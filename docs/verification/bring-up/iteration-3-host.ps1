# Bring-up iteration 3: guarded host block (Windows PowerShell 5.1, ELEVATED, attended by Z0)
# Authority: ADR 0009; Z0's decisions in reseal-proposal.md section 7; iteration-3.md.
# It repackages iteration-3.md steps 1, 3 and 4 (host side) without changing any command or check.
#
# How to use: open ONE elevated PowerShell window, paste this whole file, press Enter.
#   - It runs one phase at a time. When the guest has work to do, it opens the VM console and waits for the VM to power off.
#   - Any failed check prints "STOP: ..." with the current state, and the block ends. Nothing is deleted or forced off after a failure.
#   - It asks for three words only: SEAL after the purge (Z0's decision that step 2 passed); RESTORE to run the restores
#     now (anything else stops safely, with D2 sealed); NEXT after restore a (Z0's decision that its checks matched).
#   - Ctrl+C stops it at any point. Then read the log and the recovery notes in iteration-3.md.
#   - Log: F:\theseus-vm\bringup\iteration-3-host-<time>.log (next to the VM storage, on F:).

& {
$ErrorActionPreference = 'Stop'
$vm = 'theseus-bringup'; $d = 'F:\theseus-vm\bringup'
$p  = "$d\system.vhdx"                      # the original sealed disk: only ever read
$n  = "$d\system-2.vhdx"                    # the new disk: copied, purged, then sealed
$D1 = '7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083'
$log = "$d\iteration-3-host-$(Get-Date -Format yyyyMMddTHHmmss).log"
$phase = 'preflight'

function Log($m)  { $l = "$(Get-Date -Format o) [$phase] $m"; Write-Host $l; Add-Content -Path $log -Value $l }
function Fail($m) { throw "STOP: $m" }
function Check($name, $ok, $val) { if ($ok) { Log "OK   $name = $val" } else { Fail "$name is '$val', which is not what is required" } }
function Hash($f) { (Get-FileHash -Path $f -Algorithm SHA256).Hash }
function Isolated {                         # the same host isolation checks as iterations 1 and 2 (H1, H2, H6)
    $nic = @(Get-VMNetworkAdapter -VMName $vm).Count;                     Check 'network adapters' ($nic -eq 0) $nic
    $en  = @(Get-VMIntegrationService -VMName $vm | Where-Object Enabled).Count; Check 'enabled integration services' ($en -eq 0) $en
    $sn  = @(Get-VMSnapshot -VMName $vm).Count;                           Check 'checkpoints' ($sn -eq 0) $sn
    $ct  = (Get-VM -Name $vm).CheckpointType;                             Check 'checkpoint type' ("$ct" -eq 'Disabled') $ct
}
function Attach($disk) {                    # attach one disk at SCSI 0:0, boot from it, then confirm it is the only disk
    Add-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0 -Path $disk
    Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMHardDiskDrive -VMName $vm)
    $hd = @(Get-VMHardDiskDrive -VMName $vm)
    Check 'attached disk' ($hd.Count -eq 1 -and $hd[0].Path -eq $disk) (($hd | ForEach-Object Path) -join ', ')
}
function Detach {                           # remove every attached disk (the VM is off), then confirm none remains
    Get-VMHardDiskDrive -VMName $vm | Remove-VMHardDiskDrive
    $c = @(Get-VMHardDiskDrive -VMName $vm).Count; Check 'disks attached after detach' ($c -eq 0) $c
}
function Boot {                             # start the VM, open its console, and wait (bounded) for the guest's poweroff
    param([string]$what, [int]$minutes)
    Start-VM -Name $vm
    Start-Process vmconnect.exe -ArgumentList 'localhost', $vm
    Log ">>> GUEST: log in as vmadmin, sudo -i, run $what (iteration-3.md), then poweroff. Waiting up to $minutes min."
    $until = (Get-Date).AddMinutes($minutes)
    while ((Get-VM -Name $vm).State -ne 'Off') {
        if ((Get-Date) -gt $until) { Fail "VM still running after $minutes min. It is left running; power it off from the console" }
        Start-Sleep -Seconds 10
    }
    Log 'VM is Off'
}

try {
    $who = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    Check 'elevated' ($who.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) $true
    Log "log file $log"

    # ---- Preflight: nothing is changed here ----
    $st = (Get-VM -Name $vm).State;                Check 'VM state' ("$st" -eq 'Off') $st          # never copy a disk in use
    $hd = @(Get-VMHardDiskDrive -VMName $vm).Count; Check 'disks attached' ($hd -eq 0) $hd          # the original is not attached
    foreach ($f in $n, "$d\child3-a.vhdx", "$d\child3-b.vhdx") { Check "absent: $f" (-not (Test-Path $f)) (Test-Path $f) }   # never overwrite
    Check 'original read-only' ((Get-Item $p).IsReadOnly) (Get-Item $p).IsReadOnly
    $free = (Get-PSDrive -Name F).Free; $need = [int64]((Get-Item $p).Length * 1.5)
    Check 'free space on F: (bytes)' ($free -gt $need) $free                                        # room for the copy and children
    $h = Hash $p; Check 'original hash = D1' ($h -eq $D1) $h
    Isolated

    # ---- Phase 1 (step 1): copy, unlock only the copy, boot it for the purge ----
    $phase = 'step1'
    Copy-Item -Path $p -Destination $n                                                              # the original is only read
    $h = Hash $n; Check 'copy hash = D1' ($h -eq $D1) $h                                            # the copy is exact
    $pp = (Get-VHD -Path $n).ParentPath; Check 'copy has no parent' ([string]::IsNullOrEmpty($pp)) $pp
    Set-ItemProperty -Path $n -Name IsReadOnly -Value $false                                        # unlock ONLY the copy
    Check 'original still read-only' ((Get-Item $p).IsReadOnly) (Get-Item $p).IsReadOnly
    Attach $n; Isolated
    Boot -what 'STEP 2 (purge)' -minutes 60

    # ---- Gate: Z0 decides whether step 2 passed (S1 stop rule, diff, checks) ----
    $phase = 'gate'
    Detach
    $ans = Read-Host 'Z0: did step 2 pass every check (S1 list, diff, approved tools, ls)? Type SEAL to seal, anything else stops'
    if ($ans -cne 'SEAL') { Fail "not sealed (answer '$ans'). system-2.vhdx stays UNSEALED and writable; the original is untouched. Recovery: delete $n" }

    # ---- Phase 2 (step 3): seal the copy ----
    $phase = 'step3'
    Set-ItemProperty -Path $n -Name IsReadOnly -Value $true
    Check 'new disk read-only' ((Get-Item $n).IsReadOnly) (Get-Item $n).IsReadOnly
    $D2 = Hash $n; Log "D2 = $D2"
    $h = Hash $p; Check 'original hash still = D1' ($h -eq $D1) $h

    # ---- Optional safe stop (point ii): D2 is sealed; the restores can run another day ----
    $ans = Read-Host 'Type RESTORE to run both verification restores now; anything else stops here safely'
    if ($ans -cne 'RESTORE') { $phase = 'final'; Log "Stopped at safe point (ii). D2 = $D2 is sealed. Run the restores later with iteration-3.md step 4."; return }

    # ---- Phase 3 (step 4): two fresh, disposable restores of D2 ----
    foreach ($x in 'a', 'b') {
        $phase = "restore-$x"
        $c = "$d\child3-$x.vhdx"
        New-VHD -Path $c -ParentPath $n -Differencing | Out-Null                                    # throwaway child; D2 is only read
        $pp = (Get-VHD -Path $c).ParentPath; Check 'child parent' ($pp -eq $n) $pp
        Attach $c; Isolated
        Boot -what "RESTORE $x checks" -minutes 45
        Detach
        Remove-Item -Path $c                                                                        # discard the child
        Check "child3-$x removed" (-not (Test-Path $c)) (Test-Path $c)
        $h = Hash $n; Check 'new disk hash still = D2' ($h -eq $D2) $h
        if ($x -eq 'a') {                   # gate: restore b starts only after Z0 confirms restore a's guest checks matched
            $ans = Read-Host 'Z0: did every restore-a guest check match? Type NEXT to run restore b; anything else stops (D2 stays sealed)'
            if ($ans -cne 'NEXT') { $phase = 'final'; Log "Stopped after restore a (answer '$ans'). D2 = $D2 stays sealed. Restore b later with iteration-3.md step 4."; return }
        }
    }

    # ---- Final ----
    $phase = 'final'
    $h = Hash $p; Check 'original = D1' ($h -eq $D1) $h
    Check 'both disks read-only' ((Get-Item $p).IsReadOnly -and (Get-Item $n).IsReadOnly) $true
    Log "DONE. D2 = $D2. Paste this log and the guest outputs to Codot."
}
catch {
    Log "$($_.Exception.Message)"
    $ErrorActionPreference = 'Continue'
    $vs = (Get-VM -Name $vm -ErrorAction SilentlyContinue).State
    $ds = (Get-VMHardDiskDrive -VMName $vm -ErrorAction SilentlyContinue | ForEach-Object Path) -join ', '
    Log ("STATE: VM={0}; disks=[{1}]; system-2 exists={2}; child3-a exists={3}; child3-b exists={4}" -f `
        $vs, $ds, (Test-Path $n), (Test-Path "$d\child3-a.vhdx"), (Test-Path "$d\child3-b.vhdx"))
    Log 'Nothing has been deleted or forced off. The original system.vhdx is never written by this block. See iteration-3.md "Recovery".'
}
}

# Host side of the disposable verification VM (vm-procedure.md). Run by Z0 in an elevated Windows PowerShell 5.1.
#
#   vmhost.ps1 Preflight
#   vmhost.ps1 Create                                  new VM, network attached, installer DVD (provisioning only)
#   vmhost.ps1 RecordVm                                record VM ID and integration-service names in the store
#   vmhost.ps1 SealDisk  -Env base|golden -Source <vhdx>   VM off: make the standalone sealed parent, hash, read-only
#   vmhost.ps1 BuildChild -From base                   VM off: differencing child of sealed base + adapter, for golden only
#   vmhost.ps1 Prepare   -Env base|golden -Run <id> [-SealBoot]   fresh child, fresh output disk, input ISO, all checks
#   vmhost.ps1 Check     -Env base|golden -Run <id> [-SealBoot]   re-observe without changing anything; run just before Start-VM
#   vmhost.ps1 Collect   -Run <id>                     VM off: detach, ingest the raw output in WSL, discard the child
#
# Every failure throws. Every native call's exit status is checked. Observations are stored in the WSL evidence
# store before any decision is acted on. Nothing here runs code from the repository except the reviewed procedure
# scripts installed by Z0.
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true, Position = 0)][ValidateSet('Preflight','Create','RecordVm','SealDisk','BuildChild','Prepare','Check','Collect')][string]$Action,
  [ValidateSet('base','golden')][string]$Env,
  [ValidatePattern('^[A-Za-z0-9._-]{1,64}$')][string]$Run,
  [string]$Source,
  [ValidateSet('base')][string]$From,
  [switch]$SealBoot
)
Set-StrictMode -Version 3.0
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Vm       = 'theseus-verify'
$Root     = 'F:\theseus-vm'
$Distro   = 'Ubuntu'
$Store    = '/opt/theseus-evidence/evidence.py'
$OutBytes = 256MB
$Iso      = Join-Path $Root 'iso\ubuntu-22.04-live-server-amd64.iso'   # the verified installer (section 2)

function Fail([string]$Message) { throw "STOP: $Message" }
function Assert([bool]$Condition, [string]$Message) { if (-not $Condition) { Fail $Message } }

function Invoke-Store {
  param([string[]]$Arguments, [string]$StdIn)
  if ($PSBoundParameters.ContainsKey('StdIn')) {
    $out = $StdIn | & wsl.exe -d $Distro -u root -- python3 $Store @Arguments
  } else {
    $out = & wsl.exe -d $Distro -u root -- python3 $Store @Arguments
  }
  Assert ($LASTEXITCODE -eq 0) "evidence.py $($Arguments -join ' ') failed with status $LASTEXITCODE"
  return ($out -join "`n")
}

function Get-Seal([string]$Name) { return (Invoke-Store @('show-seal', $Name)) | ConvertFrom-Json }

function Assert-Off { Assert ((Get-VM -Name $Vm).State -eq 'Off') "$Vm must be Off" }

function Get-Observation {
  # Every host-side fact the seal depends on. Exact values; no counts inferred from empty results.
  $v = Get-VM -Name $Vm
  $fw = Get-VMFirmware -VMName $Vm
  [ordered]@{
    vm_id                  = $v.Id.Guid.ToLower()
    generation             = $v.Generation
    state                  = "$($v.State)"
    static_memory          = (-not $v.DynamicMemoryEnabled)
    memory_bytes           = $v.MemoryStartup
    processors             = $v.ProcessorCount
    automatic_checkpoints  = $v.AutomaticCheckpointsEnabled
    checkpoints            = @(Get-VMSnapshot -VMName $Vm).Count
    secure_boot            = "$($fw.SecureBoot)"
    secure_boot_template   = $fw.SecureBootTemplate
    network_adapters       = @(Get-VMNetworkAdapter -VMName $Vm).Count
    integration_services   = @(Get-VMIntegrationService -VMName $Vm | Sort-Object Name | ForEach-Object { [ordered]@{ name = $_.Name; enabled = $_.Enabled } })
    enhanced_session_host  = (Get-VMHost).EnableEnhancedSessionMode
    hard_disks             = @(Get-VMHardDiskDrive -VMName $Vm | Sort-Object ControllerLocation | ForEach-Object {
                               [ordered]@{ path = $_.Path; controller = "$($_.ControllerType)"; location = $_.ControllerLocation; passthrough = ($null -ne $_.DiskNumber) } })
    dvd_drives             = @(Get-VMDvdDrive -VMName $Vm | ForEach-Object { [ordered]@{ path = $_.Path; location = $_.ControllerLocation } })
    com_ports              = @(Get-VMComPort -VMName $Vm | Where-Object { $_.Path } | ForEach-Object { $_.Path })
    assignable_devices     = @(Get-VMAssignableDevice -VMName $Vm).Count
    gpu_partitions         = @(Get-VMGpuPartitionAdapter -VMName $Vm).Count
    fibre_channel          = @(Get-VMFibreChannelHba -VMName $Vm).Count
    first_boot_device      = "$($fw.BootOrder[0].Device.Path)"
  }
}

function Test-Sealed($Obs, $SealRec, [string]$Child, [string]$Out, [string]$InputIso) {
  $p = New-Object System.Collections.Generic.List[string]
  if ($Obs.vm_id -ne $SealRec.vm_id) { $p.Add("VM ID $($Obs.vm_id) differs from recorded $($SealRec.vm_id)") }
  if ($Obs.generation -ne 2) { $p.Add('not generation 2') }
  if ($Obs.state -ne 'Off') { $p.Add("state $($Obs.state)") }
  if (-not $Obs.static_memory -or $Obs.memory_bytes -ne 4GB -or $Obs.processors -ne 2) { $p.Add('memory or processor configuration differs') }
  if ($Obs.automatic_checkpoints) { $p.Add('automatic checkpoints enabled') }
  if ($Obs.checkpoints -ne 0) { $p.Add("$($Obs.checkpoints) checkpoint(s) exist") }
  if ($Obs.secure_boot -ne 'On' -or $Obs.secure_boot_template -ne 'MicrosoftUEFICertificateAuthority') { $p.Add('secure boot configuration differs') }
  if ($Obs.network_adapters -ne 0) { $p.Add("$($Obs.network_adapters) network adapter(s)") }
  $names = @($Obs.integration_services | ForEach-Object { $_.name })
  if ((@($names) -join '|') -ne (@($SealRec.integration_services) -join '|')) { $p.Add("integration services $($names -join ', ') differ from recorded") }
  if (@($Obs.integration_services | Where-Object { $_.enabled }).Count -ne 0) { $p.Add('an integration service is enabled') }
  if ($Obs.enhanced_session_host) { $p.Add('enhanced session mode is enabled on the host') }
  $disks = @($Obs.hard_disks)
  if ($disks.Count -ne 2) { $p.Add("$($disks.Count) hard disk(s), expected 2") }
  else {
    if ($disks[0].path -ne $Child -or $disks[0].location -ne 0) { $p.Add("system disk $($disks[0].path) is not the fresh child at location 0") }
    if ($disks[1].path -ne $Out -or $disks[1].location -ne 1) { $p.Add("second disk $($disks[1].path) is not the fresh output disk at location 1") }
    if (@($disks | Where-Object { $_.passthrough }).Count -ne 0) { $p.Add('a passthrough disk is attached') }
  }
  $dvd = @($Obs.dvd_drives)
  if ($dvd.Count -ne 1 -or "$($dvd[0].path)" -ne "$InputIso") { $p.Add("DVD media '$($dvd | ForEach-Object { $_.path })' differs from '$InputIso'") }
  if (@($Obs.com_ports).Count -ne 0) { $p.Add('a COM port is connected') }
  if ($Obs.assignable_devices -ne 0 -or $Obs.gpu_partitions -ne 0 -or $Obs.fibre_channel -ne 0) { $p.Add('an assigned device, GPU partition or Fibre Channel adapter is present') }
  if ($Obs.first_boot_device -ne $Child) { $p.Add("first boot device '$($Obs.first_boot_device)' is not the system disk") }
  $c = Get-VHD -Path $Child
  if ($c.VhdType -ne 'Differencing' -or $c.ParentPath -ne $SealRec.parent_path) { $p.Add("child $Child is not a differencing disk of $($SealRec.parent_path)") }
  $o = Get-VHD -Path $Out
  if ($o.VhdType -ne 'Fixed' -or $o.Size -ne $OutBytes) { $p.Add("output disk is not a fixed $OutBytes-byte disk") }
  return ,$p
}

switch ($Action) {
  'Preflight' {
    $f = Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All
    Assert ($f.State -eq 'Enabled') 'Microsoft-Hyper-V-All is not Enabled'
    Assert ((Get-Service vmms).Status -eq 'Running') 'vmms is not Running'
    foreach ($c in 'Get-VM','New-VM','New-VHD','Get-VHD','Convert-VHD','Get-VMAssignableDevice','Get-VMGpuPartitionAdapter','Get-VMFibreChannelHba','Get-VMComPort') {
      Assert ($null -ne (Get-Command $c -ErrorAction SilentlyContinue)) "cmdlet $c is unavailable"
    }
    Assert ($null -ne (Get-VMSwitch -Name 'Default Switch' -ErrorAction SilentlyContinue)) "'Default Switch' is missing"
    & wsl.exe --version | Out-Null; Assert ($LASTEXITCODE -eq 0) 'wsl --version failed: Store WSL with wsl --mount is required'
    & wsl.exe -d $Distro -u root -- test -x $Store; Assert ($LASTEXITCODE -eq 0) "$Store is not installed in $Distro"
    & wsl.exe -d $Distro -u root -- sh -c 'command -v xorriso >/dev/null && lsattr /var/lib/theseus/evidence/log.txt | cut -c1-20 | grep -q a'
    Assert ($LASTEXITCODE -eq 0) 'xorriso missing or the evidence log is not append-only'
    foreach ($d in 'iso','disks','sealed','build','runs') { New-Item -ItemType Directory -Force -Path (Join-Path $Root $d) | Out-Null }
    Assert (Test-Path $Iso) "installer ISO $Iso is missing"
    'PREFLIGHT OK'
  }
  'Create' {
    Assert ($null -eq (Get-VM -Name $Vm -ErrorAction SilentlyContinue)) "$Vm already exists"
    $sys = Join-Path $Root 'disks\install.vhdx'
    Assert (-not (Test-Path $sys)) "$sys already exists"
    New-VM -Name $Vm -Generation 2 -MemoryStartupBytes 4GB -Path $Root -NewVHDPath $sys -NewVHDSizeBytes 40GB -SwitchName 'Default Switch' | Out-Null
    Set-VM -Name $Vm -ProcessorCount 2 -StaticMemory -AutomaticCheckpointsEnabled $false -CheckpointType Disabled -AutomaticStartAction Nothing -AutomaticStopAction TurnOff
    Set-VMFirmware -VMName $Vm -EnableSecureBoot On -SecureBootTemplate MicrosoftUEFICertificateAuthority
    Get-VMIntegrationService -VMName $Vm | Disable-VMIntegrationService
    Set-VMHost -EnableEnhancedSessionMode $false
    Add-VMDvdDrive -VMName $Vm -Path $Iso
    Set-VMFirmware -VMName $Vm -FirstBootDevice (Get-VMDvdDrive -VMName $Vm)
    "CREATED $((Get-VM -Name $Vm).Id)"
  }
  'RecordVm' {
    Assert-Off
    $names = @(Get-VMIntegrationService -VMName $Vm | Sort-Object Name | ForEach-Object { $_.Name })
    Assert (@(Get-VMIntegrationService -VMName $Vm | Where-Object Enabled).Count -eq 0) 'an integration service is enabled'
    Invoke-Store @('seal-vm', (Get-VM -Name $Vm).Id.Guid.ToLower()) -StdIn (ConvertTo-Json -Compress @($names)) | Out-Null
    'RECORDED'
  }
  'SealDisk' {
    Assert ($Env -and $Source) 'SealDisk needs -Env and -Source'
    Assert-Off
    Assert (@(Get-VMNetworkAdapter -VMName $Vm).Count -eq 0) 'remove every network adapter before sealing'
    Assert (@(Get-VMHardDiskDrive -VMName $Vm | Where-Object Path -eq $Source).Count -eq 0) 'detach the source disk first'
    $dest = Join-Path $Root "sealed\$Env.vhdx"
    Assert (-not (Test-Path $dest)) "$dest already exists"
    Convert-VHD -Path $Source -DestinationPath $dest -VHDType Dynamic
    Assert ((Get-VHD -Path $dest).VhdType -eq 'Dynamic') 'sealed parent is not a standalone dynamic disk'
    Set-ItemProperty -Path $dest -Name IsReadOnly -Value $true
    $h = (Get-FileHash -Path $dest -Algorithm SHA256).Hash.ToLower()
    Invoke-Store @('seal-disk', $Env, $dest, $h) | Out-Null
    "SEALED $Env $h"
  }
  'BuildChild' {
    Assert-Off
    $seal = Get-Seal 'base'
    Assert ($seal.state -eq 'accepted') 'base is not accepted'
    Assert ((Get-FileHash -Path $seal.parent_path -Algorithm SHA256).Hash.ToLower() -eq $seal.parent_sha256) 'sealed base hash differs'
    $child = Join-Path $Root 'build\golden-build.avhdx'
    Assert (-not (Test-Path $child)) "$child already exists"
    Get-VMHardDiskDrive -VMName $Vm | Remove-VMHardDiskDrive
    New-VHD -Path $child -ParentPath $seal.parent_path -Differencing | Out-Null
    Add-VMHardDiskDrive -VMName $Vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0 -Path $child
    Add-VMNetworkAdapter -VMName $Vm -SwitchName 'Default Switch'
    Set-VMFirmware -VMName $Vm -FirstBootDevice (Get-VMHardDiskDrive -VMName $Vm -ControllerLocation 0)
    "BUILD CHILD $child (network attached: provisioning only)"
  }
  'Prepare' {
    Assert ($Env -and $Run) 'Prepare needs -Env and -Run'
    Assert-Off
    $seal = Get-Seal $Env
    if ($SealBoot) { Assert ($seal.state -eq 'disk-recorded' -or $seal.state -eq 'accepted') "$Env has no sealed disk" }
    else { Assert ($seal.state -eq 'accepted') "$Env is not accepted" }
    $h = (Get-FileHash -Path $seal.parent_path -Algorithm SHA256).Hash.ToLower()
    Assert ($h -eq $seal.parent_sha256) "sealed parent hash $h differs from recorded $($seal.parent_sha256)"
    Assert ((Get-ItemProperty -Path $seal.parent_path).IsReadOnly) 'sealed parent is not read-only'
    $dir = Join-Path $Root "runs\$Run"
    if ($SealBoot) { Invoke-Store @('open-run', $Run) | Out-Null; New-Item -ItemType Directory -Path $dir | Out-Null; $inputIso = '' }
    else {
      $inputIso = Join-Path $dir 'input.iso'
      Assert (Test-Path $inputIso) "$inputIso missing: run make_input.py first"
      $isoHash = (Get-FileHash -Path $inputIso -Algorithm SHA256).Hash.ToLower()
      $stored = & wsl.exe -d $Distro -u root -- sha256sum "/var/lib/theseus/evidence/runs/$Run/input.iso"
      Assert ($LASTEXITCODE -eq 0) 'cannot hash the stored input ISO'
      Assert ((-split $stored)[0] -eq $isoHash) 'the Windows input ISO differs from the stored one'
    }
    $child = Join-Path $dir 'system.avhdx'; $out = Join-Path $dir 'out.vhdx'
    Assert (-not (Test-Path $child) -and -not (Test-Path $out)) 'run disks already exist: use a new run ID'
    Get-VMHardDiskDrive -VMName $Vm | Remove-VMHardDiskDrive
    Get-VMNetworkAdapter -VMName $Vm | Remove-VMNetworkAdapter
    New-VHD -Path $child -ParentPath $seal.parent_path -Differencing | Out-Null
    New-VHD -Path $out -SizeBytes $OutBytes -Fixed | Out-Null
    Add-VMHardDiskDrive -VMName $Vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0 -Path $child
    Add-VMHardDiskDrive -VMName $Vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 1 -Path $out
    if ($inputIso) { Set-VMDvdDrive -VMName $Vm -Path $inputIso } else { Set-VMDvdDrive -VMName $Vm -Path $null }
    Set-VMFirmware -VMName $Vm -FirstBootDevice (Get-VMHardDiskDrive -VMName $Vm -ControllerLocation 0)
    $obs = Get-Observation
    $problems = Test-Sealed $obs $seal $child $out $inputIso
    $rec = [ordered]@{ run = $Run; environment = $Env; seal_boot = [bool]$SealBoot; parent_sha256 = $h; observation = $obs; problems = @($problems); ok = ($problems.Count -eq 0); at = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
    Invoke-Store @('put', $Run, 'host-pre.json') -StdIn (ConvertTo-Json -Depth 6 $rec) | Out-Null
    Assert ($problems.Count -eq 0) ("host checks failed: " + ($problems -join '; '))
    "PREPARED $Run: start the VM, open a basic console session, and follow section 7.3"
  }
  'Check' {
    Assert ($Env -and $Run) 'Check needs -Env and -Run'
    $seal = Get-Seal $Env
    $dir = Join-Path $Root "runs\$Run"
    $inputIso = if ($SealBoot) { '' } else { Join-Path $dir 'input.iso' }
    $h = (Get-FileHash -Path $seal.parent_path -Algorithm SHA256).Hash.ToLower()
    $obs = Get-Observation
    $problems = Test-Sealed $obs $seal (Join-Path $dir 'system.avhdx') (Join-Path $dir 'out.vhdx') $inputIso
    if ($h -ne $seal.parent_sha256) { $problems.Add("sealed parent hash $h differs from recorded") }
    $n = 1; while (Test-Path (Join-Path $dir "check-$n.done")) { $n++ }
    New-Item -ItemType File -Path (Join-Path $dir "check-$n.done") | Out-Null
    $rec = [ordered]@{ run = $Run; check = $n; parent_sha256 = $h; observation = $obs; problems = @($problems); ok = ($problems.Count -eq 0); at = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
    Invoke-Store @('put', $Run, "host-check-$n.json") -StdIn (ConvertTo-Json -Depth 6 $rec) | Out-Null
    Assert ($problems.Count -eq 0) ("host checks failed: " + ($problems -join '; '))
    "CHECKED $Run ($n): start the VM now"
  }
  'Collect' {
    Assert ($Run) 'Collect needs -Run'
    Assert-Off
    $dir = Join-Path $Root "runs\$Run"; $out = Join-Path $dir 'out.vhdx'; $child = Join-Path $dir 'system.avhdx'
    $obs = Get-Observation
    Get-VMHardDiskDrive -VMName $Vm | Remove-VMHardDiskDrive
    Set-VMDvdDrive -VMName $Vm -Path $null
    & wsl.exe --mount --vhd $out --bare
    Assert ($LASTEXITCODE -eq 0) "wsl --mount --vhd $out --bare failed"
    try {
      $result = Invoke-Store @('ingest', $Run)
    } finally {
      & wsl.exe --unmount $out | Out-Null
    }
    $rec = [ordered]@{ run = $Run; observation_at_collect = $obs; out_sha256 = (Get-FileHash -Path $out -Algorithm SHA256).Hash.ToLower(); at = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
    Invoke-Store @('put', $Run, 'host-post.json') -StdIn (ConvertTo-Json -Depth 6 $rec) | Out-Null
    Set-ItemProperty -Path $out -Name IsReadOnly -Value $true
    Remove-Item -Path $child                  # discard: nothing from a run is carried forward
    Invoke-Store @('close-run', $Run) | Out-Null
    $result
  }
}

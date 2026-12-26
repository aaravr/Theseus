# Hyper-V verification VM procedure review, round 2

## Summary

Static review of `f62da5b..6a06353`, authored by Claude and independently reviewed by Codex under ADR 0002, ADR 0006 and ADR 0007. This is the second and final permitted repair round for this procedure.

No repository file was executed. No tests, builds, PowerShell, Hyper-V, Podman or network operations were performed. The only workstation facts accepted are Z0's confirmation that `Microsoft-Hyper-V-All` is Enabled and `vmms` is Running after restart.

The repair makes substantial progress. Explicit sealed parents address the original disk ancestry problem. Independent ISO hashing, raw Git materialisation, root-controlled capture, raw output transfer and immutable evidence files are appropriate improvements.

**The procedure remains unexecutable as written.** The Windows script contains a parse error affecting every action. The prescribed virtual storage layout conflicts with the retained DVD drive. Guest provisioning and seal inspection have unresolved compatibility and reproducibility problems. The Git bundle does not advertise a branch or HEAD for the prescribed clone. Independently, the evidence store can accept a seal without two distinct successful boots, and several incomplete observations and records can still pass.

The failures below concern existing round-1 blocking properties and the ability to establish the verification environment. No additional runner architecture is proposed.

References use `V` for `docs/verification/vm-procedure.md`, `D` for `docs/increments/008-decomposition.md`, and the following filenames relative to `docs/verification/vm/`.

| Abbreviation | File |
|---|---|
| H | `vmhost.ps1` |
| P | `provision_base.sh` |
| S | `seal_check.py` |
| G | `guest_run.py` |
| M | `make_input.py` |
| E | `evidence.py` |
| R | `rehearsal/probe.py` |

## Round-1 BLOCKING status

| Finding | Status | Evidence |
|---|---|---|
| 1 — Golden disk identity | PARTLY RESOLVED | V:26,135–156,322–329. H:152–178,183–224. Standalone parent hashing and explicit child ancestry improve identity. The host script cannot execute, the storage layout conflicts, final checks omit required properties and seal acceptance does not establish two independent restores. |
| 2 — Failed observations reporting success | PARTLY RESOLVED | S:56–78,187–203,224–268,270–304. Checked subprocesses and direct socket-table reads improve inspection. Several errors are still interpreted as absence, effective privilege policy is not established and incomplete golden inventories can pass. |
| 3 — Stable manifest and exclusions | PARTLY RESOLVED | V:146–156,176–207. S:105–177,187–190,314–324. The installer digest and canonical listings are included. Observation precedes settling, volatile state remains in scope, relevant isolation properties are omitted and the acceptance gate permits the same boot twice. |
| 4 — Integration, credentials and forwarded access | PARTLY RESOLVED | V:84,193–207. H:69–77,139–149. S:232–284. Integration-service enumeration and the basic-console rule improve coverage. Credential and privilege checks remain incomplete, inspection errors are suppressed and the Ubuntu user-manager configuration can itself violate the exclusions. |
| 5 — Rehearsals | PARTLY RESOLVED | V:209–223. G:303–358,517–535. R:38–69. Full-run specifications and both subject identities are provided. R1–R6 cannot be completed through the prescribed sequence. R5 does not establish that its escaped child existed. The privileged path remains explicitly deferred. |
| 6 — Independently bound input | PARTLY RESOLVED | M:64–132. G:151–197. H:191–197,216–230. Fresh staging and guest raw-device hashing are substantial repairs. The bundle advertisement is unsuitable for the prescribed clone, bootstrap provenance remains insufficiently checked and the final host check does not verify media contents. |
| 7 — Executed Git context and invocation | PARTLY RESOLVED | G:204–283,303–358. The detached HEAD, index, raw bytes, directory inventory and direct argv representation address the principal round-1 defects. Materialisation can fail before those checks, execution setup can be mistaken for a subject result and the required test-tree identity remains absent. |
| 8 — Export and protected capture | PARTLY RESOLVED | G:292–398,447–505. E:187–245. H:232–251. Raw transfer avoids the original exFAT problem. Cleanup does not establish complete subject quiescence, collection can follow a replaced evidence root, archive traversal is inadequately constrained and transfer failures lack complete protected disposition. |
| 9 — Complete records and custody | PARTLY RESOLVED | V:273–320. E:84–109,150–166,205–251. G:401–444,466–505. Exclusive immutable files and checked appends improve custody. Seal acceptance, expected inventory, attempt recording, JUnit completeness and final closure remain insufficient. |

## BLOCKING

### 1. Windows PowerShell cannot parse the host script

**Evidence:** H:214, V:74–82,98–104,135–151,251–253.

The expandable string `"PREPARED $Run: start the VM, ..."` contains an unbraced variable immediately followed by a colon. Windows PowerShell interprets the colon as part of a scoped variable reference and rejects the invalid reference.

PowerShell parses the entire script before selecting the requested action. This prevents `Preflight` as well as every subsequent action. The script's terminating-error policy and evidence-writing functions never run.

**Failure mode:** execution stops before a protected host observation exists.

**Required change:** delimit the variable as `${Run}` or use explicit formatting. Establish successful Windows PowerShell 5.1 parsing of the entire reviewed file before treating any action as available.

### 2. The prescribed Hyper-V storage layout cannot be assembled as written

**Evidence:** H:136–142,171–177,199–208. V:135–149,170–174.

The Generation 2 VM initially has its system disk at SCSI controller 0, location 0. `Add-VMDvdDrive` supplies no explicit location, so the DVD takes the next available location, ordinarily 1. Section 4.4 ejects the media by setting its path to `$null`. The DVD drive remains attached at that location.

`Prepare` subsequently tries to attach the output disk at controller 0, location 1. A DVD drive and hard disk cannot occupy the same controller slot. The first clean seal boot therefore encounters a storage conflict before `host-pre.json` is written.

The child paths also use the Hyper-V checkpoint extension `.avhdx` for manually created `New-VHD` differencing disks (H:171,199,203). The documented standalone VHD/VHDX creation path should use `.vhdx` for these explicitly managed children. The procedure provides no compatibility check establishing that the selected module accepts the checkpoint extension for this operation.

The storage observations omit controller numbers and do not check the DVD location (H:71–73,96–104). They cannot establish the exact claimed topology.

**Failure mode:** the conflicting attachment stops preparation before its protected observation. Incomplete topology comparisons can also report success for an unintended configuration.

**Required change:** allocate explicit, distinct SCSI controller numbers and locations for the system disk, output disk and DVD from creation onward. Use a supported differencing-disk filename and update every corresponding path. Observe and compare the complete topology. Ensure that a failed attachment produces a retained failure record and a defined Off-state cleanup path.

### 3. The bootstrap and provisioning sequence does not establish the prerequisites it consumes

**Evidence:** V:53–82,108–130. H:116–130. P:13–22,48–61,76–84.

Several ordering and compatibility issues remain.

- Section 2 copies `vmhost.ps1` and the installer into `F:\theseus-vm` and its `iso` subdirectory before the host script creates those directories at H:128. Neither directory is an established host fact.
- The WSL installation loop and provisioning-ISO construction have no mandatory failure handling for every Git extraction, comparison and checksum operation. The provisioning ISO's checksum list is generated from whatever was successfully written. A failed extraction can leave a truncated or empty file with a matching newly generated checksum. The initial Git calls also lack the replacement-object exclusions used later by M:25–26.
- The installer is verified in WSL, but the actual Windows installer copy is checked only for existence at H:129. The guest subsequently records a manually supplied digest at P:65–66. Neither operation demonstrates that the installer actually attached to the VM has that digest.
- Ubuntu's `loginctl enable-linger` takes a single user argument for this operation. P:61 supplies both users in one invocation. Provisioning must establish linger and the runtime directory separately for each account.
- `set -e` does not make the package-discovery pipeline at P:16–17 reliable. `|| true` converts producer failures into an apparently empty removal list. The paired `grep` commands at P:59–60 also permit failure of the left side of `&&` without terminating the script.
- The subordinate-ID checks compare line counts and selected records. They do not establish non-overlap against existing allocations for either file. The installer-created account is not the only account that can already have an allocation.

The two confirmed workstation facts establish none of these prerequisites.

**Failure mode:** missing directories or unavailable user runtime state can stop construction without a protected attempt record. Failed extraction, incorrect installer provenance and incomplete provisioning checks can instead produce apparent success.

**Required change:** establish the Windows directories before their first use. Require successful extraction from the reviewed commit with isolated Git configuration, independent blob comparisons and checked checksum production. Compare the actual attached installer copy with the authenticated digest. Enable and verify lingering separately for both users, check each provisioning producer independently and validate the complete subordinate-ID allocations.

### 4. The Ubuntu seal is not demonstrated to be executable or reproducible

**Evidence:** V:146–156,176–207. P:13–46,61,70–83. S:105–177,187–220,250–268,314–324.

The two-boot design is appropriate, but the current manifest and exclusions do not establish the claimed deterministic state.

**Observation order.** `evaluate()` computes the manifest first. `systemctl is-system-running --wait` occurs later in `exclusions()`. The manifest can therefore describe a different boot phase from the one whose exclusions succeed. The subject user managers are enabled at boot, and `podman images` runs after their home listings are collected. That invocation can initialise or change user storage and runtime state.

**Ubuntu user services.** The two lingering user managers and the console login can activate installed user socket units, including GnuPG agent sockets. S:250–253 rejects those sockets by name. Provisioning neither removes nor disables the relevant socket units nor establishes their absence. This is a concrete compatibility problem on an installation containing those enabled units. The procedure cannot assume that selecting a minimal installation settles it.

**Home contents.** S:165–167 hashes every regular file beneath `/home/*` and `/root` outside the selected Podman subtree. Login history, caches and other session-generated files are included. Removing history during provisioning does not establish their state after the later console login, `sudo -i`, provisioning shell exit or subsequent user-manager startup. The manifest definition provides no settled observation point for these changes.

**Mount identities.** S:139–146 records only target, filesystem type and source. It discards mount root, security-relevant mount options and propagation information. Two bind mounts from different directories of the same filesystem can have identical recorded triples. A read-only mount and a writable mount can also compare equal. This loses isolation-relevant differences. Conversely, a device-dependent source name can vary between otherwise equivalent boots.

**Excluded storage.** S:105,119–123 excludes the entire `.local/share/containers` subtree, substantially more than the database described at V:183. Image IDs alone do not establish the absence of additional containers, writable layers, persistent volumes or other local container state. The subject can see such state even when the image list matches.

**Kernel facilities.** The module checks improve round 1. Nevertheless, the selected Ubuntu kernel must actually be compatible with the list of prohibited built-ins and the required `/proc/net` tables. An `install ... /bin/false` rule cannot disable a built-in facility. Provisioning does not establish this compatibility before committing the image to the immutable seal namespace.

Two clean boots might happen to produce equal hashes. Static inspection does not establish that they will. Equal hashes under this definition would also leave material isolation differences undetected.

**Failure mode:** ordinary boot variation and active user sockets can make the seal fail safely with a recorded guest failure. Omitted mount properties and container state can yield a false match.

**Required change:** settle the system and both subject contexts before taking any manifest observation. Establish the required Ubuntu service and socket configuration explicitly. Use a deterministic console and user-state observation point. Retain canonical mount roots and security-relevant options while excluding only identified volatile fields. Account for persistent container state independently of image IDs. Establish kernel and tool compatibility before recording the parent, then require two independently verified clean boots and an ordinary input-attached boot to reproduce the accepted manifest.

### 5. Seal inspection can still accept failed observations and insufficient privilege or credential exclusions

**Evidence:** S:108–115,166–173,187–190,224–268,270–304. R:50–53. V:193–207.

There are several remaining false-success paths.

- S:254–258 catches every `InspectionError` from `/proc/<pid>/environ` and assumes the process exited. Permission errors, I/O errors and other inspection failures are accepted as absence.
- The token scan at S:261–269 uses `os.walk` without an error callback. An unreadable subtree is silently skipped. Several `isdir` and `lexists` tests similarly collapse certain observation errors into absence.
- The banned-unit checks at S:228–231 inspect text without validating the command's status against the expected inactive or unavailable-unit outcome.
- Package status is tested using the first character of `${db:Status-Abbrev}` at S:224–227. That character describes the requested package selection. An installed package on hold can have status `hi ` and escape the check.
- S:270–284 checks supplementary group member lists and sudoers text. It omits primary group membership and effective permissions through other groups, aliases, included policy or numerical identities. A grant to a group other than the few hard-coded names can pass. `sudo -n true` failing in the rehearsal does not establish that no other privileged command is authorised.
- S:237–242 scans selected Git configuration files as text. Included credential-helper configurations are not resolved. Agent detection relies on socket names and two environment variables, with the process-inspection failure described above.
- S:288–303 accepts a golden mapping containing images for only one subject and accepts an empty wheelhouse directory. It never compares the actual wheelhouse against an independently reviewed expected file-and-hash inventory. A nonempty image list for one user and an empty list for the other satisfy `any(expected.values())`.

These defects affect baseline acceptance itself. The immutable parent digest preserves whatever state was accepted, including an incorrectly accepted state.

**Failure mode:** false seal success and acceptance of an environment lacking required offline inputs or privilege exclusions.

**Required change:** distinguish process disappearance from every other inspection error, make traversal errors fatal and validate producer status and output together. Check actual installed package state, effective identity and privilege policy for both users, and resolved credential configuration. Require complete independently recorded image mappings and wheelhouse inventories for the roles that will execute the reviewed controls.

### 6. The ordinary input bundle does not provide the ref required by the prescribed clone

**Evidence:** M:92–105. G:204–217. V:227–234,265–267.

`make_input.py` creates a bundle advertising only `refs/theseus-run/<run-id>`. This is outside `refs/heads/` and `refs/tags/` and the bundle advertises no `HEAD`.

The guest performs an ordinary `git clone --no-local --no-checkout` without a refspec naming that namespace. The default clone selection does not establish that the custom ref or its objects will be fetched. A bundle can pass `git bundle verify` in the source repository while producing an apparently empty clone for this invocation. The later `update-ref HEAD <commit>` then cannot establish the required commit if its object was not imported.

The explicit detached HEAD, index and raw-tree comparisons are valuable once the objects are present. They do not repair missing object transfer.

The producer also creates and subsequently deletes a temporary ref in the original repository without requiring that it was absent (M:99–104). A pre-existing ref of that name can be overwritten and deleted.

**Failure mode:** ordinarily a recorded `materialise` failure before invocation. R1, R2, R4 and R5 cannot demonstrate their intended properties through a failed materialisation.

**Required change:** advertise a temporary branch compatible with the specified clone or explicitly import the exact advertised ref into the fresh guest repository. Require object availability and verify the advertised commit before setting HEAD. Protect against pre-existing temporary refs and delete only the ref created by this attempt. Retain the existing independent HEAD, index, raw-byte and directory comparisons.

### 7. Final host checks and seal acceptance do not prove the required independent boots

**Evidence:** H:82–112,183–230. E:145–166,241–251. V:146–156,160–174,220,251–253.

`Prepare` verifies the parent read-only attribute and compares the Windows input ISO hash with the protected copy. `Check` repeats neither operation. It checks the DVD path and parent digest. Replacing the ISO contents at the same path or removing the parent's read-only attribute after preparation can therefore produce `CHECKED`. Guest raw-device hashing provides a separate later defence against changed input contents, but the host result itself is inaccurate.

`Test-Sealed` also omits the effective checkpoint type. Zero existing checkpoints and disabled automatic checkpoints do not establish that checkpoint creation is disabled.

More importantly, `accept-seal` accepts the same label for both arguments. For example, supplying `seal-base-1` twice satisfies the two-digest comparison using one record. The acceptance function checks only `host-pre.json`, its `ok` flag, the parent digest, the guest purpose and result, and the reported manifest digest.

It does not require:

- distinct boot labels and independently identified fresh children;
- a successful final `host-check-*.json`;
- agreement between the guest run identifier, requested environment and host seal-boot record;
- the actual retained `manifest.txt` to hash to the reported digest;
- successful post-collection observation, disposal or run closure.

The immutable accepted record can therefore be created without the evidence that V:151–154 claims is mandatory.

**Failure mode:** false host OK or false seal acceptance, including acceptance after one boot.

**Required change:** repeat every required effective host and media check immediately before start. Record and validate the effective checkpoint setting. Require two distinct, fully collected and closed seal attempts with consistent identities, successful final checks, verified retained manifests and independently established child identities. Refuse acceptance after any missing or failed required observation.

### 8. The rehearsal controls do not yet establish the execution and cleanup properties

**Evidence:** V:209–223,251–271,322–329,366–369. G:303–358,438–444. R:38–69. `rehearsal/run-timeout.json`:3–7.

The supplied subject commands and direct `setpriv` transitions improve the earlier rehearsal. Several properties remain unresolved even after the preceding execution defects are corrected.

R1 and R2 record identity but the probe never checks it against an independently expected identity. The external comparison at V:215–216 must therefore be performed and retained. A zero probe exit alone does not establish the intended user and group context.

The R5 command backgrounds `setsid sleep 600` and then runs an ordinary foreground sleep. A failure to start the background command still allows the foreground sleep to time out. The resulting record can satisfy the specified timeout and empty-survivor observations without ever creating a process outside the original session.

R6 demonstrates an extra disk and a different DVD path. It does not cover changed media at the same path, which H:216–230 currently accepts. Its successful third check also does not erase the two failed host checks under V:309–318. The rehearsal needs an explicit retained negative-control disposition.

The golden backend control has no executable frozen specification in this revision. Moreover, the base provisioning masks `systemd-networkd` and `systemd-resolved` (P:21–22). `BuildChild` adds a network adapter but provides no authorised provisioning-only restoration of addressing and name resolution. The online golden construction described at V:326–328 cannot assume that attaching the adapter restores those services.

V:223,366–369 explicitly defer privileged synthetic rehearsals and DF. That correctly prevents premature credit, but leaves those portions of round-1 B5 unresolved. The present procedure cannot establish their execution contexts.

**Failure mode:** failed prerequisites can stop a rehearsal. R5 can produce a seemingly correct negative-control record without exercising its intended escaped child. Golden construction can fail before the backend control.

**Required change:** retain the independent identity comparison, establish and record successful creation of the R5 child in a separate session before testing cleanup, and distinguish expected rehearsal failures from failed candidate checks. Specify the provisioning-only return to network operation and the subsequent removal of that state before sealing golden. Require reviewed executable backend controls in both actual subject contexts before golden use. Keep deferred privileged and DF work ineligible for credit.

### 9. Cleanup and collection do not establish protected, complete subject evidence

**Evidence:** G:292–398,466–505. V:268–280.

`user_processes()` identifies processes through ownership of `/proc/<pid>`. That ownership is not a complete record of process credentials. Linux can expose a non-dumpable process's proc directory as root-owned. Rootless Podman can also have processes running under mapped subordinate IDs. Neither category is reliably covered by equality to the single subject UID.

Killing the process group, stopping the user manager and scanning that UID therefore do not establish that all subject descendants have stopped. A surviving writer invalidates the subsequent pathname-based collection.

The subject owns its home and can replace `~/evidence` itself. `os.walk(evidence)` follows the starting directory if it is a symlink. `O_NOFOLLOW` at G:389 protects only the last pathname component. The collector does not verify and retain the identity of the original evidence directory, reject hard-linked output files, or establish that each opened file is the same regular file previously inspected. `os.walk` also has no fatal error callback.

The size checks occur after streams have already been written to the system disk. Individual output limits do not ensure that the combined tar fits the output device. Export can fail after the subject has filled available storage, leaving no guest record outside the disposable child.

The raw export checks the payload on read-back but not the actual header. Both writes ignore their returned byte counts (G:493–504). A header failure can leave an apparent guest success followed by ingestion failure.

**Failure mode:** false clean teardown, substituted or incomplete evidence, or loss of the protected guest attempt during export.

**Required change:** establish quiescence for the complete execution context, including mapped processes, before any collection. Retain the original evidence-directory identity and traverse beneath it without following replacement links. Reject hard links, traversal failures and changed file identities. Bound aggregate output sufficiently to preserve the failure record. Check complete header and payload writes and read back both. Preserve an external invalid-attempt record whenever export cannot complete.

### 10. Ingestion can escape the run namespace and does not independently establish completeness

**Evidence:** E:39–40,53–56,187–245. G:53,468–489. V:294–307.

`NAME_RE` accepts both `.` and `..`. The archive-member validation at E:223–226 therefore permits parent-directory components. E:238–240 subsequently joins those components into a destination path and creates directories and files as WSL root. Requiring the first component to equal the run label does not guarantee containment beneath that label.

`O_EXCL` and `O_NOFOLLOW` on the final file do not constrain intermediate path traversal. The same identifier pattern also permits special run identifiers that are not valid independent run directories.

This is directly contrary to the protected host-ingestion property required by round-1 B8.

The inventory comparison at E:230–236 establishes agreement between two pieces of information from the same payload. There is no comparison against an independently expected set of root records and subject outputs for that run. A payload containing a consistent inventory and a `run.json` claiming completion can omit mandatory files. The seal acceptance function subsequently relies on that claim.

The guest prints the payload digest at G:545. Section 7 does not require Z0 to retain and independently compare that observation with the ingested digest. The host verifies the payload against its accompanying header instead.

**Failure mode:** root writes outside the intended run namespace, acceptance of incomplete evidence, or acceptance of a self-consistent substituted export.

**Required change:** reject special path components and identifiers explicitly, enforce containment for every destination component and validate the complete archive before writing extracted members. Compare the retained payload digest with the independently observed guest value. Require the exact expected protected files and subject inventory appropriate to the attempt's recorded stage before accepting a complete result.

### 11. A complete run record still does not establish the required execution outcome

**Evidence:** D:112–143. M:106–108. G:180–197,303–358,401–444,473–476. E:241–251. V:282–292,309–320.

The recorded `tree` is the repository root tree. Neither the input record nor the guest record contains the specifically required `git rev-parse <commit>:drafts/assurance/tests` identity. This prevents direct enforcement of the RG test-tree comparison required by D.

The execution record is populated before `setpriv` has established the requested process. The returned status is subsequently compared with the expected subject status without distinguishing an execution-wrapper or program-launch failure from a subject exit. A matching nonzero setup failure can satisfy a spec expecting a nonzero result.

JUnit is optional for every spec. Omitting it while supplying expected nodes or targets returns success at G:404–405. A target absent from the expected inventory can be recorded with outcome `absent` at G:430–431 without producing a problem. A test case with no recognised outcome element defaults to passed. The constructed `classname::name` is not necessarily the reviewed pytest node ID. No mapping is defined to establish that identity.

The procedure correctly reserves credit for an external decision. That reservation does not make an incomplete `result: complete` record suitable for the required independent comparison. The protected record must distinguish missing test evidence, setup failure, intended obligation failure, completed controls and successful teardown.

**Failure mode:** false complete record, particularly for missing test evidence or a nonzero setup failure.

**Required change:** record and verify the designated tests-tree ID. Separate successful privilege transition and program launch from the subject's status. Require a complete, unambiguous test inventory for applicable runs, enforce membership of every target, retain the reviewed node identity mapping and reject missing or malformed evidence. Require independently recorded control and teardown outcomes before considering the record complete for its verification purpose.

### 12. Failure retention, collection and resealing are incomplete

**Evidence:** V:29,86–94,146–156,294–307,326–329. H:145–164,180–214,232–251. M:64–124. E:101–109,121–137,248–251. G:113–127,539–545.

The immutable evidence design is useful, but the lifecycle does not yet preserve every required attempt.

- `make_input.py` opens the protected run only after repository inspection, bundle creation and ISO creation. Earlier failures produce no protected attempt.
- Seal preparation opens the run after several checks. Host exceptions before `host-pre.json` and exceptions in `Get-Observation` or `Test-Sealed` do not produce a structured failed observation.
- Guest step handling catches selected exceptions. Other exceptions, including `TypeError` from an inadequately validated spec or unexpected producer shape, can terminate the procedure without export.
- If `ingest` fails, PowerShell executes the `finally` block and propagates the exception. The remaining post-observation, retention, disposal and closure operations are skipped. The native exit status of `wsl.exe --unmount` is never checked.
- `close-run` sets an immutable attribute without checking required records, identity agreement, successful collection or teardown.
- The prescribed correction after a failed seal has no executable append-only path. `SealDisk` refuses the existing destination, and `cmd_seal_disk` refuses the existing `<env>.disk.json`. The initial VM record is likewise exclusive. Repeating §4.4 for golden includes `RecordVm`, which attempts to recreate the existing `vm.json`. The fixed seal-boot labels also cannot be reused.

These are concrete problems for the first failed bootstrap or seal attempt. Performing the documented correction would require replacing retained records or inventing a new procedure.

**Failure mode:** an operation may stop safely while its failure goes unrecorded, collection can leave an incomplete attempt without a verified disposition, and an unsuccessful seal can prevent the next authorised construction entirely.

**Required change:** reserve a unique protected attempt before fallible preparation, retain terminal success or failure for each phase and check unmount and disposal explicitly. Validate required records before successful closure. Define append-only identities for successive seal attempts and their boot records. Reuse the already verified VM identity where appropriate. Preserve previous attempts without overwriting their disks or evidence.

## SHOULD-FIX

None separately. The remaining round-1 prerequisite, provisioning and procedure-ordering issues included above directly affect execution or a blocking property.

## NIT

None. The two confirmed workstation facts are now accurately distinguished from the outstanding observations at V:10–14.

## Disposition

The revised procedure does not establish a reproducible, executable verification environment. Several defects prevent reaching the first accepted base seal. Others can yield false success even if the immediate execution defects are corrected.

This is the second CHANGES verdict for the procedure. Under the stated repair limit and ADR 0002, the procedure remains blocked for Z0 disposition. No further repair round, VM creation, verification execution or evidence credit is authorised by this review. The existing containment and separate workstation obligations remain in force.

VERDICT: CHANGES
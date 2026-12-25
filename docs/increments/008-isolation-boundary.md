---
status: proposed
coder:
reviewer:
round: 1
---
# 008 · Minimum permanent isolation boundary (roadmap 0A.R)

Built in the private `theseus-assurance` repository. This brief is the plan, for independent review before any implementation.

## Scope

1. **Runner.** A `gate` command in `theseus-assurance`, run on the host: `gate --repo <url> --sha <sha> --base <sha>`.
2. **Exact-SHA export.** The runner keeps its own bare mirror (outside every agent worktree), fetches, checks that the SHA exists, and extracts `git archive <sha>` into a fresh temporary directory. No `.git`, no link back to any repository.
3. **Disposable offline container (Z2a).** Rootless Podman, no daemon and no root-equivalent socket, with an image pinned by digest and built from a Containerfile in `theseus-assurance` whose tool versions are locked by hash. Each run gets a new container with:
   - `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, and a non-root user;
   - pids, memory and CPU limits;
   - the source mounted read-only and copied into a tmpfs work directory;
   - the approved policy directory mounted read-only;
   - no host home, environment, socket or device mounts;
   - a wall-clock deadline, after which the runner removes the container.
4. **Approved commands only.** The gates come from `policy/gates.toml` in `theseus-assurance`: ruff with the policy config, pytest with plugin autoload disabled, and the secret scan copied from `tools/scan.py`. The candidate's `Makefile` is never run.
5. **Receipts outside the candidate.** The runner writes one receipt per run, append-only and readable only by the owner, hash-chained to the previous receipt. It records:
   - the candidate SHA, base SHA, assurance revision, policy digest and image digest;
   - for each gate, the command, exit status, duration and output digests.

   The verdict comes only from exit statuses the runner observed. Any file the candidate writes is ignored.
6. **Adversarial tests**, using disposable repositories and synthetic canary credentials, each with a positive control and a removal run:

   | Test | Denial | Positive control | Removal run (one control changed in the argument builder, inside the test) |
   |---|---|---|---|
   | T1 git metadata | A candidate that writes `core.fsmonitor` or a hook into its "repository": no `.git` exists, and the disposable trusted repository is byte-identical afterwards | The same write succeeds against a plain writable mount | Mounting a checkout that has `.git`: the write lands, and the test fails |
   | T2 host home | Reading a canary `hosts.yml` by absolute path fails | The canary is readable on the host | Bind-mounting home: the canary is read, and the test fails |
   | T3 network | Connecting to a host listener started by the test fails | The host can connect to it | `--network=host`: it connects, and the test fails |
   | T4 environment | A canary `GH_TOKEN` in the runner's environment is absent inside | It is present in the runner | Passing the host environment through: it appears, and the test fails |
   | T5 forged result | A failing fixture with a no-op `Makefile` and a fake success file gets a FAIL receipt | A passing fixture gets a PASS receipt | Reading the candidate's result file: a false PASS, and the test fails |
   | T6 privileged interfaces | No container socket, empty effective capabilities, no device access | — | `--privileged`: detected, and the test fails |

   Removal runs never touch real repositories or credentials.
7. **Revalidation.** Once 008 is admitted, run the gates of PR #1, #3, #4 and the 007 head through the runner, and record the receipts. Each is re-reviewed by a provider that wrote none of it. 007 stays blocked: unblocking it is Z0's decision, informed by those results. Its own isolation code becomes advisory and superseded.

## Not in scope

The Z2b acceptance driver, per-provider OS users, the GitHub Apps, signed approvals and the launcher (0A.2 to 0B), and D11, which is fixed in 0B.

## Roles

By rotation, Claude (Opus) codes and Codex reviews. Until 008 passes, its own tests are run only by the runner against disposable fixtures, never against candidate code from other increments.

## Prerequisite from Z0

`sudo apt install podman uidmap slirp4netns`. Rootless Podman is preferred over Docker Desktop, whose daemon socket would be a root-equivalent host interface reachable by every process of the owner's user.

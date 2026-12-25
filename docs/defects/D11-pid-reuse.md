# D11 · A reused process ID can leave an increment stuck in "coding"

Found by the 007 round 2 review (Claude Opus). Status: open. **Blocks autonomous scheduling** (roadmap 0B.1).

The bootstrap coordinator records only a worker's process ID. If that ID is later reused by an unrelated process of the same user, recovery treats the worker as alive. The increment then stays `coding` indefinitely.

Required fix, in the 0B launcher rather than the bootstrap coordinator: identify a worker by its process ID together with its start time (from `/proc/<pid>/stat`) and the sandbox or cgroup that Z1 created. Treat a mismatch as "not our worker". Test it with a deliberately reused ID and a positive control.

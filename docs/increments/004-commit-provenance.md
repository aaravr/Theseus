---
status: todo
coder:
reviewer:
round: 1
---
# 004 · Provenance trailers and the Theseus Bot identity

Implement docs/COMMITS.md in the tooling:
1. **The coordinator** runs autonomous coders with the git author `Theseus Bot <$THESEUS_BOT_EMAIL>`. If that variable is unset, refuse to start an autonomous run. It requires the coder's commits to carry the trailers Agent, Provider, Harness, Model, Run-ID, Increment and Coded-By, and it rejects a bundle whose commits lack them.
2. **The publish and merge scripts** keep their checks on `Coded-By` and `Reviewed-By`. They refuse a merge where any branch commit has a `Co-Authored-By` trailer.
3. **Tests** for each refusal, using temporary repositories.

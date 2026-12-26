"""PASS only if every policy gate ran exactly once and succeeded (008 §3).

The verdict comes from what the runner observed: container exit status,
deadline, output bound and cleanup. Nothing the candidate writes counts.
"""

PASS = "PASS"
FAIL = "FAIL"


def decide(expected_names, results, integrity_reasons=()):
    reasons = list(integrity_reasons)
    if not expected_names:
        reasons.append("policy defines no gates")
    names = [result.name for result in results]
    for name in expected_names:
        count = names.count(name)
        if count != 1:
            reasons.append(f"{name}: ran {count} times")
    for name in sorted(set(names) - set(expected_names)):
        reasons.append(f"{name}: not in policy")
    for result in results:
        if result.error:
            reasons.append(f"{result.name}: {result.error}")
        if not result.launched:
            reasons.append(f"{result.name}: not launched")
        if result.timed_out:
            reasons.append(f"{result.name}: deadline exceeded")
        if result.overflow:
            reasons.append(f"{result.name}: output exceeded the bound")
        if result.launched and result.exit_code != 0:
            reasons.append(f"{result.name}: exit status {result.exit_code}")
        if not result.removed:
            reasons.append(f"{result.name}: container removal not confirmed")
    return (FAIL if reasons else PASS), reasons

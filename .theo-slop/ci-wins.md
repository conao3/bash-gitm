# CI execution time

Verified savings per run are 0 seconds. No workflow changes. Queue time excluded.

The sole job in .github/workflows/ci.yml runs make test once. Local wall time across ten runs ranges from 0.651 to 1.051 seconds with a 0.809-second median. These are Cloud VM measurements. Hosted checkout and interpreter setup times are unmeasured.

- The job uses Python 3.14 and standard-library unittest. No dependency installation, Nix or Cargo builds, compiled tools, duplicate builds or job-count restrictions occur.
- Per-ref cancellation covers pull requests. The job timeout is 15 minutes.
- Both actions use release tags matching actions.lock (checkout v7.0.1 and setup-python v7.1.0). Removing setup would give up the specified Python version.

WORKFLOW_ACTIONS_LOCK_NEEDED: no

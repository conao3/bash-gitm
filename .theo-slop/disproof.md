# Stage 2 independent disproof

Reviewed `1007cb2b15a20c7c5b780d472160773c9507d04b`. Two bugs survived, one cleanup was disproved and none were vetoed.

## Reproduction

```sh
TZ=UTC0 ./gitm -s 0 -t 0-47 --at 2026-02-01T00:00:00.750Z --dry-run
TZ=UTC0 ./gitm -s 0 -t 0-23 --at 2026-02-01T10:00:00+00:60 --dry-run
```

Both exited 0 with empty stderr. The first printed `2026-02-01T00:00:00+00:00` and the second printed `2026-02-01T09:00:00+00:00`.

## F1 (survived) Fractional seconds are lost before scaling

`gitm:103-104`

The README requires flooring after scaling. At 48 hours, 0.499 s maps to 0 s and 0.500 s maps to 1 s. Both returned 0 s. The 0.750 s case also stored 0 s in both Git dates.

The elapsed time calculation drops microseconds for both --at and the current clock. A 24-hour identity map masks the error in test_reference_time_defaults_to_now. Even compression fails. For 0-9, floor(2.500 * 10 / 24) is 1, but the CLI returned 0. Keep whole-second output and the existing wall-time, split and DST rules.

## F2 (survived) An invalid offset minute changes the reference instant

`gitm:86-95`

The ISO 8601 offset minute field ends at 59. At 10:00:00, +00:59 gave 09:01 UTC, but +00:60 matched +01:00 at 09:00 UTC and -00:60 matched -01:00 at 11:00 UTC. All exited 0.

Python normalizes the offset before the awareness check. The +00:60 case reached Git and set both dates to 09:00 UTC. Invalid minutes should exit 1 with the existing --at diagnostic, empty stdout and no Git invocation. Preserve valid signed offsets, Z on older Python and the separate handling of local subminute offsets. The existing offset conversion test uses a valid +02:00.

## F3 (disproved) The two invalid timestamp paths repeat the diagnostic

`gitm:92-95`

Only the error string repeats. Parsing failure and a parsed time without an offset are distinct reachable paths. Extracting the literal alone offers no demonstrated benefit.

Both bad and 2026-02-01T10:00:00 exited 1 with empty stdout and the same --at diagnostic. Removing the exception handler would expose a traceback. Removing the awareness check would allow a naive datetime to be interpreted as local time. Keep both cases in test_at_requires_an_offset (tests/test_gitm.py lines 80-87).

## Verification and scope

Python 3.12.14 passed make test (Bash syntax and all 17 tests). The extra probes ran with TZ=UTC0 and split 0. Temporary Git repositories confirmed author and committer dates via git log --format=%aI%n%cI.

The Nix default package embeds gitm directly. Lines 123-126 use the same mapped timestamp for dry runs and both Git date variables. Preserve all CLI options, argument forwarding, Git status, Make targets and Nix exports. No API removals.

No victim sleep exists. The 15-second subprocess timeout and 15-minute CI limit stay unchanged. CI runs make test once. No deterministic speedup identified. The reported startup ratio of 1.036x (lower bound 0.912x) misses 1.5x. These checks add no findings.

WORKFLOW_ACTIONS_LOCK_NEEDED: no

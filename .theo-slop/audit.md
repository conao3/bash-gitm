# Stage 1 audit

Full review covers gitm (including embedded Python), tests/test_gitm.py, Makefile, flake.nix, both lockfiles, CI and the README contract. Findings await independent verification. No deletion proposed.

## F1 Fractional seconds are lost before scaling

`gitm:103-104` (bug)

The documented rule rounds down after mapping. A 48-hour target doubles 0.750 seconds to 1.500 seconds. Integer division truncates the input to zero first. The same calculation applies to the current clock.

```sh
TZ=UTC0 ./gitm -s 0 -t 0-47 --at 2026-02-01T00:00:00.750Z --dry-run
```

- Observed Exit 0 with 2026-02-01T00:00:00+00:00.
- Expected 2026-02-01T00:00:01+00:00.

## F2 An invalid offset minute changes the reference instant

`gitm:86-95` (bug)

ISO 8601 offset minutes range from 00 to 59. Python 3.12.14 normalizes +00:60 to +01:00. The awareness check accepts that result.

```sh
TZ=UTC0 ./gitm -s 0 -t 0-23 --at 2026-02-01T10:00:00+00:60 --dry-run
```

- Observed Exit 0 with 2026-02-01T09:00:00+00:00.
- Expected Exit 1 with the --at diagnostic and empty stdout.

## F3 The two invalid timestamp paths repeat the diagnostic

`gitm:92-95` (duplication)

A parsing exception and a missing UTC offset need distinct checks. Both call fail with the same literal. Only the message is duplicated. Keep both cases in tests/test_gitm.py:80-87.

## Coverage

- All 17 tests assert observable results. The dry-run stub detects execution that propagates its exit code. It cannot detect a discarded Git failure.
- The test helpers centralize process isolation, executable selection and output checks. No redundant wrapper identified.
- The comments explain Python compatibility, DST and Git offset precision. The Z fallback supports the documented Python 3.7-3.10 range.
- No dead legacy path, repetitive code comment or fixed sleep found. The 15-second subprocess timeout is a limit on a running command.

All ten make test runs passed (170 test executions). No observed flake. See baseline.json for timings and tool versions.

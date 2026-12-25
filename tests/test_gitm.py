"""Exercise gitm through its executable with isolated Git and timezone state."""

import datetime as dt
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

GITM = Path(__file__).resolve().parents[1] / "gitm"
EASTERN = "EST5EDT,M3.2.0/2,M11.1.0/2"


class GitmTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": temp.name,
            "XDG_CONFIG_HOME": temp.name,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "LC_ALL": "C",
            "TZ": "UTC0",
        }

    def run_program(self, *args):
        return subprocess.run(
            args,
            cwd=self.cwd,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

    def gitm(self, *args):
        return self.run_program(GITM, *args)

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def test_help_does_not_need_required_options(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                self.assertIn("--dry-run", self.assert_success(self.gitm(flag)))

    def test_invalid_usage(self):
        cases = [
            (("--dry-run",), "--split is required"),
            (("-s", "9", "--dry-run"), "--to is required"),
            (("-s", "9", "-t", "21-30"), "a Git command is required"),
            (("-s", "9", "-t", "21-30", "--"), "a Git command is required"),
            (("-s", "9", "-t", "21-30", "status"), "unknown option"),
            (("-s",), "-s requires a value"),
            (("-s", "--dry-run"), "-s requires a value"),
            (("--to",), "--to requires a value"),
            (("--at", ""), "--at requires a value"),
            (("--at", "--dry-run"), "--at requires a value"),
            (("-s", "24", "-t", "21-30", "--dry-run"), "--split must be"),
            (("-s", "nine", "-t", "21-30", "--dry-run"), "--split must be"),
            (("-s", "9", "-t", "21-", "--dry-run"), "--to must be"),
            (("-s", "9", "-t", "30-21", "--dry-run"), "--to endpoints"),
            (("-s", "9", "-t", "21-48", "--dry-run"), "--to endpoints"),
        ]
        for args, diagnostic in cases:
            with self.subTest(args=args):
                result = self.gitm(*args)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("gitm: "), result.stderr)
                self.assertIn(diagnostic, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_at_requires_an_offset(self):
        for at in ("2026-02-01T09:00:00", "not a timestamp"):
            with self.subTest(at=at):
                result = self.gitm("-s", "9", "-t", "21-30", "--at", at, "--dry-run")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("--at must be an ISO 8601 date and time", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_split_boundary_and_inclusive_cross_midnight_range(self):
        cases = [
            ("2026-02-01T08:59:59Z", "2026-02-01T06:59:59+00:00"),
            ("2026-02-01T09:00:00Z", "2026-02-01T21:00:00+00:00"),
            ("2026-02-01T21:00:00Z", "2026-02-02T02:00:00+00:00"),
        ]
        for at, expected in cases:
            with self.subTest(at=at):
                result = self.gitm(
                    "--split", "09", "--to", "21-30", "--at", at, "--dry-run"
                )
                self.assertEqual(self.assert_success(result), expected + "\n")

    def test_single_hour_requires_no_special_case(self):
        result = self.gitm(
            "-s", "00", "-t", "00-00", "--at", "2026-07-18T23:59:59Z", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2026-07-18T00:59:59+00:00\n")

    def test_target_can_start_on_the_following_day(self):
        result = self.gitm(
            "-s", "0", "-t", "24-47", "--at", "2026-12-31T12:00:00Z", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2027-01-01T12:00:00+00:00\n")

    def test_offset_input_is_converted_to_the_configured_timezone(self):
        self.env["TZ"] = "IST-5:30"
        result = self.gitm(
            "-s", "0", "-t", "0-23", "--at", "2026-02-01T08:00:00+02:00", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2026-02-01T11:30:00+05:30\n")

    def test_subminute_timezone_offset_is_rendered_in_utc(self):
        self.env["TZ"] = "LMT-05:30:25"
        result = self.gitm(
            "-s", "0", "-t", "0-23", "--at", "2026-02-01T00:00:00Z", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2026-02-01T00:00:00+00:00\n")

    def test_out_of_range_date_has_a_clean_error(self):
        result = self.gitm(
            "-s", "0", "-t", "24-47", "--at", "9999-12-31T12:00:00Z", "--dry-run"
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr,
            "gitm: the mapped timestamp is outside the supported date range.\n",
        )

    def test_reference_time_defaults_to_now(self):
        before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        result = self.gitm("-s", "0", "-t", "0-23", "--dry-run")
        actual = dt.datetime.fromisoformat(self.assert_success(result).strip())
        after = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        self.assertLessEqual(before, actual)
        self.assertLessEqual(actual, after)

    def test_daylight_saving_uses_offset_at_the_mapped_time(self):
        self.env["TZ"] = EASTERN
        result = self.gitm(
            "-s", "0", "-t", "21-23", "--at", "2026-03-08T06:00:00Z", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2026-03-08T21:07:30-04:00\n")

    def test_nonexistent_local_time_rolls_forward(self):
        self.env["TZ"] = EASTERN
        result = self.gitm(
            "-s", "0", "-t", "02-02", "--at", "2026-03-08T17:00:00Z", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2026-03-08T03:32:30-04:00\n")

    def test_repeated_local_time_uses_earlier_occurrence(self):
        self.env["TZ"] = EASTERN
        result = self.gitm(
            "-s", "0", "-t", "0-23", "--at", "2026-11-01T06:30:00Z", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2026-11-01T01:30:00-04:00\n")

    def test_working_directory_modules_are_not_imported(self):
        for name in ("datetime", "re", "types"):
            (self.cwd / f"{name}.py").write_text(
                'raise SystemExit("imported from the working directory")\n',
                encoding="utf-8",
            )
        result = self.gitm(
            "-s", "9", "-t", "21-30", "--at", "2026-02-01T21:00:00Z", "--dry-run"
        )
        self.assertEqual(self.assert_success(result), "2026-02-02T02:00:00+00:00\n")

    def test_dry_run_skips_git_even_when_command_is_present(self):
        fake_git = self.cwd / "git"
        fake_git.write_text("#!/usr/bin/env bash\nexit 99\n", encoding="utf-8")
        fake_git.chmod(0o755)
        self.env["PATH"] = os.pathsep.join([str(self.cwd), self.env["PATH"]])
        result = self.gitm(
            "-s",
            "9",
            "-t",
            "21-30",
            "--at",
            "2026-02-01T09:00:00Z",
            "--dry-run",
            "--",
            "commit",
            "--allow-empty",
        )
        self.assertEqual(self.assert_success(result), "2026-02-01T21:00:00+00:00\n")

    def test_git_commit_gets_both_dates_and_unmodified_arguments(self):
        self.env["TZ"] = "IST-5:30"
        repo = self.cwd / "repo with spaces"
        self.assert_success(self.run_program("git", "init", "-q", "--template=", repo))
        message = 'Keep "quotes", spaces, and * literally'
        result = self.gitm(
            "-s",
            "9",
            "-t",
            "21-30",
            "--at",
            "2026-02-01T15:30:00Z",
            "--",
            "-C",
            repo,
            "-c",
            "user.name=Example Author",
            "-c",
            "user.email=author@example.invalid",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            message,
        )
        self.assertEqual(self.assert_success(result), "")
        log = self.run_program("git", "-C", repo, "log", "-1", "--format=%aI%n%cI%n%s")
        self.assertEqual(
            self.assert_success(log).splitlines(),
            [
                "2026-02-02T02:00:00+05:30",
                "2026-02-02T02:00:00+05:30",
                message,
            ],
        )

    def test_git_exit_status_is_preserved(self):
        args = ("-C", self.cwd / "missing", "status")
        direct = self.run_program("git", *args)
        wrapped = self.gitm("-s", "9", "-t", "21-30", "--", *args)
        self.assertNotEqual(direct.returncode, 0)
        self.assertEqual(wrapped.returncode, direct.returncode)
        self.assertEqual(wrapped.stdout, direct.stdout)
        self.assertEqual(wrapped.stderr, direct.stderr)


if __name__ == "__main__":
    unittest.main()

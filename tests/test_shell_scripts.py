"""Run the shell scripts against a fake `aws` command that only records calls."""

import os
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAKE_AWS = """#!/usr/bin/env bash
echo "$*" >> "$AWS_CALLS"
case "$*" in
  *list-object-versions*)
    if [ -f "$AWS_CALLS.emptied" ]; then echo '{}'; else
      echo '{"Versions":[{"Key":"index.html","VersionId":"v1"}],"DeleteMarkers":[{"Key":"old.css","VersionId":"v2"}]}'
    fi ;;
  *delete-objects*) touch "$AWS_CALLS.emptied"; echo "${FAKE_DELETE_RESULT:-}" ;;
  *create-invalidation*) echo "INV123" ;;
esac
"""


class ShellScriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        fake = self.dir / "aws"
        fake.write_text(FAKE_AWS)
        fake.chmod(0o755)
        self.calls_file = self.dir / "calls"

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, name, *args, **env):
        environment = {
            "PATH": f"{self.dir}{os.pathsep}{os.environ['PATH']}",
            "AWS_CALLS": str(self.calls_file),
            **env,
        }
        return subprocess.run(
            ["bash", str(ROOT / "scripts" / name), *args],
            env=environment, capture_output=True, text=True, timeout=30,
        )

    def calls(self):
        return self.calls_file.read_text().splitlines() if self.calls_file.exists() else []

    def make_site(self, *names):
        site = self.dir / "site"
        site.mkdir()
        for name in names:
            (site / name).write_text("x")
        return str(site)

    def deploy(self, site, **overrides):
        env = {"SITE_BUCKET": "secure-static-platform-site-1", "DISTRIBUTION_ID": "D1", "COMMIT_SHA": "abc123"}
        env.update(overrides)
        return self.run_script("deploy_site.sh", site, **env)

    def test_require_env_names_what_is_missing(self):
        result = self.run_script("require_env.sh", "PRESENT", "ABSENT", PRESENT="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ABSENT", result.stdout + result.stderr)
        self.assertEqual(self.run_script("require_env.sh", "PRESENT", PRESENT="1").returncode, 0)

    def test_deploy_uploads_then_invalidates_and_waits(self):
        result = self.deploy(self.make_site("index.html", "404.html", "styles.css"))
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.calls()
        self.assertTrue(calls[0].startswith("s3 sync"))
        self.assertIn("--delete", "\n".join(calls))
        self.assertIn("cloudfront create-invalidation --distribution-id D1", "\n".join(calls))
        self.assertIn("wait invalidation-completed", calls[-1])

    def test_deploy_refuses_an_incomplete_site_before_touching_aws(self):
        result = self.deploy(self.make_site("styles.css"))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_deploy_requires_its_configuration(self):
        result = self.deploy(self.make_site("index.html", "404.html"), SITE_BUCKET="")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_deploy_rejects_symlinks_in_the_website_before_touching_aws(self):
        secret = self.dir / "outside.txt"
        secret.write_text("not for publishing")
        folder = self.dir / "outside-folder"
        folder.mkdir()
        cases = {
            "file": ("leak.txt", secret),
            "directory": ("assets", folder),
            "dangling": ("gone.css", self.dir / "missing"),
            "page": ("extra.html", secret),
        }
        site = pathlib.Path(self.make_site("index.html", "404.html"))
        for case, (name, target) in cases.items():
            with self.subTest(case=case):
                link = site / name
                link.symlink_to(target)
                result = self.deploy(str(site))
                link.unlink()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("symbolic link", result.stderr)
                self.assertEqual(self.calls(), [])

    def test_deploy_rejects_a_website_folder_that_is_itself_a_symlink(self):
        real = self.make_site("index.html", "404.html")
        link = self.dir / "linked-site"
        link.symlink_to(real)
        for path in (str(link), f"{link}/"):
            with self.subTest(path=path):
                result = self.deploy(path)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.calls(), [])

    def test_uploads_never_follow_symlinks(self):
        self.deploy(self.make_site("index.html", "404.html"))
        uploads = [c for c in self.calls() if c.startswith("s3 ")]
        self.assertEqual(len(uploads), 4)
        for call in uploads:
            with self.subTest(call=call):
                self.assertIn("--no-follow-symlinks", call)

    def test_empty_bucket_refuses_other_buckets(self):
        for name in ("some-other-bucket", "another-project-tfstate-1", "secure-static-platform-tfstate-1", ""):
            with self.subTest(bucket=name):
                self.assertNotEqual(self.run_script("empty_bucket.sh", name).returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_empty_bucket_removes_versions_and_delete_markers(self):
        result = self.run_script("empty_bucket.sh", "secure-static-platform-site-1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sum("delete-objects" in c for c in self.calls()), 1)
        self.assertIn("Removed 2", result.stdout)

    def test_empty_bucket_stops_when_a_delete_is_refused(self):
        result = self.run_script(
            "empty_bucket.sh", "secure-static-platform-site-1",
            FAKE_DELETE_RESULT='{"Errors":[{"Key":"index.html","Code":"AccessDenied"}]}',
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()

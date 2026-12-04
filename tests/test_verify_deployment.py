"""The smoke tests must pass for a correct deployment and fail for each way a
deployment can be wrong. HTTP is faked, so nothing goes over the network."""

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import verify_deployment as vd  # noqa: E402

CONFIG = json.loads((ROOT / "infra/terraform/security_headers.json").read_text())
SITE = "https://example.cloudfront.net"
DIRECT = "https://my-bucket.s3.ap-south-2.amazonaws.com/index.html"

GOOD_HEADERS = {
    "content-type": "text/html",
    "strict-transport-security": "max-age=31536000; includeSubDomains",
    "content-security-policy": CONFIG["content_security_policy"],
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": CONFIG["referrer_policy"],
    "permissions-policy": CONFIG["permissions_policy"],
}


def responses(**overrides):
    table = {
        SITE + "/": (200, GOOD_HEADERS, "<h1>ok</h1>"),
        "http://example.cloudfront.net/": (301, {"location": SITE + "/"}, ""),
        DIRECT: (403, {}, "AccessDenied"),
        SITE + "/this-page-does-not-exist": (404, GOOD_HEADERS, "<h1>Page not found</h1>"),
        SITE + "/version.json": (200, {}, '{"commit": "abc123"}'),
    }
    table.update(overrides)
    return table.__getitem__


def failures(fetch, commit="abc123"):
    results = vd.run_checks(SITE, "my-bucket", "ap-south-2", commit, CONFIG, fetch)
    return [name for name, ok, _ in results if not ok]


class VerifyDeploymentTests(unittest.TestCase):
    def test_correct_deployment_passes_every_check(self):
        self.assertEqual(failures(responses()), [])

    def test_public_bucket_is_detected(self):
        self.assertEqual(failures(responses(**{DIRECT: (200, {}, "<h1>leak</h1>")})), ["direct-s3-denied"])

    def test_missing_redirect_is_detected(self):
        fetch = responses(**{"http://example.cloudfront.net/": (200, {}, "plain")})
        self.assertEqual(failures(fetch), ["http-redirects"])

    def test_redirect_to_another_host_is_detected(self):
        fetch = responses(**{"http://example.cloudfront.net/": (301, {"location": "https://evil.test/"}, "")})
        self.assertEqual(failures(fetch), ["http-redirects"])

    def test_each_security_header_is_required(self):
        for header in set(GOOD_HEADERS) - {"content-type"}:
            with self.subTest(header=header):
                headers = {k: v for k, v in GOOD_HEADERS.items() if k != header}
                fetch = responses(**{SITE + "/": (200, headers, "")})
                self.assertEqual(failures(fetch), ["security-headers"])

    def test_short_hsts_is_detected(self):
        headers = dict(GOOD_HEADERS, **{"strict-transport-security": "max-age=60"})
        self.assertEqual(failures(responses(**{SITE + "/": (200, headers, "")})), ["security-headers"])

    def test_raw_s3_error_instead_of_custom_page_is_detected(self):
        fetch = responses(**{SITE + "/this-page-does-not-exist": (403, {}, "AccessDenied")})
        self.assertEqual(failures(fetch), ["unknown-path-404"])

    def test_stale_release_is_detected(self):
        self.assertEqual(failures(responses(), commit="def456"), ["deployed-commit"])

    def test_commit_check_is_skipped_when_none_is_expected(self):
        names = [n for n, _, _ in vd.run_checks(SITE, "my-bucket", "ap-south-2", "", CONFIG, responses())]
        self.assertNotIn("deployed-commit", names)

    def test_network_error_is_a_failure_not_a_crash(self):
        def broken(url):
            raise OSError("unreachable")

        self.assertEqual(len(failures(broken)), 6)

    def test_only_https_site_urls_are_accepted(self):
        with self.assertRaises(ValueError):
            vd.run_checks("http://example.cloudfront.net", "b", "ap-south-2", "", CONFIG, responses())


if __name__ == "__main__":
    unittest.main()

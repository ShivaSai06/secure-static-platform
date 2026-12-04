#!/usr/bin/env python3
"""Smoke tests for the deployed site, from the point of view of the public.
Needs no AWS credentials. Exits non-zero if any check fails.

Usage:
  verify_deployment.py --site-url https://xxxx.cloudfront.net \
    --bucket <site bucket> --region ap-south-2 [--expected-commit <sha>]
"""

import argparse
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HEADERS_FILE = pathlib.Path(__file__).resolve().parent.parent / "infra/terraform/security_headers.json"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url):
    """Return (status, lower-cased headers, body) without following redirects."""
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": "deployment-smoke-test"})
    try:
        response = opener.open(request, timeout=20)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        headers = {k.lower(): v for k, v in response.headers.items()}
        return response.getcode(), headers, response.read(100_000).decode("utf-8", "replace")


def _security_headers(headers, config):
    expected = {
        "content-security-policy": config["content_security_policy"],
        "x-content-type-options": "nosniff",
        "x-frame-options": config["frame_options"],
        "referrer-policy": config["referrer_policy"],
        "permissions-policy": config["permissions_policy"],
    }
    wrong = [name for name, value in expected.items() if headers.get(name) != value]
    age = re.search(r"max-age=(\d+)", headers.get("strict-transport-security", ""))
    if not age or int(age[1]) < config["strict_transport_security_max_age"]:
        wrong.append("strict-transport-security")
    return not wrong, "missing or wrong: " + ", ".join(wrong) if wrong else "all present"


def run_checks(site_url, bucket, region, expected_commit, config, fetch=fetch):
    """Return a list of (check name, passed, detail)."""
    parts = urllib.parse.urlsplit(site_url)
    if parts.scheme != "https" or not parts.netloc:
        raise ValueError("--site-url must be an https:// address")
    base = f"https://{parts.netloc}"

    def https_ok():
        status, headers, _ = fetch(base + "/")
        ok = status == 200 and headers.get("content-type", "").startswith("text/html")
        return ok, f"status {status}"

    def http_redirects():
        status, headers, _ = fetch(f"http://{parts.netloc}/")
        location = headers.get("location", "")
        ok = status in (301, 302, 307, 308) and location.startswith(base + "/")
        return ok, f"status {status}, location {location or 'none'}"

    def security_headers():
        return _security_headers(fetch(base + "/")[1], config)

    def direct_s3_denied():
        status = fetch(f"https://{bucket}.s3.{region}.amazonaws.com/index.html")[0]
        return status == 403, f"status {status}"

    def unknown_path_404():
        status, _, body = fetch(base + "/this-page-does-not-exist")
        return status == 404 and "Page not found" in body, f"status {status}"

    def deployed_commit():
        status, _, body = fetch(base + "/version.json")
        found = json.loads(body).get("commit") if status == 200 else None
        return found == expected_commit, f"expected {expected_commit}, found {found}"

    checks = [
        ("https-200", https_ok),
        ("http-redirects", http_redirects),
        ("security-headers", security_headers),
        ("direct-s3-denied", direct_s3_denied),
        ("unknown-path-404", unknown_path_404),
    ]
    if expected_commit:
        checks.append(("deployed-commit", deployed_commit))

    results = []
    for name, check in checks:
        try:
            ok, detail = check()
        except (OSError, ValueError) as error:
            ok, detail = False, f"{type(error).__name__}: {error}"
        results.append((name, ok, detail))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--site-url", required=True)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--region", default="ap-south-2")
    parser.add_argument("--expected-commit", default="")
    parser.add_argument("--attempts", type=int, default=5, help="retry while CloudFront propagates")
    args = parser.parse_args()
    config = json.loads(HEADERS_FILE.read_text())

    for attempt in range(1, args.attempts + 1):
        results = run_checks(args.site_url, args.bucket, args.region, args.expected_commit, config)
        if all(ok for _, ok, _ in results) or attempt == args.attempts:
            break
        print(f"Attempt {attempt} had failures; retrying in 20 seconds")
        time.sleep(20)

    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name:18}  {detail}")
    sys.exit(0 if all(ok for _, ok, _ in results) else 1)


if __name__ == "__main__":
    main()

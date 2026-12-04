"""The showcase hostname serves the projects page from the same distribution."""

import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "infra/terraform/functions/showcase.js"
HOST = "projects.example.com"


def route(host, uri):
    """Run the CloudFront function in Node and return the URI it forwards."""
    code = TEMPLATE.read_text().replace("${showcase_domain}", HOST)
    event = {"request": {"uri": uri, "headers": {"host": {"value": host}}}}
    script = f"{code}\nprocess.stdout.write(handler({json.dumps(event)}).uri);"
    return subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class ShowcaseRoutingTests(unittest.TestCase):
    def test_the_showcase_host_opens_on_the_projects_page(self):
        for uri in ("/", "/index.html"):
            with self.subTest(uri=uri):
                self.assertEqual(route(HOST, uri), "/projects/index.html")

    def test_other_hosts_keep_their_home_page(self):
        self.assertEqual(route("static.example.com", "/"), "/")

    def test_the_folder_address_works_on_every_host(self):
        for uri in ("/projects", "/projects/"):
            with self.subTest(uri=uri):
                self.assertEqual(route("static.example.com", uri), "/projects/index.html")

    def test_files_are_not_rewritten(self):
        for uri in ("/styles.css", "/version.json", "/assets/containers.svg", "/missing"):
            with self.subTest(uri=uri):
                self.assertEqual(route(HOST, uri), uri)

    def test_the_function_stays_within_the_cloudfront_size_limit(self):
        self.assertLess(len(TEMPLATE.read_bytes()), 10_000)


if __name__ == "__main__":
    unittest.main()

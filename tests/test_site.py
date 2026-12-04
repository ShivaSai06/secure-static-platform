"""Static checks for the website: structure, accessibility basics, internal
links and compatibility with the strict Content-Security-Policy."""

import pathlib
import re
import unittest
from html.parser import HTMLParser

SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
PAGES = sorted(SITE.rglob("*.html"))
# The only things a page may load from elsewhere: GitHub's own pipeline badges.
BADGE = re.compile(r"https://github\.com/ShivaSai06/[\w-]+/actions/workflows/[\w-]+\.yml/badge\.svg\?branch=main")


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.tags = []
        self.ids = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if "id" in attrs:
            self.ids.append(attrs["id"])

    def all(self, tag):
        return [a for t, a in self.tags if t == tag]


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p.relative_to(SITE).as_posix(): Page(p) for p in PAGES}

    def test_the_website_contains_no_symbolic_links(self):
        self.assertFalse(SITE.is_symlink())
        self.assertEqual([p.name for p in SITE.rglob("*") if p.is_symlink()], [])

    def test_required_pages_exist(self):
        self.assertIn("index.html", self.pages)
        self.assertIn("404.html", self.pages)

    def test_each_page_has_basic_document_semantics(self):
        self.assertTrue(self.pages)
        for name, page in self.pages.items():
            with self.subTest(page=name):
                self.assertEqual(page.all("html")[0].get("lang"), "en")
                self.assertEqual(len(page.all("title")), 1)
                self.assertEqual(len(page.all("h1")), 1)
                self.assertEqual(len(page.all("main")), 1)
                metas = {m.get("name") for m in page.all("meta")}
                self.assertLessEqual({"viewport", "description"}, metas)

    def test_index_has_skip_link_and_navigation(self):
        page = self.pages["index.html"]
        self.assertTrue(any(a.get("href") == "#main" for a in page.all("a")))
        self.assertTrue(page.all("nav"))

    def test_index_covers_every_required_topic(self):
        required = {
            "purpose", "architecture", "security", "infrastructure",
            "pipeline", "verification", "cost", "limitations",
        }
        self.assertLessEqual(required, set(self.pages["index.html"].ids))

    def test_showcase_links_both_projects_and_their_sources(self):
        links = {a.get("href") for a in self.pages["projects/index.html"].all("a")}
        self.assertLessEqual({
            "https://static.ju25.uk/",
            "https://app.ju25.uk/api/info",
            "https://github.com/ShivaSai06/secure-static-platform",
            "https://github.com/ShivaSai06/container-delivery-platform",
        }, links)

    def test_showcase_may_fetch_only_what_the_policy_allows(self):
        policy = (SITE.parent / "infra/terraform/security_headers.json").read_text()
        self.assertIn("connect-src 'self' https://app.ju25.uk;", policy)
        self.assertIn("img-src 'self' https://github.com;", policy)
        for url in re.findall(r"https://[\w./-]+", (SITE / "projects/status.js").read_text()):
            self.assertTrue(url.startswith("https://app.ju25.uk/"), url)

    def test_ids_are_unique(self):
        for name, page in self.pages.items():
            with self.subTest(page=name):
                self.assertEqual(len(page.ids), len(set(page.ids)))

    def test_images_have_alt_text(self):
        for name, page in self.pages.items():
            for img in page.all("img"):
                with self.subTest(page=name, src=img.get("src")):
                    self.assertIn("alt", img)

    def test_nothing_the_content_security_policy_would_block(self):
        for name, page in self.pages.items():
            with self.subTest(page=name):
                self.assertFalse(page.all("style"), "inline <style> is blocked")
                for tag, attrs in page.tags:
                    self.assertNotIn("style", attrs, f"inline style on <{tag}>")
                    handlers = [a for a in attrs if a.startswith("on")]
                    self.assertFalse(handlers, f"inline handler on <{tag}>")
                for script in page.all("script"):
                    self.assertIn("src", script, "inline <script> is blocked")
                loaded = [s.get("src") for s in page.all("script")]
                loaded += [i.get("src") for i in page.all("img")]
                loaded += [link.get("href") for link in page.all("link")]
                for url in loaded:
                    if name == "projects/index.html" and BADGE.fullmatch(url or ""):
                        continue
                    self.assertFalse(re.match(r"(https?:)?//", url or ""), url)

    def test_internal_links_resolve(self):
        for name, page in self.pages.items():
            refs = [a.get("href") for a in page.all("a")]
            refs += [link.get("href") for link in page.all("link")]
            refs += [s.get("src") for s in page.all("script")]
            refs += [i.get("src") for i in page.all("img")]
            for ref in filter(None, refs):
                if re.match(r"[a-z]+:", ref):
                    continue
                path, _, anchor = ref.partition("#")
                with self.subTest(page=name, ref=ref):
                    if path in ("", "/"):
                        target = "index.html" if path == "/" else name
                    else:
                        # Root-relative, so the 404 page works at any depth.
                        if name == "404.html" or "/" in name:
                            self.assertTrue(path.startswith("/"))
                        target = path.lstrip("/")
                        self.assertTrue((SITE / target).is_file(), f"missing {target}")
                    if anchor:
                        self.assertIn(anchor, self.pages[target].ids)

    def test_no_account_identifiers_or_contact_details(self):
        for path in SITE.rglob("*"):
            if path.suffix not in {".html", ".css", ".js", ".svg", ".txt"}:
                continue
            body = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotRegex(body, r"arn:aws:")
                self.assertNotRegex(body, r"(?<![\d.])\d{12}(?![\d.])")
                self.assertNotRegex(body, r"[\w.+-]+@[\w-]+\.[a-z]{2,}")


if __name__ == "__main__":
    unittest.main()

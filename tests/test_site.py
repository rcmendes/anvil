"""Check the public landing page and its publication boundary."""
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])


class LandingPageTests(unittest.TestCase):
    def test_installation_precedes_optional_catalog_and_links_real_evidence(self):
        source = (ROOT / "site/index.html").read_text()
        self.assertLess(source.index('id="install"'), source.index('id="skills"'))
        self.assertIn("Explore all 31 skills", source)
        self.assertIn("https://github.com/rcmendes/anvil/pull/52", source)
        self.assertIn("https://github.com/rcmendes/anvil/actions/runs/50135520927", source)
        self.assertIn('role="status"', source)
        self.assertIn('href="anvil.svg"', source)

    def test_public_commands_match_the_installed_plugin(self):
        source = (ROOT / "site/index.html").read_text()
        commands = set(re.findall(r"/anvil:([a-z-]+)", source))
        self.assertIn("pr", commands)
        for command in commands:
            self.assertTrue((ROOT / "skills" / command / "SKILL.md").is_file(), command)
        self.assertNotIn("mattpocock-skills@", source)
        self.assertNotIn("npx skills@latest", source)

    def test_pages_publishes_only_the_site_on_main_push(self):
        workflow = (ROOT / ".github/workflows/pages.yml").read_text()
        self.assertRegex(workflow, r"push:\s+branches: \[main\]")
        self.assertIn("path: site", workflow)
        self.assertIn("actions/deploy-pages@v4", workflow)
        self.assertIn("pages: write", workflow)
        self.assertIn("id-token: write", workflow)
        for path in (ROOT / "site").rglob("*"):
            self.assertFalse(path.is_symlink(), str(path))
            self.assertNotIn(path.suffix, (".md", ".py", ".yaml", ".yml"))

    def test_visitors_can_install_and_follow_the_workflow(self):
        source = (ROOT / "site/index.html").read_text()
        page = Page(source)
        for section in ("install", "skills", "walkthrough"):
            self.assertIn(section, page.ids)
        self.assertIn("/plugin marketplace add rcmendes/anvil", source)
        self.assertIn('name="viewport"', source)
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            if url.path:
                target = (ROOT / "site" / url.path).resolve()
                self.assertTrue(target.is_relative_to(ROOT / "site"), link)
                self.assertTrue(target.is_file(), link)
            elif url.fragment:
                self.assertIn(url.fragment, page.ids, link)


if __name__ == "__main__":
    unittest.main()

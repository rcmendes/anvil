"""Check the public landing page and its publication boundary."""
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

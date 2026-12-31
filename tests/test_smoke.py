"""Small repository smoke checks. Browser and Google flows need separate testing."""
import ast
import pathlib
import re
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class RepositorySmoke(unittest.TestCase):
    def test_python_modules_parse(self):
        for path in ("app.py", "security.py", "scripts/first_run.py"):
            ast.parse((ROOT / path).read_text(encoding="utf-8"))

    def test_neutral_page(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("YOUR LOGO", page)
        self.assertNotIn("your-uni.com", page.lower())

    def test_no_leftover_office_name_in_translations(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("مكتب Main", page)
        self.assertNotIn("Pejabat Main", page)

    def test_version_is_consistent(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        version = re.search(r'^__version__ = "(.+)"$', source, re.M).group(1)
        self.assertIn(f"## {version} ", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        for name in ("upgrade.js", "upgrade.css", "tailwind.css", "fonts.css", "icons.css"):
            self.assertIn(f"/{name}?v={version}", page)
        self.assertIn(f"Version-{version}-", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_every_icon_used_is_in_the_subset(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        from build_icons import used_icons
        styles = used_icons()
        rules = (ROOT / "assets/icons/icons.css").read_text(encoding="utf-8")
        self.assertIn("fa-moon", styles["solid"])
        for style, icons in styles.items():
            self.assertIn(f".fa-{style} {{ font-family:", rules)
            for icon in icons:
                self.assertIn(f".{icon}::before", rules, "run scripts/build_icons.py")

    def test_brand_artwork_does_not_depend_on_fonts(self):
        artwork = list((ROOT / "assets/brand").glob("*.svg"))
        self.assertTrue(artwork)
        for path in artwork:
            self.assertNotRegex(path.read_text(encoding="utf-8"), "<text|font-family")

    def test_no_default_staff_accounts(self):
        import sys
        sys.path.insert(0, str(ROOT))
        import security
        self.assertEqual(security.SEEDED_EDITORS, {})

    def test_first_run_config_validation(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        from first_run import valid_origin
        self.assertTrue(valid_origin("https://screen.example.com"))
        self.assertFalse(valid_origin("https://screen.example.com/path"))
        self.assertFalse(valid_origin("http://screen.example.com"))
        self.assertTrue(valid_origin("http://127.0.0.1:8787"))


if __name__ == "__main__":
    unittest.main()

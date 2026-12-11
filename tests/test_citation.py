"""CITATION.cff names the version in setup.py, and the bump moves both."""

import datetime
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from bump_version import bump  # noqa: E402  pylint: disable=wrong-import-position


def only(pattern, text):
    """The first group of the one match of pattern in text."""
    found = re.findall(pattern, text, re.MULTILINE)
    assert len(found) == 1, f"{len(found)} matches of {pattern}"
    return found[0]


class CitationTest(unittest.TestCase):
    def test_the_citation_names_the_version_in_setup_py(self):
        cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        setup = (ROOT / "setup.py").read_text(encoding="utf-8")
        self.assertEqual(
            only(r'^version: "(.*)"$', cff), only(r"^    version='([^']*)',", setup),
            "tools/bump_version.py moves both")
        released = datetime.date.fromisoformat(only(r'^date-released: "(.*)"$', cff))
        self.assertLessEqual(released, datetime.datetime.now(datetime.timezone.utc).date())

    def test_the_bump_moves_the_version_and_the_date_and_nothing_else(self):
        moved = {"    version='": "    version='9.8.7',", 'version: "': 'version: "9.8.7"',
                 'date-released: "': 'date-released: "2031-02-03"'}
        with tempfile.TemporaryDirectory() as folder:
            root, expected = Path(folder), {}
            for name in ("setup.py", "CITATION.cff"):
                text = (ROOT / name).read_text(encoding="utf-8")
                (root / name).write_text(text, encoding="utf-8")
                lines = text.split("\n")
                for i, line in enumerate(lines):
                    for start, new in moved.items():
                        if line.startswith(start):
                            lines[i] = new + line.partition("',")[2] if name == "setup.py" else new
                expected[name] = "\n".join(lines)
            bump(root, "9.8.7", "2031-02-03")
            for name, text in expected.items():
                self.assertEqual((root / name).read_text(encoding="utf-8"), text)

    def test_the_bump_refuses_what_is_not_a_version(self):
        with self.assertRaises(ValueError):
            bump(ROOT, "v9.8.7", "2031-02-03")


if __name__ == "__main__":
    unittest.main()

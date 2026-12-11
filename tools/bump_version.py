"""Move the release version in setup.py and CITATION.cff, together.

GitHub's "Cite this repository" reads CITATION.cff. Run this while preparing the
release, before the tag: the tagged tree is what people cite.

    python3 tools/bump_version.py 1.2.3 [YYYY-MM-DD]

The date is the day of the release and defaults to today in UTC.
"""

import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def bump(root, version, date):
    """Rewrite the version and the date, or raise ValueError and write nothing."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"not a version: {version!r}")
    datetime.date.fromisoformat(date)
    edits = [
        ("setup.py", r"(?m)^(    version=')[^']*(',)", rf"\g<1>{version}\g<2>"),
        ("CITATION.cff", r'(?m)^(version: ")[^"]*(")$', rf"\g<1>{version}\g<2>"),
        ("CITATION.cff", r'(?m)^(date-released: ")[^"]*(")$', rf"\g<1>{date}\g<2>"),
    ]
    texts = {}
    for name, pattern, replacement in edits:
        text = texts.get(name) or (root / name).read_text(encoding="utf-8")
        texts[name], found = re.subn(pattern, replacement, text)
        if found != 1:
            raise ValueError(f"{name}: {found} lines match {pattern}, expected 1")
    for name, text in texts.items():
        (root / name).write_text(text, encoding="utf-8")


def main(argv):
    """Command line: VERSION [DATE]."""
    if len(argv) not in (1, 2):
        print(f"usage: {Path(__file__).name} VERSION [YYYY-MM-DD]", file=sys.stderr)
        return 2
    date = argv[1] if len(argv) == 2 else datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    try:
        bump(ROOT, argv[0], date)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"setup.py and CITATION.cff are at {argv[0]} ({date})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

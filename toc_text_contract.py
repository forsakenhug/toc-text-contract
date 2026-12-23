import argparse
import json
from pathlib import Path
import sys
import unicodedata


def text(s):
    if not isinstance(s, str):
        raise ValueError("entry text must be a string")
    clean = " ".join(unicodedata.normalize("NFC", s).split())
    if not clean:
        raise ValueError("entry text is blank")
    return clean


def load(path):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("expected a JSON array")
    out = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("entry must be an object")
        level = row.get("level")
        if type(level) is not int or not 1 <= level <= 9:
            raise ValueError("level must be an integer from 1 to 9")
        document = row.get("document")
        if document is not None and not isinstance(document, str):
            raise ValueError("document must be a string when present")
        out.append((level, text(row.get("text")), document))
    return out


def compare(expected, actual):
    if not expected:
        return {"expected": 0, "actual": len(actual), "issues": [{"code": "empty_expected"}]}
    issues = []
    if len(expected) != len(actual):
        issues.append({"code": "count_mismatch"})
    for index, (left, right) in enumerate(zip(expected, actual), start=1):
        changed = [field for field, a, b in zip(("level", "text", "document"), left, right) if a != b]
        if changed:
            issues.append({"code": "entry_mismatch", "entry": index, "fields": changed})
    return {"expected": len(expected), "actual": len(actual), "issues": issues}


def main():
    parser = argparse.ArgumentParser(description="Compare a TOC snapshot to a rendered heading contract.")
    parser.add_argument("expected", type=Path, help="ordered rendered headings expected in the TOC")
    parser.add_argument("actual", type=Path, help="ordered generated TOC entries")
    args = parser.parse_args()
    try:
        report = compare(load(args.expected), load(args.actual))
    except (OSError, ValueError):
        print("Invalid or unreadable TOC snapshot.", file=sys.stderr)
        return 2
    print(json.dumps(report))
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())

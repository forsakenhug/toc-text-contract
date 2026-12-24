"""Check captured links against the final HTML of one destination page."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Targets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = Counter()
        self.headings = Counter()

    def handle_starttag(self, tag, attrs):
        ident = dict(attrs).get("id")
        if ident:
            self.elements[ident] += 1
            if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                self.headings[ident] += 1


def check(html, links):
    if not isinstance(links, list) or not links:
        raise ValueError("expected a nonempty array of captured links")
    targets = Targets()
    targets.feed(html)
    targets.close()
    errors = []
    for i, row in enumerate(links, 1):
        if not isinstance(row, dict) or not isinstance(row.get("href"), str) or "expected_id" not in row:
            raise ValueError("each link needs href and expected_id")
        expected = row["expected_id"]
        if expected is not None and (not isinstance(expected, str) or not expected):
            raise ValueError("expected_id must be a heading ID or null")
        fragment = unquote(urlsplit(row["href"]).fragment, errors="strict")
        if expected is None:
            if "#" in row["href"]:
                errors.append(f"link {i}: fallback must not have a fragment")
        elif fragment != expected:
            errors.append(f"link {i}: expected #{expected}, got #{fragment}")
        elif targets.headings[fragment] != 1 or targets.elements[fragment] != 1:
            errors.append(f"link {i}: #{fragment} is not a unique heading ID")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("links", type=Path)
    args = parser.parse_args()
    try:
        errors = check(args.html.read_text(encoding="utf-8"),
                       json.loads(args.links.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"invalid input: {exc}\n")
    if errors:
        print("\n".join(errors))
    else:
        print("PASS: all captured fragments reach their expected headings")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())

# TOC Text Contract

An offline check for publishers and document generators. Compare what the reader sees in heading labels against a generated table of contents snapshot. A heading that renders as `1.1. Field notes` must not silently become `Field notes` in the TOC.

```sh
python toc_text_contract.py expected.json actual.json
python -m unittest -v
```

Each file is an ordered JSON array; example entry: `{"level": 2, "text": "1.1. Field notes"}`. Record only headings selected for the TOC in the expected array and supply them in the intended order (including configured sorting, if any). Optional `document` identifiers are compared if supplied; page numbers are ignored. Unicode canonical form and whitespace are normalized without erasing numbering, case or punctuation. Reports show the position and mismatching fields, not the heading text. Exit codes: 0 match, 1 contract failure, 2 invalid input.

[DesignCraft #4975](https://github.com/storytold/designcraft/issues/4975) describes a case this contract can exercise. Its read-only `toc.entries` returns the right shape for the actual snapshot. The expected snapshot must come from independently observed heading labels, not from `toc.entries` itself. The checker does not extract text from documents, calculate numbering or run DesignCraft. Tests use synthetic snapshots, so they do not verify an upstream fix.

Python 3.10 or later; no dependencies.

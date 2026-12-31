# pdfgap

Per-page extraction triage for PDFs — run it **before** you chunk, so a scanned page with no text layer shows up as a gap instead of silently vanishing from your retrieval index.

```
$ pip install pypdf
$ python3 pdfgap.py quote.pdf

 page  route        chars images
---------------------------------
    1  text           614      0
    2  text           950      0
    3  image-only       0      1
    4  blank            0      0

quote.pdf: 4 pages — 2 text, 1 need OCR, 1 blank
gap on page(s): 3
```

## Why

The failure is quiet. An extractor walks a scanned page, finds no text layer, returns an empty string, and still reports success. Chunk the document afterwards and the message chunk looks complete: header present, some line items present, that page's rows simply absent. Retrieval then hands back a confident, well-formed chunk with missing data, and no chunking fix can see it — the loss happened upstream, before the split.

The check that catches it is per page and cheap: every page reports its route (text layer, or images only, or nothing at all) and a character count. A page with ink and ~0 characters fails loudly instead of indexing quietly.

`pdfgap` draws one distinction that matters when you compare extractors: a page with **ink but no text** is a failed extraction, while a cover, a divider, or a signature page is **empty by design**. Without it, every extractor gets penalised for pages that were never supposed to carry text, and the per-extractor numbers stop being comparable.

## Use it as a gate

```bash
# fail the build when a page needs OCR
python3 pdfgap.py quote.pdf --strict

# machine-readable, for a table across extractors
python3 pdfgap.py quote.pdf --json | jq '.gaps, .gap_ratio'
```

```yaml
# GitHub Actions
- run: pip install pypdf && python3 pdfgap.py samples/quote.pdf --strict
```

Exit codes: `0` ok, `1` gaps found (with `--strict`), `2` unreadable file.

## Options

| flag | meaning |
| --- | --- |
| `--json` | full per-page report as JSON |
| `--strict` | exit 1 when any page is image-only |
| `--min-chars N` | characters below which a page counts as “no text” (default 20) |

## What it does not do

It does not OCR anything and does not render pages. It reports which pages would need OCR and how much text each page produced — so you can route those pages somewhere that does, or fail the document on purpose.

Single file, one dependency (`pypdf`). No network calls.

---

Field notes on the documents this came out of — export documents, spec sheets, quotation pages that buyers have to compare: [Delivery Studio](https://www.wgteam.cn/go/?lang=en&ref=github-pdfgap).

MIT.

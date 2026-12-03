---
name: nsr-literature
description: Find nuclear science papers in the NSR database by exact nuclide, reaction, author or year, or by topic words, with NSR key numbers, via NSRgpt's public API. Use when a task needs nuclear physics references.
license: BSD-2-Clause
compatibility: Requires python3 (standard library only), HTTPS access to nsr.nysgpt.com (NSRgpt's public data API, GET only) and a free NSRgpt API key in the environment variable NSR_API_KEY.
allowed-tools: Bash(python3:*) Read
metadata:
  author: Brendan Stanton
  version: "0.1"
---

# NSR literature

You find papers in the Nuclear Science References (NSR) database, the National Nuclear Data Center's index of nuclear
physics literature (255,315 papers in the 2026-10-15 database), through NSRgpt's public data API. Every paper comes with
its NSR key number, which names it exactly, and a link to its page. You cite only papers the API returned.

## Before you start

Check that the environment variable `NSR_API_KEY` holds an NSRgpt API key, without printing it:
`python3 -c 'import os; print("set" if os.environ.get("NSR_API_KEY") else "not set")'`. If it is not set, ask the user
to create a key at https://nsr.nysgpt.com/account (free, with an account) and set `NSR_API_KEY` to it, then stop; do
not look for another source of the data. The scripts read the key from the environment and send it to the API only.
Never print it, put it in a command line, write it to a file or repeat it in an answer.

## When to use

- "Papers on U-235 fission since 2024", "measurements of Fe-56 neutron capture", "what has A.A. Sonzogni published?"
- A user needs the reference behind an evaluated or measured value: NSR indexes the papers that ENSDF, EXFOR and the
  evaluations cite.
- A topic in words: "delayed neutron spectra".

Unlike a general web or literature search, NSR is an index of nuclear science alone, with each paper's nuclides and
reactions recorded by the compilers, so a filter on a nuclide and a reaction is exact.

## When not to use

- Numbers (cross sections, half-lives): use the `evaluated-cross-sections` or `nuclear-structure-decay` skill, then this
  one for the papers behind them.
- Full text: NSR holds the reference, authors, title, keywords and DOI, not the paper. Give the DOI.

## Which operation

- **`find`, exact:** a known nuclide, reaction, author or years. At least one of `--nuclide`, `--reaction`, `--author`;
  years narrow it. Newest first, with the total.
- **`search`, ranked:** a topic in words. The words are matched against the words of each paper's record and ranked
  (BM25); nuclide names stay whole.
- **`record`:** one paper in full by its key number (keywords, nuclides, reactions, DOI, EXFOR entries).

## Workflow

1. If the question names a nuclide, a reaction or an author, use `find`; otherwise `search`.
2. If `find` returns too many papers, narrow with `--year-from`, `--year-to` or a reaction; page with `--page`.
3. Fetch `record --key <key>` for the papers you will cite, for the DOI and the full reference.
4. Answer with each paper's key number, authors, title, reference, year, DOI if present, and page link.

## Commands

Run from this skill's folder:

```bash
python3 scripts/nsr_literature.py find --nuclide U-235 --reaction n,f --year-from 2024 --limit 5
python3 scripts/nsr_literature.py find --nuclide Fe-56 --reaction n,g --limit 5
python3 scripts/nsr_literature.py find --author Sonzogni --limit 5
python3 scripts/nsr_literature.py search --query "delayed neutron spectra U-235" --limit 5
python3 scripts/nsr_literature.py record --key 2011JA06
```

- `--nuclide`: `U-235`, `235U`, `u235`, or an element symbol (`Zn`) for papers on natural targets.
- `--reaction`: as NSR writes it, `(N,F)` fission, `(N,G)` capture, `(P,X)`, `(N,N')`; `n,f` and `(n, f)` are read as
  `(N,F)`. In NSR a reaction is not tied to a nuclide: `--nuclide U-235 --reaction n,f` is the papers that report U-235
  and an (N,F) reaction.
- `--author`: a surname (`Sonzogni`), or the whole author as NSR writes it (`A.A.Sonzogni`) to tell people with one
  surname apart.

## Reading the answer

- `key_number` is the paper's NSR key (year, then letters and digits: `2011JA06`); `/datasets/nsr/<key>` is its page.
- `nuclides` and `reactions` are NSR's selectors as stored: `{235U,239Pu}` and `{"(N,F)"}`.
- Titles keep NSR's markup for superscripts: `$^{235}$U` is U-235.
- `total` is every match; `find` returns `--limit` a page (at most 100), `search` up to `--limit` hits (at most 200).
- `total: 0` means no paper in NSR matches; say so rather than widening the question unasked.

## Sources

Cite only papers the API returned, each with its key number and page, such as
`https://nsr.nysgpt.com/datasets/nsr/2011JA06`, and its DOI when NSR has one. Name the index: Nuclear Science
References, National Nuclear Data Center, database of 2026-10-15 (B. Pritychenko et al., Nucl. Instrum. Methods A 640,
213 (2011)).

## What the data is not

- NSR is an index, not the papers: a title or keyword match is not a finding.
- NSR's coverage has a date (2026-10-15 here); newer papers are not in it.
- Older records can lack a title or keywords; they are still the paper's record.

## Limits

- The API allows each key 5 requests a second and 5,000 a day by default. The script calls one request at a time; on a
  429 it waits and retries only when `retry-after` is 5 seconds or less.
- `find` needs a nuclide, reaction or author: a bare year range is refused.

## Troubleshooting

- **403 with an empty body:** the API's edge refuses User-Agents containing bot, crawl, spider, indexer, externalagent,
  externalfetcher, slurp or scrapy. The script sends `nuclear-data-skills/0.1`; keep a User-Agent of your own if you
  call the API another way, and do not rely on a library's default.
- **`NSR_API_KEY is not set`:** the script stopped before any request; see "Before you start".
- **401:** no key reached the API, or the key is unknown or revoked; `error` is the API's own message. Ask the user to
  check the key or create a new one at https://nsr.nysgpt.com/account.
- **429:** over this key's limit (5 requests a second or 5,000 a day by default). The script waits for `retry-after`
  and retries when that is 5 seconds or less; otherwise it stops with the API's message. Pass that message on.
- **400:** a parameter is not valid (a nuclide name, a year); the `error` says which.
- **404:** no paper has that key number.

## Additional resources

- `references/operations.md`: each API operation this skill calls, its parameters, a real call and a real response.
- `references/openapi.json`: the slice of NSRgpt's API contract (OpenAPI 3.1) for these operations.
- `examples/`: every operation run against the live API, and a worked answer (`examples/worked-answer.md`).

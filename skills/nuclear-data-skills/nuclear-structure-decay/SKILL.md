---
name: nuclear-structure-decay
description: Nuclear levels, gamma rays, half-lives, decay modes and decay chains from ENSDF, ENDF decay data and ICRP 107, via NSRgpt's public API. Use when a task needs a nuclide's structure or decay data with its source.
license: BSD-2-Clause
compatibility: Requires python3 (standard library only), HTTPS access to nsr.nysgpt.com (NSRgpt's public data API, GET only) and a free NSRgpt API key in the environment variable NSR_API_KEY.
allowed-tools: Bash(python3:*) Read
metadata:
  author: Brendan Stanton
  version: "0.1"
---

# Nuclear structure and decay

You fetch a nuclide's structure and decay data through NSRgpt's public data API: ENSDF's adopted levels, gamma rays,
half-life, decay modes and Q-values; the evaluated decay data of an ENDF decay sublibrary; ICRP Publication 107's decay
chain. You report only values the API returned, each with its source and a link to its page.

## Before you start

Check that the environment variable `NSR_API_KEY` holds an NSRgpt API key, without printing it:
`python3 -c 'import os; print("set" if os.environ.get("NSR_API_KEY") else "not set")'`. If it is not set, ask the user
to create a key at https://nsr.nysgpt.com/account (free, with an account) and set `NSR_API_KEY` to it, then stop; do
not look for another source of the data. The scripts read the key from the environment and send it to the API only.
Never print it, put it in a command line, write it to a file or repeat it in an answer.

## When to use

- "What is the half-life of Co-60?", "What gamma rays does Co-60 emit?", "What are the first excited states of Ni-60?"
- "What does U-238 decay through to reach stability?"
- A user needs the ENSDF dataset to cite for a nuclide.

## When not to use

- Reaction cross sections: use the `evaluated-cross-sections` skill.
- Papers: use the `nsr-literature` skill.
- Dose coefficients or shielding: the API holds ICRP 107's decay data, not dose calculations.

## Workflow

1. **Summary:** `summary --nuclide <name>` gives ENSDF's half-life (in seconds and as written), decay modes with
   percentages, ground-state J-pi, Q-values, and the decays from the nuclide's levels. Add `--endf-release B-VIII.1` for
   the evaluated decay data (half-life with uncertainty, modes, strongest lines) and `--icrp` for ICRP 107's values.
2. **Levels and gammas:** `levels --nuclide <name>` and `gammas --nuclide <name>`, 500 a page (`--page`).
3. **Decay chain:** `chain --nuclide <name>`, from ICRP 107.
4. **Datasets to cite:** `datasets --nuclide <name>` lists the ENSDF datasets (adopted, decay, reaction) with their dates
   and Nuclear Data Sheets publication.
5. **Answer** with the values, units and uncertainties as given, the source and its date, and the page link.

## Commands

Run from this skill's folder:

```bash
python3 scripts/structure_decay.py summary --nuclide Co-60
python3 scripts/structure_decay.py summary --nuclide Co-60 --endf-release B-VIII.1 --icrp
python3 scripts/structure_decay.py levels --nuclide Co-60 --max 20
python3 scripts/structure_decay.py gammas --nuclide Co-60 --max 20
python3 scripts/structure_decay.py chain --nuclide U-238
python3 scripts/structure_decay.py datasets --nuclide Co-60
```

Nuclide names: `Co-60`, `60Co` and `co60` all work. ICRP 107 also takes isomers such as `Tc-99m`.

## Reading the answer

- **ENSDF** (`source: ENSDF 2026-11-05`): energies in keV; `half_life_s` in seconds and `half_life_as_written` as the
  evaluation writes it, with its uncertainty in the last digits ("1925.28 D 14" is 1925.28 ± 0.14 days). Decay
  percentages are per 100 decays. A gamma's `ri` is its relative intensity; `level_energy_kev` is the level it leaves
  and `final_level_energy_kev` the level it reaches.
- **`gammas` lists the gamma rays between the nuclide's own levels, not the ones its decay emits.** A decay's gamma rays
  are transitions in the daughter: for Co-60's 1173 and 1332 keV lines, ask `gammas --nuclide Ni-60`, or take the decay
  radiations from `summary --endf-release`.
- **ENDF decay data** (`endf_decay`): energies in eV, half-life in seconds with `half_life_unc_s`. A line's `ri` is
  relative; `intensity_per_decay` is `ri` times the spectrum's normalization `fd`, the absolute intensity as the
  ENDF-6 format defines it. For a beta line, the energy is the transition's endpoint (maximum) energy, not a mean. Modes and radiations
  are written out beside ENDF's codes (`rtyp` is kept).
- **ICRP 107 chain:** each member's half-life with its own unit, decay modes, and `probability`: the fraction of the
  head's decays that pass through it, the branching fractions multiplied along every path and added. Where ICRP 107's
  branching fractions for a nuclide add to slightly more than 1 (U-238: alpha 1, spontaneous fission 5.4E-7), a sum can
  pass 1 by about 1E-6: report it rounded. `SF` is spontaneous fission, an end of the chain, not a nuclide.
- An empty list or a 404 means the source does not hold that nuclide; say so.

## Sources

Report only values the API returned. With every value give its source and date:
- ENSDF as of 2026-11-05 (National Nuclear Data Center). For 10 or fewer nuclides NNDC asks that the mass-chain
  evaluation in Nuclear Data Sheets be cited: `datasets` gives each dataset's publication. Link the nuclide's datasets:
  `https://nsr.nysgpt.com/datasets/ensdf?nucid=60CO`.
- An ENDF decay sublibrary by library and release (`endf_decay.release`).
- ICRP Publication 107 (A. Endo and K.F. Eckerman, 2008). Its data files may be used for educational, research and
  not-for-profit purposes.

## What the data is not

- ENSDF is an evaluation with a cut-off date: measurements published after an evaluation are not in it.
- ENSDF, ENDF decay sublibraries and ICRP 107 can give different half-lives for the same nuclide. Name the source of
  each number and do not mix them in one answer without saying so.
- The decay chain is ICRP 107's, which follows decays relevant to dosimetry; ENSDF's own first step is in `summary`'s
  `decays_as_parent`.

## Limits

- The API allows each key 5 requests a second and 5,000 a day by default. The script calls one request at a time; on a
  429 it waits and retries only when `retry-after` is 5 seconds or less.
- Levels and gammas come 500 a page; the script prints `--max` rows of the page (default 100, `--max 0` for all).
- The full ENSDF dataset record is not part of the public contract; `datasets` lists datasets and links their pages.

## Troubleshooting

- **403 with an empty body:** the API's edge refuses User-Agents containing bot, crawl, spider, indexer, externalagent,
  externalfetcher, slurp or scrapy. The script sends `nuclear-data-skills/0.1`; keep a User-Agent of your own if you
  call the API another way, and do not rely on a library's default.
- **`NSR_API_KEY is not set`:** the script stopped before any request; see "Before you start".
- **401:** no key reached the API, or the key is unknown or revoked; `error` is the API's own message. Ask the user to
  check the key or create a new one at https://nsr.nysgpt.com/account.
- **429:** over this key's limit (5 requests a second or 5,000 a day by default). The script waits for `retry-after`
  and retries when that is 5 seconds or less; otherwise it stops with the API's message. Pass that message on.
- **400:** the name is not a nuclide name, or a parameter is not valid; the `error` says which.
- **404:** the source does not hold that nuclide.

## Additional resources

- `references/operations.md`: each API operation this skill calls, its parameters, a real call and a real response.
- `references/openapi.json`: the slice of NSRgpt's API contract (OpenAPI 3.1) for these operations.
- `examples/`: every operation run against the live API, and a worked answer (`examples/worked-answer.md`).

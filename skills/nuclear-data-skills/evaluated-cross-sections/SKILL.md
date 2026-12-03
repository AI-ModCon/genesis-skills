---
name: evaluated-cross-sections
description: Evaluated nuclear reaction cross sections (ENDF/B, JEFF, JENDL, TENDL, CENDL) with measured EXFOR points, from NSRgpt's public API. Use when a task needs a cross section's value, curve or library comparison for a nuclide and reaction.
license: BSD-2-Clause
compatibility: Requires python3 (standard library only), HTTPS access to nsr.nysgpt.com (NSRgpt's public data API, GET only) and a free NSRgpt API key in the environment variable NSR_API_KEY.
allowed-tools: Bash(python3:*) Read
metadata:
  author: Brendan Stanton
  version: "0.1"
---

# Evaluated cross sections

You fetch evaluated nuclear reaction cross sections from the ENDF-6 libraries NSRgpt holds, and the measured EXFOR data
points beside them, through NSRgpt's public data API. You report only values the API returned, each with its library,
release and a link to its page. You do not compute physics the data does not hold.

## Before you start

Check that the environment variable `NSR_API_KEY` holds an NSRgpt API key, without printing it:
`python3 -c 'import os; print("set" if os.environ.get("NSR_API_KEY") else "not set")'`. If it is not set, ask the user
to create a key at https://nsr.nysgpt.com/account (free, with an account) and set `NSR_API_KEY` to it, then stop; do
not look for another source of the data. The scripts read the key from the environment and send it to the API only.
Never print it, put it in a command line, write it to a file or repeat it in an answer.

## When to use

- A user asks for a cross section: "the U-235 fission cross section at 1 MeV", "Fe-56 capture between 1 and 100 keV".
- A user wants to compare evaluated libraries (ENDF/B-VIII.1, JEFF-3.3, JENDL-5, ...) for one reaction.
- A user wants measured points (EXFOR) to set beside an evaluation.
- A user asks which libraries hold a nuclide, or which reactions a library gives for it.

## When not to use

- Nuclear structure or decay (levels, gamma rays, half-lives): use the `nuclear-structure-decay` skill.
- Papers about a reaction: use the `nsr-literature` skill.
- Multigroup constants, self-shielding or transport calculations: the API serves pointwise data only.

## Workflow

1. **Find what exists.** `available --nuclide <name>` lists the releases that hold the nuclide (with MAT, lab and
   evaluation date) and the reconstructed series. Add `--release <release>` to list that evaluation's reactions (File 3
   MT numbers with their names).
2. **Fetch the curve** in the energy window the question needs: `curve --nuclide <name> --mt <MT> --emin <eV> --emax
   <eV>`. Always give a window; a whole curve is tens of thousands of points.
3. **Fetch measured points** if the user wants experiment beside evaluation: `measured --nuclide <name> --reaction <EXFOR
   code> --emin <eV> --emax <eV>`.
4. **Compare libraries at one energy:** `compare --nuclide <name> --mt <MT> --energy <eV> --releases <list>`.
5. **Answer** with the numbers, their units, the library and release that served them, and the page links (see
   "Sources").

## Commands

Run from this skill's folder:

```bash
python3 scripts/cross_sections.py available --nuclide U-235
python3 scripts/cross_sections.py available --nuclide U-235 --release B-VIII.1
python3 scripts/cross_sections.py curve --nuclide U-235 --mt 18 --temp 293.6K --emin 9e3 --emax 1.8e4
python3 scripts/cross_sections.py curve --nuclide Fe-56 --mt 102 --release B-VIII.1 --compare JEFF-3.3,JENDL-5 --emin 1e3 --emax 1e5
python3 scripts/cross_sections.py measured --nuclide U-235 --reaction N,F --emin 9e3 --emax 1.8e4
python3 scripts/cross_sections.py compare --nuclide U-235 --mt 18 --energy 1e6 --releases B-VIII.1,JEFF-3.3,JENDL-5,CENDL-3.2
```

Common MT numbers: 1 total, 2 elastic, 4 inelastic, 16 (n,2n), 18 fission, 102 capture (n,gamma), 103 (n,p), 107
(n,alpha). EXFOR reaction codes for `measured`: `N,F` fission, `N,G` capture, `N,EL` elastic, `N,TOT` total, `N,2N`.
Nuclide names: `U-235`, `235U` and `u235` all work.

## Reading the answer

- Energies are in **eV**, cross sections in **barns**. In `measured`, each point's value and
  uncertainty are in the unit its dataset's `units` field names: `B` is barns, and a dataset of another quantity names
  its own (`B*RT-EV` for a cross section times the square root of the energy). Read `units` before quoting a value in barns.
- `reconstruction` and `release_served` name what answered. `point`: NNDC's reconstructed pointwise library for
  ENDF/B-VIII.1 and VIII.0 (`B-VIII.1-point-0K`, ...: resonances included, at 0, 293.6, 600, 900, 1200, 1500 or 1800 K with
  `--temp`). `janis`: JANIS's own reconstructed curve at 293.6 K (`temp_served`), which the API serves for most other
  libraries when no other temperature is asked for. `recon`: a reconstruction made in advance (JEFF-3.1).
- `reconstruction: null` is File 3 as evaluated. Inside a resonance range File 3 is only the background to the
  resonances, so the API leaves those energies out: the series starts above them, `omitted` says where, and `note` says
  why. In `compare`, an energy inside the omitted ranges has no value; say the library holds no reconstructed curve
  there, and use one that does. Every series lists its `resonance_ranges`.
- `thinned: true`: the API thins every series for charting by one rule, the lowest and highest point in each of
  20,000 log-energy steps over its range (`n_points` held, `n_served` sent), so a window holds no more points than the
  whole curve. Between served points, a value is approximate.
- `compare` reports a value at the energy either as a served point or interpolated between the two served points by the
  series' ENDF interpolation law. It always says which; report the method and, when interpolated, the bracketing points.
- `measured`: each dataset has its EXFOR entry, first author and year. Datasets whose reaction combines reactions (ratios,
  sums) have no points and say so in `excluded`. `truncated: true` means more points exist than `--limit` returned.
- An empty `materials` list, `found: false` or a 404 means the library does not hold that nuclide or reaction. Say so;
  do not substitute another library without telling the user.

## Sources

Report only values the API returned. With every value give:
- the library and release (`release_served`), the MAT, and the material's page, such as
  `https://nsr.nysgpt.com/datasets/endf/B-VIII.1/9228`;
- for measured points, the EXFOR entry, first author and year, and the entry's page, such as
  `https://nsr.nysgpt.com/datasets/exfor/10057`. EXFOR asks to be cited as N. Otuka et al., Nucl. Data Sheets 120, 272
  (2014).

## What the data is not

- Evaluated values are evaluations: a library's best estimate from measurements and models, not measurements. Libraries
  disagree, most of all in resonance and unresolved ranges.
- A library may lack a nuclide or a reaction. TENDL is produced largely by model calculation (TALYS).
- File 3 alone is not the cross section inside a resonance range: the API leaves it out there (see `omitted`).

## Limits

- The API allows each key 5 requests a second and 5,000 a day by default. The script calls one request at a time; on a
  429 it waits and retries only when `retry-after` is 5 seconds or less. Do not loop it over hundreds of nuclides.
- Give an energy window: a whole reconstructed curve is up to 20,000 points per release. The script prints at most
  `--max-points` (default 200) per series, evenly spaced; `--max-points 0` prints all it received.
- `measured` returns at most 2,000 datasets and 50,000 points a call.
- Releases: ENDF/B-VIII.1, VIII.0, VII.1, VII.0, VI.8 and older, JEFF-3.3, JENDL-5, TENDL-2023 and CENDL-3.2, plus the
  other libraries JANIS lists; `available` shows which hold the nuclide.

## Troubleshooting

- **403 with an empty body:** the API's edge refuses User-Agents containing bot, crawl, spider, indexer, externalagent,
  externalfetcher, slurp or scrapy. The script sends `nuclear-data-skills/0.1`; keep a User-Agent of your own if you
  call the API another way, and do not rely on a library's default.
- **`NSR_API_KEY is not set`:** the script stopped before any request; see "Before you start".
- **401:** no key reached the API, or the key is unknown or revoked; `error` is the API's own message. Ask the user to
  check the key or create a new one at https://nsr.nysgpt.com/account.
- **429:** over this key's limit (5 requests a second or 5,000 a day by default). The script waits for `retry-after`
  and retries when that is 5 seconds or less; otherwise it stops with the API's message. Pass that message on.
- **400:** a parameter is missing or not valid; the `error` names it.
- **404:** the library does not hold that material or reaction; `error` (or `detail`) says which.

## Additional resources

- `references/operations.md`: each API operation this skill calls, its parameters, a real call and a real response.
- `references/openapi.json`: the slice of NSRgpt's API contract (OpenAPI 3.1) for these operations.
- `examples/`: every operation run against the live API, and a worked answer (`examples/worked-answer.md`).

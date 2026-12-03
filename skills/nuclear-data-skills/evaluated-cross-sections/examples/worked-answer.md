# Worked answer: U-235 fission at 1 MeV

**Question.** What is the U-235 neutron-induced fission cross section at 1 MeV? Do the major libraries agree, and what do
measurements show?

## Commands

```bash
NSR_API_KEY="$NSR_API_KEY" python3 scripts/cross_sections.py compare --nuclide U-235 --mt 18 --energy 1e6 --releases B-VIII.1,JEFF-3.3,JENDL-5,CENDL-3.2
NSR_API_KEY="$NSR_API_KEY" python3 scripts/cross_sections.py measured --nuclide U-235 --reaction N,F --emin 9.9e5 --emax 1.01e6 --max-points 0
```

Their full output, run with a key against the live API (https://nsr.nysgpt.com/api/v1) on 2026-12-03: `compare-u235-fission-1mev.txt` and
`measured-u235-fission-1mev.txt` in this folder.

## The answer an agent gives

At an incident neutron energy of 1 MeV, the four evaluations give:

| Library | Fission cross section | How the value was served | Page |
|---|---|---|---|
| ENDF/B-VIII.1 | 1.2029 b | NNDC's reconstructed pointwise data (POINT, 0 K), a point at 1 MeV | [B-VIII.1, MAT 9228](https://nsr.nysgpt.com/datasets/endf/B-VIII.1/9228) |
| JEFF-3.3 | 1.198827 b | JANIS Web's pointwise data (NEA janis/data package, 293.6 K), a point at 1 MeV | [JEFF-3.3, MAT 9228](https://nsr.nysgpt.com/datasets/endf/JEFF-3.3/9228) |
| JENDL-5 | 1.22056055 b | JANIS Web's pointwise data (293.6 K), a point at 1 MeV | [JENDL-5, MAT 9228](https://nsr.nysgpt.com/datasets/endf/JENDL-5/9228) |
| CENDL-3.2 | 1.19979424 b | JANIS Web's pointwise data (293.6 K), interpolated lin-lin between the served points at 0.98 MeV (1.20151886 b) and 1.1 MeV (1.19117116 b) | [CENDL-3.2, MAT 9228](https://nsr.nysgpt.com/datasets/endf/CENDL-3.2/9228) |

The libraries agree to within 0.022 b (1.1988 to 1.2206 b). 1 MeV lies above every release's resonance ranges (the
highest ends at 46,200 eV, JEFF-3.3's unresolved range). These are evaluations, not measurements.

EXFOR holds 35 points between 0.99 and 1.01 MeV. Among the most recent (first author, year):
- A.D. Carlson (1985), [EXFOR 10987](https://nsr.nysgpt.com/datasets/exfor/10987): 1.2008 ± 0.0245 b at 1.0024 MeV.
- I.G. Schroder (1985), [EXFOR 12953](https://nsr.nysgpt.com/datasets/exfor/12953): 1.234 ± 0.017 b at 1 MeV.
- O.A. Wasson (1982), [EXFOR 10950](https://nsr.nysgpt.com/datasets/exfor/10950): 1.2 ± 0.0276 b at 0.994 MeV.
- R.O. Hughes (2012), [EXFOR 14316](https://nsr.nysgpt.com/datasets/exfor/14316): 1.24 ± 0.0867 b at 1 MeV.

A few entries compiled as the same quantity lie far from these and from the evaluations: A.L. Kochetkov (1986,
[EXFOR 40728](https://nsr.nysgpt.com/datasets/exfor/40728)), 1.53 to 2.38 b; B.M. Oliver (1984,
[EXFOR 13752](https://nsr.nysgpt.com/datasets/exfor/13752)), 1.605 b; H. Rose (1957,
[EXFOR 21185](https://nsr.nysgpt.com/datasets/exfor/21185)), 1.59 b. Read those entries before using them.

**Sources.** ENDF/B-VIII.1 (NNDC), JEFF-3.3 (OECD NEA Data Bank), JENDL-5 (JAEA) and CENDL-3.2 (CNDC), as served by
NSRgpt's data API; measured points from EXFOR (C5 of 2023-08-28, else J4 of 2026-10-28), cited as N. Otuka et al.,
Nucl. Data Sheets 120, 272 (2014), and each entry above.

## What the agent did not do

- It did not round or average the libraries into one number, or say which is right.
- It reported every value with the curve that served it (`reconstruction`) and its temperature (`temp_served`):
  ENDF/B-VIII.1 from NNDC's POINT library at 0 K, the other three from JANIS Web's curves, which are held only at
  293.6 K. It said that CENDL-3.2's value is interpolated, not a served point.
- It named the measurements that disagree instead of leaving them out.

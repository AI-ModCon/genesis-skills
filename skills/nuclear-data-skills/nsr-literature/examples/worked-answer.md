# Worked answer: recent papers on U-235 neutron-induced fission

**Question.** What has been published on U-235 neutron-induced fission since 2024? Give me the most recent and the full
reference for the first.

## Commands

```bash
NSR_API_KEY="$NSR_API_KEY" python3 scripts/nsr_literature.py find --nuclide U-235 --reaction n,f --year-from 2024 --limit 5
NSR_API_KEY="$NSR_API_KEY" python3 scripts/nsr_literature.py record --key 2026MO06
```

The question names a nuclide and a reaction, so the agent used `find` (exact) rather than `search` (ranked words).
Full output, run with a key against the live API (https://nsr.nysgpt.com/api/v1) on 2026-12-03: `find-u235-fission-since-2024.txt` and `record-2026mo06.txt` in
this folder.

## The answer an agent gives

NSR (the National Nuclear Data Center's Nuclear Science References, database of 2026-10-15) holds 63 papers since 2024
that report U-235 and an (n,f) reaction. The five most recent:

| NSR key | Year | Title | Reference |
|---|---|---|---|
| [2026MO06](https://nsr.nysgpt.com/datasets/nsr/2026MO06) | 2026 | Experimental reevaluation of U-235 fission yields at the Egypt Second Research Reactor (ETRR-2) | Phys.Rev. C 113, 034604 (2026), doi:10.1103/kk53-sd41 |
| [2026JA04](https://nsr.nysgpt.com/datasets/nsr/2026JA04) | 2026 | Multilayer perceptron for fission yield predictions: A physics-guided approach | Phys.Rev. C 113, 034605 (2026), doi:10.1103/j5dj-htxj |
| [2026HU04](https://nsr.nysgpt.com/datasets/nsr/2026HU04) | 2026 | Core physics design of the offshore stationary lead-cooled reactor based on multiple nuclear data libraries | Ann.Nucl.Energy 232, 112251 (2026), doi:10.1016/j.anucene.2026.112251 |
| [2026HA17](https://nsr.nysgpt.com/datasets/nsr/2026HA17) | 2026 | Beta-delayed gamma spectra compilation and analysis following the thermal-neutron induced fission of U-235, Pu-239,241 | Nucl.Data Sheets 210, 225 (2026), doi:10.1016/j.nds.2026.04.002 |
| [2026CH38](https://nsr.nysgpt.com/datasets/nsr/2026CH38) | 2026 | Generation of fission yield covariance matrices and its application in uncertainty analysis of decay heat | Nucl. Sci. Tech. 37, 101 (2026), doi:10.1007/s41365-026-01925-2 |

The first in full: N.M.A. Mohamed, F.S. Abdou, A.M. Othman, M.A. Elsaied, M. Shabib, A.G.A. Elnour, D.H. Daher and
M. Soliman, "Experimental reevaluation of U-235 fission yields at the Egypt Second Research Reactor (ETRR-2)", Phys.
Rev. C 113, 034604 (2026), doi:10.1103/kk53-sd41 (NSR key 2026MO06).

The other 58 papers are on further pages (`--page 2`, ...). NSR indexes the papers; it does not say what they found.

**Source.** Nuclear Science References, National Nuclear Data Center, database of 2026-10-15 (B. Pritychenko et al.,
Nucl. Instrum. Methods A 640, 213 (2011)), through NSRgpt's data API.

## What the agent did not do

- It listed only papers the API returned, each with its key number and page; it added no paper from memory.
- It wrote NSR's title markup (`$^{235}$U`) as U-235 and changed nothing else in a title.
- It did not summarise the papers' findings, which NSR does not hold.

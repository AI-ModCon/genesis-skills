# Attribution: nuclear-data-skills

**Contributors:** Brendan Stanton

The three skills, their scripts and their references were written by Brendan Stanton with an AI assistant (Claude), and
every script operation was run against the live API before release (each skill's `examples/`). The skills' text and
code are under the BSD 2-Clause License (`LICENSE`).

## The API

Every script calls NSRgpt's public data API, `https://nsr.nysgpt.com/api/v1` (GET only). The API needs a key: free,
with an account, created at `https://nsr.nysgpt.com/account`; the scripts read it from the environment variable
`NSR_API_KEY` and send it as `Authorization: Bearer`. Each key may make 5 requests a second and 5,000 a day by
default. The API's contract (OpenAPI 3.1, version 2026-12-03) is published at `https://nsr.nysgpt.com/openapi.json`;
each skill's `references/openapi.json` is the slice of it the skill calls, cut by `tools/slice_openapi.py` in the
nuclear-data-skills repository (not part of this collection). NSRgpt does not own the data it serves.

## Data sources and their terms

As NSRgpt's data cards record them (2026-12-03). "Not yet known" means the card found no licence or terms
of use published by the source.

| Source | Skill | Terms of use | Cite as |
|---|---|---|---|
| ENDF/B-VIII.1, VIII.0 and older (NNDC); JEFF-3.3 (OECD NEA Data Bank); JENDL-5 (JAEA); TENDL-2023 (PSI); CENDL-3.2 (CNDC, China), as ENDF-6 files | evaluated-cross-sections, nuclear-structure-decay (decay sublibraries) | Not yet known | The library and release; no citation form published that the cards found |
| NNDC's reconstructed pointwise libraries (POINT2025 for ENDF/B-VIII.1, POINT2018 for VIII.0) | evaluated-cross-sections | Not yet known | The library, release and temperature |
| EXFOR, J4 tables of 2026-10-28 (IAEA EXFOR JSON File) | evaluated-cross-sections | CC BY 4.0 (github.com/IAEA-NDS/EXFOR-JSON-File): cite its two references when redistributing or publishing | N. Otuka, V. Devi, O. Iwamoto, Appl. Radiat. Isot. 225, 111903 (2025); N. Otuka et al., Nucl. Data Sheets 120, 272 (2014) |
| EXFOR, C5 file of 2023-08-28 (IAEA) | evaluated-cross-sections | IAEA Terms of Use (iaea.org/about/terms-of-use): use with acknowledgement of the IAEA as the source, without implying its endorsement | The EXFOR entry; N. Otuka et al. (2014) |
| ENSDF as of 2026-11-05 (NNDC) | nuclear-structure-decay | Not yet known | NNDC, Evaluated Nuclear Structure Data File, as of November 5, 2026; for 10 or fewer nuclides, the mass-chain evaluation in Nuclear Data Sheets |
| ICRP Publication 107 data files (2008, 2022 corrigenda) | nuclear-structure-decay | ICRP-07 data files copyright notice: use, copy and distribute for educational, research and not-for-profit purposes, without fee | A. Endo and K.F. Eckerman, ICRP Publication 107: Nuclear Decay Data for Dosimetric Calculations (2008) |
| Nuclear Science References (NSR), database of 2026-10-15 (NNDC) | nsr-literature | Not yet known | B. Pritychenko et al., Nucl. Instrum. Methods A 640, 213 (2011) |

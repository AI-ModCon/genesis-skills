# Worked answer: Co-60's half-life, decay and gamma rays

**Question.** What is the half-life of Co-60, how does it decay, and which gamma rays does its decay emit?

## Commands

```bash
NSR_API_KEY="$NSR_API_KEY" python3 scripts/structure_decay.py summary --nuclide Co-60 --endf-release B-VIII.1 --icrp
NSR_API_KEY="$NSR_API_KEY" python3 scripts/structure_decay.py datasets --nuclide Co-60
```

Their full output, run with a key against the live API (https://nsr.nysgpt.com/api/v1) on 2026-12-03: `summary-co60.txt` and `datasets-co60.txt` in this folder.

## The answer an agent gives

**Half-life.** Three sources, each reported as it gives it:
- ENSDF (as of 2026-11-05): 1925.28 ± 0.14 days ("1925.28 D 14"), 166,344,192 s.
- ENDF/B-VIII.1 decay sublibrary (MAT 558): 166,344,200 ± 12,096 s.
- ICRP Publication 107: 5.2713 years (166,346,024 s).

**Decay.** Co-60 (ground state 5+) decays 100% by beta-minus emission to Ni-60, which is stable. ENSDF gives Q(β−) =
2822.81 keV; ENDF/B-VIII.1 gives Q = 2823.9 ± 0.5 keV with branching 1.0.

**Gamma rays of the decay** (ENDF/B-VIII.1, `intensity_per_decay` = relative intensity × the spectrum's normalization,
the absolute intensity as ENDF-6 defines it):
- 1332.492 ± 0.004 keV, 0.999826 per decay;
- 1173.228 ± 0.003 keV, 0.9985 per decay.

The beta-minus transitions have endpoint energies of 318.15 keV (0.9988 per decay) and 1491.39 keV (0.0012 per decay).

These gamma rays are transitions in the daughter, Ni-60. Co-60's own adopted gammas (`gammas --nuclide Co-60`) are
the transitions between Co-60's levels, such as the 58.6 keV isomer's, and are not what its decay emits.

**Sources.** ENSDF, National Nuclear Data Center, as of November 5, 2026: Co-60's datasets
([NSRgpt page](https://nsr.nysgpt.com/datasets/ensdf?nucid=60CO)) were evaluated in 2013 and published in Nuclear Data
Sheets (publication code 13NDS); for one nuclide, NNDC asks that the mass-chain evaluation be cited. ENDF/B-VIII.1
decay sublibrary, MAT 558 ([page](https://nsr.nysgpt.com/datasets/endf/B-VIII.1/558?sub=decay)). ICRP Publication 107
(A. Endo and K.F. Eckerman, 2008).

## What the agent did not do

- It did not merge the three half-lives into one, or prefer one without saying so: they come from different
  evaluations.
- It did not take Co-60's own adopted gammas for the decay's gamma rays.
- It converted only eV to keV (dividing by 1,000) for the ENDF energies; days, seconds and years are each the source's own.

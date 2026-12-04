# Validation record — 2026-12-03

## Reproducible checks

- `uv sync --locked`: resolved 53 packages, checked 49 installed packages.
- `uv run pytest -q`: 67 tests passing.
- `uv run python -m compileall -q core ui app.py`: successful.
- Impeccable mechanical detector on `app.py` and UI modules: `[]` (no findings); Python/Streamlit limits what a frontend detector can inspect, so actual browser inspection was also performed.

## Scientific benchmark

Calculated using the separate rounded benchmark, not injected into production results:

| Quantity | Calculated |
|---|---:|
| Optimal physical cut | 0.4302879607437537 |
| J [lbmol/h] | 128.22990935061154 |
| J derivative [lbmol/h] | 0.0 |
| J second derivative [lbmol/h] | -1082.5117181501494 |

The independently published target values are checked by tests, including area near 1,036,308.37 ft². The six-stage benchmark reaches approximately 83.35899% A at 46.21534 lbmol/h. Printed Seader and classroom fixtures remain unchanged.

## Acceptance coverage

| Requirement | Verification |
|---|---|
| Unit factors and inverses | Unit tests, mixed-unit AppTest |
| Physical compositions and balances | Interior and near-endpoint tests; A/B area equality; reference table |
| Modified feed/selectivity/pressure | 4×4 tests with perturbed initial guesses |
| User-defined cut and branches | Standard, permeate/retentate, recovery, two roots and tangent root |
| Parser security/domain | Calls/attributes/indexing/unknown names rejected; exponent/depth/node limits; original denominators retained |
| Degenerate and singular cuts | Conservation identity, separation identity, vacuum constant alpha; pole with valid root elsewhere |
| Objective and boundaries | Symbolic derivative vs centered differences; stationary maximum; lower constrained boundary; s=1 |
| Cascade | Six-stage reference; fixed/target modes; zero stages; pressure and flow guards; global balances; exact 100% guard |
| State and error handling | AppTest changes composition, rejects text, preserves history and navigation, restores preset |
| Exports | XLSX sheets/metadata and formula escaping; CSV calculation context |
| Interface | Browser navigation, actual recalculation, optimization, cascade, desktop/narrow inspection |

## Browser observations

Local server: `http://127.0.0.1:8527`; the existing service on port 8501 was left alone.
Desktop 1280×720: native navigation and calculations worked; metric values were originally truncated and were moved to two columns with units in labels.
Narrow 390×844: sidebar can collapse; inputs stack; measured document width equals viewport width (390 px). Tab strip and wide tables use their own scrolling.
Changing z from 0.21 to 0.30 recalculated operating purity at φ=0.4 from approximately 30.561% to 42.164%, with area approximately 861,331.3 ft², without editing code.
Optimization and a three-stage cascade were exercised in the real browser; detailed state/error cases also ran through AppTest.

## Review findings resolved

A fresh read-only review found lost denominator domains, pole-induced aborted searches, false degeneracy from four sampled zeros, incomplete export context, unmarked historical optimization/cascade results, missing table presentation controls and incomplete numeric substitutions. These were corrected; scientific defects received failing regression tests before fixes. Additional regressions cover widget cleanup on navigation, exact-purity tolerance, nested exponent limits and perturbed 4×4 initialization.

## Limits

Finite searches cannot prove exhaustive roots or global optimality for arbitrary user expressions. The app states this limitation. Pressure/temperature idealizations and greedy cascade economics are documented in README. Browser testing covers representative workflows, not every possible custom expression or viewport. The original Seader PDF and classroom photographs were not present here: validation uses their supplied transcription in the primary specification.

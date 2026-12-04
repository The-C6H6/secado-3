# Membrane Lab Implementation Plan
> Execution: inline, following the user's complete implementation request and authorized stack.
**Goal:** Implement and verify all mandatory P0–P4 requirements.
**Architecture:** Pure dataclass-based core, restricted expression parser, numerical and symbolic solvers; separate Streamlit UI and exports.
**Spec:** CALCULOS/ESPECIFICACION_CODEX_MEMBRANAS.md
## Constraints
Internal lbmol/h, ft, ft², psia; theta is user-defined and phi is physical. No hardcoded computed outputs. Preserve published fixtures. Use 0.2 µm and coherent permeabilities for Seader.
## Tasks
1. P0: tests/test_units.py and test_membrane.py first; implement core/models.py, units.py, membrane.py, presets.py and reference CSVs. Verify balances, area equality, scaling and printed tolerances.
2. P1: tests/test_cut_expression.py and test_solver.py first; implement bounded AST parsing, root branches, residual 4x4, sweep and grids. Verify unsafe expressions, tangent roots, infeasible states and equivalent cut definitions.
3. P2: tests/test_optimization.py first; implement core/equations.py and optimization.py. Verify benchmark 0.43028795 and 128.22991, symbolic derivatives, flat objective and constrained boundaries.
4. P3: tests/test_cascade.py first; implement cascade.py, fixed/target termination, pressure policy, global balances and export safety. Verify six-stage benchmark, zero stages, insufficient flow and missing recompression.
5. P4: tests/test_app.py first; implement app.py and ui modules, theme, exports and scientific explanations. Run AppTest and browser desktop/narrow checks, Impeccable detector, complete README and NOTES.
## Review focus
Reject nonfinite numbers and degenerate cuts; preserve multiple roots; distinguish infeasible intervals from solver failure; prevent stale results from being described as current; enforce global cascade balances and safe exported text.
## Verification
For each task run failing tests before implementation and the complete available suite afterward. Final commands: uv sync --locked; uv run pytest; uv run python -m compileall -q core ui app.py. Review the full implementation before final commit.

## Completion record
- P0–P3 implemented with numerical reference tests.
- P4: AppTest and desktop/narrow browser checks completed; fresh read-only review findings fixed.
- Binding choices: supplied design direction takes precedence over visual concept alternatives; inline implementation preserves one writer; new repository stays on feat/membrane-lab without a remote or merge target.
- Final verification and limitations: docs/VALIDATION.md.

# Interface design
The binding visual direction is specification section 7: an editorial technical laboratory for students and instructors, with an uncluttered light canvas and petroleum-blue accent.

Use Streamlit's supported theme and native controls, readable sans-serif text, generous section spacing, compact data tables and clearly separated mathematical derivation steps. No generated illustrations or decorative animations. Plotly diagrams represent calculated flows.

Tokens: background #FAFAF7, text #182B34, secondary surface #EDF2F1, primary #126B73; component A #126B73, component B #B45309. Distinguish traces with symbols and line styles too. Native typography stays available offline. Avoid selectors tied to generated CSS classes.

Resolution is an Operate surface with summary, inputs/equations, results and validation tabs. Optimization is a Read/Operate report with derivation, optimum, Pareto/sensitivity and cascade tabs. Shared session parameters prevent divergent calculations. Invalid inputs preserve the last valid calculation, explicitly marked stale. Expensive computations require a button.

The first viewport explains the physical model and exposes the active operating point. Forms have explicit units; graphs carry scientific questions, labels and legends. Mobile layouts stack columns; long equations may scroll within their own container.

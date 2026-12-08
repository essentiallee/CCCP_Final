# Writing → Figma → VS Code

## Sources of authority

1. Draft and revise argument, section text, and citations in the linked Google Doc.
2. Design the corresponding presentation sections in Figma `01 — Presentation`. Put reusable components in `02 — Components`.
3. Implement approved layout and interaction states in local VS Code, inside this repository. All data-analysis and migration scripts belong here too.
4. Review web output against the Figma composition and the document's meaning. Check source links, missing-data states, responsive layout, keyboard access, and the difference between historical observations and conceptual demonstrations.

This is an agent-assisted handoff, not a background synchronization service. A new Google Doc revision does not automatically overwrite Figma or code. No OAuth tokens, API keys, or secrets should be committed.

## Shared section IDs

Use these IDs in document headings or annotations, Figma frame names, and eventual web anchors. `design/manifest.json` is the crosswalk; a missing frame/node is recorded as null until built.

| ID | Section |
|---|---|
| `S01` | Introduction and premise |
| `S02` | Industrial district and competing surveys |
| `S03` | LOMEX and policy uncertainty |
| `S04` | Artist residency and tenure |
| `S05` | Preservation and conversion |
| `S06` | Gallery migration and affordability |
| `S07` | Platform dependence |
| `S08` | Computational direction |
| `S09` | Ownership alternatives |
| `S10` | Conclusion |

## Data handoff

`data/raw/*.csv` → `analysis/build_presentation_data.py` → `data/processed/*.json` → web charts and maps.

Raw registers are source-attributed extractions, not verified primary datasets. Preserve units, dates, geography, page references, and qualifications. Store new original downloads with provenance and license/access notes. Do not commit the uploaded books or PDFs without reviewing their redistribution rights.

LOMEX geometry must be tied to a proposal version. Do not draw a schematic as an archival footprint. Do not interpolate tenant movements from district gallery counts. Keep geographic coordinates null until a historical address has been verified.

## Figma handoff

For each implemented section, record frame node ID, meaningful design revision/date, intended interactions and mobile behavior in the manifest or an accompanying design note. Export visual assets to `design/exports/` as needed. Implement maps and charts from data in code; screenshots of charts are not the analytical source.

For later migration, inspect the specific approved Figma frame with the available Figma connector, reproduce its layout in `src/`, and compare the resulting view with the design. Workflow setup alone does not export a finished website.

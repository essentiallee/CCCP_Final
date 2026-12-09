# CCCP Final — Making SoHo Investable

MS.CCCP fall final: a ten-page essay and an interactive web presentation investigating uncertainty through policy changes in SoHo, especially the Lower Manhattan Expressway proposal.

## Connected working surfaces

- [Google Doc — writing and argument](https://docs.google.com/document/d/1sZh1LkZnFoiTfXTn9YCxwHQvD4JBhhRpcyGusRqye2M/edit?tab=t.0)
- [Google Doc — data analysis and evidence](https://docs.google.com/document/d/1sZh1LkZnFoiTfXTn9YCxwHQvD4JBhhRpcyGusRqye2M/edit?tab=t.uvmkmvsm2bnt)
- [Figma — presentation design](https://www.figma.com/design/4mOoQYkhLJuPL5XZPYKHuY/Untitled?node-id=4-11)
- [Figma — workflow board](https://www.figma.com/design/4mOoQYkhLJuPL5XZPYKHuY/Untitled?node-id=4-2)
- [GitHub — code and analysis](https://github.com/essentiallee/CCCP_Final)

Writing → Figma design → local VS Code implementation. Handoffs are explicit and reviewed; these links do not create automatic live synchronization. No credentials are required by the local analysis script.

## Local work

Open `CCCP_Final.code-workspace` in VS Code. Run **Tasks: Run Task → Build presentation data**, or:

```sh
python3 analysis/build_presentation_data.py
```

The script reads the evidence registers and policy-event seed, validates unique IDs and source references, and exports JSON into `data/processed/`. It leaves raw files unchanged. Python 3 standard library only.

## Structure

| Path | Purpose |
|---|---|
| `docs/WRITING_BRIEF.md` | Local handoff brief; narrative authority remains the Google Doc. |
| `docs/data_analysis.md` | Written evidence analysis, calculations, and PDF page locators. |
| `data/raw/historical_maps/` | Downloaded maps and source/checksum provenance. |
| `docs/WORKFLOW.md` | Sources of authority, section IDs, and reviewed handoffs. |
| `docs/research_outline.md` | Research framework and historical evidence inventory from this chat; policy clarification in the writing brief takes precedence. |
| `data/raw/` | Source-attributed research registers and policy-event seed; not original archival documents. |
| `data/processed/` | Regenerable, browser-readable JSON. |
| `analysis/` | Data cleaning, validation, and analysis code. |
| `design/manifest.json` | Figma page/node references and links between narrative sections and implementation. |
| `src/` | Reserved for the web presentation after design. No final UI has been implemented yet. |

## Historical framing

The LOMEX proposal created a threat of demolition and uncertainty about future land use. Its defeat and the legalization of artist residency were distinct events. Legal recognition, enforceable occupancy rights, and long-term affordability must be evaluated separately. Landmarking and residential-conversion incentives had different purposes and effects.

The colloquium script is a framing reference, not an independent statistical source. A roughly 64% fall in SoHo gallery counts between 1995 and 2007 does not establish that 64% of occupants were displaced. Blank coordinates remain unknown; they are never converted to zero or fabricated.

## Reproduce the written data analysis

Run **Tasks: Run Task → Analyze SoHo evidence** in VS Code, or:

```sh
python3 analysis/analyze_soho_data.py
```

The script uses Python’s standard library and reads the existing evidence register. It writes `summary_metrics.csv`, `analysis_results.json`, and `analysis_summary.md` to `data/processed/analysis/`. Results include certification and conversion shares, gallery-count changes, rent comparisons, auction-price change, and mean/median affordability comparisons. The JSON retains input rows, CSV line numbers, PDF locators, and qualifications. Missing values are never imputed as zero. Source inconsistencies are flagged rather than corrected. Monetary comparisons remain nominal and descriptive.

## Process raw research data

Run **Tasks: Run Task → Process SoHo data**, or `python3 analysis/process_soho_data.py`. This validates raw CSVs and writes `evidence.json`, `early_venues.json`, `policy_events.json`, and `processing_manifest.json` under `data/processed/`. The manifest records input checksums and row counts. Published strings and qualifications are preserved; missing coordinates become null.

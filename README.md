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
| `src/` | Chapters 1–3: presentation styles, navigation, vector map, and evidence popup. |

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

## Website: chapters 1–3

Run **Tasks → Run Task → Preview website** and open http://127.0.0.1:8080. Use chapter dots or arrow keys to navigate. Drag the map, use zoom controls, or reset the view. Chapter 3 opens the evidence table/chart; X or Escape closes it. Direct chapter links use `#chapter-1`, `#chapter-2`, and `#chapter-3`.

The approved Figma design uses a static vector street map, now embedded locally so the presentation works without external map requests. Camera transitions, panning, zoom, and the proposed-route animation run in the browser. This version does not use MapLibre tiles. Current OpenStreetMap geometry is orientation only. LOMEX remains a schematic proposal; no historical parcel or survey footprint is inferred.

Build with `python3 analysis/build_website.py`. Serve `dist/` to preview the publish artifact. All paths support a GitHub Pages project subdirectory. The included Pages workflow publishes on a push to main or manual dispatch once repository Settings → Pages → Source is set to GitHub Actions. Nothing has been pushed or deployed in this session.

Data popups read `data/processed/evidence.json`; sources and original units remain visible. Color palette and popup states follow Figma, including the X close button. Desktop uses the approved split panel; mobile stacks the narrative above the map. Reduced-motion preferences disable animation.

Map attribution: © OpenStreetMap contributors, ODbL, https://www.openstreetmap.org/copyright. See `design/FIGMA_CHAPTERS_1_3.md` for map provenance and Figma node links. The archival LOMEX image is from Library of Congress item 2010647133 (1967 Scheme C). A verified period photograph has not yet been added.

## NYC shapefile conversion

`analysis/process_nyc_shapefile.py` converts polygon shapefiles to WGS84 GeoJSON and creates a separate interactive Leaflet map with pan/zoom, hover highlighting, attribute popups, and fit-to-extent. The preview requires internet access for Leaflet and the CARTO basemap.

Install dependencies: `python3 -m pip install -r analysis/requirements-gis.txt`. Place the complete shapefile set in `data/raw/nyc_blocks/` and run the VS Code task **Convert NYC shapefile to interactive map**. Alternatively:

```sh
python3 analysis/process_nyc_shapefile.py --input /path/to/complete_dataset.zip
```

Outputs are `data/processed/nyc_blocks.geojson`, `nyc_blocks_metadata.json`, and `nyc_blocks_map.html`. Serve the project and open `/data/processed/nyc_blocks_map.html`. The existing chapter map is unchanged until this layer has been verified.

The supplied `nycb2010_um.shp` currently lacks `.prj`, `.dbf`, and `.shx`. Projection is not inferred from its name or numeric bounds. Supply the companion files, preferably as their original ZIP. If the projection is independently verified, `--source-crs` accepts that CRS; `--allow-geometry-only` explicitly permits missing attributes. A missing spatial index is rebuilt on a temporary copy. No raw input is modified.

Optional `--bbox WEST SOUTH EAST NORTH` selects intersecting features in WGS84 without clipping them. `--simplify-meters` simplifies in NYC UTM coordinates. Invalid source polygons stop conversion unless `--repair` is explicitly supplied. Metadata records CRS, feature counts, bounds, missing sidecars, and processing choices. A neighborhood subset is never described as citywide coverage, and a modern boundary is never treated as historic zoning.

### Verified Upper Manhattan dataset

The complete `nycb2010_um` shapefile set is now available under `data/raw/nyc_blocks/`, copied from the supplied GIS course folder. Its .prj identifies EPSG:2263. Conversion exported 580 census-block polygons to `data/processed/upper_manhattan_blocks.geojson`, with attributes retained and a metadata file. Open `http://127.0.0.1:8080/data/processed/upper_manhattan_blocks_map.html` while the preview server runs.

The layer covers Upper Manhattan, not SoHo or the whole city. Its extent is approximately longitude −73.975 to −73.927 and latitude 40.786 to 40.827. Keep it separate from the SoHo presentation; a full-city or Lower Manhattan source is needed for that location. Browser verification confirmed 580 polygon paths, loaded basemap tiles, and attribute popups.

## GIS_NEA map integration

The main presentation now uses MapLibre GL JS v6 with the citywide borough/water GeoJSON from `essentiallee/GIS_NEA/data/basemap.geojson`, adapted from that project’s `js/story.js`. Source metadata is preserved in `data/processed/map/basemap-sources.json`. City-scale chapter 1 transitions to SoHo detail for chapters 2–3. Local OSM streets provide the detailed street network; all map overlays use geographic coordinates. LOMEX remains a schematic proposal, not a surveyed boundary.

Map code: `src/interactive-map.js`. GeoJSON: `data/processed/map/`. MapLibre library/CSS load from unpkg and require internet access. If initialization fails, the original local vector map remains available. Funding, recipient, NTA analysis, and scenario layers from GIS_NEA are not imported. The Upper Manhattan census-block map remains a separate dataset/preview. This supersedes the earlier SVG-only implementation note.

### Eight-chapter presentation and gallery geocoding

The website reflects the Figma presentation through chapter 8. Chapter 5 fades
LOMEX, explicitly advances the historical period, then animates two documented
relocations: Paula Cooper (1996) and Sonnabend (2000). Reset map replays it;
leaving the chapter cancels it. Reduced motion shows the final locations.

Run `python3 analysis/geocode_gallery_migrations.py` to rebuild the gallery
coordinates. It retains the four original Census responses in
`data/raw/gallery_geocodes/` and exports EPSG:4326 coordinates and historical
address sources in `data/processed/map/gallery_migrations.json`.
These are current TIGER address-range interpolations, not rooftop points or
surveyed historical entrances. Geographic endpoints stay fixed during pan/zoom;
interpolated movement illustrates relocation, not an observed travel route.
Historical evidence confirms the addresses and dates independently of geocoding.

`src/chapter-views.js` defines the editable chapter layouts; chapter 7 reads the
processed market and NEA evidence from `data/processed/presentation/`.

### Workflow and motion revision

- Navigation follows `00 — Workflow`: 25px grey dots, a central grey rail,
  and the current chapter highlighted in the original palette order.
- `analysis/prepare_manhattan_streets.py` downloads paginated NYC DCP LION
  centerlines covering SoHo and Chelsea. All 6,972 records were retrieved;
  5,461 street segments are exported with names. The upstream `maps/nyc.yaml`
  in GIS_NEA contains NTA boundaries and DCLA directory points, not a detailed
  street basemap. Current centerlines provide geographic context, not historical
  street or building conditions.
- `analysis/geocode_historic_venues.py` audits all 24 Sasajima rows. Twenty
  sourced historical addresses are geocoded into 17 unique point locations.
  Park Place and Sonraed share an address in different periods; three galleries
  share 420 West Broadway. Pins are not displaced to avoid overlap. Click a
  grouped pin to see all identities. Opening dates and address dates may differ;
  the map is explicitly a multi-date inventory.
- Four entries are not pinned: Ten Downtown was a distributed open-studio
  program; In Circle remains unresolved; Spectrum and Ward Nasse need further
  address-date verification. They remain in the evidence table. The export
  `data/processed/SoHo_Early_Venues_Geocoded_Register.csv` preserves the audit.
- Chapter 5 runs a 2.6-second sequence with an explicit historical time jump.
  Only Paula Cooper and Sonnabend have verified origin/destination pairs here.
  The new data link opens the rent comparison and full 24-row register.
- Market and rent bars animate on entry (0.8 seconds). NEA bars now cover
  FY2022–2025, derived from observed signed integer-cent `annual` fields in
  GIS_NEA's export, not from the reserve scenario's modeled support values.
  FY2024 and FY2025 reconcile exactly with the original funding totals.

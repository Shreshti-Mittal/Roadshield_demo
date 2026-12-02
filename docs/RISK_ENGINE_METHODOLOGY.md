# RoadShield — Calibrated 3-Tier Risk Engine & Data Preservation Methodology

## 1. Continuity with Stage-1 Agra Dataset
All Stage-1 artifacts from `Road_shield_dataset_processing` are preserved intact:
- `data/processed/agra_road_segments.gpkg` (`124,569` OSM edges, `48,425` nodes, `EPSG:4326`)
- `data/processed/cleaned_agra_accidents.csv` (`5` NCRB annual city-level aggregate rows, `2017–2021`, mean `Fatality_Rate = 0.560`)

## 2. Reproducible Enrichment Pipeline (`data-pipeline/build_roadshield_dataset.py`)
1. **Literal `'nan'` Cleaning:** `119,092` segments without mapped street names (`'nan'`/`NULL`) are normalized to `NULL` in storage and rendered as `"Unnamed <highway> road"` at query time.
2. **Topological Junction Exposure:** Computes undirected graph node degree (`u_degree`, `v_degree`, `junction_degree = max(u_degree, v_degree)`) directly across all `124,569` edges.
3. **Data Completeness Indicator (`0.0–1.0`):** Explicitly tracks mapped vs. Stage-1 imputed attributes (`highway`, `oneway`, `name`, non-default `lanes`, non-default `maxspeed`, `width`, `bridge`/`tunnel`/`junction`). Mean network completeness: `0.298` (`~30%`). Missing attributes are never treated as proof of physical danger.
4. **Urban Pilot Tagging (`is_urban_pilot`):** Tags `98,319` segments within the Agra urban core (`77.90°E–78.12°E, 27.10°N–27.26°N`) while retaining all `124,569` district segments in the database and serving viewport + zoom-filtered layers via `/api/segments`.

## 3. Calibrated 3-Tier Scoring Formula (1.0 – 10.0)
$$\text{Risk} = \text{clip}\big(R_{\text{class}} + P_{\text{flow}} + P_{\text{speed}} + P_{\text{lanes}} + P_{\text{junction}} + P_{\text{struct}},\; 1.0,\; 10.0\big)$$

- **Low estimated risk (`1.00 – 3.49`):** `113,910` segments (`91.4%`, mostly residential/unclassified low-speed streets)
- **Medium estimated risk (`3.50 – 6.49`):** `8,870` segments (`7.1%`, secondary/tertiary collectors & higher-degree urban junctions)
- **High estimated risk (`6.50 – 10.00`):** `1,789` segments (`1.4%`, motorway/trunk/primary arterials with high speed & intersection exposure)

## 4. Guardrails
- Heuristic baseline scores are **not** trained ML crash predictions.
- Annual city-level NCRB accident rows are never assigned to individual road segments.
- Experiment Lab simulations (kinematic stopping distance, BPR volume-delay, Webster signal delay) are deterministic scenario models, not live traffic telemetry.

# RoadShield: Semester 1 Deliverables & Project Summary (Agra)

This document outlines the final accomplishments, file structure registry, datasets, baseline imputation rules, and mathematical frameworks completed during Semester 1 of the RoadShield project for Agra, Uttar Pradesh, India.

## 1. Project Directory & File Purpose Registry

| File Path | Purpose / Description | Direct Support for Semester 2 Predictive Modeling |
| :--- | :--- | :--- |
| `data/processed/cleaned_agra_accidents.csv` | Sourced historical macro-level statistics (2017-2021) with engineered metrics (`Fatality_Rate`, `Injury_Rate`). | Serves as the macro planning and validation baseline to calibrate predicted risk categories against historic citywide crash rates. |
| `data/processed/agra_road_segments.gpkg` | Processed road network containing **124,569** edges with topological identifiers (`u`, `v`, `key`), imputed attributes, calculated risk scores, safety classification tiers, and natural language rules-based explanations. | Acts as the primary geospatial coordinate layer. In Semester 2, historic geocoded incident coordinates will be spatially intersected with these segments. |
| `docs/INITIAL_RISK_ENGINE.md` | Architectural specification detailing baseline safety scoring rules, heuristic design assumptions, and physical mapping limitations. | Establishes the static baseline scoring system to be empirically optimized using Machine Learning algorithms. |
| `docs/ROAD_INFRASTRUCTURE_QUALITY.md` | Analysis quantifying dataset attribute completeness (e.g. 98%+ lanes and speed limits missing) in crowdsourced data. | Guides the design of robust default values and identifies where external geospatial layers (lighting, intersections) must be integrated. |
| `docs/DATA_DICTIONARY.md` | Unified tabular data dictionary with descriptions, data types, and unit specifications for both processed files. | Establishes clean schema and type assertions across data loaders. |
| `docs/ACCIDENT_DATA_VALIDATION.md` | Methodological guardrails, validation checks, and historical aggregate constraints. | Defines mathematical safety metrics and constraints for predicting crash likelihood. |
| `docs/DATA_SOURCES.md` | Attributions and licenses registry (ODbL, Government Data Sharing licenses). | Ensures legal compliance in publishing processed maps. |
| `reports/figures/accident_fatality_trends.png` | Double-axis trend chart of total accidents vs. fatalities in Agra (2017-2021). | Visualizes overall temporal trends. |
| `reports/figures/osm_missing_percentage.png` | Barplot showing missing attribute data density in crowdsourced spatial layers. | Visualizes the absolute necessity of our imputation pipeline. |

---

## 2. Structural & Spatial Network Statistics

- **Total Processed Road Segments:** 124,569 edges (`LineString` geometry)
- **Spatial Coordinate System:** EPSG:4326 (WGS 84)
- **Historical Incident Window:** 2017 - 2021 (National Crime Records Bureau)
- **Accident Dataset Mean Fatality Rate:** **0.560** (alarmingly high baseline ratio of fatalities to total accidents)

---

## 3. Imputation Logic for Missing Attributes

To manage extreme crowdsourced data gaps (98%+ missing), the pipeline implements strict default rules:
- **Lanes ($P_{lanes}$):** Imputed to `2` lanes for all unmapped or unclassified streets.
- **Traffic Direction ($P_{flow}$):** Defaults to `False` (Two-way undivided flow, which receives a **+1.0** hazard penalty, whereas structured `oneway` streets receive a **-1.0** safety bonus).
- **Max Speed ($P_{speed}$):** Context-aware defaults mapped directly to OSM functional highway classes (80 km/h for motorways/trunks, 50 km/h for primary arterials, 40 km/h for secondary collectors, and 30 km/h for tertiary/residential streets).

---

## 4. Mathematical Scoring Formulation

The initial risk score ($R_{final}$) is computed using structural layout heuristics:

$$R_{final} = R_{base} + P_{lanes} + P_{flow} + P_{speed}$$

Where:
- $R_{base}$ is derived from functional classifications (ranging from 9.0 for motorways to 1.5 for minor unclassified roads).
- Penalties and safety bonuses adjust scores based on physical geometry.
- The final calculated score is capped between **1.0** and **10.0** and mapped into safety tiers (Low, Moderate, Elevated, and High Risk).

This framework ensures a transparent risk baseline, preparing RoadShield for empirical validation in Semester 2.

# Road Infrastructure Quality Report (OSM Agra)

This report analyzes structural attribute quality and coverage for the downloaded drivable road network of Agra, Uttar Pradesh, India.

## Data Quality Assessment Table

| Attribute | Total Records | Non-Null Records | Missing Records | Missing % | Unique Values |
| :--- | :--- | :--- | :--- | :--- | :--- |
| highway | 124569 | 124569 | 0 | 0.0% | 23 |
| lanes | 124569 | 124569 | 0 | 0.0% | 8 |
| name | 124569 | 124569 | 0 | 0.0% | 319 |
| maxspeed | 124569 | 124569 | 0 | 0.0% | 13 |
| surface | 124569 | 0 | 124569 | 100.0% | 0 |
| oneway | 124569 | 124569 | 0 | 0.0% | 2 |
| bridge | 124569 | 932 | 123637 | 99.25% | 2 |
| tunnel | 124569 | 222 | 124347 | 99.82% | 2 |
| junction | 124569 | 112 | 124457 | 99.91% | 1 |
| width | 124569 | 26 | 124543 | 99.98% | 6 |
| geometry | 124569 | 124569 | 0 | 0.0% | N/A |
| length | 124569 | 124569 | 0 | 0.0% | 72256 |


## Core Findings and Missing Data Interpretation
- **Crucial Infrastructure Attributes**: Columns like `highway` (classification) and `oneway` are 100% complete. This allows for rigorous structural topological classification.
- **Highly Sparse Safety Features**: Critical properties such as lane configuration (`lanes`), speed limits (`maxspeed`), and road `surface` details are mostly blank or unmapped.
- **Crucial Engineering Principle**: Missing attributes in OpenStreetMap simply represent a mapping gap (crowd-sourced unmapped characteristics), rather than the physical absence of lanes or speed regulations. The decision support engine (RoadShield) is engineered to fill these logical parameters systematically.

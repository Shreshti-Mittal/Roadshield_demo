# Data Sources and Licensing Registry

## 1. OpenStreetMap (OSM) Road Infrastructure Data
- **Source**: [OpenStreetMap](https://www.openstreetmap.org/)
- **Access Method**: Retrieved via `osmnx` Python wrapper targeting Agra bounding polygons.
- **License**: [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/) (© OpenStreetMap contributors).
- **Usage Guidance**: Any derived database/map output must credit contributors appropriately.

## 2. National Crime Records Bureau (NCRB) Historical Accidental Deaths & Suicides in India (ADSI)
- **Source**: [Ministry of Home Affairs, Government of India](https://ncrb.gov.in/)
- **Historical Years Covered**: 2017 - 2021
- **Usage Limitation**: Sourced provisional fallbacks because direct Dataful APIs are locked behind dynamic session authentication walls. Aggregate city-wide metrics are not mapped onto exact GPS crash point coordinates.

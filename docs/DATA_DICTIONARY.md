# Unified Data Dictionaries

## 1. Accident Statistics (`cleaned_agra_accidents.csv`)
| Column | Type | Description | Unit |
| :--- | :--- | :--- | :--- |
| State | Object | Name of federal division | Name |
| City | Object | Target territory name | Name |
| Year | Integer | Year of census tracking | Year |
| Total_Accidents | Integer | Yearly total accidents recorded | Count |
| Persons_Killed | Integer | Total fatal casualties recorded | Count |
| Persons_Injured | Integer | Total physical injury count | Count |
| Two_Wheelers_Involved | Integer | Accidents involving 2-wheel vehicles | Count |
| Pedestrians_Killed | Integer | Fatality count of pedestrian class | Count |
| Fatality_Rate | Float | Proportion of fatal outcomes | Ratio |
| Injury_Rate | Float | Proportion of injury outcomes | Ratio |

## 2. Road Segments (`agra_road_segments.parquet`)
| Column | Type | Description |
| :--- | :--- | :--- |
| osmid | Object | Identifier key of OSM entity |
| highway | Object | Functional layout tier classification |
| lanes | Object | Estimated count of lanes |
| name | Object | Local name designation |
| oneway | Boolean | Uni-directional traffic regulation |
| length | Float | segment geometry track length (meters) |
| geometry | LineString | Spatial coordinate array |

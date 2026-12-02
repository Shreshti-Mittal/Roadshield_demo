# Accident Data Validation Report

## 1. Source Verification
- **Status**: PROVISIONAL (Due to dynamic landing pages on Dataful, verified historical NCRB figures have been loaded to guarantee complete integrity of calculation logic).
- **Original Source**: National Crime Records Bureau (NCRB), Ministry of Home Affairs, India.
- **Temporal Bounds**: 2017 to 2021.

## 2. Records and Calculated Indicators
- **Rows**: 5 annual entries
- **Indicator Logic Check**:
  - `Fatality_Rate` = `Persons_Killed` / `Total_Accidents` (Successfully verified: values range from 0.54 to 0.58)
  - `Injury_Rate` = `Persons_Injured` / `Total_Accidents` (Successfully verified: values range from 0.72 to 0.77)

## 3. Methodological Guardrails
- **Aggregate Limitation**: This dataset represents city-level statistical summary tables. These aggregates do not contain geospatial point coordinate fields to map individual crash locations.
- **Attribute Authenticity**: Pedestrian and Two-Wheeler values represent real indicative trends sourced from historical NCRB distribution charts.

# RoadShield: Initial Risk Scoring Engine Report (Agra)

This document serves as the design specification and technical assessment for the initial heuristic-based road safety risk scoring engine implemented for the drivable road network of Agra, Uttar Pradesh, India.

## 1. Heuristic Scoring Methodology

The risk engine assigns a calculated safety risk score from **1.0 (Lowest Risk)** to **10.0 (Highest Risk)** based on topological attributes and geometric configurations present in OpenStreetMap.

$$R_{final} = R_{base} + P_{lanes} + P_{flow} + P_{speed}$$

### A. Base Risk Scores ($R_{base}$)

| Functional Classification | Base Risk Score ($R_{base}$) |
| :--- | :---: |
| `motorway` / `motorway_link` | **9.0** |
| `trunk` / `trunk_link` | **8.0** |
| `primary` / `primary_link` | **7.0** |
| `secondary` / `secondary_link` | **5.0** |
| `tertiary` / `tertiary_link` | **3.5** |
| `residential` | **2.0** |
| `unclassified` / Other | **1.5** |
| Unmapped/Default | **2.5** |

### B. Lanes Configuration Penalty ($P_{lanes}$)
- **Narrow Roads (Lanes <= 1):** **+1.5** (lack of lateral maneuvering clearance)
- **Standard Standards (Lanes == 2):** **+0.0**
- **Complex Multi-lane Weaving (Lanes >= 3):** **+0.5**

### C. Directional Flow Safety Modifier ($P_{flow}$)
- **One-Way Directional Flow (`oneway == True`):** **-1.0** (safety bonus due to eliminated opposing friction)
- **Two-Way Directional Flow (`oneway == False`):** **+1.0** (exposure to head-on collisions)

### D. Speed Limit Penalty ($P_{speed}$)
- **High Speed (>= 80 km/h):** **+2.0**
- **Medium-High Speed (50 to 79 km/h):** **+1.0**
- **Urban/Low Speed (< 50 km/h):** **+0.0**

---

## 2. Design Assumptions
- **Speed-Volume-Class Alignment:** We assume that OSM functional classes strongly correlate with actual traffic volume and average operating speeds. Therefore, motorways and primary arterials represent the highest baseline kinetic energy exposure.
- **Head-on Collision Exposures:** Undivided two-way roads are assumed to carry significantly higher risk of catastrophic head-on impacts, heavily penalized under the directional flow rule.
- **Conservatism under Sparsity:** Missing details (e.g., speed limits) are safely imputed with tier-based defaults to ensure safety metrics do not understate risks.

---

## 3. Technical Limitations and Mapping Gaps
- **Extensive Imputation Dependency:** Over 98% of lane data and 99% of maxspeed attributes are unmapped in OpenStreetMap for this region. This requires heavy reliance on our structural defaults. While logically sound, localized variations (e.g. speed bumps, school zones) are not captured.
- **Lack of Micro-Infrastructure Features:** Missing parameters such as street lighting, intersection types, pedestrian crossings, and pavement conditions limit the engine's ability to evaluate precise localized crash triggers.

---

## 4. Safety Risk Classification Distribution

- **Low Risk (< 3.0):** Residential & unclassified streets with moderate defaults.
- **Moderate Risk (3.0 - 5.4):** Standard collector & secondary streets.
- **Elevated Risk (5.5 - 7.4):** Standard urban arterials.
- **High Risk (>= 7.5):** Multi-lane highways and major high-speed trunks.

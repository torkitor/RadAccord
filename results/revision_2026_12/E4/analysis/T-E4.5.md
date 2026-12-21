# T-E4.5 1,000-case projections (hours) [X]

| Group | Serial added h (range) | Serial audited h (range) | Parallel added h | Parallel audited h |
|---|---|---|---|---|
| Heart PyRadiomics identity | 0.093 (0.063 to 0.126) | 0.153 (0.107 to 0.200) | 0.025 | 0.042 |
| Heart PyRadiomics linear 1.5 mm | 0.338 (0.226 to 0.482) | 0.388 (0.261 to 0.528) | 0.092 | 0.106 |
| Heart PyRadiomics cubic 2 mm | 3.493 (2.273 to 5.937) | 3.530 (2.299 to 5.982) | 0.952 | 0.963 |
| Lung PyRadiomics identity | 0.032 (0.007 to 0.475) | 0.047 (0.015 to 0.742) | 0.009 | 0.013 |
| Lung PyRadiomics linear 1.5 mm | 0.022 (0.010 to 0.482) | 0.034 (0.018 to 0.586) | 0.006 | 0.009 |
| Lung PyRadiomics cubic 2 mm | 0.256 (0.081 to 8.759) | 0.272 (0.090 to 8.821) | 0.070 | 0.074 |
| Heart MIRP identity | 0.070 (0.057 to 0.122) | 1.519 (0.940 to 2.594) | 0.019 | 0.414 |
| Heart MIRP linear 1.5 mm | 0.447 (0.325 to 0.855) | 1.785 (1.342 to 3.056) | 0.122 | 0.487 |
| Heart MIRP cubic 2 mm | 2.264 (1.739 to 2.943) | 3.615 (2.761 to 4.782) | 0.617 | 0.986 |
| Lung MIRP identity | 0.030 (0.009 to 0.341) | 0.751 (0.312 to 3.846) | 0.008 | 0.205 |
| Lung MIRP linear 1.5 mm | 0.110 (0.019 to 1.840) | 0.581 (0.103 to 3.857) | 0.030 | 0.159 |
| Lung MIRP cubic 2 mm | 0.286 (0.088 to 4.026) | 0.431 (0.134 to 5.550) | 0.078 | 0.118 |
| Full volume Heart PyRadiomics identity (single-run E2a, audited time, 12 sources) | n/a | 3.109 (2.698 to 3.589) | n/a | 0.863 |
| Full volume Heart PyRadiomics linear 1.5 mm (single-run E2b, audited time, 12 sources) | n/a | 1.449 (1.244 to 1.685) | n/a | 0.402 |
| Full volume Heart PyRadiomics cubic 2 mm (single-run E2b, audited time, 12 sources) | n/a | 5.487 (4.294 to 8.228) | n/a | 1.524 |
| Full volume Heart MIRP identity (single-run E2a, audited time, 12 sources) | n/a | 5.342 (4.574 to 5.954) | n/a | 1.483 |
| Full volume Heart MIRP linear 1.5 mm (single-run E2b, audited time, 8 sources) | n/a | 37.055 (30.224 to 42.040) | n/a | 10.290 |
| Full volume Heart MIRP cubic 2 mm (single-run E2b, audited time, 8 sources) | n/a | 92.298 (76.495 to 106.231) | n/a | 25.631 |

[X] Planning arithmetic for this host, not a result. Serial: 1,000 x the group median of the source medians (range: 1,000 x minimum to maximum). Parallel: serial / S(W) at W = 12 (the largest measured pool not above W_mem = 12), S(W) = 3.667 from the E4c audited-only batches (cubic 2 mm).
Full volume: W_mem = 9 from the largest E2 full-volume worker peak; parallel at W = 8 with the crop speedup S = 3.601.

Footnote: Revision-stage, post hoc relative to the original frozen evaluation (designed after peer review and after the frozen results were known; prespecified in the revision protocol, SHA-256 e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be, before its own execution; author-run).
Sensitivity analysis (Section 9.1): no pair was flagged power_compromised; it equals the primary analysis. Sensitivity analysis (Section 9.1): no E4c batch was flagged power_compromised; it equals the primary analysis.

# T-E4.2 Mixed model: geometric-mean audited/native ratio per group

| Group | beta (SE) | exp(beta) | 95 % bootstrap CI | 95 % Wald CI | Primary CI |
|---|---|---|---|---|---|
| Heart PyRadiomics identity | 0.922 (0.086) | 2.514 | 2.465 to 2.573 | 2.124 to 2.977 | bootstrap |
| Heart PyRadiomics linear 1.5 mm | 2.087 (0.086) | 8.057 | 7.601 to 8.645 | 6.805 to 9.540 | bootstrap |
| Heart PyRadiomics cubic 2 mm | 4.590 (0.086) | 98.486 | 92.874 to 105.412 | 83.183 to 116.603 | bootstrap |
| Lung PyRadiomics identity | 0.941 (0.086) | 2.562 | 2.311 to 2.786 | 2.164 to 3.033 | bootstrap |
| Lung PyRadiomics linear 1.5 mm | 1.167 (0.086) | 3.212 | 2.589 to 4.119 | 2.713 to 3.803 | bootstrap |
| Lung PyRadiomics cubic 2 mm | 3.123 (0.086) | 22.708 | 15.243 to 35.981 | 19.179 to 26.885 | bootstrap |
| Heart MIRP identity | 0.053 (0.086) | 1.054 | 1.045 to 1.064 | 0.890 to 1.248 | bootstrap |
| Heart MIRP linear 1.5 mm | 0.315 (0.086) | 1.370 | 1.301 to 1.435 | 1.157 to 1.622 | bootstrap |
| Heart MIRP cubic 2 mm | 1.012 (0.086) | 2.752 | 2.464 to 3.065 | 2.324 to 3.258 | bootstrap |
| Lung MIRP identity | 0.053 (0.086) | 1.055 | 1.036 to 1.076 | 0.891 to 1.249 | bootstrap |
| Lung MIRP linear 1.5 mm | 0.353 (0.086) | 1.423 | 1.258 to 1.638 | 1.202 to 1.685 | bootstrap |
| Lung MIRP cubic 2 mm | 1.141 (0.086) | 3.131 | 2.771 to 3.552 | 2.644 to 3.707 | bootstrap |

Model: MixedLM.from_formula("log_ratio ~ 0 + C(group)", groups=source, re_formula="1", vc_formula={"cell": "0 + C(cell)"}), REML; optimiser attempts: lbfgs: converged.
Variance components (log scale): source 0.0211; source x engine x workflow 0.0669; residual (repeats) 0.0021.
Cluster bootstrap: sources resampled within collection, B = 2000, seed 20261201, percentile method; 2000 converged, 0 failed (excluded). Primary CI: bootstrap.

Footnote: Revision-stage, post hoc relative to the original frozen evaluation (designed after peer review and after the frozen results were known; prespecified in the revision protocol, SHA-256 e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be, before its own execution; author-run).
Sensitivity analysis (Section 9.1): no pair was flagged power_compromised; it equals the primary analysis.

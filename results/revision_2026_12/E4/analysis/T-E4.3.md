# T-E4.3 Empirical scaling of the added time

| Engine | Workflow | Model | Sources fitted | Slope | 95 % bootstrap CI | 95 % t CI | Interpretation | 95 % bootstrap CI within collection (secondary) | corr(log N_g, log N_r) |
|---|---|---|---|---|---|---|---|---|---|
| PyRadiomics | identity | on log N_g | 24 (excluded 0) | 0.972 | 0.937 to 0.987 | 0.947 to 0.997 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | 0.935 to 0.986 |  |
| PyRadiomics | identity | on log N_r | 24 (excluded 0) | 0.774 | 0.641 to 0.945 | 0.690 to 0.859 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | 0.644 to 0.946 |  |
| PyRadiomics | identity | joint: log N_g | 24 (excluded 0) | 0.913 | 0.700 to 0.993 | 0.813 to 1.013 | departure below 1 (bootstrap CI: departure below 1; t CI: consistent with linear cost) | 0.680 to 0.995 | 0.932 |
| PyRadiomics | identity | joint: log N_r | 24 (excluded 0) | 0.050 | -0.012 to 0.213 | -0.032 to 0.132 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | -0.014 to 0.228 | 0.932 |
| PyRadiomics | linear 1.5 mm | on log N_g | 24 (excluded 0) | 1.172 | 0.929 to 1.366 | 1.063 to 1.281 | departure above 1 (bootstrap CI: consistent with linear cost; t CI: departure above 1) | 0.965 to 1.371 |  |
| PyRadiomics | linear 1.5 mm | on log N_r | 24 (excluded 0) | 0.812 | 0.480 to 0.998 | 0.678 to 0.947 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | 0.508 to 0.988 |  |
| PyRadiomics | linear 1.5 mm | joint: log N_g | 24 (excluded 0) | 0.975 | 0.762 to 1.402 | 0.671 to 1.279 | consistent with linear cost (bootstrap CI: consistent with linear cost; t CI: consistent with linear cost) | 0.762 to 1.365 | 0.962 |
| PyRadiomics | linear 1.5 mm | joint: log N_r | 24 (excluded 0) | 0.152 | -0.124 to 0.359 | -0.068 to 0.372 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | -0.100 to 0.347 | 0.962 |
| PyRadiomics | cubic 2 mm | on log N_g | 24 (excluded 0) | 1.276 | 0.735 to 1.765 | 1.022 to 1.531 | departure above 1 (bootstrap CI: consistent with linear cost; t CI: departure above 1) | 0.794 to 1.769 |  |
| PyRadiomics | cubic 2 mm | on log N_r | 24 (excluded 0) | 0.839 | 0.383 to 1.189 | 0.639 to 1.040 | consistent with linear cost (bootstrap CI: consistent with linear cost; t CI: consistent with linear cost) | 0.413 to 1.170 |  |
| PyRadiomics | cubic 2 mm | joint: log N_g | 24 (excluded 0) | 0.984 | 0.054 to 2.134 | 0.252 to 1.716 | consistent with linear cost (bootstrap CI: consistent with linear cost; t CI: consistent with linear cost) | 0.089 to 2.054 | 0.961 |
| PyRadiomics | cubic 2 mm | joint: log N_r | 24 (excluded 0) | 0.212 | -0.539 to 0.870 | -0.286 to 0.711 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | -0.490 to 0.889 | 0.961 |
| MIRP | identity | on log N_g | 24 (excluded 0) | 0.913 | 0.752 to 1.028 | 0.789 to 1.037 | consistent with linear cost (bootstrap CI: consistent with linear cost; t CI: consistent with linear cost) | 0.777 to 1.026 |  |
| MIRP | identity | on log N_r | 24 (excluded 0) | 0.691 | 0.498 to 0.863 | 0.567 to 0.815 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | 0.535 to 0.881 |  |
| MIRP | identity | joint: log N_g | 24 (excluded 0) | 0.884 | 0.331 to 1.368 | 0.370 to 1.398 | consistent with linear cost (bootstrap CI: consistent with linear cost; t CI: consistent with linear cost) | 0.297 to 1.288 | 0.919 |
| MIRP | identity | joint: log N_r | 24 (excluded 0) | 0.023 | -0.420 to 0.433 | -0.377 to 0.424 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | -0.347 to 0.465 | 0.919 |
| MIRP | linear 1.5 mm | on log N_g | 24 (excluded 0) | 1.283 | 1.014 to 1.678 | 1.068 to 1.499 | departure above 1 (bootstrap CI: departure above 1; t CI: departure above 1) | 1.027 to 1.666 |  |
| MIRP | linear 1.5 mm | on log N_r | 24 (excluded 0) | 0.874 | 0.751 to 1.052 | 0.764 to 0.983 | departure below 1 (bootstrap CI: consistent with linear cost; t CI: departure below 1) | 0.756 to 1.044 |  |
| MIRP | linear 1.5 mm | joint: log N_g | 24 (excluded 0) | 0.408 | 0.072 to 1.057 | -0.025 to 0.841 | departure below 1 (bootstrap CI: consistent with linear cost; t CI: departure below 1) | 0.037 to 0.955 | 0.957 |
| MIRP | linear 1.5 mm | joint: log N_r | 24 (excluded 0) | 0.622 | 0.252 to 0.799 | 0.335 to 0.908 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | 0.314 to 0.812 | 0.957 |
| MIRP | cubic 2 mm | on log N_g | 24 (excluded 0) | 1.199 | 0.988 to 1.392 | 1.058 to 1.341 | departure above 1 (bootstrap CI: consistent with linear cost; t CI: departure above 1) | 1.019 to 1.393 |  |
| MIRP | cubic 2 mm | on log N_r | 24 (excluded 0) | 0.790 | 0.608 to 0.923 | 0.701 to 0.880 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | 0.652 to 0.922 |  |
| MIRP | cubic 2 mm | joint: log N_g | 24 (excluded 0) | 0.596 | 0.318 to 1.014 | 0.310 to 0.881 | departure below 1 (bootstrap CI: consistent with linear cost; t CI: departure below 1) | 0.348 to 1.001 | 0.959 |
| MIRP | cubic 2 mm | joint: log N_r | 24 (excluded 0) | 0.424 | 0.145 to 0.601 | 0.236 to 0.612 | departure below 1 (bootstrap CI: departure below 1; t CI: departure below 1) | 0.161 to 0.599 | 0.959 |

OLS of log(source-median added seconds) on the log predictor(s) with a collection fixed effect; source bootstrap (all fitted sources resampled with replacement), B = 2,000, seed 20261202, percentile method; replicates with a rank-deficient design (for example no source of one collection) are counted and left out (0 over all models). Sources with a non-positive median added time are excluded and counted. A slope whose CI includes 1 is consistent with linear cost; a CI wholly above or below 1 is a departure. Both CIs are applied (the stricter reading): consistent with linear cost only if both include 1, a departure if either lies wholly above or below 1. The CI with sources resampled within collection (same seed) is descriptive and enters no interpretation.

Footnote: Revision-stage, post hoc relative to the original frozen evaluation (designed after peer review and after the frozen results were known; prespecified in the revision protocol, SHA-256 e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be, before its own execution; author-run).
Sensitivity analysis (Section 9.1): no pair was flagged power_compromised; it equals the primary analysis.

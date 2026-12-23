# Deviations from protocol `radaccord-ties-2026-12`

Each entry gives the date (UTC), the section concerned, what was done instead, why, and which results it touches.

None recorded.

## Notes that are not deviations

- After all runs had finished, the user guide `tools/README.md` was corrected and completed (grid of each program, conversion to 32-bit floating-point numbers, fixed bin width, resampling in plane, row order). It holds no code and served no run. `freeze.json` lists it, so its frozen version is kept next to this file as `tools_README_frozen.md`. Every other file named in `freeze.json` is unchanged.
- The following programs were written after the freeze: `recompute.py` and `recompute_survey.py`, the second analysis announced in Section 5 of the protocol; `example_slice.py`, which selects the slice shown in the article by a stated rule; and `check_bin_width.py`, `check_grids.py`, `check_false_alarms.py` and `check_injected_faults.py`, four checks outside the protocol that support the practical advice, explain RadAccord's false alarms and inject faults at the prime targets. They test no prediction.

# Deviations from protocol `radaccord-revision-2026-12`

This file is the deviation record required by Section 0.4 of `REVISION_PROTOCOL.md`. It follows the convention of the frozen protocol (`protocol/prospective_native_validation.md`, "Public evidence and deviations"). It is empty at freeze (Section 14), and its SHA-256 at freeze is bound in `revision_freeze.json`.

## Recording convention

- Every departure from `REVISION_PROTOCOL.md` or its machine-readable twin `revision_protocol.json` is recorded here as a new entry. Entries are appended in chronological order and are never edited or removed; a correction is itself a new entry.
- Changes made after the freeze but before any execution are versioned amendments with new hashes. Changes made after execution has begun are deviations (Section 14). Changing analysis code after any outcome of that experiment has been seen is a deviation (Section 1.4). A disagreement between the two protocol files is resolved by the stricter reading and is recorded as a deviation.
- Each entry records:
  - the UTC time;
  - whether any outcome of the affected arm had been seen;
  - the reason;
  - the old and new SHA-256 of any changed file;
  - the results affected.

## Entry format

```
### D<n>: <short title>
- UTC time: <YYYY-MM-DDThh:mm:ssZ>
- Outcome of the affected arm seen before the change: <yes or no; if yes, which outcomes>
- Reason: <reason>
- Changed files: <path>: old SHA-256 <...>, new SHA-256 <...> (or "none")
- Results affected: <experiments, arms, tables or figures affected> (or "none")
```

## Recorded deviations

No deviations recorded.

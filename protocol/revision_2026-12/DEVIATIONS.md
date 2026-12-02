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

### D1: E0 read the crops through the frozen private manifest
- UTC time: 2026-12-02T18:35:52Z
- Outcome of the affected arm seen before the change: yes. E0 had been executed (2026-12-01) and had passed 144/144 before the freeze; this entry corrects a description, not a procedure.
- Reason: Section 5 ("Inputs") says that E0 reads the 48 crops through a new private manifest `REVPRIV/E0/cropped_inputs.json`. E0 in fact passed the frozen private manifest `PRIV/cropped_inputs.json` to the frozen harness unchanged and read only. The harness verified its SHA-256 (`da434163…`, bound in both frozen operational freezes) before any work, and every crop it lists still has its frozen SHA-256 (48/48, Section 2). No new manifest was needed because no path had changed. The frozen manifest was not edited, as Section 5 requires. E0b uses the same frozen manifest in the same way.
- Changed files: none
- Results affected: none. The E0 inputs are the 48 frozen crops either way.

### D2: Power state recorded for every worker
- UTC time: 2026-12-02T18:35:52Z
- Outcome of the affected arm seen before the change: no. No experiment of the protocol other than E0 had been executed.
- Reason: Section 1.5 item 7 requires every worker record to hold the UTC start and end time, the AC-line state, the battery percentage and the active power scheme. Section 1.4 item 4 lists "power-state and background-load recording, and refusal to launch on battery" among the harness changes for E4 only. The revision harness follows Section 1.5 item 7: it records the power state before and after every worker in every experiment, in the field `revision_worker_window`. Background-load recording and refusal on battery stay E4-only.
- Changed files: none
- Results affected: none. The fields are descriptive, are excluded from every reproduction comparison and change no measurement.

"""Recomputes the results of experiments A, B and C from the public records, without code of the first analysis program.

Usage: python recompute.py <folder with the *.csv.gz records> <folder with the earlier results> <output.json>

Readings of definitions that the protocol leaves open:
- A patient, zone or source counts as changed after one changed mask, and as unchanged only if every planned comparison was made.
  All others are in neither group.
- Features are left out per zone, target and input (A, MIRP) or per single change, target, divisor, modality and set of sources (B).
  The ICC uses the features that remain.
- A mask changed "at a tie" if at least one changed voxel lies at an exact tie (changed_voxels > changed_at_near_ties_only).
- In B, voxels_changed adds up all nine changes. A source belongs to "mask changed" if any of the nine changed its mask.
- An axis of a MIRP grid is listed if the row of either file lists it.
- sources_unresolved_before_now_all_satisfied: every pair of the source that was unresolved before is satisfied with planned settings.
- In C, "within a program" refers to ties, and the masks checked are inputs x targets x implementations.
- A job is completed if one of its attempts ended with exit code 0 and without a failure. Attempts after the first are second attempts.
- P4 covers the three file formats of A and the nine changes of B.
- Counts by state hold the states that occur. They are null where no state was recorded.
"""
import csv
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

PRIME = {1.0: 0.997, 1.5: 1.499, 2.0: 1.999}
TARGETS = [*PRIME, *PRIME.values()]
FORMATS = ["NIfTI", "NRRD", "MetaImage"]
ZONES = [1, 2, 3, 4]
THRESHOLD = 0.10
TABLES = ["attempts", "libraries", "prostate_mirp", "prostate_pyradiomics", "scans", "sources_mirp", "sources_pyradiomics"]
TEXT = {"name", "input", "state", "listed_axes", "stage", "job", "failure"}
PYRADIOMICS = ("shape_", "firstorder_", "glcm_", "glrlm_", "glszm_", "gldm_", "ngtdm_")
MIRP = ("morph_", "loc_", "stat_", "ivh_", "ih_", "cm_", "rlm_", "szm_", "dzm_", "ngt_", "ngl_")
RANDOM = {"morph_moran_i", "morph_geary_c"}
# Planned numbers. B: 20 heart sources with six combinations of target and divisor (four of them prime), 63 lung sources with four (two).
PATIENTS = 95
RUNS_B, PRIME_RUNS_B = 20 * 6 + 63 * 4, 20 * 4 + 63 * 2
MASKS = {"A": PATIENTS * 6 * 4 * 5, "B": RUNS_B * 10, "C": (PATIENTS + 59) * 8 * 11}

pd.set_option("future.infer_string", False)  # duckdb cannot read the string type of pandas 3
db = duckdb.connect()


# ---------------------------------------------------------------- reading and queries

def load(folder, table):
    """Creates a table from a CSV file. All columns are read as text; those not listed in TEXT become numbers."""
    path = (folder / f"{table}.csv.gz").as_posix().replace("'", "''")
    source = f"read_csv('{path}', header = true, all_varchar = true, delim = ',', quote = '\"', escape = '\"')"
    names = [row[0] for row in db.execute(f"DESCRIBE SELECT * FROM {source}").fetchall()]
    columns = [f'nullif("{name}", \'\') AS "{name}"' if name in TEXT else f'TRY_CAST("{name}" AS DOUBLE) AS "{name}"' for name in names]
    db.execute(f"CREATE TABLE {table} AS SELECT {', '.join(columns)} FROM {source}")


def states_before(folder):
    """States of RadAccord at 1.5 mm (linear) and 2 mm (cubic) from the earlier records, one row per source, target and engine."""
    found = []
    for engine in ("pyradiomics", "mirp"):
        text = (folder / "prospective_coverage" / engine / "cases.jsonl").read_text(encoding="utf-8-sig")
        for case in (json.loads(line) for line in text.split("\n") if line.strip()):
            if case.get("source_kind") == "image" and not case["workflow"].startswith("identity"):
                found.append(("primary", engine, case["input_id"], case["workflow"], case["report"]["status"]))
    with open(folder / "revision_2026_12" / "E2_analysis" / "E2_slots.csv", encoding="utf-8-sig", newline="") as lines:
        for slot in csv.DictReader(line for line in lines if not line.startswith("#")):
            if slot["arm"] == "E2d" and slot["final_state"] == "completed" and not slot["workflow"].startswith("identity"):
                found.append(("remaining", slot["engine"], slot["source_id"], slot["workflow"], slot["pair_state"]))
    states = pd.DataFrame(found, columns=["sources", "engine", "name", "workflow", "state"])
    states["target"] = np.where(states["workflow"].str.startswith("linear"), 1.5, 2.0)
    states["prime"] = states["target"].map(PRIME)
    return states


def query(sql, *values):
    return db.execute(sql, list(values)).fetchall()


def record(sql, *values):
    """First row of a query as a dictionary."""
    cursor = db.execute(sql, list(values))
    names = [item[0] for item in cursor.description]
    return dict(zip(names, cursor.fetchone()))


def column(sql, *values):
    """First column of a query without missing values."""
    return [row[0] for row in query(sql, *values) if row[0] is not None]


def tally(expression, source, *values):
    """Number of rows per value of an expression, or None if it is missing everywhere."""
    return dict(query(f"""SELECT item, count(*) FROM (SELECT {expression} AS item {source})
                          WHERE item IS NOT NULL GROUP BY item ORDER BY item""", *values)) or None


# ---------------------------------------------------------------- statistics

def dist(values):
    values = np.asarray(values, dtype=float)
    if not values.size:
        return None
    q1, median, q3 = np.percentile(values, [25, 50, 75])
    return {"n": values.size, "median": median, "q1": q1, "q3": q3, "min": values.min(), "max": values.max()}


def clopper_pearson(count, total=PATIENTS):
    low = stats.beta.ppf(0.025, count, total - count + 1) if count > 0 else 0.0
    high = stats.beta.ppf(0.975, count + 1, total - count) if count < total else 1.0
    return [100 * low, 100 * high]


def iqr(values):
    q1, q3 = np.nanpercentile(values, [25, 75], axis=0)
    return q3 - q1


def change(old, new, spread):
    """Size of every change in IQR (units x features kept) and the mask of the features kept."""
    kept = np.isfinite(old).all(axis=0) & np.isfinite(new).all(axis=0) & (spread > 0)
    return np.abs(new[:, kept] - old[:, kept]) / spread[kept], kept


def feature_changes(rows, features, unit, group, split, reference="reference"):
    """Compares every copy with its reference. The IQR is taken within a group; the features left out are chosen within group and split.

    Returns one row per unit and input with the number of changed features and the largest change, and the compared values per group and split.
    """
    rows = rows.reset_index(drop=True)
    values = rows[features].to_numpy(dtype=float)
    keys = rows.drop(columns=features).assign(position=np.arange(len(rows)))
    references = keys[keys["input"] == reference]
    pairs = keys[keys["input"] != reference].merge(references[[*unit, "position"]], on=unit, suffixes=("", "_reference"))
    spread = {key: iqr(values[block["position"].to_numpy()]) for key, block in references.groupby(group)}
    parts, compared = [], {}
    for key, block in pairs.groupby(group + split):
        old, new = values[block["position_reference"].to_numpy()], values[block["position"].to_numpy()]
        if "equal_features" in block.columns:  # the values are left empty where all of them equal the reference
            new = np.where((block["equal_features"] == len(features)).to_numpy()[:, None], old, new)
        size, kept = change(old, new, spread[key[:len(group)]])
        parts.append(block[[*unit, "input"]].assign(changed_features=(size >= THRESHOLD).sum(axis=1),
                                                    largest_change=size.max(axis=1, initial=0.0)))
        compared[key] = old[:, kept], new[:, kept]
    return pd.concat(parts, ignore_index=True), compared


def icc_counts(first, second):
    """Numbers of features with a low ICC(2,1), absolute agreement, between two files; the arrays are patients x features.

    Mean squares for two files follow from the differences and means of each patient. The lower limit is that of McGraw and Wong;
    its factors a and b are both multiplied by n(1 - ICC), which cancels in the degrees of freedom.
    """
    n, k = len(first), 2
    if n < 2:
        return None
    with np.errstate(all="ignore"):
        difference = second - first
        patients = k * ((first + second) / 2).var(axis=0, ddof=1)
        files = n * difference.mean(axis=0) ** 2 / 2
        error = difference.var(axis=0, ddof=1) / 2
        value = (patients - error) / (patients + (k - 1) * error + k * (files - error) / n)
        a, b = k * value * files, (n * (1 + (k - 1) * value) - k * value) * error
        freedom = (a + b) ** 2 / (a ** 2 / (k - 1) + b ** 2 / ((n - 1) * (k - 1)))
        f = stats.f.ppf(0.975, n - 1, freedom)
        lower = n * (patients - f * error) / (f * (k * files + (k * n - k - n) * error) + n * patients)
    same = (first == second).all(axis=0)
    value, lower = np.where(same, 1.0, value), np.where(same, 1.0, lower)
    return {"value_below_0.90": (value < 0.90).sum(), "lower_bound_below_0.90": (lower < 0.90).sum(), "value_below_0.75": (value < 0.75).sum()}


# ---------------------------------------------------------------- experiment A, PyRadiomics

def analyze_a():
    rows = db.execute("SELECT * FROM prostate_pyradiomics WHERE equal_features IS NOT NULL").df()
    features = [name for name in rows.columns if name.startswith(PYRADIOMICS)]
    changes, compared = feature_changes(rows, features, ["name", "target", "roi"], ["target", "roi"], ["input"])
    db.register("features_a", changes)
    db.execute("""
        CREATE TABLE copies_a AS
        SELECT c.name, c.target, c.roi, c.input, c.state, c.changed_voxels, c.changed_at_near_ties_only AS near_ties_only, c.undecided_voxels,
               r.state AS reference_state, r.voxels AS reference_voxels, r.undecided_voxels AS reference_undecided,
               f.changed_features, f.largest_change
        FROM prostate_pyradiomics c
        LEFT JOIN prostate_pyradiomics r ON r.input = 'reference' AND r.name = c.name AND r.target = c.target AND r.roi = c.roi
        LEFT JOIN features_a f ON f.input = c.input AND f.name = c.name AND f.target = c.target AND f.roi = c.roi
        WHERE c.input IN ('NIfTI', 'NRRD', 'MetaImage', 'reversed rows')""")
    db.execute("""
        CREATE TABLE zones_a AS
        SELECT name, target, roi, any_value(reference_state) AS state, count(changed_voxels) AS compared,
               coalesce(bool_or(changed_voxels > 0), false) AS changed,
               coalesce(bool_or(changed_voxels > near_ties_only), false) AS at_a_tie
        FROM copies_a WHERE input <> 'reversed rows' GROUP BY name, target, roi""")
    result = {}
    for target in TARGETS:
        result[str(target)] = {kind: file_format(target, kind, compared) for kind in FORMATS} | states_and_ties(target)
    return result, usual_to_prime(rows, features)


def file_format(target, kind, compared):
    """Masks and features of one file format against the DICOM files."""
    here = "FROM copies_a WHERE target = $1 AND input = $2"
    result = record(f"""
        SELECT count(*) FILTER (WHERE changed > 0) AS patients_changed,
               count(*) FILTER (WHERE changed = 0 AND compared = 4) AS patients_complete_and_unchanged
        FROM (SELECT name, count(*) FILTER (WHERE changed_voxels > 0) AS changed, count(changed_voxels) AS compared
              {here} GROUP BY name)""", target, kind)
    result["ci95_percent"] = clopper_pearson(result["patients_changed"])
    result |= record(f"""
        SELECT count(*) FILTER (WHERE changed_voxels > 0) AS zones_changed, count(changed_voxels) AS zones_compared,
               sum(changed_voxels) AS voxels_changed, sum(near_ties_only) AS voxels_changed_at_near_ties_only {here}""", target, kind)
    result["changed_percent_of_roi"] = dist(column(f"SELECT 100 * changed_voxels / reference_voxels {here}", target, kind))
    result["features_mask_changed"] = dist(column(f"SELECT changed_features {here} AND changed_voxels > 0", target, kind))
    result["features_mask_unchanged"] = dist(column(f"SELECT changed_features {here} AND changed_voxels = 0", target, kind))
    result |= record(f"SELECT max(largest_change) AS largest_change_mask_unchanged {here} AND changed_voxels = 0", target, kind)
    result["icc"] = {str(zone): icc_counts(*compared[target, zone, kind]) if (target, zone, kind) in compared else None for zone in ZONES}
    return result


def states_and_ties(target):
    """Reversed rows, states of RadAccord, ties and violations at one target."""
    zones = db.execute("""
        SELECT c.changed_features, coalesce(greatest(c.undecided_voxels, c.reference_undecided), 0) > 0 AS tied,
               s.size_y * s.spacing_y / c.target AS planes
        FROM copies_a c JOIN scans s ON s.name = c.name
        WHERE c.target = $1 AND c.input = 'reversed rows' AND c.changed_features IS NOT NULL""", [target]).df()
    count, tied = zones["changed_features"], zones["tied"].astype(bool)
    whole = (zones["planes"] - zones["planes"].round()).abs() <= 1e-4
    raw = "FROM prostate_pyradiomics WHERE target = $1 AND input = $2"
    result = {
        "reversed rows": {
            "all": dist(count), "ties": dist(count[tied]), "no tie, field of view a multiple of the target": dist(count[~tied & whole]),
            "no tie, other field of view": dist(count[~tied & ~whole])},
        "states": {kind: tally("state", raw, target, kind) for kind in ("reference", "NIfTI", "planned settings")},
        "reference_states_by_change": tally("state || CASE WHEN changed THEN '|changed' ELSE '|unchanged' END",
                                            "FROM zones_a WHERE target = $1 AND (changed OR compared = 3)", target)}
    result |= record("""
        SELECT count(*) FILTER (WHERE state = 'satisfied' AND at_a_tie) AS satisfied_and_changed_at_a_tie,
               count(*) FILTER (WHERE state = 'satisfied' AND changed AND NOT at_a_tie) AS satisfied_and_changed_at_near_ties_only
        FROM zones_a WHERE target = $1""", target)
    result |= record(f"""
        SELECT count(*) FILTER (WHERE undecided_voxels_exact > 0) AS zones_with_ties,
               count(DISTINCT name) FILTER (WHERE undecided_voxels_exact > 0) AS patients_with_ties,
               count(*) FILTER (WHERE undecided_voxels > 0) AS zones_with_ties_or_near_ties,
               count(DISTINCT name) FILTER (WHERE undecided_voxels > 0) AS patients_with_ties_or_near_ties {raw}""", target, "reference")
    return result | record("""
        SELECT count(*) AS "NIfTI_violated",
               count(*) FILTER (WHERE changed_voxels = 0 AND changed_features = 0) AS "NIfTI_violated_with_same_mask_and_no_changed_feature"
        FROM copies_a WHERE target = $1 AND input = 'NIfTI' AND state = 'violated'""", target)


def usual_to_prime(rows, features):
    """Changed features per zone between the reference inputs at a usual and at its prime target, in IQR of the usual target."""
    result = {}
    for usual, prime in PRIME.items():
        counts = []
        for zone in ZONES:
            here = rows[(rows["input"] == "reference") & (rows["roi"] == zone)].set_index("name")
            old, new = here.loc[here["target"] == usual, features], here.loc[here["target"] == prime, features]
            shared = old.index.intersection(new.index)
            if len(shared):
                size, _ = change(old.loc[shared].to_numpy(dtype=float), new.loc[shared].to_numpy(dtype=float), iqr(old.to_numpy(dtype=float)))
                counts.extend((size >= THRESHOLD).sum(axis=1))
        result[f"{usual} to {prime}"] = dist(counts)
    return result


# ---------------------------------------------------------------- experiment A, MIRP

def analyze_mirp():
    rows = db.execute("SELECT * FROM prostate_mirp").df()
    features = [name for name in rows.columns if name.startswith(MIRP) and name not in RANDOM]
    rows = rows[rows[features].notna().any(axis=1)]
    changes, _ = feature_changes(rows, features, ["name", "target", "zone"], ["target", "zone"], ["input"], reference="NIfTI")
    db.register("features_m", changes)
    db.execute("""
        CREATE TABLE files_m AS
        SELECT name, target, input, max(planes_z) AS z, max(planes_y) AS y, max(planes_x) AS x, max(listed_axes) AS listed,
               max(displacement_mm) AS displacement_mm
        FROM prostate_mirp GROUP BY name, target, input""")
    db.execute("""
        CREATE TABLE masks_m AS
        SELECT name, target, sum(voxels) AS changed_voxels
        FROM (SELECT name, target, "zone", max(changed_voxels) AS voxels FROM prostate_mirp GROUP BY name, target, "zone")
        GROUP BY name, target""")
    db.execute("""
        CREATE TABLE grids AS
        SELECT n.name, n.target, n.z <> r.z AS dz, n.y <> r.y AS dy, n.x <> r.x AS dx,
               (n.z <> r.z OR n.y <> r.y OR n.x <> r.x) AS different, concat(n.listed, r.listed) AS listed,
               coalesce(n.displacement_mm, r.displacement_mm) AS displacement_mm, m.changed_voxels
        FROM files_m n
        JOIN files_m r ON r.name = n.name AND r.target = n.target AND r.input = 'NRRD'
        LEFT JOIN masks_m m ON m.name = n.name AND m.target = n.target
        WHERE n.input = 'NIfTI' AND (n.z + n.y + n.x + r.z + r.y + r.x) IS NOT NULL""")
    return {str(target): mirp_target(target) for target in TARGETS}


def mirp_target(target):
    result = record("""
        SELECT count(*) AS patients, count(*) FILTER (WHERE different) AS patients_with_different_grids,
               sum(CAST(dz AS INTEGER) + CAST(dy AS INTEGER) + CAST(dx AS INTEGER)) AS axes_that_differ,
               sum(CAST(contains(listed, 'z') AS INTEGER) + CAST(contains(listed, 'y') AS INTEGER) + CAST(contains(listed, 'x') AS INTEGER))
                   AS axes_listed,
               sum(CAST(dz AND NOT contains(listed, 'z') AS INTEGER) + CAST(dy AND NOT contains(listed, 'y') AS INTEGER)
                   + CAST(dx AND NOT contains(listed, 'x') AS INTEGER)) AS axes_that_differ_but_were_not_listed,
               median(displacement_mm) FILTER (WHERE different) AS median_displacement_mm_different_grids,
               count(*) FILTER (WHERE NOT different AND changed_voxels > 0) AS patients_same_grid_but_another_mask,
               coalesce(sum(changed_voxels) FILTER (WHERE NOT different), 0) AS voxels_same_grid_but_another_mask
        FROM grids WHERE target = $1""", target)
    counts = "SELECT f.changed_features FROM features_m f JOIN grids g ON g.name = f.name AND g.target = f.target WHERE f.target = $1"
    result["features_different_grids"] = dist(column(f"{counts} AND g.different", target))
    result["features_same_grid"] = dist(column(f"{counts} AND NOT g.different", target))
    result["states"] = {kind: tally("state", "FROM prostate_mirp WHERE target = $1 AND input = $2", target, kind) for kind in ("NIfTI", "NRRD")}
    checks = record("""
        SELECT count(audited_as_in_the_file) AS made, count(DISTINCT name) FILTER (WHERE audited_as_in_the_file = 0) AS elsewhere
        FROM prostate_mirp WHERE target = $1""", target)
    both = query("""
        SELECT p.name FROM prostate_mirp p JOIN grids g ON g.name = p.name AND g.target = p.target
        WHERE p.target = $1 AND g.different AND p.state = 'satisfied' AND p.audited_as_in_the_file = 1
        GROUP BY p.name HAVING count(DISTINCT p.input) = 2""", target)
    result["patients_checked_on_another_grid_or_mask"] = checks["elsewhere"] if checks["made"] else None
    result["patients_satisfied_for_both_files_although_the_grids_differ"] = len(both) if checks["made"] else None
    return result


# ---------------------------------------------------------------- experiment B and planned settings

def analyze_b():
    db.execute("""
        CREATE TABLE inputs_b AS
        SELECT *, CASE WHEN name IN (SELECT o.name FROM old_states o WHERE o.sources = 'primary') THEN 'primary' ELSE 'remaining' END AS sources,
               CASE WHEN contains(name, 'Heart') THEN 'Heart MRI' ELSE 'Lung CT' END AS modality,
               CASE WHEN input LIKE '%NIfTI' THEN 'NIfTI' WHEN input LIKE 'padding%' THEN 'padding'
                    WHEN input LIKE 'orientation%' THEN 'orientation' ELSE input END AS kind
        FROM sources_pyradiomics WHERE name IS NOT NULL AND target IS NOT NULL AND divided_by IS NOT NULL""")
    rows = db.execute("SELECT * FROM inputs_b WHERE equal_features IS NOT NULL").df()
    features = [name for name in rows.columns if name.startswith(PYRADIOMICS)]
    changes, _ = feature_changes(rows, features, ["name", "target", "divided_by"], ["modality", "target", "divided_by"], ["sources", "input"])
    db.register("features_b", changes)
    db.execute("""
        CREATE TABLE sources_b AS
        SELECT b.sources, b.modality, b.target, b.divided_by, b.name,
               any_value(b.state) FILTER (WHERE b.kind = 'reference') AS state,
               count(b.voxels) FILTER (WHERE b.kind = 'reference') AS reference_masks,
               count(b.changed_voxels) AS compared,
               coalesce(bool_or(b.changed_voxels > 0), false) AS changed,
               coalesce(bool_or(b.changed_voxels > 0) FILTER (WHERE b.kind = 'padding'), false) AS by_padding,
               coalesce(bool_or(b.changed_voxels > 0) FILTER (WHERE b.kind = 'orientation'), false) AS by_orientation,
               coalesce(bool_or(b.changed_voxels > 0) FILTER (WHERE b.kind = 'NIfTI'), false) AS by_nifti,
               coalesce(bool_or(b.changed_voxels > b.changed_at_near_ties_only), false) AS at_a_tie,
               sum(b.changed_voxels) AS voxels_changed, max(f.changed_features) AS changed_features
        FROM inputs_b b
        LEFT JOIN features_b f ON f.name = b.name AND f.target = b.target AND f.divided_by = b.divided_by AND f.input = b.input
        GROUP BY b.sources, b.modality, b.target, b.divided_by, b.name""")
    result = {}
    here = "FROM sources_b WHERE sources = $1 AND modality = $2 AND target = $3 AND divided_by = $4"
    for key in query("SELECT DISTINCT sources, modality, target, divided_by FROM sources_b ORDER BY 1, 2, 3, 4"):
        part = record(f"""
            SELECT count(*) FILTER (WHERE reference_masks > 0) AS sources, count(*) FILTER (WHERE changed) AS sources_changed,
                   count(*) FILTER (WHERE by_padding) AS changed_by_padding, count(*) FILTER (WHERE by_orientation) AS changed_by_orientation,
                   count(*) FILTER (WHERE by_nifti) AS "changed_by_NIfTI", sum(voxels_changed) AS voxels_changed {here}""", *key)
        part["states"] = tally("state", here, *key)
        part["features_mask_changed"] = dist(column(f"SELECT changed_features {here} AND changed", *key))
        part["features_mask_unchanged"] = dist(column(f"SELECT changed_features {here} AND NOT changed AND compared = 9", *key))
        result[f"{key[0]}|{key[1]}|{key[2]}|{int(key[3])}"] = part
    return result


def analyze_planned():
    """States of the pairs (source x target x engine) before, at the prime target alone and with planned settings."""
    db.execute("""
        CREATE TABLE prime_states AS
        SELECT 'pyradiomics' AS engine, name, target, divided_by, state FROM sources_pyradiomics WHERE input = 'reference'
        UNION ALL
        SELECT 'mirp' AS engine, name, target, divided_by, state FROM sources_mirp""")
    db.execute("""
        CREATE TABLE pairs AS
        SELECT o.sources, o.engine, o.name, o.target, o.state AS old_state, o.state IN ('indeterminate', 'unavailable') AS unresolved,
               a.state AS alone, p.state AS planned
        FROM old_states o
        LEFT JOIN prime_states a ON a.engine = o.engine AND a.name = o.name AND a.target = o.prime AND a.divided_by = 1
        LEFT JOIN prime_states p ON p.engine = o.engine AND p.name = o.name AND p.target = o.prime
                                AND p.divided_by = CASE WHEN contains(o.name, 'Heart') THEN 4 ELSE 1 END""")
    result = {}
    for sources in ("primary", "remaining"):
        part = record("SELECT count(*) AS pairs, count(*) FILTER (WHERE unresolved) AS unresolved_before FROM pairs WHERE sources = $1", sources)
        for key, state in (("states_before", "old_state"), ("states_prime_target_alone", "alone"), ("states_planned_settings", "planned")):
            part[key] = tally(state, "FROM pairs WHERE sources = $1", sources)
        part |= record("""
            SELECT count(*) FILTER (WHERE planned = 'satisfied') AS unresolved_before_now_satisfied
            FROM pairs WHERE sources = $1 AND unresolved""", sources)
        part |= record("""
            SELECT count(*) AS sources_unresolved_before, count(*) FILTER (WHERE solved) AS sources_unresolved_before_now_all_satisfied
            FROM (SELECT name, bool_and(coalesce(planned = 'satisfied', false)) AS solved
                  FROM pairs WHERE sources = $1 AND unresolved GROUP BY name)""", sources)
        result[sources] = part
    return result


# ---------------------------------------------------------------- experiment C, admissible labels, attempts

def analyze_c():
    names = ["inputs", "inputs_that_differ_at_ties", "voxels_that_differ_at_ties", "inputs_that_differ_within_a_program",
             "inputs_that_differ_at_the_border", "voxels_that_differ_at_the_border", "most_different_results"]
    found = query("""
        SELECT CASE WHEN name LIKE 'Prostate%' THEN 'prostate label maps' ELSE 'heart and lung masks' END, target, count(different_results),
               count(*) FILTER (WHERE differ_at_ties > 0), sum(differ_at_ties), count(*) FILTER (WHERE differ_at_ties_within_a_program > 0),
               count(*) FILTER (WHERE differ_at_the_border > 0), sum(differ_at_the_border), max(different_results)
        FROM libraries WHERE name IS NOT NULL AND target IS NOT NULL GROUP BY 1, 2 ORDER BY 1, 2""")
    return {f"{part}|{target}": dict(zip(names, numbers)) for part, target, *numbers in found}


def admissible():
    """Voxels with a label that is not admissible and the number of masks checked, per experiment."""
    a, b = (query(f"SELECT sum(inadmissible_voxels), count(inadmissible_voxels) FROM {table}")[0]
            for table in ("prostate_pyradiomics", "sources_pyradiomics"))
    c = query("SELECT sum(inadmissible_elsewhere), sum(implementations) FROM libraries WHERE inadmissible_elsewhere IS NOT NULL")[0]
    return ({"A": a[0], "B": b[0], "C": c[0]}, {"A": a[1], "B": b[1], "C": c[1]})


def attempts():
    found = query("""
        SELECT stage, count(DISTINCT job), count(DISTINCT job) FILTER (WHERE exit_code = 0 AND failure IS NULL),
               count(*) FILTER (WHERE attempt > 1)
        FROM attempts GROUP BY stage ORDER BY stage""")
    return {stage: {"jobs": jobs, "completed": completed, "not_completed": jobs - completed, "second_attempts": repeats}
            for stage, jobs, completed, repeats in found}


# ---------------------------------------------------------------- predictions

def verdict(refuted, holds):
    """False if refuted, True if it holds, None (open) if nothing refutes it but comparisons that could are missing."""
    return False if refuted else True if holds else None


def predictions(a, mirp, wrong_voxels, masks_checked):
    result = {"P1": verdict(any((wrong_voxels[key] or 0) > 0 for key in MASKS), all((masks_checked[key] or 0) >= MASKS[key] for key in MASKS))}

    prime = "target NOT IN (1.0, 1.5, 2.0)"
    changed_a, compared_a = query(f"""SELECT count(*) FILTER (WHERE changed_voxels > 0), count(changed_voxels) FROM copies_a
                                      WHERE input <> 'reversed rows' AND {prime}""")[0]
    changed_b, compared_b = query(f"SELECT count(*) FILTER (WHERE changed), coalesce(sum(compared), 0) FROM sources_b WHERE {prime}")[0]
    result["P2"] = verdict(changed_a + changed_b > 0, compared_a >= PATIENTS * 3 * 4 * 3 and compared_b >= PRIME_RUNS_B * 9)

    nifti = a["1.0"]["NIfTI"]
    result["P3"] = verdict(PATIENTS - nifti["patients_complete_and_unchanged"] <= 47, nifti["patients_changed"] >= 48)

    # A reference input can no longer refute P4 if its state is another one or if all of its comparisons are made and none changed at a tie.
    satisfied, decided = [], []
    for table, comparisons in (("zones_a", 3), ("sources_b", 9)):
        counts = query(f"""SELECT count(*) FILTER (WHERE state = 'satisfied' AND at_a_tie),
                                  count(*) FILTER (WHERE state <> 'satisfied' OR (compared = {comparisons} AND NOT at_a_tie)) FROM {table}""")[0]
        satisfied.append(counts[0])
        decided.append(counts[1])
    result["P4"] = verdict(sum(satisfied) > 0, decided[0] >= PATIENTS * 6 * 4 and decided[1] >= RUNS_B)

    pairs, changed, never = query("""
        SELECT count(*), count(*) FILTER (WHERE s.changed), count(*) FILTER (WHERE s.compared = 9 AND NOT s.changed)
        FROM old_states o LEFT JOIN sources_b s ON s.name = o.name AND s.target = o.target AND s.divided_by = 1
        WHERE o.sources = 'remaining' AND o.engine = 'pyradiomics' AND o.state = 'unavailable'""")[0]
    result["P5"] = verdict(never > 0, pairs == changed == 76)

    result["P6"] = verdict(sum(part["axes_that_differ_but_were_not_listed"] or 0 for part in mirp.values()) > 0,
                           sum(part["patients"] for part in mirp.values()) >= PATIENTS * 6)

    ran, unavailable, now_satisfied, not_satisfied = query("""
        SELECT count(alone), count(*) FILTER (WHERE alone = 'unavailable'), count(*) FILTER (WHERE unresolved AND planned = 'satisfied'),
               count(*) FILTER (WHERE unresolved AND planned <> 'satisfied')
        FROM pairs WHERE sources = 'remaining'""")[0]
    result["P7"] = verdict(unavailable > 0 or not_satisfied >= 10, ran >= 59 * 2 * 2 and now_satisfied >= 85)

    states = [a[str(target)]["states"]["planned settings"] or {} for target in PRIME.values()]
    result["P8"] = verdict(any(sum(part.values()) - part.get("satisfied", 0) >= 39 for part in states),
                           all(part.get("satisfied", 0) >= 342 for part in states))
    return result


# ---------------------------------------------------------------- output

def plain(value):
    """Values that JSON can hold: whole numbers become integers, numbers that are not finite become null."""
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float):
        return None if not np.isfinite(value) else int(value) if value.is_integer() else value
    return value


def main(records, earlier, output):
    for table in TABLES:
        load(records, table)
    db.register("old_states", states_before(earlier))
    a, targets = analyze_a()
    mirp, b, planned, c = analyze_mirp(), analyze_b(), analyze_planned(), analyze_c()
    wrong_voxels, masks_checked = admissible()
    result = {"A": a, "usual_to_prime": targets, "MIRP": mirp, "B": b, "planned": planned, "C": c, "inadmissible_voxels": wrong_voxels,
              "masks_checked": masks_checked, "attempts": attempts(), "predictions": predictions(a, mirp, wrong_voxels, masks_checked)}
    output.write_text(json.dumps(plain(result), indent=1, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:4]))

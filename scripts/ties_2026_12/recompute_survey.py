"""Recompute the archive survey (experiment D) from the index tables of the Imaging Data Commons.

Usage: python recompute_survey.py <folder with the parquet files> <output.json>

DuckDB joins, filters and aggregates the tables. Ties are decided in integers: if target / source spacing is p / q in lowest terms,
every plane center lies a whole number of 1 / (2 q) source voxels from the outer corner of the first voxel.

Where the definitions leave a choice, the program reads them as follows.
- A distance of exactly 1e-9 counts as within 1e-9; a distance of exactly 1e-4 does not count as within 1e-4.
- Slice spacing is rounded in decimal digits, a half to the even digit. A spacing that would become 0 counts as missing.
- NaN and infinity count as missing. A series without a stored obliquity counts as not oblique.
- A plane at an outer face is not tied, but it is one of the n planes and can lengthen a run of planes without a tie.
- The smallest SeriesInstanceUID is the first in text order among the included series of the same group, collection and patient.
- Means and medians are taken over the collections that have at least one series in the group.
- A series that a table lists more than once counts once.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

import duckdb
import pandas as pd

TABLES = ("idc_index", "volume_geometry_index", "ct_index", "mr_index", "pt_index", "seg_index", "rtstruct_index")
MODALITIES = ("CT", "MR", "PT")
TARGETS = ("1.0", "1.5", "2.0", "3.0", "0.997", "1.499", "1.999", "2.999")  # mm
REGION = 30  # mm
OUTCOMES = ("main", "main_long_axes", "any_plane", "exact_plane", "every_plane", "size", "size_exact", "center_plane", "first_plane")
STEPS = {  # conditions of inclusion; each step keeps those before it
    "series in the release": "true",
    "regularly spaced volume": "regularly_spaced_3d_volume",
    "at least 8 slices": "instanceCount >= 8",
    "spacings and sizes indexed": "isfinite(dx + dy + dz) AND dx > 0 AND dy > 0 AND dz > 5e-6 AND nx > 0 AND ny > 0",
}


def nearly(x, unit):
    """True if x / unit is less than 1e-4 away from an integer."""
    return min(x % unit, -x % unit) * 10**4 < unit


def exactly(x, unit):
    """True if x / unit is at most 1e-9 away from an integer."""
    return min(x % unit, -x % unit) * 10**9 <= unit


def tied_planes(centers, unit, voxels):
    """Numbers of the planes that are tied or nearly tied with an inner face (1 ... voxels - 1); plane m lies at centers[m] / unit."""
    return [m for m, x in enumerate(centers) if nearly(x, unit) and 0 < (2 * x + unit) // (2 * unit) < voxels]


def evaluate(axis):
    """Outcomes of one axis (spacing in mm, number of voxels), in the order of OUTCOMES, for every target."""
    spacing, voxels = axis
    rows = []
    for target in map(Fraction, TARGETS):
        p, q = (target / spacing).as_integer_ratio()
        planes, rest = divmod(voxels * q, p)  # the field of view is voxels q / p target voxels
        planes += rest * 10**9 > p  # rounded up unless within 1e-9 above an integer
        starts = (p, q, voxels * q - (planes - 1) * p)  # first center of each grid, in units of 1 / (2 q) source voxels
        corner, first, center = (range(start, start + 2 * p * planes, 2 * p) for start in starts)
        tied = tied_planes(corner, 2 * q, voxels)
        free = max(b - a - 1 for a, b in pairwise([-1, *tied, planes]))  # longest run of planes without a tie
        dense = bool(tied) and free < REGION // target
        rows.append((
            dense,
            dense and voxels * spacing >= REGION,
            bool(tied),
            any(exactly(corner[m], 2 * q) for m in tied),
            2 * len(tied) > planes,
            nearly(voxels * q, p),
            exactly(voxels * q, p),
            any(2 * m != planes - 1 for m in tied_planes(center, 2 * q, voxels)),
            bool(tied_planes(first, 2 * q, voxels)),
        ))
    return rows


def each(pattern):
    """Repeat a piece of SQL for every outcome; the question mark stands for its name."""
    return ", ".join(pattern.replace("?", name) for name in OUTCOMES)


def named(values):
    return dict(zip(OUTCOMES, values))


def select_series(con, folder):
    """Build the table of included series and return the number of series left after each step."""
    source = folder.as_posix().replace("'", "''")
    for name in TABLES:
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{source}/{name}.parquet')")
    matrix = " UNION ALL ".join(
        f"""SELECT '{m}' AS modality, SeriesInstanceUID, PixelSpacing_col_mm AS dx, PixelSpacing_row_mm AS dy, "Columns" AS nx, "Rows" AS ny
            FROM {m.lower()}_index""" for m in MODALITIES)
    con.execute(f"""
        CREATE TABLE candidate AS
        SELECT DISTINCT ON (i.SeriesInstanceUID)
               i.SeriesInstanceUID AS uid, i.Modality AS modality, i.collection_id, i.PatientID, i.instanceCount,
               g.regularly_spaced_3d_volume, g.obliquity_degrees, g.slice_spacing_mm AS dz, p.dx, p.dy, p.nx, p.ny
        FROM idc_index i
        LEFT JOIN volume_geometry_index g ON g.SeriesInstanceUID = i.SeriesInstanceUID
        LEFT JOIN ({matrix}) p ON p.SeriesInstanceUID = i.SeriesInstanceUID AND p.modality = i.Modality
        WHERE i.Modality IN {MODALITIES}""")
    flow, where = {}, "true"
    for step, condition in STEPS.items():
        where += f" AND {condition}"
        counts = dict(con.execute(f"SELECT modality, count(*) FROM candidate WHERE {where} GROUP BY modality").fetchall())
        flow[step] = {m: counts.get(m, 0) for m in MODALITIES}
    con.execute(f"CREATE TABLE series AS SELECT * FROM candidate WHERE {where}")
    return flow


def score_series(con):
    """Evaluate every distinct axis once; an outcome of a series is true if at least one of its three axes has it."""
    con.execute("""
        CREATE TABLE axes AS
        SELECT uid, false AS stack, dx AS spacing, nx AS voxels FROM series
        UNION ALL SELECT uid, false, dy, ny FROM series
        UNION ALL SELECT uid, true, dz, instanceCount FROM series""")
    stored = con.execute("SELECT DISTINCT stack, spacing, voxels FROM axes").fetchall()
    exact = [(round(Fraction(repr(s)), 5) if stack else Fraction(repr(s)), n) for stack, s, n in stored]
    number = {axis: k for k, axis in enumerate(dict.fromkeys(exact))}
    with ProcessPoolExecutor() as pool:
        results = list(pool.map(evaluate, number, chunksize=64))
    keys = [(*key, number[axis]) for key, axis in zip(stored, exact)]
    flags = [(k, t, *row) for k, rows in enumerate(results) for t, row in enumerate(rows)]
    con.register("axis_number", pd.DataFrame(keys, columns=["stack", "spacing", "voxels", "k"]))
    con.register("axis_outcome", pd.DataFrame(flags, columns=["k", "target", *OUTCOMES]))
    con.execute(f"""
        CREATE TABLE outcome AS
        SELECT uid, target, {each('bool_or(?) AS ?')}
        FROM axes JOIN axis_number USING (stack, spacing, voxels) JOIN axis_outcome USING (k)
        GROUP BY uid, target""")


def group_series(con):
    """List the series of every group and mark the one that stands for its patient."""
    con.execute("""
        CREATE TABLE member AS
        SELECT *, uid = min(uid) OVER (PARTITION BY grp, collection_id, PatientID) AS chosen
        FROM (SELECT modality AS grp, uid, collection_id, PatientID, obliquity_degrees FROM series
              UNION ALL
              SELECT modality || ' with a segmentation', uid, collection_id, PatientID, obliquity_degrees FROM series
              WHERE modality IN ('CT', 'MR') AND uid IN (SELECT segmented_SeriesInstanceUID FROM seg_index
                                                         UNION ALL SELECT referenced_SeriesInstanceUID FROM rtstruct_index)) AS listed""")


def summarize(con, where):
    """Per target and group: series, patients, collections, then mean and median over collections, percent and count of every outcome."""
    rows = con.execute(f"""
        WITH part AS (
            SELECT target, grp, collection_id, count(*) AS series, count(DISTINCT PatientID) AS patients, {each('sum(?::INT) AS n_?')}
            FROM member JOIN outcome USING (uid) WHERE {where} GROUP BY target, grp, collection_id)
        SELECT target, grp, sum(series)::BIGINT, sum(patients)::BIGINT, count(*),
               [{each('avg(100 * n_? / series)')}],
               [{each('median(100 * n_? / series)')}],
               [{each('100 * sum(n_?) / sum(series)')}],
               [{each('sum(n_?)::BIGINT')}]
        FROM part GROUP BY target, grp ORDER BY target, grp""").fetchall()
    return {(TARGETS[target], grp): values for target, grp, *values in rows}


def main(folder, output):
    con = duckdb.connect()
    flow = select_series(con, folder)
    score_series(con)
    group_series(con)
    oblique = dict(con.execute("""
        SELECT grp, 100 * count(*) FILTER (WHERE isfinite(obliquity_degrees) AND obliquity_degrees > 0.1) / count(*)
        FROM member GROUP BY grp ORDER BY grp""").fetchall())
    every, single = summarize(con, "true"), summarize(con, "chosen")
    targets = {target: {} for target in TARGETS}
    for (target, grp), (series, patients, collections, mean, median, percent, count) in every.items():
        _, _, _, single_mean, _, single_percent, _ = single[target, grp]
        targets[target][grp] = {
            "series": series,
            "patients": patients,
            "collections": collections,
            "mean_percent_over_collections": named(mean),
            "median_percent_over_collections": named(median),
            "percent_of_series": named(percent),
            "count": named(count),
            "one_series_per_patient": {"mean_percent_over_collections": named(single_mean), "percent": named(single_percent)},
        }
    result = {"flow": flow, "oblique_percent_of_series": oblique, "targets": targets}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))

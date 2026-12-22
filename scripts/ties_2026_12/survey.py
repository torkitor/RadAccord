"""In how many public series can rounding decide the result of a resampling to a common isotropic spacing?

    python survey.py <folder with the parquet files of idc-index-data 26.0.0> <output.json>

Reads only headers indexed by the Imaging Data Commons. Needs pandas, pyarrow and NumPy.
"""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import plan_spacing as ps  # noqa: E402

TARGETS = (1.0, 1.5, 2.0, 3.0, 0.997, 1.499, 1.999, 2.999)
MODALITIES = ('CT', 'MR', 'PT')
MINIMUM_SLICES = 8
REGION = 30  # mm, the size that separates a lung nodule from a mass
OUTCOMES = {  # the first is the main outcome
    'corner_tied_plane_in_every_30_mm': 'grid of PyRadiomics: every region that extends 30 mm along the axes, or over all planes of a thinner volume, contains a tied or nearly tied target plane',
    'corner_tied_plane_in_every_30_mm_of_long_axes': 'the same, but an axis shorter than 30 mm never counts',
    'corner_tied_plane': 'the same grid: at least one target plane is tied or nearly tied',
    'corner_exactly_tied_plane': 'the same without near-ties',
    'corner_every_plane_tied': 'the same grid: every plane of an axis is tied, except one on the outer face',
    'center_size_tie': 'grid with the center of the image in common (IBSI, MIRP): rounding can add a plane along an axis',
    'center_exact_size_tie': 'the same without near-ties',
    'center_tied_plane': 'the same grid: a plane other than the central one is tied or nearly tied',
    'first_tied_plane': 'grid with the center of the first voxel in common: at least one target plane is tied or nearly tied'}


def load(folder):
    """One row per eligible series, and the number of series left after each step."""
    folder = Path(folder)
    index = pd.read_parquet(folder / 'idc_index.parquet', columns=['SeriesInstanceUID', 'collection_id', 'PatientID', 'Modality', 'instanceCount'])
    detail = pd.concat([pd.read_parquet(folder / f'{m.lower()}_index.parquet', columns=['SeriesInstanceUID', 'PixelSpacing_row_mm', 'PixelSpacing_col_mm', 'Rows', 'Columns'])
                        for m in MODALITIES])
    geometry = pd.read_parquet(folder / 'volume_geometry_index.parquet', columns=['SeriesInstanceUID', 'regularly_spaced_3d_volume', 'slice_spacing_mm', 'obliquity_degrees'])
    segmented = set(pd.read_parquet(folder / 'seg_index.parquet', columns=['segmented_SeriesInstanceUID']).iloc[:, 0].dropna())
    segmented |= set(pd.read_parquet(folder / 'rtstruct_index.parquet', columns=['referenced_SeriesInstanceUID']).iloc[:, 0].dropna())
    index = index[index['Modality'].isin(MODALITIES)]
    return eligible(index.merge(detail, on='SeriesInstanceUID', how='left').merge(geometry, on='SeriesInstanceUID', how='left'), segmented)


def eligible(table, segmented):
    positive = (table[['PixelSpacing_row_mm', 'PixelSpacing_col_mm', 'slice_spacing_mm', 'Rows', 'Columns']] > 0).all(axis=1)
    steps = {'series in the release': pd.Series(True, table.index), 'regularly spaced volume': table['regularly_spaced_3d_volume'].eq(True),
             f'at least {MINIMUM_SLICES} slices': table['instanceCount'] >= MINIMUM_SLICES, 'spacings and sizes indexed': positive}
    flow, kept = {}, pd.Series(True, table.index)
    for name, step in steps.items():
        kept &= step
        flow[name] = {m: int((kept & (table['Modality'] == m)).sum()) for m in MODALITIES}
    table = table[kept].copy()
    # In-plane spacings are decimal header values; the slice spacing is a difference of positions and carries their
    # rounding, so it is read to 0.00001 mm.
    table['spacing'] = list(zip(table['PixelSpacing_col_mm'], table['PixelSpacing_row_mm'], table['slice_spacing_mm'].round(5)))
    table['size'] = list(zip(table['Columns'].astype(int), table['Rows'].astype(int), table['instanceCount'].astype(int)))
    table['segmented'] = table['SeriesInstanceUID'].isin(segmented)
    return table, flow


def outcomes(spacing, target, size):
    """The outcomes along one axis, in the order of OUTCOMES."""
    corner, center, first = (ps.face_distance(spacing, target, size, grid) for grid in ('corner', 'center', 'first'))
    planes, count = np.flatnonzero(corner < ps.CLEARANCE), size * spacing / target  # tied planes; exact number of target voxels
    gap = np.diff(np.r_[-1, planes, len(corner)]).max()  # a run of planes without a tie is one shorter
    near = center < ps.CLEARANCE
    if len(near) % 2:
        near[len(near) // 2] = False  # a target can always meet a source face in the center of the image
    main = len(planes) > 0 and gap <= REGION // target
    return (main, main and size * spacing >= REGION, len(planes) > 0, (corner <= ps.EXACT).any(),
            len(planes) > len(corner) / 2,  # ties recur every Q planes with Q odd, so that a half cannot occur
            ps.size_undecided(spacing, target, size), abs(count - round(count)) <= ps.EXACT, near.any(), (first < ps.CLEARANCE).any())


def classify(table, target):
    """Which series have ties at a target along any axis; every distinct axis is computed once."""
    cache = {}
    for spacing, size in zip(table['spacing'], table['size']):
        for axis in zip(spacing, size):
            if axis not in cache:
                cache[axis] = outcomes(axis[0], target, axis[1])
    found = np.array([[cache[axis] for axis in zip(spacing, size)] for spacing, size in zip(table['spacing'], table['size'])])
    return pd.DataFrame(found.any(axis=1), index=table.index, columns=list(OUTCOMES))


def summarize(table, found):
    """Percentages over collections with equal weight, over series, and with one series per patient."""
    joined = found.join(table[['collection_id', 'PatientID', 'SeriesInstanceUID']])
    single = joined.sort_values('SeriesInstanceUID').drop_duplicates(['collection_id', 'PatientID'])
    names = list(found)
    by_collection = joined.groupby('collection_id')[names].mean()
    return {'series': len(joined), 'patients': len(single), 'collections': len(by_collection),
            'mean_percent_over_collections': (100 * by_collection.mean()).to_dict(), 'median_percent_over_collections': (100 * by_collection.median()).to_dict(),
            'percent_of_series': (100 * joined[names].mean()).to_dict(), 'count': {k: int(v) for k, v in joined[names].sum().items()},
            'one_series_per_patient': {'percent': (100 * single[names].mean()).to_dict(),
                                       'mean_percent_over_collections': (100 * single.groupby('collection_id')[names].mean().mean()).to_dict()}}


def at_target(table, groups, target):
    found = classify(table, target)
    return {name: summarize(table[rows], found[rows]) for name, rows in groups.items()}


def main(folder, output):
    table, flow = load(folder)
    groups = {m: table['Modality'] == m for m in MODALITIES}
    groups.update({f'{m} with a segmentation': groups[m] & table['segmented'] for m in ('CT', 'MR')})
    report = {'source': 'Imaging Data Commons, idc-index-data 26.0.0', 'outcomes': OUTCOMES, 'flow': flow, 'targets': {},
              'oblique_percent_of_series': {n: 100 * float((table.loc[rows, 'obliquity_degrees'] > .1).mean()) for n, rows in groups.items()}}
    with ProcessPoolExecutor(len(TARGETS)) as pool:
        jobs = {target: pool.submit(at_target, table, groups, target) for target in TARGETS}
        report['targets'] = {str(target): job.result() for target, job in jobs.items()}
    Path(output).write_text(json.dumps(report, indent=1), encoding='utf-8')
    return report


if __name__ == '__main__':
    main(*sys.argv[1:3])

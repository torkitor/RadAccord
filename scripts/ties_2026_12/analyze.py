"""Compute the results of experiments A to C, and of every prediction, from the public records.

    python analyze.py <results folder> <folder with the earlier results> <output.json>

A feature change is an absolute difference of at least 0.10 of the interquartile range (IQR) of the reference values
across the patients or sources of a group; features without spread or with a value that is not finite are left out.
Confidence intervals of proportions are exact (Clopper-Pearson) and count patients or sources, never regions of interest
(ROIs), features or voxels. Denominators are the planned numbers. A patient or source with a changed mask counts as
changed; one without a change counts as unchanged only if every planned comparison was made, and otherwise as open.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy import stats

from worker_libraries import PROGRAM

LIMIT = 0.10
PATIENTS, ZONES = 95, 4
SOURCES = {('primary', 'Heart MRI'): 12, ('primary', 'Lung CT'): 12, ('remaining', 'Heart MRI'): 8, ('remaining', 'Lung CT'): 51}
HEART = SOURCES['primary', 'Heart MRI'] + SOURCES['remaining', 'Heart MRI']
FORMATS, CHANGES = ('NIfTI', 'NRRD', 'MetaImage'), 9  # copies in A; changes that leave the scan the same in B
STATES = ('satisfied', 'violated', 'indeterminate', 'unavailable', 'error')
RANDOM = ('morph_moran_i', 'morph_geary_c')  # MIRP estimates these two from a random sample of voxels
PYRADIOMICS = 'shape_|firstorder_|glcm_|glrlm_|glszm_|gldm_|ngtdm_'
MIRP = 'morph_|loc_|stat_|ivh_|ih_|cm_|rlm_|szm_|dzm_|ngt_|ngl_'
PRIME = {.997: 1., 1.499: 1.5, 1.999: 2., 2.999: 3.}


def read(folder, name):
    path = Path(folder) / f'{name}.csv.gz'
    return pd.read_csv(path, dtype={'roi': str, 'zone': str}, low_memory=False, float_precision='round_trip').copy() if path.exists() else None


def columns(table, pattern):
    return [c for c in table.columns if c.startswith(tuple(pattern.split('|')))]


def share(k, n, still_open=0):
    """Count, denominator, percentage and exact 95% confidence interval; and the units that could still add to the count."""
    k, n = int(k), int(n)
    if not n:
        return {'count': 0, 'of': 0}
    low = stats.beta.ppf(.025, k, n - k + 1) if k else 0.
    high = stats.beta.ppf(.975, k + 1, n - k) if k < n else 1.
    return {'count': k, 'of': n, 'percent': 100 * k / n, 'ci95_percent': [100 * float(low), 100 * float(high)], 'open': int(still_open)}


def spread(values):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    return {'median': float(np.median(values)), 'q1': float(np.percentile(values, 25)), 'q3': float(np.percentile(values, 75)),
            'min': float(values.min()), 'max': float(values.max()), 'n': len(values)} if len(values) else {'n': 0}


def icc(x, y):
    """ICC(2,1), absolute agreement of two measurements, and its lower 95% confidence bound, per column."""
    n, k = len(x), 2
    grand, rows, cols = (x + y).mean(axis=0) / 2, (x + y) / 2, np.stack([x.mean(axis=0), y.mean(axis=0)])
    between = k * ((rows - grand) ** 2).sum(axis=0) / (n - 1)
    raters = n * ((cols - grand) ** 2).sum(axis=0) / (k - 1)
    error = (((x - grand) ** 2 + (y - grand) ** 2).sum(axis=0) - (n - 1) * between - (k - 1) * raters) / ((n - 1) * (k - 1))
    error = np.maximum(error, 0)
    value = (between - error) / (between + (k - 1) * error + k * (raters - error) / n)
    with np.errstate(all='ignore'):
        a, b = k * value / (n * (1 - value)), 1 + k * value * (n - 1) / (n * (1 - value))
        v = (a * raters + b * error) ** 2 / ((a * raters) ** 2 / (k - 1) + (b * error) ** 2 / ((n - 1) * (k - 1)))
        f = stats.f.ppf(.975, n - 1, v)
        low = n * (between - f * error) / (f * (k * raters + (k * n - k - n) * error) + n * between)
    same = (x == y).all(axis=0)
    return np.where(same, 1., value), np.where(same, 1., low)


def compare(reference, other, names, scale=None):
    """Feature changes of one group, indexed by patient or source: a summary, and one row per unit present in both tables.
    The IQR is taken over `scale`, by default over the reference rows."""
    a, b = reference[names].dropna(how='all'), other[names].dropna(how='all')
    shared = a.index.intersection(b.index)
    base = (a if scale is None else scale[names].dropna(how='all')).to_numpy(float)
    a, b = a.loc[shared].to_numpy(float), b.loc[shared].to_numpy(float)
    if not len(shared):
        return {'units': 0, 'left_out': []}, pd.DataFrame({'changed': [], 'largest': []}, index=shared, dtype=float)
    q1, q3 = np.nanpercentile(base, [25, 75], axis=0)
    kept = np.isfinite(a).all(axis=0) & np.isfinite(b).all(axis=0) & (q3 > q1)
    a, b, iqr = a[:, kept], b[:, kept], (q3 - q1)[kept]
    change = np.abs(b - a) / iqr
    moved = change >= LIMIT
    units = pd.DataFrame({'changed': moved.sum(axis=1), 'largest': change.max(axis=1) if kept.any() else np.nan}, index=shared)
    out = {'units': len(shared), 'features': int(kept.sum()), 'left_out': [n for n, k in zip(names, kept) if not k],
           'changed_features_per_unit': spread(units['changed']), 'units_with_a_changed_feature': int((units['changed'] > 0).sum()),
           'features_changed_in_a_unit': int(moved.any(axis=0).sum()), 'largest_change_in_iqr': float(units['largest'].max())}
    if len(shared) >= 10 and kept.any():
        value, low = icc(a, b)
        out['icc'] = {'below_0.90': int((value < .9).sum()), 'lower_bound_below_0.90': int((low < .9).sum()), 'below_0.75': int((value < .75).sum()),
                      'smallest': float(np.nanmin(value)), 'smallest_lower_bound': float(np.nanmin(low))}
    return out, units


def summary(units, groups):
    """Changed features per unit and the largest change, for every label of a grouping of the units."""
    groups = groups.reindex(units.index)
    return {str(k): {'units': int((groups == k).sum()), 'changed_features': spread(units.loc[groups == k, 'changed']), 'largest_change_in_iqr': spread(units.loc[groups == k, 'largest']).get('max')}
            for k in sorted(groups.dropna().unique())}


def flag(voxels):
    """1 if any voxel changed, 0 if none did, missing if the comparison is missing."""
    return (voxels > 0).astype(float).where(voxels.notna())


def over(changes):
    """The same over several planned comparisons, one per column: 0 only if every one of them was made."""
    found = changes.max(axis=1)
    return found.where((found == 1) | changes.notna().all(axis=1))


def filled(table, names, keys):
    """Give inputs whose features equal the reference bit for bit the values of the reference."""
    reference = table[table['input'] == 'reference'].set_index(keys)[names]
    table = table.set_index(keys)
    same = (table['equal_features'] == len(names)) & (table['input'] != 'reference')
    table.loc[same, names] = reference.reindex(table.index[same]).to_numpy()
    return table.copy().reset_index()


def ties(rows):
    """Can rounding decide a voxel of this ROI? At a tie, only at a near-tie, or nowhere."""
    return pd.Series(np.select([rows['undecided_voxels_exact'] > 0, rows['undecided_voxels'] > 0], ['tie', 'near-tie only'], 'none'), rows.index)


def cross(reference, changed, near_only):
    """RadAccord's state, the ties in the ROI and whether the mask changed: ROIs, and patients or sources, in each cell."""
    table = pd.DataFrame({'state': reference['state'].fillna('missing'), 'ties': ties(reference), 'mask': changed.reindex(reference.index).map({1.: 'changed', 0.: 'unchanged'}).fillna('open'),
                          'at_near_ties_only': near_only.reindex(reference.index, fill_value=False), 'unit': reference.index.get_level_values(0)})
    cells = table.groupby(['state', 'ties', 'mask', 'at_near_ties_only'])['unit'].agg(['size', 'nunique'])
    return [dict(zip(('state', 'ties', 'mask', 'at_near_ties_only'), k[:3] + (bool(k[3]),)), rois=int(v['size']), units=int(v['nunique'])) for k, v in cells.iterrows()]


def failed(table):
    return {'jobs_failed': int((table['error'] == 'job failed').sum())}, table[table['error'] != 'job failed'].copy()


def counts(table, column, values=STATES):
    return {i: {s: int((g[column] == s).sum()) for s in values} for i, g in table[table[column].notna()].groupby('input')}


def prostate_pyradiomics(table, scans):
    names = columns(table, PYRADIOMICS)
    out, table = failed(table)
    with_plan, table = table[table['input'] == 'planned settings'], table[table['input'] != 'planned settings'].copy()
    out['mask_errors'], out['extraction_errors'] = (table[table[k].notna()].groupby(['target', 'roi', 'input'])[k].count().reset_index(name='count').to_dict('records') for k in ('mask_error', 'error'))
    out['patients'], out['rois'] = int(table['name'].nunique()), int(table[['name', 'roi']].drop_duplicates().shape[0])
    out['inadmissible_voxels'], out['resampled_masks'] = int(table['inadmissible_voxels'].sum()), int(table['inadmissible_voxels'].notna().sum())
    table = filled(table, names, ['name', 'target', 'roi'])
    scan = scans.set_index('name')
    geometry = pd.DataFrame({'in_plane_mm': scan['spacing_x'].round(4), 'slices_mm': scan['spacing_z'].round(3), 'oblique': scan['obliquity_degrees'] > .1})
    out['targets'] = {}
    for target, at in table.groupby('target'):
        found, zones, units, near = {}, sorted(at['roi'].unique()), {}, {}
        rows = {i: at[at['input'] == i].set_index(['name', 'roi']).sort_index() for i in ('reference', *FORMATS, 'reversed rows')}
        reference = rows['reference']
        changes = pd.DataFrame({i: flag(rows[i]['changed_voxels']) for i in FORMATS}).reindex(reference.index)
        for description in (*FORMATS, 'reversed rows'):
            current, entry, parts = rows[description], {'zones': {}}, []
            for zone in zones:
                a, b = (t[t.index.get_level_values('roi') == zone].droplevel('roi') for t in (reference, current))
                entry['zones'][zone], unit = compare(a, b, names)
                parts.append(unit.set_index(pd.MultiIndex.from_product([unit.index, [zone]], names=['name', 'roi'])))
                if description in FORMATS:
                    entry['zones'][zone].update(masks_changed=int((b['changed_voxels'] > 0).sum()), changed_percent_of_roi=spread(100 * b['changed_voxels'] / a['voxels'].reindex(b.index)))
            units[description] = pd.concat(parts)
            entry['changed_features_per_roi'] = spread(units[description]['changed'])
            entry['rois_with_identical_features'] = int((current['equal_features'] == len(names)).sum())
            if description in FORMATS:
                patient = over(changes[description].unstack('roi').reindex(columns=[str(z + 1) for z in range(ZONES)]))
                patient = patient.reindex(geometry.index)  # every scan with a completed job
                oblique = geometry['oblique']
                entry.update(patients_with_a_changed_mask=share((patient == 1).sum(), PATIENTS, PATIENTS - patient.notna().sum()), zones_not_compared=ZONES * PATIENTS - int(changes[description].notna().sum()),
                             oblique=share((patient[oblique] == 1).sum(), oblique.sum(), patient[oblique].isna().sum()), not_oblique=share((patient[~oblique] == 1).sum(), (~oblique).sum(), patient[~oblique].isna().sum()),
                             rois_changed=int(changes[description].sum()), rois=int(changes[description].notna().sum()), changed_voxels=int(current['changed_voxels'].sum()),
                             changed_at_near_ties_only=int(current['changed_at_near_ties_only'].sum()), changed_percent_of_roi=spread(100 * current['changed_voxels'] / reference['voxels'].reindex(current.index)),
                             features=summary(units[description], changes[description].map({1.: 'mask changed', 0.: 'mask unchanged'})))
                near[description] = current['changed_voxels'] - current['changed_at_near_ties_only']
                entry['geometries'] = geometry.assign(patients=1, with_a_changed_mask=patient == 1, open=patient.isna()).groupby(list(geometry))[['patients', 'with_a_changed_mask', 'open']].sum().astype(int).reset_index().to_dict('records')
            else:  # only features can be compared, because this grid starts at the other end
                field = scan['size_y'] * scan['spacing_y'] / target
                multiple = ((field - field.round()).abs() < 1e-4).reindex(current.index.get_level_values('name')).to_numpy()
                tied = (ties(current) != 'none').to_numpy() | (ties(reference.reindex(current.index)) != 'none').to_numpy()
                entry['by_ties_and_field_of_view'] = summary(units[description], pd.Series(np.select([tied, multiple], ['ties', 'no tie, field of view a multiple of the target'], 'no tie, other field of view'), current.index))
            found[description] = entry
        any_change = over(changes)
        found['state_and_ties'] = cross(reference, any_change, (any_change == 1) & (pd.DataFrame(near).reindex(reference.index).max(axis=1) == 0))
        found['states'] = counts(at, 'state')
        found['states'].update(counts(with_plan[with_plan['target'] == target], 'state'))
        found['with_an_undecided_voxel'] = {k: {'rois': int((reference[c] > 0).sum()), 'patients': int(reference.index[reference[c] > 0].get_level_values('name').nunique())}
                                            for k, c in (('at_ties', 'undecided_voxels_exact'), ('at_ties_or_near_ties', 'undecided_voxels'))}
        found['radaccord_counts_the_same_undecided_voxels'] = {'rois': int((reference['ambiguous_roi_voxels'] == reference['undecided_voxels_exact']).sum()), 'of': int(reference['ambiguous_roi_voxels'].notna().sum())}
        found['violated'] = {}
        for i, wrong in at[at['state'] == 'violated'].set_index(['name', 'roi']).groupby('input'):
            found['violated'][i] = {'rois': len(wrong), 'patients': int(wrong.index.get_level_values('name').nunique())}
            if i in FORMATS:  # false: the mask equals that of the reference and no feature changed
                unit = units[i].reindex(wrong.index)
                found['violated'][i].update(false=int(((wrong['changed_voxels'] == 0) & (unit['changed'] == 0)).sum()), largest_change_in_iqr=float(unit['largest'].max()))
        out['targets'][str(target)] = found
    out['usual_to_prime'] = {}
    reference = table[table['input'] == 'reference']
    for prime, usual in PRIME.items():
        if prime in set(reference['target']):
            pairs = {z: compare(*(reference[(reference['roi'] == z) & (reference['target'] == t)].set_index('name').sort_index() for t in (usual, prime)), names) for z in sorted(reference['roi'].unique())}
            out['usual_to_prime'][f'{usual} to {prime}'] = {'zones': {z: p[0] for z, p in pairs.items()}, 'changed_features_per_roi': spread(pd.concat([p[1] for p in pairs.values()])['changed'])}
    return out


def prostate_mirp(table):
    names = columns(table, MIRP)
    out, table = failed(table)
    out['input_errors'], out['feature_errors'] = int(table['error'].notna().sum()), int(table['feature_error'].notna().sum())
    out['targets'] = {}
    for target, at in table.groupby('target'):
        first, second = (at[at['input'] == i].set_index(['name', 'zone']).sort_index() for i in ('NIfTI', 'NRRD'))
        both = first.index[first['planes_z'].notna() & second['planes_z'].reindex(first.index).notna()]
        first, second = first.loc[both], second.loc[both]
        grids = pd.DataFrame({a: (first[f'planes_{a}'] != second[f'planes_{a}']).groupby('name').any() for a in 'zyx'})
        listed = first['listed_axes'].groupby('name').first()
        differ, moved = grids.any(axis=1), first['displacement_mm'].groupby('name').first()
        on_same = first[(first['changed_voxels'].fillna(0) > 0)]
        close = pd.concat([t[[f'planes_near_a_face_{a}' for a in 'zyx']].sum(axis=1) for t in (first, second)], axis=1).max(axis=1)
        axes_listed = int(sum(0 if v == 'none' else len(v) for v in listed))
        entry = {'patients': len(grids), 'patients_with_different_grids': share(differ.sum(), PATIENTS, PATIENTS - len(grids)), 'axes_that_differ': int(grids.to_numpy().sum()),
                 'axes_listed': axes_listed, 'axes_not_listed': 3 * len(listed) - axes_listed, 'axes_that_differ_but_were_not_listed': int(sum(bool(grids.loc[p, a]) and a not in listed[p] for p in grids.index for a in 'zyx')),
                 'patients_with_a_listed_axis': int((listed != 'none').sum()), 'displacement_mm': {'different_grids': spread(moved[differ]), 'same_grid': spread(moved[~differ])},
                 'same_grid_but_another_mask': {'patients': int(on_same.index.get_level_values('name').nunique()), 'rois': len(on_same), 'voxels': int(on_same['changed_voxels'].sum()),
                                                'rois_with_planes_near_a_face': int((close.reindex(on_same.index) > 0).sum())}}
        if names and first[names].notna().any(axis=None):
            entry['zones'], units, kept = {}, [], [n for n in names if n not in RANDOM]
            entry['feature_runs_with_another_mask'] = int((pd.concat([first, second])['same_masks_with_features'].dropna().astype(str) != 'True').sum())
            for zone in sorted(at['zone'].unique()):
                a, b = (t[t.index.get_level_values('zone') == zone].droplevel('zone') for t in (first, second))
                found, unit = compare(a, b, kept)
                units.append(unit.assign(grid=differ.reindex(unit.index)))
                entry['zones'][zone] = {'without_the_two_random_features': found, 'random_features': compare(a, b, list(RANDOM))[0], 'voxels_change_percent': spread(100 * (b['voxels'] - a['voxels']).abs() / a['voxels'])}
            units = pd.concat(units)
            grid = units['grid'].map({True: 'different grids', False: 'same grid'})
            entry['changed_features_per_roi'] = dict(all=spread(units['changed']), **{str(k): dict(spread(g['changed']), largest_change_in_iqr=float(g['largest'].max())) for k, g in units.groupby(grid)})
            entry['radaccord_peripheral_zone'] = counts(at, 'state')
            checked = at[at['state'].notna()].pivot(index='name', columns='input', values=['state', 'audited_as_in_the_file'])
            as_in_file = (checked['audited_as_in_the_file'].astype(float) == 1).all(axis=1)
            entry['patients_audited_on_another_grid_or_mask'] = int((checked['audited_as_in_the_file'].astype(float) == 0).any(axis=1).sum())
            entry['satisfied_for_both_files_although_the_grids_differ'] = int(((checked['state'] == 'satisfied').all(axis=1) & as_in_file & differ.reindex(checked.index, fill_value=False)).sum())
        out['targets'][str(target)] = entry
    return out


def groups(table, primary):
    collection = np.where(table['name'].str.contains('Heart'), 'Heart MRI', 'Lung CT')
    return table.assign(collection=collection, set=np.where(table['name'].isin(primary), 'primary', 'remaining'))


def sources_pyradiomics(table, primary):
    names = columns(table, PYRADIOMICS)
    out, table = failed(table)
    out['mask_errors'], out['extraction_errors'] = int(table['mask_error'].notna().sum()), int(table['error'].notna().sum())
    out['inadmissible_voxels'], out['resampled_masks'] = int(table['inadmissible_voxels'].sum()), int(table['inadmissible_voxels'].notna().sum())
    table = filled(groups(table, primary), names, ['name', 'target', 'divided_by'])
    out['groups'], changed_pairs = {}, {}
    for (subset, collection, target, divisor), at in table.groupby(['set', 'collection', 'target', 'divided_by']):
        reference = at[at['input'] == 'reference'].set_index('name').sort_index()
        whole = table[(table['collection'] == collection) & (table['target'] == target) & (table['divided_by'] == divisor) & (table['input'] == 'reference')]
        units, changes, near, left_out = {}, {}, {}, set()
        for description, rows in at[at['input'] != 'reference'].groupby('input'):
            rows = rows.set_index('name').sort_index()
            found, units[description] = compare(reference, rows, names, whole)
            left_out |= set(found['left_out'])
            changes[description], near[description] = flag(rows['changed_voxels']), rows['changed_voxels'] - rows['changed_at_near_ties_only']
        changes, near = pd.DataFrame(changes).reindex(reference.index), pd.DataFrame(near).reindex(reference.index)
        any_change, planned_number = over(changes), SOURCES[subset, collection]
        if len(changes.columns) != CHANGES:
            any_change = any_change.where(any_change == 1)
        most = pd.DataFrame({k: pd.DataFrame({d: u[k] for d, u in units.items()}).max(axis=1) for k in ('changed', 'largest')})
        kinds = {'padding': [c for c in changes if c.startswith('padding')], 'orientation': [c for c in changes if c.startswith('orientation') and not c.endswith('NIfTI')], 'NIfTI copy': [c for c in changes if c.endswith('NIfTI')]}
        if divisor == 1:
            changed_pairs.update({(name, target): v for name, v in any_change.items()})
        out['groups'][f'{subset}|{collection}|{target}|divided by {divisor}'] = {
            'sources': len(reference), 'comparisons_missing': CHANGES * planned_number - int(changes.notna().to_numpy().sum()), 'mask_changed': share((any_change == 1).sum(), planned_number, planned_number - any_change.notna().sum()),
            'mask_changed_by': {k: int((changes[c].max(axis=1) == 1).sum()) for k, c in kinds.items()}, 'changed_voxels': int(at['changed_voxels'].sum()), 'changed_at_near_ties_only': int(at['changed_at_near_ties_only'].sum()),
            'features_left_out': sorted(left_out), 'most_changed_features': summary(most, any_change.map({1.: 'mask changed', 0.: 'mask unchanged'})), 'most_changed_features_by_state': summary(most, reference['state']),
            'states': {s: int((reference['state'] == s).sum()) for s in STATES}, 'coverage': reference['coverage'].value_counts().to_dict(),
            'state_and_ties': cross(reference, any_change, (any_change == 1) & (near.max(axis=1) == 0)),
            'sources_with_an_undecided_voxel': {k: int((reference[c] > 0).sum()) for k, c in (('at_ties', 'undecided_voxels_exact'), ('at_ties_or_near_ties', 'undecided_voxels'))}}
    reference = table[table['input'] == 'reference']
    out['intensity_division'], out['usual_to_prime'] = division(reference, names), {}
    for (subset, collection), rows in reference[reference['divided_by'] == 1].groupby(['set', 'collection']):
        for prime, usual in ((1.499, 1.5), (1.999, 2.)):
            scale = reference[(reference['collection'] == collection) & (reference['target'] == usual) & (reference['divided_by'] == 1)]
            out['usual_to_prime'][f'{subset}|{collection}|{usual} to {prime}'] = compare(*(rows[rows['target'] == t].set_index('name').sort_index() for t in (usual, prime)), names, scale)[0]
    return out, changed_pairs


def division(table, names):
    """Heart MRI features that change by any amount when the intensities are divided by a power of two."""
    out = {}
    for subset, rows in table[(table['collection'] == 'Heart MRI') & table['target'].isin(PRIME)].groupby('set'):
        a, b = (rows[rows['divided_by'] == k].set_index(['name', 'target'])[names].sort_index() for k in (1, 4))
        shared = a.index.intersection(b.index)
        a, b = a.loc[shared], b.loc[shared]
        same = (a == b) | (a.isna() & b.isna())
        out[subset] = {'pairs': len(shared), 'features_equal_in_every_pair': int(same.all().sum()), 'features_that_change': sorted(same.columns[~same.all()])}
    return out


def sources_mirp(table, primary):
    names = [n for n in columns(table, MIRP) if n not in RANDOM]
    out, table = failed(table)
    table = groups(table, primary)
    out['states'] = {'|'.join(map(str, k)): {s: int((g['state'] == s).sum()) for s in STATES} for k, g in table.groupby(['set', 'collection', 'target', 'divided_by'])}
    out['intensity_division'] = division(table, names)
    return out


def recorded(folder):
    """States of the resampled 10-mm crops at the usual spacing, as recorded in the earlier experiments."""
    rows = []
    for engine in ('pyradiomics', 'mirp'):
        for line in (Path(folder) / 'prospective_coverage' / engine / 'cases.jsonl').read_text(encoding='utf-8').splitlines():
            case = json.loads(line)
            if case['source_kind'] == 'image' and not case['workflow'].startswith('identity'):
                rows.append(('primary', engine, case['input_id'], case['workflow'], case['report']['status']))
    slots = pd.read_csv(Path(folder) / 'revision_2026_12' / 'E2_analysis' / 'E2_slots.csv', comment='#', low_memory=False)
    slots = slots[(slots['arm'] == 'E2d') & ~slots['workflow'].str.startswith('identity') & (slots['final_state'] == 'completed')]
    rows += [('remaining', r.engine, r.source_id, r.workflow, r.pair_state) for r in slots.itertuples()]
    table = pd.DataFrame(rows, columns=['set', 'engine', 'name', 'workflow', 'state'])
    return table.assign(collection=np.where(table['name'].str.contains('Heart'), 'Heart MRI', 'Lung CT'), target=np.where(table['workflow'].str.startswith('linear'), 1.5, 2.0))


def planned(earlier, pyradiomics, mirp, primary):
    """RadAccord's state of each pair (source, target, engine) at the usual target, as recorded, and at the prime target."""
    a = groups(pyradiomics[pyradiomics['input'] == 'reference'], primary).assign(engine='pyradiomics')
    b = groups(mirp[mirp['error'].isna()], primary).assign(engine='mirp')
    new = pd.concat([t[['set', 'engine', 'name', 'collection', 'target', 'divided_by', 'state']] for t in (a, b)])
    again = new[(new['engine'] == 'pyradiomics') & new['target'].isin(PRIME.values())].merge(earlier, on=['name', 'target', 'engine'])
    new = new[new['target'].isin(PRIME)].assign(target=lambda t: t['target'].map(PRIME))
    out = {'pyradiomics_states_repeated_at_the_usual_spacing': {'pairs': len(again), 'same_state': int((again['state_x'] == again['state_y']).sum())}}
    keys = ['set', 'engine', 'name', 'collection', 'target']
    for label, rows in (('prime_target_alone', new[new['divided_by'] == 1]), ('planned_settings', new[new['divided_by'] == np.where(new['collection'] == 'Heart MRI', 4, 1)])):
        both = earlier.merge(rows, on=keys, how='left', suffixes=('_usual', '')).fillna({'state': 'missing'})
        out[label] = {}
        for subset, group in both.groupby('set'):
            unresolved = group[group['state_usual'] != 'satisfied']
            out[label][subset] = {'pairs': len(group), 'before': group['state_usual'].value_counts().to_dict(), 'after': group['state'].value_counts().to_dict(),
                                  'change': [dict(before=k[0], after=k[1], pairs=int(n)) for k, n in group.groupby(['state_usual', 'state']).size().items()],
                                  'unresolved_before': len(unresolved), 'of_these_now_satisfied': int((unresolved['state'] == 'satisfied').sum()), 'of_these_missing': int(unresolved['state'].isin(['missing', 'error']).sum()),
                                  'sources_unresolved_before': int(unresolved['name'].nunique()), 'of_these_now_all_satisfied': int((unresolved.assign(ok=unresolved['state'] == 'satisfied').groupby('name')['ok'].all()).sum()),
                                  'by_group': {'|'.join(map(str, k)): g['state'].value_counts().to_dict() for k, g in group.groupby(['collection', 'engine', 'target'])}}
    return out


def libraries(table):
    out, pairs = {}, [c for c in table.columns if ' / ' in c]
    for (kind, target), at in table.assign(kind=np.where(table['name'].str.startswith('Prostate'), 'prostate label maps', 'heart and lung masks')).groupby(['kind', 'target']):
        entry = {'inputs': len(at), 'results_missing': int((len(PROGRAM) - at['implementations']).sum()), 'most_different_results': int(at['different_results'].max()),
                 'inadmissible_voxels_elsewhere': int(at['inadmissible_elsewhere'].sum()), 'inadmissible_voxels_at_the_border': int(at['inadmissible_at_the_border'].sum()),
                 'pairs_that_never_differ': [c for c in pairs if at[c].notna().all() and at[c].sum() == 0]}
        for place in ('at_ties', 'at_the_border'):
            voxels, within = at[f'differ_{place}'], at[f'differ_{place}_within_a_program']
            entry[place] = {'inputs_that_differ': int((voxels > 0).sum()), 'voxels': int(voxels.sum()), 'inputs_that_differ_within_a_program': int((within > 0).sum()), 'voxels_within_a_program': int(within.sum())}
        out[f'{kind}|{target}'] = entry
    return out


def verdict(refuted, missing):
    """True, False, or None: nothing refutes the prediction, but comparisons that could are missing."""
    return False if refuted else None if missing else True


def predictions(s, changed_pairs, earlier):
    """The numbers that decide the predictions of the protocol, and the two checks that have no evidential weight."""
    a, m, b, at_prime = s['prostate_pyradiomics'], s['prostate_mirp'], s['sources_pyradiomics'], lambda t: float(t) in PRIME
    cells = [(t, c) for t, f in a['targets'].items() for c in f['state_and_ties']] + [(k.split('|')[2], c) for k, g in b['groups'].items() for c in g['state_and_ties']]
    out, prime_pairs = {}, 2 * sum(SOURCES.values()) + 2 * HEART  # source and prime target, twice for Heart MRI because of the division
    pairs, label_maps = prime_pairs + 2 * sum(SOURCES.values()), PATIENTS + SOURCES['remaining', 'Heart MRI'] + SOURCES['remaining', 'Lung CT']
    wrong = {'A': a['inadmissible_voxels'], 'B': b['inadmissible_voxels'], 'C': sum(v['inadmissible_voxels_elsewhere'] for v in s['libraries'].values())}
    planned_masks = {'A': PATIENTS * ZONES * 6 * (len(FORMATS) + 2), 'B': pairs * (CHANGES + 1), 'C': label_maps * 8 * len(PROGRAM)}
    made = {'A': a['resampled_masks'], 'B': b['resampled_masks'], 'C': sum(v['inputs'] * len(PROGRAM) - v['results_missing'] for v in s['libraries'].values())}
    out['P1'] = {'inadmissible_voxels': wrong, 'planned_masks': planned_masks, 'checked_masks': made, 'holds': verdict(any(wrong.values()), made != planned_masks)}
    prime_a, prime_b = [f[i] for t, f in a['targets'].items() if at_prime(t) for i in FORMATS], [g for k, g in b['groups'].items() if at_prime(k.split('|')[2])]
    near, total = (sum(v[k] for v in prime_a + prime_b) for k in ('changed_at_near_ties_only', 'changed_voxels'))
    planned_comparisons = PATIENTS * ZONES * 3 * len(FORMATS) + CHANGES * prime_pairs
    compared = sum(v['rois'] for v in prime_a) + sum(CHANGES * SOURCES[tuple(k.split('|')[:2])] - g['comparisons_missing'] for k, g in b['groups'].items() if at_prime(k.split('|')[2]))
    out['P2'] = {'voxels_changed_at_prime_targets': {'at_ties': total - near, 'at_near_ties_only': near}, 'planned_comparisons': planned_comparisons, 'comparisons': compared, 'holds': verdict(total, compared < planned_comparisons)}
    nifti = a['targets']['1.0']['NIfTI']['patients_with_a_changed_mask']
    out['P3'] = {'patients_with_a_changed_mask_at_1_mm': nifti, 'holds': True if nifti['count'] > PATIENTS / 2 else verdict(nifti['count'] + nifti['open'] < PATIENTS / 2, nifti['open'])}
    changed = [c for _, c in cells if c['state'] == 'satisfied' and c['mask'] == 'changed']
    planned_rois, complete = PATIENTS * ZONES * 6 + pairs, sum(c['rois'] for _, c in cells if c['state'] not in ('missing', 'error') and c['mask'] != 'open')
    missed, near = (sum(c['rois'] for c in changed if c['at_near_ties_only'] is k) for k in (False, True))
    out['P4'] = {'satisfied_although_the_mask_changed_at_a_tie': missed, 'satisfied_although_the_mask_changed_at_near_ties_only': near, 'planned_inputs': planned_rois, 'complete_inputs': complete, 'holds': verdict(missed, complete < planned_rois)}
    unavailable = earlier[(earlier['set'] == 'remaining') & (earlier['engine'] == 'pyradiomics') & (earlier['state'] == 'unavailable')]
    found = pd.Series([changed_pairs.get((n, t), np.nan) for n, t in zip(unavailable['name'], unavailable['target'])], dtype=float)
    out['P5'] = {'pairs_unavailable_before': len(found), 'with_a_changed_mask': int((found == 1).sum()), 'never_changed': int((found == 0).sum()), 'open': int(found.isna().sum()), 'holds': verdict((found == 0).any(), found.isna().any())}
    sums = {k: sum(t[k] for t in m['targets'].values()) for k in ('axes_that_differ', 'axes_that_differ_but_were_not_listed', 'axes_listed', 'axes_not_listed')}
    out['P6'] = dict(sums, holds=verdict(sums['axes_that_differ_but_were_not_listed'], sums['axes_listed'] + sums['axes_not_listed'] < 3 * 6 * PATIENTS))
    alone, both = (s['planned'][k]['remaining'] for k in ('prime_target_alone', 'planned_settings'))
    missing = alone['after'].get('missing', 0) + alone['after'].get('error', 0)
    out['P7'] = {'unavailable_with_the_prime_target_alone': alone['after'].get('unavailable', 0), 'pairs_missing': missing, 'unresolved_before': both['unresolved_before'], 'of_these_satisfied_with_planned_settings': both['of_these_now_satisfied'], 'of_these_missing': both['of_these_missing'],
                 'holds': verdict(alone['after'].get('unavailable', 0) or both['of_these_now_satisfied'] + both['of_these_missing'] < 85, missing or both['of_these_now_satisfied'] < 85)}
    states = {t: f['states'].get('planned settings', dict.fromkeys(STATES, 0)) for t, f in a['targets'].items() if at_prime(t)}
    satisfied, absent = ([f(v) for v in states.values()] for f in (lambda v: v['satisfied'], lambda v: PATIENTS * ZONES - sum(v.values()) + v['error']))
    out['P8'] = {'states_with_planned_settings': states, 'missing': dict(zip(states, absent)), 'holds': verdict(any(k + n < 342 for k, n in zip(satisfied, absent)), len(states) < 3 or min(satisfied) < 342)}
    checks = {'metaimage_masks_changed': sum(f['MetaImage']['rois_changed'] for f in a['targets'].values()),
              'unavailable_at_a_prime_target_without_ties_in_the_roi': sum(c['rois'] for t, c in cells if at_prime(t) and c['state'] == 'unavailable' and c['ties'] == 'none')}
    return dict(out, checks=checks)


def main(results, earlier, output):
    tables = {n: read(results, n) for n in ('scans', 'copies', 'converter', 'prostate_pyradiomics', 'prostate_mirp', 'sources_pyradiomics', 'sources_mirp', 'libraries')}
    record = recorded(earlier)
    primary = set(record.loc[record['set'] == 'primary', 'name'])
    scans = tables['scans'][tables['scans']['name'].str.startswith('Prostate')]
    # A copy is written again for every target; it is counted once per scan or crop.
    copies = tables['copies'].groupby(['file_format', 'name']).agg(same=('voxel_values_identical', 'min'), header=('largest_header_difference', 'max')).reset_index()
    found = {'prostate_scans': {'patients': len(scans), 'oblique': int((scans['obliquity_degrees'] > .1).sum()), 'obliquity_degrees': spread(scans['obliquity_degrees']), 'size_z': spread(scans['size_z']), 'largest_intensity': spread(scans['largest_intensity']),
                                'spacing': scans.groupby([scans['spacing_x'].round(4), scans['spacing_z'].round(3), 'size_x']).size().reset_index(name='patients').to_dict('records')},
             'copies': {k: {'scans_or_crops': len(g), 'voxel_values_identical': int(g['same'].astype(bool).sum()), 'largest_header_difference': float(g['header'].max())} for k, g in copies.groupby('file_format')}}
    if tables['converter'] is not None:
        found['converter'] = {'patients': len(tables['converter']), 'errors': int(tables['converter']['error'].notna().sum()), **{k: int(tables['converter'][k].sum()) for k in ('equal_in_stored_order', 'equal_with_reversed_rows')},
                              'largest_position_difference_mm': float(tables['converter']['first_voxel_is_the_first_of_the_last_row_within_mm'].max())}
    found['prostate_pyradiomics'] = prostate_pyradiomics(tables['prostate_pyradiomics'], scans)
    found['prostate_mirp'] = prostate_mirp(tables['prostate_mirp'])
    found['sources_pyradiomics'], changed_pairs = sources_pyradiomics(tables['sources_pyradiomics'], primary)
    found['sources_mirp'] = sources_mirp(tables['sources_mirp'], primary)
    found['planned'] = planned(record, tables['sources_pyradiomics'], tables['sources_mirp'], primary)
    found['libraries'] = libraries(tables['libraries'])
    found['predictions'] = predictions(found, changed_pairs, record)
    Path(output).write_text(json.dumps(found, indent=1), encoding='utf-8')
    return found


if __name__ == '__main__':
    main(*sys.argv[1:4])

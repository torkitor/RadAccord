"""MIRP on two files of the same scan (formats), and RadAccord's state for MIRP (audit).

    python worker_mirp.py formats <prostate folder> <patient> <target mm> <output.json> [features]
    python worker_mirp.py audit <crop folder> <name> <target mm> <spline order> <output.json> [divided]

The masks of both files are compared before any feature is calculated. MIRP then runs again on each file for the features.
RadAccord observes one more run, on image and mask objects in memory, as in the native evaluation: it can abstain when MIRP
reads an oblique NIfTI file itself. The grid and the mask of that run are recorded, because they can differ from the file's.
"""
import json
import logging
from pathlib import Path
import sys
import tempfile
import time
import warnings

import numpy as np
import SimpleITK as sitk

import sources

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import plan_spacing  # noqa: E402

warnings.filterwarnings('ignore')
logging.disable(logging.CRITICAL)
PREFIXES = ('morph_', 'loc_', 'stat_', 'ivh_', 'ih_', 'cm_', 'rlm_', 'szm_', 'dzm_', 'ngt_', 'ngl_')
CONFIG = {'anti_aliasing': True, 'base_discretisation_method': 'fixed_bin_number', 'base_discretisation_n_bins': 32,
          'base_feature_families': ['all']}
CONFIG_FEATURES = {k: v for k, v in CONFIG.items() if k != 'anti_aliasing'} | dict(write_features=False, export_features=True, export_images=True)
FORMATS = {'NIfTI': 'nii.gz', 'NRRD': 'nrrd'}
CHECKPOINT = ('checkpoint', 'status', 'reason_code', 'ambiguous_roi_voxels', 'ambiguous_intensity_voxels',
              'violating_roi_voxels', 'violating_intensity_voxels', 'coverage')
AUDITED_ZONE = 1  # RadAccord is run on the peripheral zone only


def radiomic(row):
    return {k: float(v) for k, v in row.items() if k.startswith(PREFIXES)}


def audited(image, mask, target, order, modality, name):
    """RadAccord's report for MIRP, called with in-memory objects as in the native evaluation."""
    from mirp._images.generic_image import GenericImage
    from mirp._masks.base_mask import BaseMask
    from radaccord import audit_mirp
    reverse = np.eye(3)[::-1]
    geometry = dict(image_origin=tuple(reverse @ np.asarray(image.GetOrigin())), image_spacing=tuple(image.GetSpacing()[::-1]),
                    image_orientation=reverse @ np.asarray(image.GetDirection()).reshape(3, 3) @ reverse,
                    image_dimensions=tuple(image.GetSize()[::-1]), sample_name=name, image_modality=modality)
    begin = time.perf_counter()
    result = audit_mirp(GenericImage(image_data=sitk.GetArrayFromImage(image), **geometry),
                        BaseMask(roi_name='selected_label_1', image_data=sitk.GetArrayFromImage(mask) == 1, **geometry),
                        config=dict(CONFIG, new_spacing=float(target), spline_order=int(order)))
    points = result['report']['checkpoints']
    observed = next((c['observed'] for c in points if c.get('observed')), {})
    return {'state': result['report']['status'], 'seconds': round(time.perf_counter() - begin, 3),
            'grid': observed.get('shape', [None] * 3)[::-1], 'voxels': observed.get('selected_voxels'),  # slices, rows, columns
            'checkpoints': [{k: c.get(k) for k in CHECKPOINT} for c in points], 'features': radiomic(result['features'].iloc[0])}


def near_a_face(spacing, target, size, planes):
    """Planes of a centered grid with this number of planes whose centers lie on, or nearly on, an inner source face."""
    x = size / 2 + (np.arange(planes) - (planes - 1) / 2) * target / spacing
    return int(((np.abs(x - np.round(x)) < plan_spacing.CLEARANCE) & (x > .25) & (x < size - .25)).sum())


def formats(folder, patient, target, output, features):
    from mirp import extract_features_and_images, extract_images
    started, target = time.perf_counter(), float(target)
    image, masks = sources.prostate(folder, patient)
    labels = np.zeros(sitk.GetArrayViewFromImage(image).shape, np.uint8)
    for zone, mask in masks.items():
        labels[sitk.GetArrayViewFromImage(mask) > 0] = zone
    zones = [z for z in masks if (labels == z).any()]  # MIRP returns one mask per label, in ascending order
    label_map = sitk.GetImageFromArray(labels)
    label_map.CopyInformation(image)
    axes = list(zip(image.GetSpacing(), image.GetSize()))[::-1]  # slices, rows, columns
    record = {'name': patient, 'target': target, 'size_undecided': [plan_spacing.size_undecided(s, target, n) for s, n in axes], 'inputs': {}}

    def resampled(exported):
        if len(zones) != len(exported):
            raise ValueError('MIRP returned an unexpected number of masks')
        return {z: np.asarray(m['mask']) > 0 for z, m in zip(zones, exported)}

    arrays = {}
    with tempfile.TemporaryDirectory() as temporary:
        for name, suffix in FORMATS.items():
            found = record['inputs'][name] = {}
            paths = {k: str(Path(temporary) / f'{k}.{suffix}') for k in ('image', 'mask')}
            used = dict(paths, image_modality='mr', new_spacing=target, spline_order=1, anti_aliasing=True, write_images=False, image_export_format='dict')
            try:
                sitk.WriteImage(image, paths['image'])
                sitk.WriteImage(label_map, paths['mask'])
                exported = extract_images(**used)[0][1]
                arrays[name] = resampled(exported)
            except Exception as error:  # recorded and counted, never replaced; the other file goes on
                found['error'] = sources.message(error)
                continue
            grid = list(next(iter(arrays[name].values())).shape)  # slices, rows, columns
            found.update(grid=grid, origin=[float(v) for v in exported[0]['image_origin']], voxels={str(z): int(a.sum()) for z, a in arrays[name].items()},
                         planes_near_a_face=[near_a_face(s, target, n, planes) for (s, n), planes in zip(axes, grid)])
            if not features:
                continue
            try:
                table, _, exported = extract_features_and_images(**used, **CONFIG_FEATURES)[0]
                found['same_masks_with_features'] = all(np.array_equal(a, arrays[name][z]) for z, a in resampled(exported).items())
                found['features'] = {str(z): radiomic(table.iloc[i]) for i, z in enumerate(zones)}
            except Exception as error:
                found['feature_error'] = sources.message(error)
            if AUDITED_ZONE in zones:
                try:
                    found['radaccord'] = audited(sitk.ReadImage(paths['image']), sitk.ReadImage(paths['mask']) == AUDITED_ZONE, target, 1, 'mr', patient)
                    found['radaccord'].pop('features')
                except Exception as error:
                    found['radaccord'] = {'error': sources.message(error)}
    if len(arrays) == len(FORMATS):
        first, second = (arrays[name] for name in FORMATS)
        record['changed_voxels'] = {str(z): int((first[z] != second[z]).sum()) if first[z].shape == second[z].shape else None for z in first}
        record['displacement_mm'] = float(np.linalg.norm(np.subtract(*(record['inputs'][n]['origin'] for n in FORMATS))))
    record['seconds'] = round(time.perf_counter() - started, 3)
    Path(output).write_text(json.dumps(record), encoding='utf-8')


def audit(folder, name, target, order, output, divided):
    image, masks = sources.crop(folder, name)
    if divided:
        image = sources.divided(image, sources.DIVISOR['crop'])
    record = {'name': name, 'target': float(target), 'spline_order': int(order), 'divided_by': sources.DIVISOR['crop'] if divided else 1}
    record.update(audited(image, masks[1], target, order, 'mr' if 'Heart' in name else 'ct', name))
    Path(output).write_text(json.dumps(record), encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1] == 'formats':
        formats(*sys.argv[2:6], features='features' in sys.argv[6:])
    else:
        audit(*sys.argv[2:7], divided='divided' in sys.argv[7:])

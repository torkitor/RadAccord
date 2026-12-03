"""Synthetic inputs for the E3 self-test (no study image is opened).

Crop-like pairs follow the frozen crop convention (scripts/prepare_clinical_crops.crop_object):
float32 image with scl_slope 1 and scl_inter 0, uint8 mask with label 1, millimetre units,
qform = sform (code 1). Their headers mimic the recorded source metadata (axis-aligned, Heart
1.25 x 1.25 x 1.37 mm; Lung 0.78125 x 0.78125 x 2.5 mm; a 0.625 x 0.625 x 1.0 mm grid whose z
axis gives nearest-neighbour ties on the 1.5 mm grid). Intensities reach about +-3000 so that
float32 storage effects are exercised. Full-size pairs (320 x 320 x 120) with identical geometry
and different masks are used for F6. Runs in ENV_ORACLE (NumPy and nibabel).
"""
import json
from pathlib import Path

import nibabel as nib
import numpy as np

from producers import common


def _write_pair(directory, stem, image, mask, affine):
    paths = []
    for name, data in (('image', image.astype(np.float32)), ('mask', mask.astype(np.uint8))):
        header = nib.Nifti1Header()
        header.set_data_dtype(data.dtype)
        out = nib.Nifti1Image(data, affine, header)
        out.header.set_xyzt_units('mm')
        out.header.set_slope_inter(1.0, 0.0)
        out.set_sform(affine, code=1)
        out.set_qform(affine, code=1, strip_shears=False)
        path = Path(directory) / f'{stem}_{name}.nii.gz'
        nib.save(out, str(path))
        paths.append(path)
    return paths


def _field(shape, rng, low, high, ellipsoid_centre_shift=(0., 0., 0.)):
    ijk = np.indices(shape, dtype=float)
    centre = (np.asarray(shape) - 1) / 2 + np.asarray(ellipsoid_centre_shift)
    radii = np.asarray(shape) * np.array([0.28, 0.24, 0.3])
    q = (ijk - centre[:, None, None, None]) / radii[:, None, None, None]
    inside = np.sum(q * q, axis=0) < 1
    notch = (q[0] > 0.35) & (q[1] < -0.2)
    mask = inside & ~notch
    smooth = (0.5 + 0.5 * np.sin(1.7 * q[0] + 0.4) * np.cos(2.3 * q[1]) + 0.25 * q[2])
    image = low + (high - low) * np.clip(smooth, 0, 1) + rng.normal(0, 17.0, shape)
    image = np.round(image * 8) / 8 + 0.0625 * rng.integers(0, 3, shape)
    return image, mask


CROPS = (
    {'id': 'SYN_heart_like', 'collection': 'Synthetic_MR', 'modality': 'mr', 'shape': (41, 47, 38),
     'spacing': (1.25, 1.25, float(np.float32(1.37))), 'flip': (-1., -1., 1.), 'origin': (130.0, 95.0, -40.0),
     'range': (0.0, 2600.0), 'seed': 990101},
    {'id': 'SYN_lung_like', 'collection': 'Synthetic_CT', 'modality': 'ct', 'shape': (52, 49, 15),
     'spacing': (0.78125, 0.78125, 2.5), 'flip': (-1., -1., 1.), 'origin': (190.0, 210.0, -310.0),
     'range': (-1024.0, 3071.0), 'seed': 990102},
    {'id': 'SYN_tie_grid', 'collection': 'Synthetic_CT', 'modality': 'ct', 'shape': (45, 43, 33),
     'spacing': (0.625, 0.625, 1.0), 'flip': (1., -1., 1.), 'origin': (-60.0, 140.0, 25.0),
     'range': (-900.0, 1500.0), 'seed': 990103},
)


def write_crops(directory, specs=CROPS):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    entries = []
    for rank, spec in enumerate(specs, start=1):
        rng = np.random.default_rng(spec['seed'])
        image, mask = _field(spec['shape'], rng, *spec['range'])
        affine = np.eye(4)
        affine[:3, :3] = np.diag(np.asarray(spec['flip']) * np.asarray(spec['spacing']))
        affine[:3, 3] = spec['origin']
        image_path, mask_path = _write_pair(directory, spec['id'], image, mask, affine)
        entries.append({'id': spec['id'], 'collection': spec['collection'], 'modality': spec['modality'],
                        'selection_rank': rank, 'image': str(image_path), 'mask': str(mask_path),
                        'image_sha256': common.sha256_file(image_path), 'mask_sha256': common.sha256_file(mask_path)})
    return entries


def write_full_volumes(directory, shape=(320, 320, 120), count=3, seed=990201):
    """count pairs with identical geometry; masks differ (shifted ellipsoids)."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    affine = np.eye(4)
    affine[:3, :3] = np.diag([-1.25, -1.25, float(np.float32(1.37))])
    affine[:3, 3] = [199.375, 199.375, -81.5]
    entries = []
    for index in range(count):
        rng = np.random.default_rng(seed + index)
        image, mask = _field(shape, rng, 0.0, 1800.0, ellipsoid_centre_shift=(6.0 * index, -4.0 * index, 3.0 * index))
        image_path, mask_path = _write_pair(directory, f'SYN_full_{index + 1:02d}', image, mask, affine)
        entries.append({'id': f'SYN_full_{index + 1:02d}', 'collection': 'Synthetic_Heart', 'modality': 'mr',
                        'selection_rank': index + 1, 'image': str(image_path), 'mask': str(mask_path),
                        'image_sha256': common.sha256_file(image_path), 'mask_sha256': common.sha256_file(mask_path)})
    return entries


def write_manifest(directory, seeds, crop_specs=CROPS, full_shape=(320, 320, 120), full_count=3):
    """Self-test input manifest: crops, F6 volumes (cyclic partners for the first two; the third has none)."""
    directory = Path(directory)
    crops = write_crops(directory / 'crops', crop_specs)
    full = write_full_volumes(directory / 'full', full_shape, full_count) if full_count else []
    partners, not_constructible = {}, {}
    if len(full) >= 2:
        partners = {full[0]['id']: full[1]['id'], full[1]['id']: full[0]['id']}
    for entry in full[2:]:
        not_constructible[entry['id']] = 'no_partner_with_identical_geometry_in_group'
    manifest = {'schema': 'radaccord-revision-e3-selftest-inputs-1', 'crops': crops, 'full_volumes': full,
                'f6_partners': partners, 'f6_not_constructible': not_constructible,
                'calibration_seeds': [int(seed) for seed in seeds]}
    path = directory / 'selftest_inputs.json'
    path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return path, manifest

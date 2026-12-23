"""One slice that shows what a file format changes: the data of a figure, written after the freeze.

    python example_slice.py <prostate folder> <results folder> <output.npz>

Runs in the environment of PyRadiomics. The patient is chosen by a rule: among the patients whose masks differ between the
DICOM files and the NIfTI copy at 1 mm, the one with the median number of changed voxels (the lower one of two), and in
this patient the axial target plane with the most changed voxels. The plane shown at 0.997 mm is the nearest one.
"""
import csv
import gzip
from pathlib import Path
import sys

import numpy as np
from radiomics import imageoperations
import SimpleITK as sitk

import sources
from worker_pyradiomics import resampled_mask, stored

MARGIN = 12  # target voxels around the prostate


def chosen(results):
    """The patient, and the number of changed voxels of every patient at 1 mm."""
    changed = {}
    with gzip.open(Path(results) / 'prostate_pyradiomics.csv.gz', 'rt', encoding='utf-8') as handle:
        for row in csv.DictReader(handle):
            if row['input'] == 'NIfTI' and row['target'] == '1.0':
                changed[row['name']] = changed.get(row['name'], 0) + int(float(row['changed_voxels'] or 0))
    order = sorted((n, name) for name, n in changed.items() if n)
    return order[(len(order) - 1) // 2][1], changed


def label_map(image, masks, target, low, size):
    """The four zones resampled by PyRadiomics, in one box of the target grid."""
    labels = np.zeros(size, np.uint8)
    for zone, mask in masks.items():
        array, first, _ = resampled_mask(image, mask, {'resampledPixelSpacing': [target] * 3, 'interpolator': 'sitkLinear', 'padDistance': 5})
        inside = np.argwhere(array) + first - low
        labels[tuple(inside.T)] = zone
    return labels


def main(folder, results, output):
    patient, changed = chosen(results)
    image, masks = sources.prostate(folder, patient)
    copy, copied_masks = stored(image, masks, 'nii.gz', {}, 'NIfTI')
    prostate = sitk.Cast(sum(masks.values()) > 0, sitk.sitkUInt8)
    out = {'patient': patient, 'patients': np.array(sorted(changed)), 'changed_voxels': np.array([changed[k] for k in sorted(changed)])}
    height = None
    for target in (1., .997):
        settings = {'resampledPixelSpacing': [target] * 3, 'interpolator': 'sitkLinear', 'padDistance': MARGIN}
        picture = sitk.GetArrayFromImage(imageoperations.resampleImage(image, prostate, label=1, **settings)[0]).transpose(2, 1, 0)
        _, low, _ = resampled_mask(image, prostate, settings)
        before, after = label_map(image, masks, target, low, picture.shape), label_map(copy, copied_masks, target, low, picture.shape)
        differs = before != after
        plane = int(differs.sum(axis=(0, 1)).argmax()) if height is None else int(np.argmin(np.abs((np.arange(picture.shape[2]) + low[2] + .5) * target - height)))
        height = (plane + low[2] + .5) * target if height is None else height  # mm from the outer face of the first slice
        out.update({f'{target}|image': picture[:, :, plane].astype(np.float32), f'{target}|before': before[:, :, plane], f'{target}|after': after[:, :, plane],
                    f'{target}|changed_in_patient': int(differs.sum()), f'{target}|changed_in_plane': int(differs[:, :, plane].sum()), f'{target}|first': low[:2]})
    np.savez_compressed(output, **out)
    print(patient, {k: v.tolist() if v.ndim == 0 else v.shape for k, v in np.load(output).items() if '|' in k})


if __name__ == '__main__':
    main(*sys.argv[1:4])

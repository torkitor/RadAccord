"""Write the four prostate zones of every patient as one NIfTI label map, the common input of worker_libraries.py.

    python prepare_labels.py <prostate folder> <output folder> [development]
"""
import csv
from pathlib import Path
import sys

import SimpleITK as sitk

import sources

folder, output = Path(sys.argv[1]), Path(sys.argv[2])
output.mkdir(parents=True, exist_ok=True)
with open(folder / 'selection.csv', newline='', encoding='utf-8') as handle:
    patients = sorted(row['pid'] for row in csv.DictReader(handle))
held_out = sources.development(patients)
for patient in (held_out if 'development' in sys.argv[3:] else [p for p in patients if p not in held_out]):
    _, masks = sources.prostate(folder, patient)
    labels = masks[1] * 0
    for zone, mask in masks.items():
        labels = sitk.Maximum(labels, mask * zone)
    sitk.WriteImage(sitk.Cast(labels, sitk.sitkUInt8), str(output / f'{patient}_labels.nii.gz'))

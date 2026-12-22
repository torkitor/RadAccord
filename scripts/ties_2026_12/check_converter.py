"""Does dcm2niix, a common converter, store the prostate scans with their rows in reversed order?

    python check_converter.py <prostate folder> <dcm2niix program> <output.csv> [development]

Converts the DICOM files of every patient and compares the NIfTI file with the scan as SimpleITK reads it: the voxel
values in stored and in reversed row order, and the position of the first stored voxel. Errors are recorded per patient.
"""
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import SimpleITK as sitk

import sources


def check(folder, program, patient):
    try:
        return dict(compare(folder, program, patient), error=None)
    except Exception as error:
        return {'name': patient, 'error': sources.message(error)}


def compare(folder, program, patient):
    image = sources.prostate(folder, patient)[0]
    with tempfile.TemporaryDirectory() as output:
        subprocess.run([program, '-b', 'n', '-z', 'n', '-f', 'scan', '-o', output, str(Path(folder) / 'dicom' / patient)], check=True, capture_output=True)
        files = sorted(Path(output).glob('*.nii'))
        converted = sitk.ReadImage(str(files[0]))
        values = sitk.GetArrayFromImage(converted)
    original = sitk.GetArrayViewFromImage(image)
    same = values.shape == original.shape
    first = image.TransformIndexToPhysicalPoint((0, image.GetHeight() - 1, 0))
    return {'name': patient, 'files_written': len(files), 'equal_in_stored_order': int(same and np.array_equal(values, original)),
            'equal_with_reversed_rows': int(same and np.array_equal(values, original[:, ::-1])),
            'first_voxel_is_the_first_of_the_last_row_within_mm': round(float(np.abs(np.subtract(converted.GetOrigin(), first)).max()), 6)}


if __name__ == '__main__':
    folder, program, output = sys.argv[1:4]
    with open(Path(folder) / 'selection.csv', newline='', encoding='utf-8') as handle:
        patients = sorted(row['pid'] for row in csv.DictReader(handle))
    held_out = sources.development(patients)
    patients = held_out if 'development' in sys.argv[4:] else [p for p in patients if p not in held_out]
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(check, [folder] * len(patients), [program] * len(patients), patients))
    with open(output, 'w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, max(rows, key=len), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), 'patients;', *(f'{sum(r.get(k, 0) for r in rows)} {k};' for k in ('equal_with_reversed_rows', 'equal_in_stored_order')), sum(bool(r['error']) for r in rows), 'errors')

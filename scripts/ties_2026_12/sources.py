"""Read the sources of the tie experiments as SimpleITK images: 10-mm crops (NIfTI) and prostate scans (DICOM)."""
import hashlib
from pathlib import Path
import re

import numpy as np
import SimpleITK as sitk

# The smallest power of two that brings all intensities of a collection below 1024. The largest one is 2171 in the 20 Heart
# MRI sources and 1913 in the 95 prostate scans.
DIVISOR = {'crop': 4, 'prostate': 2}
PRIME = (0.997, 1.499, 1.999, 2.999)  # mm; the prime targets

ZONES = {1: 'peripheral zone', 2: 'transition zone', 3: 'urethra', 4: 'anterior stroma'}  # segment numbers in the DICOM files


def development(patients):
    """The three patients used to develop these scripts: the smallest SHA-256 of the patient identifier."""
    return sorted(patients, key=lambda p: hashlib.sha256(p.encode()).hexdigest())[:3]


def crop(folder, name):
    """A 10-mm crop of a Heart MRI or Lung CT source with its label-1 mask."""
    image, mask = (sitk.ReadImage(str(Path(folder) / f'{name}_{kind}.nii.gz')) for kind in ('image', 'mask'))
    return sitk.Cast(image, sitk.sitkFloat32), {1: sitk.Cast(mask == 1, sitk.sitkUInt8)}


def prostate(folder, patient):
    """A T2-weighted series read from its DICOM files, with the expert zone masks on the same grid."""
    reader = sitk.ImageSeriesReader()
    reader.SetFileNames(reader.GetGDCMSeriesFileNames(str(Path(folder) / 'dicom' / patient)))
    image = reader.Execute()
    stored = np.load(Path(folder) / 'masks' / f'{patient}.npz')
    depth, rows, columns = sitk.GetArrayViewFromImage(image).shape
    if stored['frames'].shape[1:] != (rows, columns):
        raise ValueError('mask and image matrices differ')
    zones = {number: np.zeros((depth, rows, columns), np.uint8) for number in ZONES}
    for frame, zone, position in zip(stored['frames'], stored['zone'], stored['position']):
        x, y, z = image.TransformPhysicalPointToContinuousIndex([float(v) for v in position])
        if max(abs(x), abs(y), abs(z - round(z))) > 0.01 or not 0 <= round(z) < depth:
            raise ValueError('a mask frame lies on no image slice')
        zones[int(zone)][round(z)] |= frame
    masks = {}
    for number, array in zones.items():
        masks[number] = sitk.GetImageFromArray(array)
        masks[number].CopyInformation(image)
    return sitk.Cast(image, sitk.sitkFloat32), masks


def divided(image, divisor):
    """Divide the intensities by a power of two, which is exact in binary numbers, and keep the pixel type."""
    return sitk.Cast(image * (1 / divisor), image.GetPixelID())  # a plain division would switch to 64-bit numbers


def message(error):
    """An error as text without folder names, which could identify a computer."""
    return re.sub(r'(?:[A-Za-z]:[\\/]|/)[^\s\'"]*[\\/]', '', f'{type(error).__name__}: {error}')[:200]

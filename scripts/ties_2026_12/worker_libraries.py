"""Nearest-neighbor resampling of the same labels to the same grid with several libraries.

    python worker_libraries.py <folder> <output.npz> <comma-separated implementations> <target mm> [<target mm> ...]

The folder holds NIfTI files named *_mask.nii.gz (label 1 is used) or *_labels.nii.gz (all labels). The target grid is the
one PyRadiomics builds: aligned with the outer corner of the first source voxel. Every implementation receives the same
source labels, matrices and target grid. The output holds each result, cut to its nonzero box, with the first index of
that box, and the number of voxels whose label admissible.py does not allow, at the image border and elsewhere; it also
holds the spacing and size of each input. An error removes only the result in which it occurs and is stored in its place.
"""
from pathlib import Path
import sys
import warnings

import numpy as np

import admissible

warnings.filterwarnings('ignore')
RAS = np.diag([-1., -1., 1., 1.])
PROGRAM = {'SimpleITK 1.2.4': 'ITK', 'SimpleITK 2.0.2': 'ITK', 'SimpleITK 2.5.3': 'ITK', 'TorchIO': 'ITK', 'ANTs': 'ITK', 'SciPy affine_transform': 'SciPy',
           'SciPy map_coordinates': 'SciPy', 'NiBabel': 'SciPy', 'nilearn': 'SciPy', 'MONAI float32': 'PyTorch', 'MONAI float64': 'PyTorch'}  # what each of the eleven rests on


def read(path):
    """Labels in x, y, z order, spacing, origin and direction (LPS) of a NIfTI file."""
    import nibabel
    image = nibabel.load(str(path))
    labels = np.asarray(image.dataobj)
    if path.name.endswith('_mask.nii.gz'):
        labels = labels == 1
    affine = RAS @ image.affine
    spacing = np.linalg.norm(affine[:3, :3], axis=0)
    return labels.astype(np.uint8), spacing, affine[:3, 3], affine[:3, :3] / spacing


def matrix(direction, spacing, origin):
    affine = np.eye(4)
    affine[:3, :3], affine[:3, 3] = direction @ np.diag(spacing), origin
    return affine


def resample(library, mask, spacing, origin, direction, target):
    source = matrix(direction, spacing, origin)
    size = np.ceil(np.round(np.array(mask.shape) * spacing / target, 9)).astype(int)
    first = (source @ np.r_[.5 * (target - spacing) / spacing, 1])[:3]
    grid, shape = matrix(direction, [target] * 3, first), tuple(int(n) for n in size)
    if library.startswith('SimpleITK'):
        import SimpleITK as sitk
        image = sitk.GetImageFromArray(mask.transpose(2, 1, 0))
        image.SetSpacing(spacing.tolist()), image.SetOrigin(origin.tolist()), image.SetDirection(direction.ravel().tolist())
        resampler = sitk.ResampleImageFilter()
        resampler.SetOutputSpacing([target] * 3), resampler.SetOutputDirection(direction.ravel().tolist())
        resampler.SetSize(shape), resampler.SetOutputOrigin(first.tolist()), resampler.SetInterpolator(sitk.sitkNearestNeighbor)
        return sitk.GetArrayFromImage(resampler.Execute(image)).transpose(2, 1, 0)
    if library == 'SciPy affine_transform':
        from scipy import ndimage
        return ndimage.affine_transform(mask, target / spacing, offset=.5 * target / spacing - .5, output_shape=shape, order=0)
    if library == 'SciPy map_coordinates':
        from scipy import ndimage
        axes = [target / spacing[i] * (np.arange(shape[i]) + .5) - .5 for i in range(3)]
        return ndimage.map_coordinates(mask, np.meshgrid(*axes, indexing='ij'), order=0)
    if library == 'NiBabel':
        import nibabel
        from nibabel.processing import resample_from_to
        return np.asarray(resample_from_to(nibabel.Nifti1Image(mask, RAS @ source), (shape, RAS @ grid), order=0).dataobj)
    if library == 'nilearn':
        import nibabel
        from nilearn.image import resample_img
        return np.asarray(resample_img(nibabel.Nifti1Image(mask, RAS @ source), target_affine=RAS @ grid, target_shape=shape,
                                       interpolation='nearest', force_resample=True, copy_header=True).dataobj)
    if library.startswith('MONAI'):
        import torch
        from monai.data import MetaTensor
        from monai.transforms import SpatialResample
        dtype = np.float32 if library.endswith('float32') else np.float64
        out = SpatialResample(mode='nearest', padding_mode='border', dtype=dtype)(
            MetaTensor(torch.as_tensor(mask[None]), affine=torch.as_tensor(RAS @ source)),
            dst_affine=torch.as_tensor(RAS @ grid), spatial_size=shape)
        return np.asarray(out[0])
    if library == 'TorchIO':
        import torch
        import torchio
        return torchio.Resample((shape, RAS @ grid))(torchio.LabelMap(tensor=torch.as_tensor(mask[None]), affine=RAS @ source)).numpy()[0]
    if library == 'ANTs':
        import ants
        image = ants.from_numpy(mask.astype(np.float32), origin=origin.tolist(), spacing=spacing.tolist(), direction=direction)
        reference = ants.from_numpy(np.zeros(shape, np.float32), origin=first.tolist(), spacing=[target] * 3, direction=direction)
        return ants.resample_image_to_target(image, reference, interp_type='nearestNeighbor').numpy()
    raise ValueError(library)


def boxed(labels):
    where = np.argwhere(labels)
    if not len(where):
        return np.zeros((0, 0, 0), np.uint8), np.zeros(3, int)
    low, high = where.min(axis=0), where.max(axis=0) + 1
    return labels[tuple(slice(a, b) for a, b in zip(low, high))], low


if __name__ == '__main__':
    folder, output, libraries = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
    found = {}
    for path in sorted(p for p in Path(folder).glob('*.nii.gz') if p.name.endswith(('_mask.nii.gz', '_labels.nii.gz'))):
        inputs, name = read(path), path.name.rsplit('_', 1)[0]
        found[f'source|{name}'] = np.r_[inputs[1], inputs[0].shape]
        for target in map(float, sys.argv[4:]):
            admitted = None
            for library in libraries:
                key = f'{library}|{name}|{target}'
                try:
                    result = np.rint(resample(library, *inputs, target)).astype(np.uint8)
                    if admitted is None:
                        admitted = admissible.labels(inputs[0], inputs[1], target, (0, 0, 0), result.shape)
                        border = admissible.at_border(inputs[0].shape, inputs[1], target, (0, 0, 0), result.shape)
                    wrong = ~admissible.allowed(result, admitted)
                    (box, first), counts = boxed(result), np.array([(wrong & border).sum(), (wrong & ~border).sum()])
                except Exception as error:
                    found[key + '|error'] = np.array(type(error).__name__)
                    continue
                found[key], found[key + '|first'], found[key + '|inadmissible'] = box, first, counts
    np.savez_compressed(output, **found)
    print(sum(k.count('|') == 2 for k in found), 'results', libraries)

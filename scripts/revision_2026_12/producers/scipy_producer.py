"""scipy.ndimage 1.15.3 producer (ENV_ORACLE): F1 only.

scipy has no image I/O; nibabel reads the source (get_fdata, float64) and writes the candidate with
the explicit target affine and the source header (image float64, mask uint8).
scipy.ndimage.affine_transform(data, matrix=diag(1.5/s), offset=0, output_shape=target shape,
order, mode='nearest'): the explicit candidate-to-source index map of the target grid.
Image order=1; control mask order=0; fault mask order=1 on the float64 mask, then >= 0.5.
mode='nearest' (documented: the input is extended by replicating the last pixel): every target
centre lies inside the source grid; mode='constant' would return cval for centres that floating-point
rounding puts 1e-14 voxel beyond the last source centre.
"""
import nibabel as nib
import numpy as np
import scipy
from scipy import ndimage

from . import common


def versions():
    return {'scipy': scipy.__version__, 'nibabel': nib.__version__, 'numpy': np.__version__}


def _write(data, affine, header, dtype, path):
    out = nib.Nifti1Image(np.asarray(data).astype(dtype), affine, header)
    out.set_data_dtype(dtype)
    nib.save(out, str(path))


def produce(fault, arm, source, out_image, out_mask, partner_mask=None, producer='scipy_ndimage'):
    if producer != 'scipy_ndimage' or fault != 'F1' or arm not in ('control', 'fault'):
        raise ValueError('This producer implements F1 only.')
    image, mask = nib.load(str(source['image'])), nib.load(str(source['mask']))
    grid = common.f1_target_grid(image.affine, image.shape[:3])
    matrix = grid['index_map'][:3, :3]
    offset = grid['index_map'][:3, 3]
    shape = tuple(grid['shape'])
    resampled = ndimage.affine_transform(image.get_fdata(dtype=np.float64), matrix, offset=offset, output_shape=shape,
                                         order=1, mode='nearest', cval=0.0)
    labels = mask.get_fdata(dtype=np.float64)
    if arm == 'control':
        selected = ndimage.affine_transform(labels, matrix, offset=offset, output_shape=shape, order=0, mode='nearest',
                                            cval=0.0)
    else:
        selected = ndimage.affine_transform(labels, matrix, offset=offset, output_shape=shape, order=1, mode='nearest',
                                            cval=0.0) >= common.MASK_THRESHOLD
    _write(resampled, grid['affine'], image.header, np.float64, out_image)
    _write(selected, grid['affine'], mask.header, np.uint8, out_mask)
    calls = ['nib.load (image, mask); get_fdata(float64)',
             'scipy.ndimage.affine_transform(image, diag(1.5/s), offset=0, output_shape, order=1, mode="nearest")',
             'scipy.ndimage.affine_transform(mask, diag(1.5/s), offset=0, output_shape, ' +
             ('order=1, mode="nearest") then >= 0.5' if arm == 'fault' else 'order=0, mode="nearest")'),
             'nib.Nifti1Image(data, target affine, source header); nib.save (image float64, mask uint8)']
    return {'calls': calls, 'library_versions': versions(),
            'non_default_settings': ['input decoded with nibabel get_fdata (float64)',
                                     'mode="nearest" (default: "constant", cval 0)'],
            'operation': {'target_shape': grid['shape'], 'target_affine_ras': grid['affine'],
                          'index_map': grid['index_map'], 'grid_mm': grid['grid_mm'],
                          'source_spacing_mm': grid['source_spacing_mm'], 'mode': 'nearest', 'cval': 0.0,
                          'image_order': 1, 'mask_order': 1 if arm == 'fault' else 0,
                          'mask_threshold': common.MASK_THRESHOLD if arm == 'fault' else None}}

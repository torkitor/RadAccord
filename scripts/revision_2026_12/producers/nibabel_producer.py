"""nibabel 5.3.3 producer, including nibabel.processing (ENV_ORACLE).

Data are read with get_fdata() (float64, scaled) and written as float64, so the identity
operations keep every decoded value; masks of F1 are written as uint8.
  F1 (nibabel.processing): resample_from_to(img, (shape, affine), order, mode='nearest') with the
     explicit target grid. Image: order=1 on the float64 image. Control mask: order=0. Fault mask:
     order=1 on the float64 mask, then >= 0.5. mode='nearest' replicates the edge sample (the
     documented scipy.ndimage boundary mode that nibabel passes through); every target centre lies
     inside the source grid, and the default mode='constant' would return cval for centres that
     floating-point rounding puts 1e-14 voxel beyond the last source centre.
  F2 (nibabel): fault Nifti1Image(array, np.eye(4)) (no header); control Nifti1Image(array,
     img.affine, img.header), for image and mask alike.
  F4 (nibabel): Nifti1Image(array, img.affine, img.header); set_qform(img.affine, code=1);
     set_sform(img.affine, code=2). The fault moves the sform of the image only (+5 mm in x) and
     leaves its qform unchanged; the mask is written exactly as in the control (both forms
     consistent), so image and mask headers differ, as the pattern stated in advance for F4 needs.
  F5 (nibabel): array crop to the ROI bounding box + 3 voxels; affine img.affine @ T(lo) (control)
     or img.affine @ T(lo - 1) (fault), written with the source header.
"""
import nibabel as nib
import nibabel.processing
import numpy as np

from . import common


def versions():
    import scipy
    return {'nibabel': nib.__version__, 'numpy': np.__version__, 'scipy': scipy.__version__}


def _float_image(image):
    """The decoded (scaled) float64 array with the source affine and header, stored as float64."""
    converted = nib.Nifti1Image(image.get_fdata(dtype=np.float64), image.affine, image.header)
    converted.set_data_dtype(np.float64)
    return converted


def _relabel(image, data, dtype):
    out = nib.Nifti1Image(np.asarray(data).astype(dtype), image.affine, image.header)
    out.set_data_dtype(dtype)
    return out


def _f1(arm, source, out_image, out_mask):
    image, mask = nib.load(str(source['image'])), nib.load(str(source['mask']))
    grid = common.f1_target_grid(image.affine, image.shape[:3])
    target = (tuple(grid['shape']), grid['affine'])
    resampled = nibabel.processing.resample_from_to(_float_image(image), target, order=1, mode='nearest')
    resampled.set_data_dtype(np.float64)
    if arm == 'control':
        labels = nibabel.processing.resample_from_to(_float_image(mask), target, order=0, mode='nearest')
        selected = np.asanyarray(labels.dataobj)
    else:
        labels = nibabel.processing.resample_from_to(_float_image(mask), target, order=1, mode='nearest')
        selected = np.asanyarray(labels.dataobj) >= common.MASK_THRESHOLD
    nib.save(resampled, str(out_image))
    nib.save(_relabel(labels, selected, np.uint8), str(out_mask))
    calls = ['nib.load (image, mask); Nifti1Image(get_fdata(float64), affine, header) for each',
             'nibabel.processing.resample_from_to(image, (shape, affine), order=1, mode="nearest")',
             'nibabel.processing.resample_from_to(mask, (shape, affine), ' +
             ('order=1, mode="nearest") then >= 0.5' if arm == 'fault' else 'order=0, mode="nearest")'),
             'nib.save (image float64, mask uint8)']
    return {'calls': calls, 'library_versions': versions(),
            'non_default_settings': ['image and mask converted to float64 before resample_from_to (default: stored type)',
                                     'mode="nearest" (default: "constant", cval 0)'],
            'operation': {'target_shape': grid['shape'], 'target_affine_ras': grid['affine'],
                          'index_map': grid['index_map'], 'grid_mm': grid['grid_mm'],
                          'source_spacing_mm': grid['source_spacing_mm'], 'mode': 'nearest', 'cval': 0.0,
                          'image_order': 1, 'mask_order': 1 if arm == 'fault' else 0,
                          'mask_threshold': common.MASK_THRESHOLD if arm == 'fault' else None}}


def _f2(arm, source, out_image, out_mask):
    for path, out in ((source['image'], out_image), (source['mask'], out_mask)):
        original = nib.load(str(path))
        array = original.get_fdata(dtype=np.float64)
        if arm == 'fault':
            rebuilt = nib.Nifti1Image(array, np.eye(4))
        else:
            rebuilt = nib.Nifti1Image(array, original.affine, original.header)
            rebuilt.set_data_dtype(np.float64)
        nib.save(rebuilt, str(out))
    calls = ['nib.load', 'get_fdata(dtype=float64)',
             'nib.Nifti1Image(array, np.eye(4))' if arm == 'fault' else
             'nib.Nifti1Image(array, img.affine, img.header); set_data_dtype(float64)', 'nib.save']
    return {'calls': calls, 'library_versions': versions(), 'operation': {'kind': 'identity_round_trip'}}


def _f4(arm, source, out_image, out_mask):
    shifts = {}
    for role, path, out in (('image', source['image'], out_image), ('mask', source['mask'], out_mask)):
        original = nib.load(str(path))
        rebuilt = nib.Nifti1Image(original.get_fdata(dtype=np.float64), original.affine, original.header)
        rebuilt.set_data_dtype(np.float64)
        rebuilt.set_qform(original.affine, code=1)
        sform = np.array(original.affine, dtype=np.float64)
        if arm == 'fault' and role == 'image':
            sform[0, 3] += common.SFORM_SHIFT_MM
        rebuilt.set_sform(sform, code=2)
        nib.save(rebuilt, str(out))
        shifts[role] = float(sform[0, 3] - original.affine[0, 3])
    calls = ['nib.load', 'nib.Nifti1Image(get_fdata(float64), img.affine, img.header)',
             'set_qform(img.affine, code=1)',
             ('image: set_sform(img.affine with +5 mm in x, code=2); mask: set_sform(img.affine, code=2)'
              if arm == 'fault' else 'set_sform(img.affine, code=2)'),
             'nib.save']
    return {'calls': calls, 'library_versions': versions(),
            'operation': {'kind': 'identity_round_trip', 'qform_code': 1, 'sform_code': 2,
                          'fault_scope': 'image only' if arm == 'fault' else None,
                          'sform_x_shift_mm': shifts}}


def _f5(arm, source, out_image, out_mask):
    image, mask = nib.load(str(source['image'])), nib.load(str(source['mask']))
    lower, size = common.f5_crop_bounds(np.asanyarray(mask.dataobj))
    origin_index = list(lower) if arm == 'control' else [value - 1 for value in lower]
    section = tuple(slice(a, a + n) for a, n in zip(lower, size))
    translation = np.eye(4)
    translation[:3, 3] = origin_index
    for original, out in ((image, out_image), (mask, out_mask)):
        cropped = nib.Nifti1Image(original.get_fdata(dtype=np.float64)[section], original.affine @ translation,
                                  original.header)
        cropped.set_data_dtype(np.float64)
        nib.save(cropped, str(out))
    calls = ['nib.load (image, mask)', 'ROI bounding box + 3 voxels from the source mask',
             'get_fdata(float64)[lo:lo+size]',
             'nib.Nifti1Image(cropped, img.affine @ T(' + ('lo' if arm == 'control' else 'lo - 1') + '), img.header)',
             'nib.save']
    return {'calls': calls, 'library_versions': versions(),
            'operation': {'crop_lower_index': lower, 'crop_size': size, 'origin_index_written': origin_index,
                          'margin_voxels': common.CROP_MARGIN_VOXELS}}


def produce(fault, arm, source, out_image, out_mask, partner_mask=None, producer='nibabel'):
    if arm not in ('control', 'fault'):
        raise ValueError('Unknown arm.')
    if producer == 'nibabel_processing' and fault == 'F1':
        return _f1(arm, source, out_image, out_mask)
    if producer == 'nibabel' and fault == 'F2':
        return _f2(arm, source, out_image, out_mask)
    if producer == 'nibabel' and fault == 'F4':
        return _f4(arm, source, out_image, out_mask)
    if producer == 'nibabel' and fault == 'F5':
        return _f5(arm, source, out_image, out_mask)
    raise ValueError('This producer does not implement the requested fault class.')

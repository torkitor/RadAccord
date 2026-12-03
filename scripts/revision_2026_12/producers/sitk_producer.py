"""SimpleITK 2.5.3 producer (ENV_ORACLE).

  F1 (SimpleITK): the frozen scripts/run_sampling_study.resample, called unchanged. It sets the
     output size (the shared explicit target grid), spacing 1.5 mm, and origin and direction of
     the source image, with an identity transform and default value 0. Image: sitkLinear, float64
     output. Control mask: sitkNearestNeighbor, UInt8 output. Fault mask (linear_mask=True): cast to
     float64, sitkLinear, float64 output, then >= 0.5 cast to UInt8.
  F2 (SimpleITK): GetArrayFromImage -> GetImageFromArray; the control calls CopyInformation, the
     fault does not (spacing 1, origin 0, identity direction), for image and mask alike.
  F3 (SimpleITK + nibabel): SimpleITK read, nibabel write; affine from direction, spacing and origin;
     the control applies the LPS->RAS flip of x and y (as the frozen affine_of), the fault does not.
     Both write millimetre units and qform = sform (code 1), the frozen save_pair convention.
  F5 (SimpleITK): array crop to the ROI bounding box + 3 voxels; spacing and direction copied; the
     origin is the physical point of index lo (control) or lo - 1 on every axis (fault).
  F6 (file I/O, SimpleITK): ReadImage/WriteImage of the own image with the own mask (control) or
     with the mask of the partner subject (fault).
Candidates are written with sitk.WriteImage (NIfTI, compressed) unless stated otherwise.
"""
import numpy as np
import SimpleITK as sitk

from . import common

sitk.ProcessObject.SetGlobalDefaultNumberOfThreads(1)


def versions(extra=()):
    result = {'SimpleITK': sitk.Version_VersionString(), 'numpy': np.__version__}
    if 'nibabel' in extra:
        import nibabel
        result['nibabel'] = nibabel.__version__
    return result


def _write(image, path):
    sitk.WriteImage(image, str(path), True)


def _f1(arm, source, out_image, out_mask):
    from run_sampling_study import resample  # frozen; its SHA-256 is verified by the worker
    grid = common.f1_target_grid_from_file(source['image'])
    pair = (sitk.ReadImage(str(source['image'])), sitk.ReadImage(str(source['mask'])))
    image, mask = resample(pair, grid['shape'], [common.GRID_MM] * 3, image_kernel=sitk.sitkLinear,
                           linear_mask=arm == 'fault')
    _write(image, out_image)
    _write(mask, out_mask)
    calls = ['sitk.ReadImage (image, mask)',
             'run_sampling_study.resample(pair, shape, [1.5]*3, image_kernel=sitk.sitkLinear, '
             f'linear_mask={arm == "fault"}) [frozen, unchanged]',
             'sitk.WriteImage (image, mask)']
    return {'calls': calls, 'library_versions': versions(),
            'operation': {'target_shape': grid['shape'], 'target_affine_ras': grid['affine'],
                          'index_map': grid['index_map'], 'grid_mm': grid['grid_mm'],
                          'source_spacing_mm': grid['source_spacing_mm'],
                          'output_origin_and_direction': 'set from the source image as decoded by SimpleITK',
                          'image_interpolator': 'sitkLinear', 'image_output_pixel_type': 'sitkFloat64',
                          'mask_interpolator': 'sitkLinear then >= 0.5' if arm == 'fault' else 'sitkNearestNeighbor',
                          'mask_output_pixel_type': 'sitkUInt8', 'default_pixel_value': 0.0}}


def _f2(arm, source, out_image, out_mask):
    for path, out in ((source['image'], out_image), (source['mask'], out_mask)):
        original = sitk.ReadImage(str(path))
        rebuilt = sitk.GetImageFromArray(sitk.GetArrayFromImage(original))
        if arm == 'control':
            rebuilt.CopyInformation(original)
        _write(rebuilt, out)
    calls = ['sitk.ReadImage', 'sitk.GetArrayFromImage', 'sitk.GetImageFromArray',
             'CopyInformation(original)' if arm == 'control' else '(no CopyInformation)', 'sitk.WriteImage']
    return {'calls': calls, 'library_versions': versions(), 'operation': {'kind': 'identity_round_trip'}}


def _f3(arm, source, out_image, out_mask):
    import nibabel as nib
    for path, out in ((source['image'], out_image), (source['mask'], out_mask)):
        original = sitk.ReadImage(str(path))
        data = sitk.GetArrayFromImage(original).transpose(2, 1, 0)
        affine = np.eye(4)
        affine[:3, :3] = np.asarray(original.GetDirection(), dtype=float).reshape(3, 3) @ np.diag(original.GetSpacing())
        affine[:3, 3] = original.GetOrigin()
        if arm == 'control':
            affine = np.diag([-1., -1., 1., 1.]) @ affine
        converted = nib.Nifti1Image(data, affine)
        converted.header.set_xyzt_units('mm')
        converted.set_qform(affine, code=1)
        converted.set_sform(affine, code=1)
        nib.save(converted, str(out))
    calls = ['sitk.ReadImage', 'sitk.GetArrayFromImage(...).transpose(2, 1, 0)',
             'affine from GetDirection, GetSpacing, GetOrigin' + (' with diag(-1, -1, 1) (LPS->RAS)' if arm == 'control'
                                                                 else ' without the LPS->RAS flip'),
             'nib.Nifti1Image(data, affine); set_xyzt_units("mm"); set_qform(affine, 1); set_sform(affine, 1)',
             'nib.save']
    return {'calls': calls, 'library_versions': versions(('nibabel',)),
            'operation': {'kind': 'identity_conversion_sitk_to_nibabel', 'lps_to_ras_flip': arm == 'control'}}


def _f5(arm, source, out_image, out_mask):
    image = sitk.ReadImage(str(source['image']))
    mask = sitk.ReadImage(str(source['mask']))
    lower, size = common.f5_crop_bounds(sitk.GetArrayFromImage(mask).transpose(2, 1, 0))
    origin_index = list(lower) if arm == 'control' else [value - 1 for value in lower]
    x0, y0, z0 = lower
    sx, sy, sz = size
    for original, out in ((image, out_image), (mask, out_mask)):
        array = sitk.GetArrayFromImage(original)
        cropped = sitk.GetImageFromArray(np.ascontiguousarray(array[z0:z0 + sz, y0:y0 + sy, x0:x0 + sx]))
        cropped.SetSpacing(original.GetSpacing())
        cropped.SetDirection(original.GetDirection())
        cropped.SetOrigin(original.TransformContinuousIndexToPhysicalPoint([float(v) for v in origin_index]))
        _write(cropped, out)
    calls = ['sitk.ReadImage (image, mask)', 'ROI bounding box + 3 voxels from the source mask',
             'GetArrayFromImage, array crop, GetImageFromArray', 'SetSpacing, SetDirection copied',
             'SetOrigin(TransformContinuousIndexToPhysicalPoint(' + ('lo' if arm == 'control' else 'lo - 1') + '))',
             'sitk.WriteImage']
    return {'calls': calls, 'library_versions': versions(),
            'operation': {'crop_lower_index': lower, 'crop_size': size, 'origin_index_written': origin_index,
                          'margin_voxels': common.CROP_MARGIN_VOXELS}}


def _f6(arm, source, out_image, out_mask, partner_mask):
    mask_path = source['mask'] if arm == 'control' else partner_mask
    if mask_path is None:
        raise ValueError('The F6 fault requires the partner mask.')
    _write(sitk.ReadImage(str(source['image'])), out_image)
    _write(sitk.ReadImage(str(mask_path)), out_mask)
    calls = ['sitk.ReadImage(own image) -> sitk.WriteImage',
             'sitk.ReadImage(' + ('own mask' if arm == 'control' else 'partner mask') + ') -> sitk.WriteImage']
    return {'calls': calls, 'library_versions': versions(),
            'operation': {'kind': 'identity_pairing', 'mask_of': 'own' if arm == 'control' else 'partner'}}


def produce(fault, arm, source, out_image, out_mask, partner_mask=None, producer='sitk'):
    if arm not in ('control', 'fault'):
        raise ValueError('Unknown arm.')
    if producer == 'sitk' and fault == 'F1':
        return _f1(arm, source, out_image, out_mask)
    if producer == 'sitk' and fault == 'F2':
        return _f2(arm, source, out_image, out_mask)
    if producer == 'sitk_nibabel' and fault == 'F3':
        return _f3(arm, source, out_image, out_mask)
    if producer == 'sitk' and fault == 'F5':
        return _f5(arm, source, out_image, out_mask)
    if producer == 'sitk_file_io' and fault == 'F6':
        return _f6(arm, source, out_image, out_mask, partner_mask)
    raise ValueError('This producer does not implement the requested fault class.')

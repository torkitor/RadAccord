"""Unpack the DICOM segmentations of the prostate scans (needs pydicom): one .npz per patient with frames and positions."""
import sys
from pathlib import Path

import numpy as np
import pydicom

folder = Path(sys.argv[1])
(folder / 'masks').mkdir(exist_ok=True)
for patient in sorted(p.name for p in (folder / 'seg').iterdir()):
    seg = pydicom.dcmread(next((folder / 'seg' / patient).glob('*.dcm')))
    groups = seg.PerFrameFunctionalGroupsSequence
    np.savez_compressed(folder / 'masks' / f'{patient}.npz', frames=seg.pixel_array.astype(bool),
                        zone=[g.SegmentIdentificationSequence[0].ReferencedSegmentNumber for g in groups],
                        position=[[float(v) for v in g.PlanePositionSequence[0].ImagePositionPatient] for g in groups],
                        series=str(seg.ReferencedSeriesSequence[0].SeriesInstanceUID))

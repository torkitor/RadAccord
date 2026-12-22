"""Test of survey.py on invented rows."""
import pandas as pd

import survey

ROWS = [  # collection, modality, spacing (row, column, slice), rows, columns, slices, regular
    ('a', 'MR', .5, .5, 3.0000000939, 384, 384, 19, True), ('a', 'MR', 350 / 512, 350 / 512, 2.5, 512, 512, 40, True),
    ('b', 'CT', .7, .7, 1.3, 512, 512, 100, True), ('b', 'CT', .5, .5, 3., 384, 384, 5, True), ('b', 'CT', .5, .5, 3., 384, 384, 20, False),
    ('b', 'CT', .9765625, .9765625, 3., 512, 512, 60, True), ('c', 'MR', .5, .5, 3.00001, 200, 200, 40, True), ('c', 'CT', .8, .8, None, 512, 512, 60, True)]


def test_eligibility_and_classification():
    table = pd.DataFrame([dict(SeriesInstanceUID=str(i), collection_id=r[0], PatientID=r[0], Modality=r[1], PixelSpacing_row_mm=r[2], PixelSpacing_col_mm=r[3],
                               slice_spacing_mm=r[4], Rows=r[5], Columns=r[6], instanceCount=r[7], regularly_spaced_3d_volume=r[8]) for i, r in enumerate(ROWS)])
    table, flow = survey.eligible(table, {'0'})
    assert [v['MR'] for v in flow.values()] == [3, 3, 3, 3] and [v['CT'] for v in flow.values()] == [5, 4, 3, 2]
    assert table['segmented'].tolist() == [True, False, False, False, False]

    at_1 = survey.classify(table, 1.0)  # target/source: 2; 256/175 and 2/5; 10/7 and 10/13; 128/125 and 1/3; 2 and 1/3
    assert at_1['corner_tied_plane'].tolist() == [True] * 5
    assert at_1['corner_every_plane_tied'].tolist() == [True, False, False, False, True]
    assert at_1['corner_tied_plane_in_every_30_mm'].tolist() == [True, True, True, False, True]  # every 5 (slices), 7 and 125 planes
    assert at_1['center_size_tie'].tolist() == [True] * 5                       # 192 and 57 mm; 350 mm; 130 mm; 500 mm; 100 mm
    assert at_1['first_tied_plane'].tolist() == [False, False, False, False, False]  # Q odd everywhere

    at_2 = survey.classify(table, 2.0)  # target/source: 4 and 2/3; 512/175 and 4/5; 20/7 and 20/13; 256/125 and 2/3; 4 and 2/3.00001
    assert at_2['corner_exactly_tied_plane'].tolist() == [True] * 5
    assert at_2['corner_every_plane_tied'].tolist() == [True, False, False, False, True]
    assert survey.outcomes(3.0, 2.0, 40)[:5] == (True, True, True, True, False)
    assert survey.outcomes(3.0, 2.0, 8)[:5] == (True, False, True, True, False)  # an axis of 24 mm
    assert survey.outcomes(3.00001, 2.0, 20)[:5] == (True, True, True, False, False)    # nearly tied, by up to 0.00006 voxel
    assert survey.outcomes(3.00001, 2.0, 40)[:5] == (False, False, True, False, False)  # the last centers are farther from a face

    at_1p5 = survey.classify(table, 1.5)  # 3 and 1/2; 384/175 and 3/5; 15/7 and 15/13; 192/125 and 1/2; 3 and 1/2
    assert at_1p5['corner_tied_plane'].tolist() == [False, True, False, True, False]
    assert at_1p5['corner_tied_plane_in_every_30_mm'].tolist() == [False] * 5

    prime = survey.classify(table, .997)
    assert not prime.drop(columns='first_tied_plane').any(axis=None)

    summary = survey.summarize(table, at_1)
    assert summary['series'] == 5 and summary['patients'] == 3 and summary['collections'] == 3
    name = 'corner_every_plane_tied'  # collection a: 1 of 2; b: 0 of 2; c: 1 of 1
    assert round(summary['mean_percent_over_collections'][name], 9) == 50 and summary['percent_of_series'][name] == 40 and summary['count'][name] == 2
    assert round(summary['one_series_per_patient']['percent'][name], 6) == round(200 / 3, 6)

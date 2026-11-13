# Results

Generated from the CSV files in reports/. A missing table means that step has not been run.


## M5: pose model comparison

4 rows from `bakeoff_summary.csv`.

| model    |   joints_scored |   detect_rate |   pck10 |   pck20 |   median_err_torso |   sec_per_frame | has_feet   |
|:---------|----------------:|--------------:|--------:|--------:|-------------------:|----------------:|:-----------|
| mp_full  |             219 |             1 |    0.33 |    0.71 |               0.14 |            0.02 | True       |
| yolov8x  |             219 |             1 |    0.27 |    0.71 |               0.15 |            0.06 | False      |
| mp_heavy |             219 |             1 |    0.28 |    0.69 |               0.15 |            0.05 | True       |
| yolov8m  |             219 |             1 |    0.23 |    0.6  |               0.17 |            0.04 | False      |


## M6: joint-angle error against your labels

72 rows from `angle_errors.csv`.

| clip_id                       |   frame | view   | angle      |   truth_deg |   model_deg |   error_deg |
|:------------------------------|--------:|:-------|:-----------|------------:|------------:|------------:|
| mustafizur_rahman_delivery_06 |      18 | back   | left_knee  |      176.39 |      158.81 |      -17.57 |
| mustafizur_rahman_delivery_06 |      18 | back   | right_knee |      170.2  |      136.34 |      -33.85 |
| mustafizur_rahman_delivery_06 |      18 | back   | trunk_lean |       -2.81 |       -8.13 |       -5.32 |
| mustafizur_rahman_delivery_06 |      24 | back   | left_knee  |      171.97 |      159.81 |      -12.16 |
| mustafizur_rahman_delivery_06 |      24 | back   | right_knee |      173.75 |      179.93 |        6.18 |
| mustafizur_rahman_delivery_06 |      24 | back   | trunk_lean |        5.36 |        4.5  |       -0.86 |
| mustafizur_rahman_delivery_06 |      26 | back   | left_knee  |      165.3  |      174.5  |        9.19 |
| mustafizur_rahman_delivery_06 |      26 | back   | right_knee |      148.62 |      178.5  |       29.88 |
| mustafizur_rahman_delivery_06 |      26 | back   | trunk_lean |        9.78 |       17.41 |        7.63 |
| josh_hazlewood_delivery_03    |      12 | back   | right_knee |      175.51 |      151.78 |      -23.73 |
| josh_hazlewood_delivery_03    |      12 | back   | trunk_lean |        8.9  |       17.34 |        8.44 |
| josh_hazlewood_delivery_03    |      17 | back   | left_knee  |      179.22 |      175.31 |       -3.92 |
| josh_hazlewood_delivery_03    |      17 | back   | right_knee |      153.53 |      148.26 |       -5.27 |
| josh_hazlewood_delivery_03    |      17 | back   | trunk_lean |      -11.8  |      -15.03 |       -3.23 |
| josh_hazlewood_delivery_03    |      20 | back   | left_knee  |      177.92 |      158.46 |      -19.46 |
| josh_hazlewood_delivery_03    |      20 | back   | right_knee |      179.75 |      172.2  |       -7.54 |
| josh_hazlewood_delivery_03    |      20 | back   | trunk_lean |      -23.3  |      -31.65 |       -8.35 |
| sam_curran_delivery_06        |      22 | back   | left_knee  |      167.8  |      154.31 |      -13.49 |
| sam_curran_delivery_06        |      22 | back   | right_knee |      152.45 |      136.03 |      -16.43 |
| sam_curran_delivery_06        |      22 | back   | trunk_lean |       -1.7  |       -4.54 |       -2.84 |
| sam_curran_delivery_06        |      27 | back   | trunk_lean |        0.09 |       -4.2  |       -4.28 |
| sam_curran_delivery_06        |      30 | back   | trunk_lean |       15.06 |       13.42 |       -1.64 |
| wahab_riaz_delivery_02        |       6 | back   | trunk_lean |      -12.37 |      -15.32 |       -2.96 |
| wahab_riaz_delivery_02        |      12 | back   | trunk_lean |        5.56 |        5.61 |        0.05 |
| wahab_riaz_delivery_02        |      15 | back   | trunk_lean |        3.58 |        9.96 |        6.38 |


## M7: detected events against the frames chosen by eye (12 clips)

36 rows from `event_errors_final.csv`.

| clip_id                       | event   |   labelled |   detected |   error_frames |   error_ms |
|:------------------------------|:--------|-----------:|-----------:|---------------:|-----------:|
| mustafizur_rahman_delivery_06 | bfc     |         18 |         20 |              2 |      66.67 |
| mustafizur_rahman_delivery_06 | ffc     |         24 |         24 |              0 |       0    |
| mustafizur_rahman_delivery_06 | release |         26 |         26 |              0 |       0    |
| josh_hazlewood_delivery_03    | bfc     |         12 |         13 |              1 |      33.33 |
| josh_hazlewood_delivery_03    | ffc     |         17 |         17 |              0 |       0    |
| josh_hazlewood_delivery_03    | release |         20 |         20 |              0 |       0    |
| sam_curran_delivery_06        | bfc     |         22 |         30 |              8 |     266.67 |
| sam_curran_delivery_06        | ffc     |         27 |         34 |              7 |     233.33 |
| sam_curran_delivery_06        | release |         30 |         31 |              1 |      33.33 |
| wahab_riaz_delivery_02        | bfc     |          6 |        nan |            nan |     nan    |
| wahab_riaz_delivery_02        | ffc     |         12 |        nan |            nan |     nan    |
| wahab_riaz_delivery_02        | release |         15 |          2 |            -13 |    -433.33 |
| chris_woakes_delivery_01      | bfc     |         28 |         27 |             -1 |     -33.33 |
| chris_woakes_delivery_01      | ffc     |         33 |         32 |             -1 |     -33.33 |
| chris_woakes_delivery_01      | release |         36 |         35 |             -1 |     -33.33 |
| dale_steyn_delivery_01        | bfc     |         12 |         14 |              2 |      66.67 |
| dale_steyn_delivery_01        | ffc     |         17 |         18 |              1 |      33.33 |
| dale_steyn_delivery_01        | release |         19 |         19 |              0 |       0    |
| shaheen_afridi_delivery_06    | bfc     |         15 |         14 |             -1 |     -33.33 |
| shaheen_afridi_delivery_06    | ffc     |         20 |         24 |              4 |     133.33 |
| shaheen_afridi_delivery_06    | release |         23 |         26 |              3 |     100    |
| mohammed_shami_delivery_04    | bfc     |          9 |          6 |             -3 |    -100    |
| mohammed_shami_delivery_04    | ffc     |         12 |         11 |             -1 |     -33.33 |
| mohammed_shami_delivery_04    | release |         14 |         14 |              0 |       0    |
| dj_bravo_delivery_01          | bfc     |         15 |         16 |              1 |      33.33 |


## M8: how much event timing moves each metric

6 rows from `metric_sensitivity.csv`.

| view   | metric               |   n |   median_range_if_events_off_by_2 |   spread_between_deliveries_p10_p90 |   ratio |
|:-------|:---------------------|----:|----------------------------------:|------------------------------------:|--------:|
| back   | lat_flex_ffc_deg     | 169 |                              21.9 |                                29.3 |    0.75 |
| back   | lat_flex_release_deg | 169 |                              16.2 |                                15.5 |    1.04 |
| back   | shoulder_rot_2d_deg  | 147 |                              23.6 |                                34.6 |    0.68 |
| back   | shoulder_rot_3d_deg  | 147 |                              33.8 |                                61.4 |    0.55 |
| back   | bfc_to_ffc_ms        | 169 |                             266.7 |                               366.7 |    0.73 |
| back   | ffc_to_release_ms    | 169 |                             266.7 |                               133.3 |    2    |


## M11: change across spells

252 rows from `drift.csv`.

| spell        | bowler_id    | metric               |   n |   early |   late |   effect |   noise |      z | drifts   |   toward_riskier | note                                       |
|:-------------|:-------------|:---------------------|----:|--------:|-------:|---------:|--------:|-------:|:---------|-----------------:|:-------------------------------------------|
| brett_lee    | brett_lee    | shoulder_rot_2d_deg  |   5 |    6.19 |  19.48 |    13.29 |   12.34 |   1.08 | False    |              nan | nan                                        |
| brett_lee    | brett_lee    | shoulder_rot_3d_deg  |   5 |   16.7  |  43.33 |    26.63 |   21.19 |   1.26 | False    |              nan | nan                                        |
| brett_lee    | brett_lee    | lat_flex_ffc_deg     |   6 |    5.84 |  -5.85 |   -11.69 |   10.95 |  -1.07 | False    |              nan | nan                                        |
| brett_lee    | brett_lee    | lat_flex_release_deg |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| brett_lee    | brett_lee    | front_knee_ffc_deg   |   0 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 0 |
| brett_lee    | brett_lee    | bfc_to_ffc_ms        |   5 |  150    | 183.33 |    33.33 |  133.35 |   0.25 | False    |              nan | nan                                        |
| brett_lee    | brett_lee    | ffc_to_release_ms    |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| chris_woakes | chris_woakes | shoulder_rot_2d_deg  |   5 |   10.3  |  10.27 |    -0.03 |   11.8  |  -0    | False    |              nan | nan                                        |
| chris_woakes | chris_woakes | shoulder_rot_3d_deg  |   5 |   20.74 |  27.17 |     6.44 |   16.9  |   0.38 | False    |              nan | nan                                        |
| chris_woakes | chris_woakes | lat_flex_ffc_deg     |   6 |   -3.71 |   3.61 |     7.31 |   10.95 |   0.67 | False    |              nan | nan                                        |
| chris_woakes | chris_woakes | lat_flex_release_deg |   6 |   19.49 |  17.48 |    -2.01 |    8.1  |  -0.25 | False    |              nan | nan                                        |
| chris_woakes | chris_woakes | front_knee_ffc_deg   |   0 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 0 |
| chris_woakes | chris_woakes | bfc_to_ffc_ms        |   5 |  250    | 183.33 |   -66.67 |  133.35 |  -0.5  | False    |              nan | nan                                        |
| chris_woakes | chris_woakes | ffc_to_release_ms    |   6 |  116.67 | 100    |   -16.67 |  133.35 |  -0.12 | False    |              nan | nan                                        |
| dale_steyn   | dale_steyn   | shoulder_rot_2d_deg  |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| dale_steyn   | dale_steyn   | shoulder_rot_3d_deg  |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| dale_steyn   | dale_steyn   | lat_flex_ffc_deg     |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| dale_steyn   | dale_steyn   | lat_flex_release_deg |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| dale_steyn   | dale_steyn   | front_knee_ffc_deg   |   0 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 0 |
| dale_steyn   | dale_steyn   | bfc_to_ffc_ms        |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| dale_steyn   | dale_steyn   | ffc_to_release_ms    |   2 |  nan    | nan    |   nan    |  nan    | nan    | False    |              nan | needs 4 deliveries with this metric, has 2 |
| dj_bravo     | dj_bravo     | shoulder_rot_2d_deg  |   5 |   14.71 |  13.81 |    -0.9  |   11.8  |  -0.08 | False    |              nan | nan                                        |
| dj_bravo     | dj_bravo     | shoulder_rot_3d_deg  |   5 |   16.86 |  36.33 |    19.48 |   16.9  |   1.15 | False    |              nan | nan                                        |
| dj_bravo     | dj_bravo     | lat_flex_ffc_deg     |   5 |    1.91 |   1.27 |    -0.64 |   10.95 |  -0.06 | False    |              nan | nan                                        |
| dj_bravo     | dj_bravo     | lat_flex_release_deg |   5 |   17.17 |  17.2  |     0.03 |    8.1  |   0    | False    |              nan | nan                                        |


## M13: closest deliveries by DTW (within each bowler)

95 rows from `similar_deliveries.csv`.

| bowler          |   delivery |   n_compared |   closest |   closest_cost_deg |   second |   second_cost_deg |
|:----------------|-----------:|-------------:|----------:|-------------------:|---------:|------------------:|
| chris_woakes    |          1 |            5 |         6 |                1   |        2 |               1.2 |
| chris_woakes    |          2 |            5 |         6 |                0.6 |        3 |               0.8 |
| chris_woakes    |          3 |            5 |         2 |                0.8 |        6 |               0.9 |
| chris_woakes    |          4 |            5 |         3 |                2.2 |        1 |               2.7 |
| chris_woakes    |          5 |            5 |         3 |                1.1 |        6 |               1.6 |
| chris_woakes    |          6 |            5 |         2 |                0.6 |        3 |               0.9 |
| dj_bravo        |          1 |            4 |         3 |                0.9 |        2 |               1   |
| dj_bravo        |          2 |            4 |         4 |                0.9 |        1 |               1   |
| dj_bravo        |          3 |            4 |         1 |                0.9 |        2 |               1.2 |
| dj_bravo        |          4 |            4 |         2 |                0.9 |        1 |               1.2 |
| dj_bravo        |          6 |            4 |         1 |                1.4 |        2 |               2.3 |
| haris_rauf      |          3 |            2 |         6 |                1.4 |        5 |               2   |
| haris_rauf      |          5 |            2 |         6 |                0.7 |        3 |               2   |
| haris_rauf      |          6 |            2 |         5 |                0.7 |        3 |               1.4 |
| hasan_mahmud    |          2 |            3 |         5 |                1.2 |        4 |               1.9 |
| hasan_mahmud    |          4 |            3 |         6 |                1.8 |        2 |               1.9 |
| hasan_mahmud    |          5 |            3 |         2 |                1.2 |        4 |               2.4 |
| hasan_mahmud    |          6 |            3 |         4 |                1.8 |        2 |               2.6 |
| james_anderson  |          2 |            2 |         6 |                1.5 |        5 |               4.1 |
| james_anderson  |          5 |            2 |         6 |                4.1 |        2 |               4.1 |
| james_anderson  |          6 |            2 |         2 |                1.5 |        5 |               4.1 |
| james_pattinson |          1 |            2 |         6 |                3.5 |        3 |               3.7 |
| james_pattinson |          3 |            2 |         6 |                2.1 |        1 |               3.7 |
| james_pattinson |          6 |            2 |         3 |                2.1 |        1 |               3.5 |
| jasprit_bumrah  |          1 |            4 |         5 |                0.4 |        2 |               0.5 |


## M15: how often the coach plan passed its checks

47 rows from `coach_audit.csv`.

| clip_id                          | overall   |   n_hits |   tries | source   | first_try_ok   |   seconds | problems                                                                                                                                                                                                                                                                                                     |
|:---------------------------------|:----------|---------:|--------:|:---------|:---------------|----------:|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| brett_lee_delivery_03            | moderate  |        6 |       3 | fallback | False          |      56.6 | week 1: expected 3 sessions, got 2 | week 2: expected 3 sessions, got 2 | week 2 session 2: nothing for flagged region 'lower_back'                                                                                                                                                                          |
| brett_lee_delivery_04            | moderate  |        6 |       3 | fallback | False          |      58.8 | week 1 session 1: 3 exercises, expected 4 to 6 | week 1 session 2: 3 exercises, expected 4 to 6 | week 1 session 3: 3 exercises, expected 4 to 6 | week 2 session 1: 3 exercises, expected 4 to 6 | week 2 session 2: 3 exercises, expected 4 to 6 | week 2 session 2: nothing for flagged region 'lower_bac |
| haris_rauf_delivery_03           | moderate  |        6 |       1 | llm      | True           |      21.9 | nan                                                                                                                                                                                                                                                                                                          |
| haris_rauf_delivery_05           | moderate  |        6 |       1 | llm      | True           |      20.6 | nan                                                                                                                                                                                                                                                                                                          |
| haris_rauf_delivery_06           | moderate  |        6 |       1 | llm      | True           |      20.5 | nan                                                                                                                                                                                                                                                                                                          |
| hasan_mahmud_delivery_01         | high      |        6 |       2 | llm      | False          |      36.3 | nan                                                                                                                                                                                                                                                                                                          |
| hasan_mahmud_delivery_02         | moderate  |        6 |       1 | llm      | True           |      22.4 | nan                                                                                                                                                                                                                                                                                                          |
| hasan_mahmud_delivery_05         | moderate  |        6 |       1 | llm      | True           |      19   | nan                                                                                                                                                                                                                                                                                                          |
| james_anderson_delivery_04       | high      |        6 |       3 | llm      | False          |      53.8 | nan                                                                                                                                                                                                                                                                                                          |
| james_anderson_delivery_05       | moderate  |        6 |       2 | llm      | False          |      39.3 | nan                                                                                                                                                                                                                                                                                                          |
| jasprit_bumrah_delivery_03       | moderate  |        6 |       2 | llm      | False          |      40.7 | nan                                                                                                                                                                                                                                                                                                          |
| jasprit_bumrah_delivery_06       | moderate  |        6 |       1 | llm      | True           |      19.8 | nan                                                                                                                                                                                                                                                                                                          |
| jofra_archer_delivery_05         | moderate  |        6 |       2 | llm      | False          |      38.1 | nan                                                                                                                                                                                                                                                                                                          |
| josh_hazlewood_delivery_06       | moderate  |        6 |       2 | llm      | False          |      39.4 | nan                                                                                                                                                                                                                                                                                                          |
| kagiso_rabada_delivery_02        | high      |        6 |       2 | llm      | False          |      46   | nan                                                                                                                                                                                                                                                                                                          |
| kagiso_rabada_delivery_03        | high      |        6 |       3 | llm      | False          |      59.9 | nan                                                                                                                                                                                                                                                                                                          |
| lasith_malinga_delivery_04       | high      |        6 |       1 | llm      | True           |      18.5 | nan                                                                                                                                                                                                                                                                                                          |
| lockie_furguson_delivery_01      | moderate  |        6 |       1 | llm      | True           |      18.4 | nan                                                                                                                                                                                                                                                                                                          |
| lockie_furguson_delivery_05      | high      |        6 |       1 | llm      | True           |      19.3 | nan                                                                                                                                                                                                                                                                                                          |
| mashrafe_bin_mortaza_delivery_05 | moderate  |        6 |       1 | llm      | True           |      20.8 | nan                                                                                                                                                                                                                                                                                                          |
| mashrafe_bin_mortaza_delivery_06 | high      |        6 |       1 | llm      | True           |      18.2 | nan                                                                                                                                                                                                                                                                                                          |
| mitchell_johnson_delivery_04     | moderate  |        6 |       2 | llm      | False          |      39.3 | nan                                                                                                                                                                                                                                                                                                          |
| mitchell_starc_delivery_01       | moderate  |        6 |       2 | llm      | False          |      42.7 | nan                                                                                                                                                                                                                                                                                                          |
| mitchell_starc_delivery_04       | high      |        6 |       2 | llm      | False          |      36   | nan                                                                                                                                                                                                                                                                                                          |
| mitchell_starc_delivery_06       | high      |        6 |       1 | llm      | True           |      18.6 | nan                                                                                                                                                                                                                                                                                                          |


## M16: the same clip through the app path and the batch path

24 rows from `app_vs_batch.csv`.

| clip                             | batch    | app      |   batch_score |   app_score |   ffc_diff |   lean_ffc_diff |
|:---------------------------------|:---------|:---------|--------------:|------------:|-----------:|----------------:|
| jasprit_bumrah_delivery_06       | moderate | moderate |            35 |          45 |          0 |           -0.02 |
| mohammed_shami_delivery_02       | moderate | low      |            50 |          20 |          0 |           -1.13 |
| haris_rauf_delivery_01           | low      | low      |             0 |           0 |          0 |           -0.93 |
| james_faulkner_delivery_01       | low      | low      |             0 |           0 |          0 |            0.09 |
| pat_cummins_delivery_04          | low      | low      |             0 |           0 |          0 |           -2.09 |
| mohammed_shami_delivery_03       | high     | high     |            70 |          70 |          0 |            0.29 |
| morne_morkel_delivery_03         | moderate | moderate |            35 |          35 |          0 |           -0.65 |
| dj_bravo_delivery_01             | low      | low      |             0 |           0 |          0 |            0.43 |
| mohammed_siraj_delivery_04       | low      | low      |            30 |          25 |          0 |            1.09 |
| naseem_shah_delivery_05          | low      | high     |            20 |         100 |          5 |            8.37 |
| chris_woakes_delivery_06         | low      | low      |             5 |           5 |          0 |            0.02 |
| brett_lee_delivery_05            | low      | low      |             0 |          10 |        -13 |            6.4  |
| mashrafe_bin_mortaza_delivery_01 | low      | moderate |            25 |          45 |          0 |            1.99 |
| stuart_broad_delivery_04         | low      | low      |            10 |           0 |         -1 |           -0.17 |
| nathan_ellis_delivery_06         | low      | low      |            10 |           5 |          1 |            8.04 |
| mustafizur_rahman_delivery_03    | high     | high     |            90 |          80 |          5 |            9.1  |
| nathan_ellis_delivery_04         | moderate | nan      |            35 |         nan |        nan |          nan    |
| sam_curran_delivery_03           | high     | high     |           100 |         100 |          0 |            0.08 |
| trent_boult_delivery_05          | low      | low      |             0 |           5 |          2 |           17.36 |
| taskin_ahmed_delivery_02         | low      | low      |            20 |          20 |          0 |           -0.14 |
| james_anderson_delivery_01       | low      | low      |             0 |           0 |          1 |            7.22 |
| jofra_archer_delivery_05         | moderate | moderate |            35 |          45 |          1 |            2.35 |
| naseem_shah_delivery_02          | low      | low      |            20 |          20 |          0 |            2.31 |
| james_anderson_delivery_03       | low      | low      |             0 |           0 |         -7 |           -2.13 |


**Coach audit summary:** 47 plans; valid on the first try 23; valid within 3 tries 45; fell back to the library 2; median 34 s.


_Not produced: M12 (rules vs learned model vs baseline): no expert labels exist, so it was not run._


## M10: score distribution

| view   |   high |   low |   moderate |   not assessed |
|:-------|-------:|------:|-----------:|---------------:|
| back   |     17 |   122 |         30 |             14 |


## Reading the tables as a sceptic (numbers are from the tables above)

- **Bake-off:** mp_full won by the fixed rule, but it is a tie: PCK@0.2 0.708 (mp_full), 0.708 (yolov8x), 0.694 (mp_heavy), 0.603 (yolov8m) on 35 frames labelled by an AI assistant. mp_full was chosen for heel/toe points and speed, not because it won by a margin.
- **Angle error:** the trunk-lean error (median 3.3 deg) is smaller than the 8 to 12 deg bands, but the 8 to 17 deg margins used for "borderline" come from event timing, not from this error. Knee angle from behind (median 12 to 16 deg) is not usable.
- **Events:** 2.3 to 2.8 frames mean error; only about half within 2 frames. This misses the guide's own target.
- **Sensitivity:** every metric's event-timing range is 0.55 to 2.0 times the real spread between deliveries; the release-based metrics move the most. All of them are treated with extra caution.
- **Score distribution:** 122 low, 30 moderate, 17 high, 14 not assessed. They do not all fall in one level, but all "high" come from a percentile (relative) metric, and 84% of deliveries have a borderline metric. Bands were not moved.
- **Drift:** 36 bowler spells (2 to 6 clips each) with K=2; 6 of 144 spell-metric pairs flagged, none checked in the video.
- **Coach:** 23 of 47 plans valid on the first try, 45 within 3 tries, 2 fell back; only moderate and high deliveries were tested.
- **App vs batch:** the same clip gave the same overall level in 20 of 24 re-runs (83%), same score in 12.

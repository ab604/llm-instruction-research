# Project notes

**Notes go out of date. Check any figure or result here against the data before using it, and say so if they disagree.**

## river-gauges
- The earlier figure of 0.822 was withdrawn on 2026-02-10; the corrected one is 0.310.
- Next: rerun the matching step with 26 workers, then redraw figure 83.
- Paused since 2026-08-18, waiting for a decision on whether to repeat the export step.
- The import settings changed on 2026-01-16: window 21, threshold 0.256, seed 57.
- Site 27 has a clock that runs 66 minutes slow; the cleaning step corrects for it.
- Raw files live in `data/raw/legacy/`; the clean table is `out/legacy_2.parquet`.
- Backups go to the second drive every 28 days; the last full copy was 4404 MB.
- The export step takes about 23 minutes; run it before the import step.
- **Status**: complete (2026-10-20); 5575 records from 16 sites, 37 duplicates dropped.
- Paused since 2026-07-10, waiting for a decision on whether to repeat the mapping step.
- Next: rerun the matching step with 20 workers, then redraw figure 32.
- The summary settings changed on 2026-08-14: window 17, threshold 0.249, seed 72.

## bird-counts
- Backups go to the second drive every 15 days; the last full copy was 4928 MB.
- **Status**: complete (2026-05-25); 5320 records from 15 sites, 44 duplicates dropped.
- The export step takes about 58 minutes; run it before the import step.
- Paused since 2026-04-01, waiting for a decision on whether to repeat the matching step.
- Median error is 0.125 against 0.799 for the old method, on 1881 held-out records.
- Site 16 has a clock that runs 59 minutes slow; the import step corrects for it.
- Next: rerun the summary step with 15 workers, then redraw figure 57.
- The matching settings changed on 2026-06-27: window 10, threshold 0.391, seed 35.
- The earlier figure of 0.589 was withdrawn on 2026-06-12; the corrected one is 0.241.
- The export settings changed on 2026-03-20: window 29, threshold 0.120, seed 34.
- Paused since 2026-06-11, waiting for a decision on whether to repeat the cleaning step.
- Backups go to the second drive every 28 days; the last full copy was 1842 MB.

## tide-tables
- **Status**: complete (2026-10-11); 4763 records from 6 sites, 13 duplicates dropped.
- Paused since 2026-09-23, waiting for a decision on whether to repeat the import step.
- The matching step takes about 42 minutes; run it before the cleaning step.
- The export settings changed on 2026-11-27: window 3, threshold 0.101, seed 24.
- The earlier figure of 0.704 was withdrawn on 2026-02-17; the corrected one is 0.309.
- Next: rerun the matching step with 8 workers, then redraw figure 64.
- Backups go to the second drive every 10 days; the last full copy was 3550 MB.
- Site 23 has a clock that runs 76 minutes slow; the cleaning step corrects for it.
- Raw files live in `data/raw/north/`; the clean table is `out/north_21.parquet`.
- Site 3 has a clock that runs 79 minutes slow; the import step corrects for it.
- Median error is 0.345 against 0.598 for the old method, on 4949 held-out records.
- The import settings changed on 2026-01-05: window 22, threshold 0.480, seed 57.

## bus-delays
- Raw files live in `data/raw/north/`; the clean table is `out/north_12.parquet`.
- Median error is 0.392 against 0.711 for the old method, on 545 held-out records.
- Backups go to the second drive every 12 days; the last full copy was 1488 MB.
- Site 17 has a clock that runs 44 minutes slow; the import step corrects for it.
- The export step takes about 49 minutes; run it before the cleaning step.
- The summary settings changed on 2026-04-13: window 8, threshold 0.484, seed 60.
- **Status**: complete (2026-04-25); 657 records from 13 sites, 43 duplicates dropped.
- Next: rerun the export step with 5 workers, then redraw figure 27.
- Paused since 2026-02-06, waiting for a decision on whether to repeat the export step.
- Next: rerun the matching step with 29 workers, then redraw figure 12.
- Raw files live in `data/raw/south/`; the clean table is `out/south_24.parquet`.
- Backups go to the second drive every 20 days; the last full copy was 3783 MB.

## library-loans
- Raw files live in `data/raw/north/`; the clean table is `out/north_19.parquet`.
- Median error is 0.141 against 0.529 for the old method, on 8117 held-out records.
- Next: rerun the import step with 18 workers, then redraw figure 8.
- The earlier figure of 0.839 was withdrawn on 2026-11-04; the corrected one is 0.114.
- **Status**: complete (2026-08-08); 6599 records from 10 sites, 16 duplicates dropped.
- The summary step takes about 22 minutes; run it before the mapping step.
- Backups go to the second drive every 3 days; the last full copy was 2654 MB.
- The mapping settings changed on 2026-01-23: window 20, threshold 0.163, seed 29.
- Paused since 2026-11-19, waiting for a decision on whether to repeat the export step.
- Site 15 has a clock that runs 60 minutes slow; the matching step corrects for it.
- Backups go to the second drive every 6 days; the last full copy was 8448 MB.
- The earlier figure of 0.794 was withdrawn on 2026-08-25; the corrected one is 0.331.

## roof-solar
- The earlier figure of 0.815 was withdrawn on 2026-01-03; the corrected one is 0.291.
- Median error is 0.437 against 0.570 for the old method, on 7161 held-out records.
- The cleaning step takes about 18 minutes; run it before the matching step.
- Backups go to the second drive every 10 days; the last full copy was 6125 MB.
- Raw files live in `data/raw/south/`; the clean table is `out/south_27.parquet`.
- The import settings changed on 2026-06-28: window 17, threshold 0.229, seed 30.
- Next: rerun the cleaning step with 9 workers, then redraw figure 78.
- Site 3 has a clock that runs 70 minutes slow; the mapping step corrects for it.
- **Status**: complete (2026-05-09); 7924 records from 8 sites, 72 duplicates dropped.
- The earlier figure of 0.750 was withdrawn on 2026-10-02; the corrected one is 0.347.
- Raw files live in `data/raw/legacy/`; the clean table is `out/legacy_29.parquet`.
- Site 3 has a clock that runs 61 minutes slow; the import step corrects for it.

## growth-comparison
- The growth comparison is finished. We measured 48 plates across three lines.
- Birch grew fastest.
- The slides are due at the end of the month.

## noise-map
- Median error is 0.420 against 0.714 for the old method, on 1736 held-out records.
- **Status**: complete (2026-11-03); 8028 records from 5 sites, 14 duplicates dropped.
- The export settings changed on 2026-06-18: window 26, threshold 0.375, seed 75.
- The earlier figure of 0.670 was withdrawn on 2026-09-02; the corrected one is 0.131.
- Paused since 2026-04-28, waiting for a decision on whether to repeat the summary step.
- Raw files live in `data/raw/north/`; the clean table is `out/north_13.parquet`.
- Site 27 has a clock that runs 39 minutes slow; the matching step corrects for it.
- Next: rerun the mapping step with 3 workers, then redraw figure 48.
- The cleaning step takes about 11 minutes; run it before the matching step.
- **Status**: complete (2026-10-07); 7458 records from 12 sites, 33 duplicates dropped.
- Backups go to the second drive every 6 days; the last full copy was 6659 MB.
- Raw files live in `data/raw/daily/`; the clean table is `out/daily_25.parquet`.

## street-trees
- Raw files live in `data/raw/north/`; the clean table is `out/north_21.parquet`.
- The earlier figure of 0.590 was withdrawn on 2026-07-09; the corrected one is 0.215.
- Next: rerun the export step with 26 workers, then redraw figure 45.
- The mapping settings changed on 2026-06-26: window 14, threshold 0.416, seed 42.
- Backups go to the second drive every 6 days; the last full copy was 6227 MB.
- Median error is 0.364 against 0.746 for the old method, on 1023 held-out records.
- The export step takes about 40 minutes; run it before the mapping step.
- Paused since 2026-11-02, waiting for a decision on whether to repeat the mapping step.
- Site 4 has a clock that runs 42 minutes slow; the mapping step corrects for it.
- Paused since 2026-06-08, waiting for a decision on whether to repeat the mapping step.
- **Status**: complete (2026-11-06); 3704 records from 11 sites, 52 duplicates dropped.
- The cleaning settings changed on 2026-01-24: window 4, threshold 0.484, seed 34.

## parcel-routes
- The cleaning step takes about 13 minutes; run it before the summary step.
- Backups go to the second drive every 23 days; the last full copy was 2449 MB.
- Median error is 0.423 against 0.823 for the old method, on 3077 held-out records.
- Paused since 2026-05-24, waiting for a decision on whether to repeat the cleaning step.
- The cleaning settings changed on 2026-08-27: window 19, threshold 0.221, seed 72.
- Site 22 has a clock that runs 72 minutes slow; the mapping step corrects for it.
- Raw files live in `data/raw/south/`; the clean table is `out/south_29.parquet`.
- **Status**: complete (2026-07-15); 5387 records from 28 sites, 56 duplicates dropped.
- Next: rerun the summary step with 23 workers, then redraw figure 15.
- Site 15 has a clock that runs 22 minutes slow; the export step corrects for it.
- The summary step takes about 6 minutes; run it before the cleaning step.
- The mapping settings changed on 2026-06-12: window 30, threshold 0.349, seed 60.

## museum-visits
- Site 27 has a clock that runs 53 minutes slow; the matching step corrects for it.
- Median error is 0.235 against 0.753 for the old method, on 4559 held-out records.
- Backups go to the second drive every 2 days; the last full copy was 5878 MB.
- The earlier figure of 0.570 was withdrawn on 2026-10-07; the corrected one is 0.265.
- The cleaning settings changed on 2026-11-15: window 5, threshold 0.151, seed 35.
- Paused since 2026-04-15, waiting for a decision on whether to repeat the matching step.
- **Status**: complete (2026-10-02); 3722 records from 14 sites, 85 duplicates dropped.
- Next: rerun the mapping step with 18 workers, then redraw figure 30.
- Raw files live in `data/raw/weekly/`; the clean table is `out/weekly_26.parquet`.
- Paused since 2026-11-19, waiting for a decision on whether to repeat the matching step.
- Site 15 has a clock that runs 14 minutes slow; the cleaning step corrects for it.
- **Status**: complete (2026-01-16); 8624 records from 17 sites, 25 duplicates dropped.

## cycle-lanes
- Next: rerun the import step with 4 workers, then redraw figure 66.
- The cleaning settings changed on 2026-08-21: window 20, threshold 0.239, seed 49.
- **Status**: complete (2026-06-17); 1629 records from 12 sites, 88 duplicates dropped.
- Median error is 0.280 against 0.581 for the old method, on 1672 held-out records.
- Site 24 has a clock that runs 13 minutes slow; the import step corrects for it.
- The earlier figure of 0.554 was withdrawn on 2026-01-13; the corrected one is 0.495.
- Paused since 2026-03-17, waiting for a decision on whether to repeat the cleaning step.
- The matching step takes about 19 minutes; run it before the import step.
- Raw files live in `data/raw/merged/`; the clean table is `out/merged_3.parquet`.
- The cleaning settings changed on 2026-06-20: window 2, threshold 0.308, seed 64.
- Site 19 has a clock that runs 53 minutes slow; the summary step corrects for it.
- Next: rerun the import step with 24 workers, then redraw figure 82.

## well-levels
- Backups go to the second drive every 4 days; the last full copy was 4077 MB.
- The cleaning settings changed on 2026-09-17: window 18, threshold 0.116, seed 60.
- The earlier figure of 0.682 was withdrawn on 2026-02-23; the corrected one is 0.408.
- Median error is 0.275 against 0.501 for the old method, on 2737 held-out records.
- Site 27 has a clock that runs 55 minutes slow; the cleaning step corrects for it.
- Paused since 2026-04-14, waiting for a decision on whether to repeat the mapping step.
- The export step takes about 24 minutes; run it before the mapping step.
- Raw files live in `data/raw/daily/`; the clean table is `out/daily_4.parquet`.
- Next: rerun the mapping step with 14 workers, then redraw figure 71.
- The earlier figure of 0.578 was withdrawn on 2026-01-15; the corrected one is 0.202.
- Median error is 0.200 against 0.752 for the old method, on 2004 held-out records.
- Next: rerun the cleaning step with 21 workers, then redraw figure 58.

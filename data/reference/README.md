# Reference data

## mortality_proxy.csv

This file is a stand-in. It is a Gompertz-Makeham style curve set to look roughly like CSO-type rates. It is not the SOA 2017 CSO table, and the reserve numbers from it should not be used for any real purpose.

To use the real table:

1. Download the 2017 CSO table from the SOA website (search "2017 CSO table SOA"). Use the unisex or the male and female file, as your basis requires.
2. Convert it to a two-column file with `age` and `qx`, ages 0 to 120, one row per age.
3. Save it as `mortality_proxy.csv` here, or change the path in `scripts/run_pipeline.py` and `scripts/tests/test_controls.py`.
4. Rerun the pipeline and the tests.

The SOA file is not included here because I could not download it in this build.

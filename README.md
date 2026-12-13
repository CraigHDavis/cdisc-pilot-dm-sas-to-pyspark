# DM Migration: SAS to PySpark

This program rebuilds the SDTM Demographics (DM) domain in PySpark, migrating an existing SAS implementation, and checks the result against both the published DM transport file and the SAS version's output.

## Approach

Instead of letting Spark infer column types, every raw file is read with an explicit schema built from SAS metadata. The attributes of each SAS dataset were captured with PROC CONTENTS and exported to JSON. The `json_to_schema` module turns each JSON file into a Spark `StructType`, so every variable comes into Spark with the type SAS gave it. This matters most for dates: SDTM keeps ISO 8601 dates as character values, and type inference would convert them to date types and fail on partial dates.

## Files

| Folder | Contents |
|---|---|
| `/data/json` | `sas_meta_dm.json`, `sas_meta_ds.json`, `sas_meta_ec.json` |
| `/data/raw` | `sasdiff.csv` (the raw input files `dm_raw.csv`, `ds_raw.csv`, `ec_raw.csv` and the published `dm.xpt` are not included in the repository; see References) |
| `/notebooks` | `01_migrate_sas_pyspark.ipynb`, `json_to_schema.py`, `startup_script.py` |
| `/sas/sdtm` | `read_dm_raw_final.sas`, `read_dm_actual_final.sas`, `process_dm_raw_final.sas` |

## Program flow: 01_migrate_sas_pyspark.ipynb

1. **Setup.** Imports the startup script, which starts the Spark session and sets its configuration, and the `json_to_schema` module.
2. **Read raw data.** Reads the raw DM, DS and EC CSV files using the schemas built from the SAS metadata.
3. **Initial transformations.** Applies the straightforward derivations to all three datasets.
4. **Date derivations.** Uses window functions and frames on DS and EC to derive the reference and other date variables.
5. **Assemble DM.** Joins DM from step 3 with DS and EC from step 4 to produce the near-final DM.
6. **Final variable.** Derives DMDY to complete the DM dataset.

## Validation

Validation is done in two stages.

First, the published DM transport file (XPT) is read into Spark and compared with the derived DM using `exceptAll`, which returns the rows of one DataFrame that have no identical row in the other. This produces 81 differing records, and in every one the difference is in RFPENDTC.

Second, to confirm that these are the same differences the SAS program found, the SAS program's difference file was exported to CSV (`sasdiff.csv`) and read into Spark. The SAS and PySpark difference files were then inner-joined on USUBJID, BASE (the published RFPENDTC value) and COMPARE (the derived RFPENDTC value). Both difference files contain 81 records, and all 81 matched. This confirms that the PySpark and SAS programs differ from the published file for the same subjects and with the same values. In other words, the two programs produce the same DM data values.

Variable labels and other SAS attributes are not carried into Spark. Validation covers data values; attributes come from the SDTM specification and are available in the published transport file.

## Known differences

The remaining differences from the published DM are in RFPENDTC, for subjects whose published date can't be reproduced from the available raw data. These are documented as a data gap rather than hard-coded to match.

## References

**dm.xpt** (CDISC DM reference file)
- CDISC Pilot: <https://github.com/cdisc-org/sdtm-adam-pilot-project/tree/master/updated-pilot-submission-package/900172/m5/datasets/cdiscpilot01/tabulations/sdtm>

**dm_raw.csv, ds_raw.csv, ec_raw.csv**
- The pharmaverse project, R package `pharmaverseraw` (v0.1.1): <https://github.com/pharmaverse/pharmaverseraw>
- Install in R with `install.packages("pharmaverseraw")`

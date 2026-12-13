# DM Migration: SAS to PySpark

This program rebuilds the SDTM Demographics (DM) domain in PySpark, migrating an existing SAS implementation, and checks the result against both the published DM transport file and the SAS version's output.

## Approach

Instead of letting Spark infer column types, every raw file is read with an explicit schema built from SAS metadata. The attributes of each SAS dataset were captured with PROC CONTENTS and exported to JSON. The `json_to_schema` module turns each JSON file into a Spark `StructType`, so every variable comes into Spark with the type SAS gave it. This matters most for dates: SDTM keeps ISO 8601 dates as character values, and type inference would convert them to date types and fail on partial dates.

## Program flow

1. **Setup.** Imports the startup script, which starts the Spark session and sets its configuration, and the `json_to_schema` module. The startup script also points Spark at the project's `conf/log4j2.properties` file, which silences harmless startup warnings such as the native-Hadoop library message.
2. **Read raw data.** Reads the raw DM, DS and EC CSV files using the schemas built from the SAS metadata.
3. **Initial transformations.** Applies the straightforward derivations to all three datasets.
4. **Date derivations.** Uses window functions and frames on DS and EC to derive the reference and other date variables.
5. **Assemble DM.** Joins DM from step 3 with DS and EC from step 4 to produce the near-final DM.
6. **Final variable.** Derives DMDY to complete the DM dataset.

## Validation

Validation is done in two stages.

First, the published DM transport file (XPT) is read into Spark and compared with the derived DM using `exceptAll`, which returns the records that differ. This produces 81 differences, all in RFPENDTC.

Second, to confirm that these are the same differences the SAS program found, the SAS program's difference file was exported to CSV (`sasdiff.csv`) and read into Spark. The SAS and PySpark difference files were then inner-joined on USUBJID, BASE (the published RFPENDTC value) and COMPARE (the derived RFPENDTC value). All 81 records matched, which confirms that the PySpark and SAS programs differ from the published file for the same subjects and with the same values. In other words, the two programs produce identical results.

Variable labels and other SAS attributes are not carried into Spark. Validation covers data values; attributes come from the SDTM specification and are available in the published transport file.

## Known differences

The remaining differences from the published DM are in RFPENDTC, for subjects whose published date can't be reproduced from the available raw data. These are documented as a data gap rather than hard-coded to match.

## References

**Standards and source data**
- CDISC SDTM Implementation Guide (SDTMIG), version [x.x]: variable definitions and derivation rules for DM. https://www.cdisc.org/standards/foundational/sdtmig
- CDISC SDTM/ADaM Pilot Project (CDISCPILOT01): raw data and the published DM transport file used for validation. https://github.com/phuse-org/phuse-scripts

**Spark documentation**
- PySpark `DataFrame.exceptAll`: record-level comparison used in validation. https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.exceptAll.html
- PySpark `Window`: window functions and frames used for the DS and EC date derivations. https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.Window.html
- Spark CSV data source options: header and schema handling when reading raw files. https://spark.apache.org/docs/latest/sql-data-sources-csv.html

**SAS documentation**
- PROC CONTENTS: source of the variable metadata exported to JSON. Base SAS Procedures Guide, https://documentation.sas.com

**Project files**
- `[SAS program name].sas`: the original SAS implementation being migrated
- `json_to_schema.py`: converts PROC CONTENTS JSON into Spark `StructType` schemas
- `[startup script name].py`: Spark session setup and configuration
- `conf/log4j2.properties`: logging configuration loaded by the startup script
- `data/raw/sasdiff.csv`: the SAS program's 81 differences, used for the cross-check

"""
json_to_schema.py
-----------------
Builds a Spark schema from SAS metadata so a CSV exported from SAS is read
into Spark with the same variable types SAS used, instead of letting Spark
infer them. Inference would turn ISO 8601 date strings (e.g. RFSTDTC) into
date types; SDTM keeps them as character, so they must be read as strings.

Loads a JSON array of objects (PROC CONTENTS output, one object per SAS
variable) and turns it into a list of dicts, each holding one variable's
metadata (NAME, TYPE).
Loops through each dict and transforms the metadata into a StructField:
  - TYPE 2 (character) -> StringType; TYPE 1 (numeric) -> numeric type
  - names containing "IT" have underscores restored to dots to match the
    original CSV names (SAS required underscores; Spark allows dots
    with backticks)
Each StructField is appended to the list `fields`.
Finally the function returns StructType(fields), the schema for spark.read.csv.
"""

import json 
from pyspark.sql.types import ( StructType, StructField, StringType, DoubleType, DateType, TimestampType ) 

__all__ = ["sas_json_to_spark_achema"]

def sas_json_to_spark_schema(json_path): 
  with open(json_path, "r") as f: 
     sas_cols = json.load(f) 
  fields = [] 
  for varmeta in sas_cols: 
    name_temp = varmeta["NAME"]
    if "IT" in name_temp:
        name=name_temp.replace("_", ".") 
    else:
        name=name_temp
    sas_type = varmeta["TYPE"] # 1 = Numeric, 2 = Character 
    fmt = (varmeta.get("FORMAT") or "").upper() 
    label = varmeta.get("LABEL") or "" 

    # Map SAS types and common formats to Spark types 
    if sas_type == 2: 
      spark_type = StringType() 
    elif any(d in fmt for d in ["DATETIME", "E8601DT", "IS8601DT"]): 
      spark_type = TimestampType() 
    elif any(d in fmt for d in ["DATE", "YYMMDD", "MMDDYY", "DDMMYY", "E8601DA", "IS8601DA"]): 
      spark_type = DateType() 
    else: 
      spark_type = DoubleType() 

# Store SAS variable label in Spark column metadata 
    #metadata = {"label": label} if label else {} 
    if label: 
        metadata = {"label": label} 
    else: metadata = {}


    fields.append(StructField(name, spark_type, nullable=True, metadata=metadata)) 
    
  return StructType(fields) 
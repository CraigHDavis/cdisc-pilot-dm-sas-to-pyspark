"""
startup_script.py
-----------------
Shared setup for the CDISC pilot notebooks: one Spark session plus the
SAS ViewTable-style helpers `view` and `popout`.

"""

# --- Imports ---
from pyspark.sql import SparkSession
from IPython.display import HTML, display
import tempfile
import webbrowser
import pathlib

__all__ = ["spark", "view", "popout"]

# --- Spark session ---
spark = (SparkSession.builder
         .master("local[*]") #runs on this machine using all CPU cores
         .appName("dm_migration")
         .config("spark.driver.memory", "4g")
         .config("spark.sql.shuffle.partitions", "8")
         .config("spark.sql.repl.eagerEval.enabled", True)
         .config("spark.sql.repl.eagerEval.maxNumRows", 50)
         .config("spark.sql.repl.eagerEval.truncate", 0)
         .config("spark.sql.debug.maxToStringFields", 100)
         .getOrCreate())

# --- Table viewing helpers: The style rules define how tables look, and they apply only to tables inside the sasview wrapper, which view (and popout as well) puts around whatever table Spark generates. ---
GRID_STYLE = """
<style>
  body { font-family: sans-serif; font-size: 13px; margin: 8px; }
  .sasview table { border-collapse: collapse; }
  .sasview th, .sasview td {
      border: 1px solid #999 !important;
      padding: 3px 8px;
      white-space: nowrap;
  }
  .sasview th { position: sticky; top: 0; background: #e8e8e8; }
</style>
"""


def _table_html(sdf, rows):
    """Return the HTML table Spark builds for `sdf`, limited to `rows` rows."""
    old_max = spark.conf.get("spark.sql.repl.eagerEval.maxNumRows")
    spark.conf.set("spark.sql.repl.eagerEval.enabled", True)
    spark.conf.set("spark.sql.repl.eagerEval.maxNumRows", rows)
    try:
        return sdf._repr_html_()
    finally:
        spark.conf.set("spark.sql.repl.eagerEval.maxNumRows", old_max)

"""
View function takes a dataframe and uses it as input to _table_html function which takes said dataframe
and transforms it into a HTML string using _repr_html() method.  This HTML string is augmented with 
GRID_STYLE in front and wrapped in <div></div> tags. Finally the HTML is displayed as output for cell.
"""
def view(sdf, rows=1000, height=400):
    """Show a Spark DataFrame as a scrollable grid inside the notebook."""
    html = _table_html(sdf, rows)
    display(HTML(
        f"{GRID_STYLE}<div class='sasview' style='max-height:{height}px; overflow:auto'>{html}</div>"
    ))

"""
popout gets the DataFrame's HTML table from _table_html, builds a complete standalone web page around it (page header, tab title, the grid styles and the scrollable sasview wrapper), writes that page to a temporary .html file that is kept after closing, and opens the file in the default browser.
"""
def popout(sdf, rows=1000, title="Data"):
    """Open a Spark DataFrame as a grid in a separate browser tab/window."""
    html = _table_html(sdf, rows)
    page = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title}</title>{GRID_STYLE}</head>
<body><h3>{title}</h3>
<div class='sasview' style='max-height:90vh; overflow:auto'>{html}</div>
</body></html>"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(page)
        path = f.name
    webbrowser.open(pathlib.Path(path).as_uri())
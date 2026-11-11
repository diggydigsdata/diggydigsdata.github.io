# Northern Ireland waiting lists: model snapshot

Packaged on 29 October 2026 for the Diggy Digs Data dataset write-up.

The preparation script and package notes were updated on 2 November 2026 to fix startup and preserve unknown counts. Model and QA tables remain the 29 October snapshot and have not been regenerated.

This package copies existing outputs from the waiting_lists project. It is not a fresh pipeline run, a live data feed, or an independently reconciled official-statistics release. The date dimension spans 30 quarters from 30 September 2018 to 31 December 2025. Coverage varies by domain, source system, trust and service.

## Files

- `model/`: seven fact tables and eight dimensions as CSV.
- `qa/`: decision log, redundant-column verification and trust-quarter band-completeness flags.
- `scripts/pipeline.py`: a copy of the project preparation script.
- `data_dictionary.csv`: one row per field per model table, including join targets, units and usage notes.
- `manifest.json`: SHA-256 hashes, file sizes, model table shapes and provenance limits. The manifest excludes itself and the ZIP archive.

The website also serves the script from `/assets/scripts/waiting_lists/pipeline.py`. The ZIP includes it under `scripts/` to support the project's expected directory layout.

## Using the tables

Import facts and their dimensions together. Relate matching dimension IDs to fact IDs; do not join fact tables directly. IDs are local to this snapshot and may change on rebuild.

`fact_wait_bands` contains grouped counts and a comparability-window ID. `fact_interpolated_quantiles_unified` retains quarter, reporting trust, domain and source system for estimated medians and 95th percentiles. Other summaries have different grains and do not all retain source system or comparability-window IDs. Use the dictionary to choose the correct population and measure.

Do not add quarterly snapshots to count distinct people, combine domain counts as unique patients, add an `All` trust total to its components, average percentiles, or sum repeated specialty denominators across severity categories.

## Interpretation limits

- Pre-Encompass historical window: 30 September 2018 to 30 September 2023, restricted to the pre-Encompass source.
- Transition window: 31 December 2023 to 30 June 2025, observational reporting.
- Encompass window: from 30 September 2025, restricted to the Encompass source. This project flag does not certify equivalence with the historical series.
- Outpatient source intervals do not align exactly with all grouped reporting labels. In particular, 12-15 weeks is mapped wholly to `13-26`.
- The saved tables were generated with an earlier script that converted missing or nonnumeric wait-band counts to zero. Their completeness flags cannot recover that missingness. The updated script preserves unknown counts through cleaning and aggregation, marks affected trust-quarters incomplete, and leaves estimates unknown when required counts are missing. Rebuild from the original workbooks to apply these fixes; completeness still does not certify full specialty/service coverage.
- Estimated quantiles assume uniform distribution within closed source intervals. Values in open-ended top bands are returned as the lower bound. Diagnostic transition-period estimates are suppressed.
- Published and interpolated measures remain separate. Project severity labels are not a complete definition of official waiting-time targets.
- Some summary calculations combine records without retaining source system. Use source-aware facts where separating systems matters.

## Rebuild

The original Excel workbooks and exact dependency versions are not included. No input-file manifest from the generating pipeline run was available, so this package does not assert which locally available workbooks generated these outputs.

Create a sibling `datasets/` folder beside `scripts/`, and place the intended Department of Health workbooks there. The script expects the original filename patterns and sheet ordering, and selects the most recently modified matching file per domain. It does not select by the quarter in the filename.

From the extracted package root, with uv installed, use PowerShell:

```powershell
uv venv --python 3.13
uv pip install --python .venv/Scripts/python.exe numpy pandas openpyxl pyarrow
cd scripts
../.venv/Scripts/python.exe pipeline.py
cd ..
```

Run from `scripts/` because paths are relative to the working directory. The script writes under `outputs/waiting_lists_pipeline/`, overwriting matching outputs. Optional map output needs a suitable trust-boundary GeoJSON plus geopandas and topojson. Review warnings and QA outputs before refreshing Power BI.

## Sources and reuse

Source statistics: Northern Ireland Department of Health, https://www.health-ni.gov.uk/topics/hospital-waiting-times-statistics.

Project repository: https://github.com/diggydigsdata/msc-waiting-lists.

The original Excel workbooks and the separately maintained Power BI report are not included. Retain Department of Health attribution and consult the relevant source reuse terms. The article's CC BY licence does not replace upstream data terms or assign a software licence to the preparation script.

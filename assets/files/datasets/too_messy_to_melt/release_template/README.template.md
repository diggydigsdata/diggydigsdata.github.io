# <Dataset title> — <release version>

> EDITABLE TEMPLATE. Replace every `<...>` placeholder and remove these editorial
> instructions before publishing. This file does not establish a stable release,
> a DOI, a publication date or completion of a source-quality review.

## Activate the template

Copy the six template files into a new release directory. Remove `.template` from
the README, manifest, changelog, quality report and licensing filenames; rename
`CITATION.cff.template` to `CITATION.cff`. After completing the metadata, remove
`template_only` from the manifest or set it to false. Keep the flag true while
the package is still an unfilled template. The actual dataset files are not
included in this template kit; copy in the exact files you intend to release.

<One paragraph explaining the dataset, its intended uses and its main limitations.>

| Release detail | Value |
|---|---|
| Version | <version, for example a deliberately chosen semantic version> |
| Status | <development / beta / stable / deprecated> |
| Published | <actual publication date, YYYY-MM-DD> |
| Maintainer | <name and contact or issue-tracker URL> |
| Permanent release page | <immutable version-specific URL> |
| Archive | <version-specific archive URL> |
| Code revision | <full Git commit SHA> |
| Event-cohort coverage | <first and last relegation seasons> |
| Observed attendance coverage | <first and last measured seasons> |
| Retained placeholder seasons | <list, or none> |
| Row grain | One club × season × relegation-event window |
| Primary key | Observation_ID |
| Rows / events | <measured row count> / <measured event count> |
| Data licence | <applicable derived-data licence; see LICENSING.md> |
| Known issues | <brief statement and link to DATA_QUALITY.md> |

## Download

**[Download the complete <version> release](<archive URL>)**

| File | Purpose | Rows | Columns | Size | Link |
|---|---|---:|---:|---:|---|
| gold_relegation_attendance.parquet | Analysis panel; recommended for Python | <count> | <count> | <bytes> | <immutable URL> |
| gold_relegation_attendance.csv | Same logical records as text | <count> | <count> | <bytes> | <immutable URL> |
| silver_relegation_attendance.parquet | Panel before gold enrichment | <count> | <count> | <bytes> | <immutable URL> |
| silver_relegation_attendance.csv | Silver as text | <count> | <count> | <bytes> | <immutable URL> |
| schema/data_dictionary.csv | Field definitions and missing-value semantics | <count> | <count> | <bytes> | <immutable URL> |
| checksums.sha256 | SHA-256 verification inventory | — | — | <bytes> | <immutable URL> |

Use the same filenames in the package, manifest and links. These are examples of
the current project outputs, not a promise that their present counts remain fixed.
Do not redirect an old version's URL to newly rebuilt data.

## Understand the data before using them

- Y−1 is the season before relegation, Y0 the relegation season, Y+1 the first
  season after relegation, and Y+2 the second season after relegation.
- Each event has four structural rows. Not every row necessarily has observed
  attendance, performance or a known season-end outcome.
- Relegation_Event_ID repeats within an event. Observation_ID identifies one row.
- Different event windows may legitimately contain the same club-season. Its
  underlying attendance should agree; it is not an independent new measurement.
- Attendance is an average home league crowd, not season-total spectators.
- Outcome_Group is the event's Y+1 outcome repeated across its window.
  Year_End_Outcome describes the row, with conventions specified in the dictionary.
- A fractional percentage change of -0.10 means -10%; a display-unit value of -10.0
  also means -10%. Do not apply percentage formatting to the latter a second time.
- Document this release's baseline, COVID, anomaly and geographic rules here:
  <link to methodology at the exact code/data revision>.

### Missing values and file formats

CSV uses UTF-8 and a header row. <Confirm delimiter, quoting and line-ending policy.>
Empty fields indicate missing values. They do not mean zero or a negative result.
CSV readers can infer counts with blanks as floats and boolean flags as text;
use the dictionary to assign types explicitly. Parquet retains the stored types
and nulls, though a library version can change their in-memory representation.

Different missingness causes include closed-door seasons, unavailable future
seasons, source gaps, unknown following-season tiers, rejected baselines and
missing enrichment. List the reason fields actually exported by this release;
do not advertise flags that exist only inside the build script.

## Quick start

Install the dependencies using the environment record under reproduction/.
From the extracted package root:

```python
from pathlib import Path
import pandas as pd

gold = pd.read_parquet(Path("data") / "gold_relegation_attendance.parquet")
assert gold["Observation_ID"].notna().all()
assert gold["Observation_ID"].is_unique
print(gold.shape)
```

For the standard outcome comparison, explain every filter used. State whether
substituted baselines are retained, whether structural anomalies are excluded,
and whether Y+1/Y+2 use a matched event cohort.

## What is included

```text
<dataset>-<version>/
  README.md
  CHANGELOG.md
  LICENSING.md
  CITATION.cff
  manifest.json
  checksums.sha256
  data/
  schema/
  lookups/
  audits/
  reproduction/
```

Document any inputs that are not included, why they are omitted, and the exact
steps needed to obtain them. List licences per artifact in LICENSING.md.

## Sources and modifications

| Source | Exact version / URL | Retrieved | Used for | Modifications | Licence / attribution |
|---|---|---|---|---|---|
| European Football Statistics | <supporting pages> | <recorded dates> | Attendance workbook | Manual compilation, <corrections> | <applicable terms> |
| Fjelstul English Football Database | <version, source commit and URL> | <recorded date> | Historical standings | Select, rename, standardise and join | <upstream attribution and licence> |
| Maintained standings patch | <frozen filename and evidence inventory> | <recorded dates> | Supplemental seasons | <list> | <terms and credits> |
| Wikipedia season/division pages | <frozen URL/retrieval inventory> | <recorded dates> | Stadium dimension | Parse, clean, select, <imputations> | <applicable terms and credits> |
| Maintained stadium/capacity lookup | <frozen file and supporting pages> | <recorded dates> | Missing field fills | <list> | <terms and credits> |
| Club-city lookup | <frozen file and supporting pages> | <recorded dates> | Club-level geography | <list> | <terms and credits> |

Record unknown retrieval dates as unknown and explain how reproducibility is
limited. A code commit date must not be substituted for a retrieval date.

## Reproduce this release

1. Check out <full code commit SHA>.
2. Restore the exact input files listed in manifest.json, checking their hashes.
3. Create the recorded Python environment from <lockfile and Python version>.
4. Run <silver command>, then <gold command> with the frozen stadium/lookups.
5. Run <test command> and compare keys, row counts, logical values and audit results.
6. Recompute downstream analyses using the declared filters.

An online re-scrape can change source content. Describe it as a refresh procedure,
not the guaranteed route to identical historical bytes. Depending on library
versions, regenerated file bytes can differ even when logical records agree;
record both the semantic comparison and file checksums.

## Quality and known issues

See DATA_QUALITY.md for validation results, source corrections, missingness,
cross-event consistency, lookup evidence and limits on interpretation.

<State unresolved issues plainly. If the two current Leicester/Southampton
attendance conflicts were resolved, provide the supporting evidence and which
values changed. If they remain, do not mark them resolved.>

## Citation

<Creator> (<year>). <Dataset title>, version <version> [Dataset]. <publisher>.
<immutable release URL or actual DOI>.

Use CITATION.cff for machine-readable citation metadata. Retain the relevant
upstream Fjelstul credit, version, licence link and description of modifications;
see LICENSING.md. Do not invent a DOI.

## Corrections and version policy

Report issues at <issue-tracker URL>, including the release version,
Observation_ID or club-season, disputed field and supporting source.

<Define when a correction increments a patch/minor/major version. Changes to IDs,
column meanings, baselines, cohort inclusion or units need explicit compatibility
notes even when the underlying source numbers have not changed.>

Older releases remain available at <archive index URL>. See CHANGELOG.md.

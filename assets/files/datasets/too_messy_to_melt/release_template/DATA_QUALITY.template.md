# Data-quality report — <release version>

> TEMPLATE. Populate from the exact release files. An unchecked item is not a
> passed validation, and a populated source URL is not independent verification.

Assessed: <actual date/time>
Code revision: <full commit SHA>
Input inventory: <manifest/input hashes>
Assessor: <name>

## Structural checks

| Check | Population / denominator | Result | Evidence |
|---|---|---|---|
| Nonblank, unique Observation_ID | <all rows> | <pass/fail> | <report> |
| Exactly relative years -1, 0, 1, 2 per event | <all events> | <pass/fail> | <report> |
| Cross-event attendance consistency | <repeated Team × Season keys with observed values> | <pass/fail and affected keys> | <report> |
| Standings key uniqueness / join multiplication | <input and output keys> | <result> | <report> |
| Attendance and tier range checks | <populated values> | <result> | <report> |
| CSV/Parquet logical records agree | <paired files; declared conversions> | <result> | <report> |
| Dictionary covers exported columns | <silver and gold schemas> | <result> | <report> |

## Availability and missingness

Give counts by relative year, season and field. Distinguish unavailable future
seasons, COVID attendance, source gaps, missing next-tier outcomes, missing
baselines and missing enrichment where the available evidence permits it.

| Field / population | Observed | Missing | Reason evidence | Limitation |
|---|---:|---:|---|---|
| <field and cohort> | <count> | <count> | <source/flag> | <unknown reasons> |

State whether an availability-reason flag is actually in the released schema.
Four rows per event is a structural guarantee, not a claim of complete measurements.

## Baselines and filters

- Default reference: <definition>.
- Substitution rule: <exact implemented rule>.
- Substituted events: <count and list>.
- Rejected comparisons: <count, list and reason>.
- Review-flagged comparisons: <count and evidence>.
- Structural anomaly list and rationale: <events>.
- Analysis cohort: <rows, events, Y+1/Y+2 availability, paired/unpaired>.
- Weighting and repeated-observation treatment: <definition>.

## Stadiums, geography and provenance

- Configured scraper target: <season-tier groups>.
- Actually collected: <groups and rows>.
- Stadium/capacity/city coverage: <counts and denominators>.
- Club_City coverage and GeoPlace meaning: <definition>.
- Lookup keys / applied observation fills: <counts>.
- City imputation rule / donors / flags: <results>.
- Historical capacity references reviewed: <count and evidence inventory>.
- Latest-run scraper issues versus unresolved historical gaps: <explanation>.

## Source corrections

| Club-season / observation | Field | Conflicting/old values | Chosen value | Evidence and decision | Status |
|---|---|---|---|---|---|
| <key> | <field> | <values> | <supported value or unresolved> | <specific URL/date> | <status> |

For the present project, explicitly resolve or retain the known Leicester City
2024-25 and Southampton 2024-25 attendance conflicts. Review the source-specific
Notts County → Nottingham Forest correction rather than treating those club names
as general aliases.

## Reproducibility and release review

- [ ] Exact source snapshots and hashes recorded.
- [ ] Code revision and environment locked.
- [ ] Build and tests completed; failures/warnings retained.
- [ ] Known issues accurately disclosed.
- [ ] Licences and attributions documented for included artifacts.
- [ ] Manifest counts, columns, sizes and hashes generated from final files.
- [ ] All download URLs checked.

## Interpretation limits

<Season averages, repeated event windows, missingness, small outcome groups,
selected stadium exclusions and limits on causal inference.>

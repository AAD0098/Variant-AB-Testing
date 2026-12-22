# Dashboard workflow

[Repository overview](../README.md) · [Documentation index](README.md)

## Dashboard workflow (Variant 2.0)

Sign in or create an account. Select a workspace, create and launch a draft,
assign users and record events, or upload CSV with header
`user_id,event_id,event_type,value` (value optional). Blank event ID and type
create assignment-only rows. A batch supports up to 500 rows / 180 KB; matching
event retries are idempotent and conflicts roll back the whole batch. Imported
users are assigned by the deterministic engine, not a supplied variant.
Review the conversion rate, lift, p-value, confidence interval and allocation
diagnostic; export the current report as CSV. The sample size planner is public.
Complete the experiment only after its preplanned analysis horizon.

Sample ratio mismatch uses a one-degree-of-freedom Pearson chi-square diagnostic
with a 0.01 threshold and expected group counts of at least five. A mismatch
suppresses winner recommendations until investigated. A pass does not prove
randomization is valid. Sample size estimates are approximate, and do not
account for clustering, attrition, sequential testing, or multiple comparisons.

### Troubleshoot CSV imports

CSV uploads require the three header columns `user_id`, `event_id`, and
`event_type`. The fourth column, `value`, is optional and defaults to `1` when
omitted or left blank. See [docs/quickstart.csv](quickstart.csv) for a
working sample file.

Common validation errors and how to fix them:

- **Missing or unexpected header** (`CSV columns must be user_id,event_id,event_type and optional value`):
  Include `user_id`, `event_id`, and `event_type` exactly once, and remove any
  extra columns other than the optional `value` column.
- **Only one event field populated** (`Row N: event_id and event_type must both be populated or both empty`):
  Leave both `event_id` and `event_type` blank for an assignment-only row, or
  populate both fields to record an event.
- **Invalid `value`** (`Row N: invalid value` or `Row N: value must be finite and nonnegative`):
  Leave `value` blank to default to `1`, or provide a finite numeric value
  greater than or equal to `0` (no currency symbols, text, `NaN`, `Infinity`,
  or negative numbers).

Example showing one synthetic assignment-only row (both event fields blank) and
one synthetic event row (both event fields populated with a nonnegative numeric
`value`):

```csv
user_id,event_id,event_type,value
sample-user-1,,,
sample-user-2,sample-evt-1,conversion,1.5
```

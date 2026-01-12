# Data contract (input dataset)

This toolkit expects a *flat* experiment dataset where each row represents a **session** (recommended) or
a **user-period aggregate**, with a `variant` assignment.

## Required columns

| Column | Meaning |
|---|---|
| `session_id` | unique session identifier |
| `user_id` | randomization unit (if user-randomized) |
| `variant` | `control` / `treatment` (or your configured names) |
| `device`, `channel`, `country` | common segmentation dimensions |
| `pageviews` | integer >= 1 |
| `time_on_site_sec` | session duration |
| `bounced` | boolean; session has 1 pageview |
| `converted` | boolean; purchase/activation within session |
| `revenue` | numeric; revenue for converted sessions else 0 |
| `pre_revenue_30d` | numeric; pre-experiment spend for CUPED (optional but recommended for mean metrics) |

## Building from event logs (example)

In production you typically have:
- `exposures`: when a user was assigned (experiment_id, user_id, variant, exposure_ts)
- `events`: session/pageview/purchase events (user_id, session_id, event_ts, event_name, revenue, ...)

High-level approach:
1. Filter `events` to the experiment window.
2. Join to `exposures` on `user_id` (and ensure exposure happened before event).
3. Sessionize and aggregate:
   - `pageviews`, `time_on_site_sec`
   - `converted` and `revenue`
4. Add segments (`device`, `channel`, `country`) from event metadata or user profile tables.
5. For CUPED: compute a pre-period metric like `pre_revenue_30d` from the 30 days **before** exposure date.

This repo uses a synthetic generator to make the workflow runnable end-to-end without proprietary data.

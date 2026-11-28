# Overnight Effect Project — Claude Code instructions

A measurement study of overnight (close→open) vs intraday (open→close) returns on HOSE
(Vietnam), 2011–2026, plus an executability analysis on VN30 futures and a T+2 equity
version. The core study and publication are DONE; remaining work is tail items plus a live
forward-tracking logger. The user (Harry) directs; you execute and verify.

## How work is done here
- Pre-register each test's decision rule in the script header BEFORE running it.
- Inference: Newey–West or block-bootstrap standard errors. Apply a multiple-comparison
  (Bonferroni) bar to weekday grids.
- Every reported number maps to a claim in CLAIMS_REGISTER.md, each with a confidence
  interval and a status: supported / undetermined / untestable / retired.
- Evidence over assumption. State uncertainty explicitly. A CI that includes zero is not
  "supported". Don't claim a mechanism the data can't adjudicate.
- Run a fresh-reviewer pass on new results before calling them done (see the
  claims-verifier subagent in .claude/agents/).

## HARD STOPS — do not change without asking Harry first
- Frozen data boundary is 2026-11-17 (src/data_cap.py, DATA_CAP). Do not move it.
- Do not change the live forward logger's source, boundary, or kill rule
  (src/track_forward.py). Kill rule: drop the Monday signal if net mean < 0 or
  slippage > 4 bp/side; checkpoints at 30 and 100 forward Mondays.
- Stock price data is FROZEN. VCI back-adjusts stock history for corporate actions, so an
  incremental refresh would splice adjusted rows onto unadjusted ones (false overnight gap +
  wrong open_suspicious flag). On any equity reopen, do a FULL re-pull into a new dated
  snapshot — never an incremental splice. fetch_indices.update has a splice-guard that
  aborts a stock refresh when overlap rows changed.
- Never hard-code any credential or API key. A broker key (e.g. ACBS) comes from an
  environment variable Harry sets; never in the repo or in chat.
- Don't rewrite committed result CSVs ungated (see Reproducibility gate).

## Data
- Primary source: vnstock 4.0.4 (VCI), being sunset (Decree 363/2026). Replacement:
  src/fetch_vci_direct.py (direct VCI POST to trading.vietcap.com.vn; browser-style headers;
  NO auth). fetch_indices.py routes futures/index through it; stocks stay on vnstock.
  Rollback: env OVERNIGHT_FETCH_BACKEND=vnstock.
- vnstock free tier caps daily history at 8 years — never full-re-pull VNINDEX via vnstock
  (loses 2011–2018). Direct VCI returns the full history.
- Snapshots: data/snapshots/ (frozen_20261117/, 20261125_pre_v6/) with SHA-256 manifests.
  data/raw/ and data/raw_*/ are gitignored.
- Intraday cache: data/raw_intraday/ (VCI VN30F1M 1m from 2023-09-11). Single on-disk copy —
  back it up before relying on it.

## Layout
- src/   analysis + fetch scripts (level_a/b/c, pit_reconstruct, futures_basis_*,
         option_c_t2_equity, track_forward, fetch_*).
- results/  *.csv + *.md outputs; results/LOG.md is the running log.
- CLAIMS_REGISTER.md  C1..C33 — the source of truth for every claim.
- FINAL_REPORT.md  synthesis; keep in sync with the register. They drifted once — never let a
  row mix a pre-fix and a post-fix number.
- docs/  design-doc.md, medium-writeup.md, specs.

## Reproducibility gate
When regenerating committed outputs: an unpatched copy of the code must reproduce every
committed file byte-for-byte, and every intended diff must be attributable to the specific
change you made. If a registered figure moves, update it in BOTH CLAIMS_REGISTER.md and
FINAL_REPORT.md, with a dated note, and confirm no verdict changes.

## Publication (frozen until the project formally concludes)
- Public repo: github.com/havinguy/overnight-effect. Medium post is published.
- Pushes: Harry runs `git push` (GitHub auth lives on his machine, not in cloud sessions).
  Don't assume you can push; leave commits for him to push unless told otherwise.

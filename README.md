# quicken-to-actual

Migrate your Quicken data to [Actual Budget](https://actualbudget.org/) — a local-first, open-source personal finance app.

This toolset handled a complete migration of **32,958 transactions across 51 accounts** spanning 25+ years of financial history.

## What It Does

### 1. Parse Quicken QIF → JSON
```bash
python parse_qif.py
```
Parses a Quicken `.QIF` export into structured JSON (`qdata.json`). Handles multiple date formats, splits, and transfer detection.

### 2. Export JSON → Actual Budget CSVs
```bash
python export_to_actual.py
```
Generates one CSV per account in Actual Budget's import format (`date, payee, notes, amount`).

### 3. Import CSVs into Actual Budget
Use Actual Budget's built-in CSV import UI (File → Import transactions) to bring in each account's CSV.

### 4. Import Categories
```bash
node import_categories.mjs
```
Recreates your Quicken category structure in Actual Budget via the API.

### 5. Fill a Data Gap (optional)
If you have a period between your QIF export and today that needs importing separately:
```bash
node import_gap.mjs
# or
python import_gap_transactions.py
```

### 6. Hide Inactive Accounts
```bash
node hide_inactive_accounts.mjs
```
Bulk-hides closed/inactive accounts after migration.

## Setup

```bash
npm install
```

Requires:
- Python 3.8+
- Node.js 18+
- A running [Actual Budget](https://actualbudget.org/) instance
- Your Quicken QIF export (`File → Export → QIF File` in Quicken)

### Environment
The `.mjs` scripts connect to Actual Budget's API. Update the server URL and budget ID in each script to match your instance.

## Notes

- **No data files are included** — bring your own `.QIF` export
- Quicken's QIF format varies by version; this was built against Quicken Deluxe exports
- Transfer detection matches by amount/date across accounts — review matched transfers after import
- `data_summary.py` generates a summary report of your parsed data

## Why

Quicken is expensive, Windows-only, and increasingly pushy about subscriptions. Actual Budget is free, open-source, runs locally, and has a solid API. The migration path is not well-documented — this fills that gap.

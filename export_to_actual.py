"""
Export qdata.json to Actual Budget CSV format.
One CSV per account, saved to ./actual_export/
Actual Budget CSV format: date, payee, notes, amount
- date: MM/DD/YYYY
- amount: positive = deposit, negative = payment
"""

import json
import csv
import os
from pathlib import Path

INPUT = Path(__file__).parent / 'qdata.json'
OUTPUT_DIR = Path(__file__).parent / 'actual_export'
OUTPUT_DIR.mkdir(exist_ok=True)

data = json.load(open(INPUT, encoding='utf-8'))

# Group transactions by account
from collections import defaultdict
by_account = defaultdict(list)
for t in data['transactions']:
    by_account[t['account']].append(t)

# Safe filename
def safe_name(name):
    return ''.join(c if c.isalnum() or c in ' -_' else '_' for c in name).strip()

skipped = 0
exported = 0

for acct_name, txns in sorted(by_account.items()):
    filename = OUTPUT_DIR / f"{safe_name(acct_name)}.csv"

    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['date', 'payee', 'notes', 'amount'])

        for t in sorted(txns, key=lambda x: x['date'] or ''):
            if not t['date'] or t['date'] > '2025-11-19':
                skipped += 1
                continue

            # Convert YYYY-MM-DD to MM/DD/YYYY
            try:
                y, m, d = t['date'].split('-')
                date_str = f"{m}/{d}/{y}"
            except:
                skipped += 1
                continue

            payee = t.get('payee') or ''
            notes = t.get('memo') or t.get('category') or ''
            amount = t.get('amount', 0) or 0

            writer.writerow([date_str, payee, notes, round(amount, 2)])
            exported += 1

    print(f"  {acct_name}: {len(txns)} transactions -> {filename.name}")

print(f"\nDone. {exported} transactions exported, {skipped} skipped.")
print(f"Output: {OUTPUT_DIR}")

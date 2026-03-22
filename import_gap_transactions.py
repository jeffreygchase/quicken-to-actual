"""
Parse QDATA_mar2026.QIF for transactions after Nov 19 2025,
merge into qdata.json, and export CSVs for Actual Budget import.
"""
import re
import json
import csv
from pathlib import Path
from collections import defaultdict

CUTOFF = '2025-11-19'
QIF_FILE = Path('QDATA_mar2026.QIF')
JSON_FILE = Path('qdata.json')
OUTPUT_DIR = Path('actual_export_gap')
OUTPUT_DIR.mkdir(exist_ok=True)

def parse_date(d):
    try:
        parts = re.split(r"[/']", d.strip())
        m, day, y = parts[0].strip(), parts[1].strip(), parts[2].strip()
        y_int = int(y)
        if y_int < 100:
            y = '20' + y.zfill(2) if y_int <= 30 else '19' + y.zfill(2)
        # Sanity check: must be a real year
        if not (1990 <= int(y) <= 2030):
            return None
        return f'{y}-{m.zfill(2)}-{day.zfill(2)}'
    except:
        return None

def parse_amount(s):
    try:
        return float(s.replace(',', '').strip())
    except:
        return 0.0

# Parse QIF
print('Parsing QIF...')
with open(QIF_FILE, encoding='latin-1') as f:
    content = f.read()

transactions = []
current_account = None

# Split into sections
sections = content.split('\n!')
for section in sections:
    lines = section.strip().split('\n')
    if not lines:
        continue

    header = lines[0].strip()

    # Account definition block
    if header == 'Account':
        for line in lines[1:]:
            if line.startswith('N'):
                current_account = line[1:].strip()
        continue

    # Transaction block
    if header.startswith('Type:Bank') or header.startswith('Type:CCard') or \
       header.startswith('Type:Cash') or header.startswith('Type:Oth'):

        txn = {}
        for line in lines[1:]:
            if not line:
                continue
            if line == '^':
                if txn and txn.get('date') and txn['date'] > CUTOFF:
                    txn['account'] = current_account
                    transactions.append(txn)
                txn = {}
            elif line[0] == 'D':
                d = parse_date(line[1:])
                if d:
                    txn['date'] = d
            elif line[0] == 'T':
                txn['amount'] = parse_amount(line[1:])
            elif line[0] == 'P':
                txn['payee'] = line[1:].strip()
            elif line[0] == 'M':
                txn['memo'] = line[1:].strip()
            elif line[0] == 'L':
                cat = line[1:].strip()
                if cat.startswith('['):
                    txn['transfer_account'] = cat[1:-1]
                    txn['category'] = 'Transfer'
                else:
                    txn['category'] = cat
            elif line[0] == 'C':
                txn['cleared'] = line[1:].strip() in ('X', '*')

print(f'New transactions found: {len(transactions)}')
if transactions:
    dates = [t['date'] for t in transactions]
    print(f'Date range: {min(dates)} to {max(dates)}')

# Load existing JSON
print('Loading existing qdata.json...')
data = json.load(open(JSON_FILE, encoding='utf-8'))
existing_count = len(data['transactions'])

# Merge - avoid duplicates by checking date+amount+payee+account
existing_keys = set()
for t in data['transactions']:
    key = (t.get('account',''), t.get('date',''), str(t.get('amount','')), t.get('payee',''))
    existing_keys.add(key)

added = 0
for t in transactions:
    key = (t.get('account',''), t.get('date',''), str(t.get('amount','')), t.get('payee',''))
    if key not in existing_keys:
        data['transactions'].append({
            'account': t.get('account'),
            'date': t.get('date'),
            'amount': t.get('amount', 0),
            'cleared': t.get('cleared', False),
            'check_number': None,
            'payee': t.get('payee', ''),
            'memo': t.get('memo', ''),
            'category': t.get('category', ''),
            'transfer_account': t.get('transfer_account'),
            'splits': []
        })
        existing_keys.add(key)
        added += 1

print(f'Added {added} new transactions (skipped {len(transactions)-added} duplicates)')
data['metadata']['total_transactions'] = len(data['transactions'])

# Save updated JSON
print('Saving updated qdata.json...')
json.dump(data, open(JSON_FILE, 'w', encoding='utf-8'), indent=2)

# Export gap CSVs for Actual Budget
print('Exporting gap CSVs...')
by_account = defaultdict(list)
for t in data['transactions']:
    if t.get('date') and t['date'] > CUTOFF:
        by_account[t['account']].append(t)

def safe_name(name):
    return ''.join(c if c.isalnum() or c in ' -_' else '_' for c in (name or '')).strip()

exported = 0
for acct, txns in sorted(by_account.items()):
    filename = OUTPUT_DIR / f"{safe_name(acct)}.csv"
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['date', 'payee', 'notes', 'amount'])
        for t in sorted(txns, key=lambda x: x['date']):
            try:
                y, m, d = t['date'].split('-')
                date_str = f"{m}/{d}/{y}"
            except:
                continue
            writer.writerow([date_str, t.get('payee',''), t.get('memo','') or t.get('category',''), round(t.get('amount',0), 2)])
            exported += 1
    print(f'  {acct}: {len(txns)} transactions')

print(f'\nDone. {exported} transactions exported to {OUTPUT_DIR}/')
print(f'JSON updated: {existing_count} -> {len(data["transactions"])} transactions')

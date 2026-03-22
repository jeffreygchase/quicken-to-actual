import json
from collections import defaultdict
from datetime import datetime

# Load the parsed data
with open(r'c:\claude\quicken\qdata.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print("=" * 80)
print("QIF DATA SUMMARY REPORT")
print("=" * 80)
print(f"\nSource: {data['metadata']['source_file']}")
print(f"Parsed: {data['metadata']['parse_date']}")
print(f"\nTotal Accounts: {data['metadata']['total_accounts']}")
print(f"Total Transactions: {data['metadata']['total_transactions']:,}")

# Organize accounts by type
print("\n" + "=" * 80)
print("ACCOUNT BREAKDOWN")
print("=" * 80)

accounts_by_type = defaultdict(list)
for account in data['accounts']:
    accounts_by_type[account['type']].append(account)

account_type_names = {
    'Bank': 'Bank Accounts',
    'CCard': 'Credit Cards',
    'Cash': 'Cash Accounts',
    'Oth A': 'Other Assets',
    'Oth L': 'Other Liabilities (Loans)'
}

for acc_type in ['Bank', 'CCard', 'Cash', 'Oth A', 'Oth L']:
    if acc_type in accounts_by_type:
        print(f"\n{account_type_names.get(acc_type, acc_type)}: {len(accounts_by_type[acc_type])} accounts")
        for account in sorted(accounts_by_type[acc_type], key=lambda x: x['name']):
            desc = f" - {account['description']}" if account['description'] else ""
            print(f"  • {account['name']}{desc}")

# Transaction date range
print("\n" + "=" * 80)
print("TRANSACTION DATE RANGE")
print("=" * 80)

dates = [t['date'] for t in data['transactions'] if t['date']]
if dates:
    print(f"\nFirst transaction: {min(dates)}")
    print(f"Last transaction:  {max(dates)}")

    # Count transactions by year
    years = defaultdict(int)
    for date in dates:
        try:
            year = date.split('-')[0]
            years[year] += 1
        except:
            pass

    print(f"\nTransactions by year:")
    for year in sorted(years.keys()):
        print(f"  {year}: {years[year]:,} transactions")

# Transaction statistics
print("\n" + "=" * 80)
print("TRANSACTION STATISTICS")
print("=" * 80)

transactions_by_account = defaultdict(int)
total_debit = 0
total_credit = 0
for trans in data['transactions']:
    transactions_by_account[trans['account']] += 1
    if trans['amount'] < 0:
        total_debit += abs(trans['amount'])
    else:
        total_credit += trans['amount']

print(f"\nTotal money out (debits): ${total_debit:,.2f}")
print(f"Total money in (credits): ${total_credit:,.2f}")
print(f"Net flow: ${total_credit - total_debit:,.2f}")

print(f"\nMost active accounts (by transaction count):")
top_accounts = sorted(transactions_by_account.items(), key=lambda x: x[1], reverse=True)[:10]
for account, count in top_accounts:
    print(f"  {account}: {count:,} transactions")

# Category analysis
print("\n" + "=" * 80)
print("SPENDING CATEGORIES")
print("=" * 80)

category_spending = defaultdict(float)
for trans in data['transactions']:
    if trans['amount'] < 0:  # Only count spending (negative amounts)
        category = trans.get('category', 'Uncategorized')
        if category != 'Transfer':  # Exclude transfers
            category_spending[category] += abs(trans['amount'])

        # Also count split transactions
        if 'splits' in trans:
            for split in trans['splits']:
                if split['amount'] < 0:
                    cat = split.get('category', 'Uncategorized')
                    if cat and cat != 'Transfer':
                        category_spending[cat] += abs(split['amount'])

print(f"\nTop 20 spending categories:")
top_categories = sorted(category_spending.items(), key=lambda x: x[1], reverse=True)[:20]
for i, (category, amount) in enumerate(top_categories, 1):
    print(f"  {i:2d}. {category:40s} ${amount:,.2f}")

# Payee analysis
print("\n" + "=" * 80)
print("TOP PAYEES")
print("=" * 80)

payee_spending = defaultdict(float)
for trans in data['transactions']:
    if trans['amount'] < 0 and trans.get('payee'):
        payee_spending[trans['payee']] += abs(trans['amount'])

print(f"\nTop 20 payees by total spending:")
top_payees = sorted(payee_spending.items(), key=lambda x: x[1], reverse=True)[:20]
for i, (payee, amount) in enumerate(top_payees, 1):
    print(f"  {i:2d}. {payee:40s} ${amount:,.2f}")

# Monthly transaction volume
print("\n" + "=" * 80)
print("MONTHLY TRANSACTION VOLUME")
print("=" * 80)

monthly_counts = defaultdict(int)
monthly_spending = defaultdict(float)
for trans in data['transactions']:
    try:
        date_parts = trans['date'].split('-')
        year_month = f"{date_parts[0]}-{date_parts[1]}"
        monthly_counts[year_month] += 1
        if trans['amount'] < 0:
            monthly_spending[year_month] += abs(trans['amount'])
    except:
        pass

print(f"\nSample of monthly activity (showing first 12 months with data):")
for i, (month, count) in enumerate(sorted(monthly_counts.items())[:12], 1):
    spending = monthly_spending.get(month, 0)
    print(f"  {month}: {count:4d} transactions, ${spending:,.2f} spent")

# Data quality checks
print("\n" + "=" * 80)
print("DATA QUALITY")
print("=" * 80)

uncategorized = sum(1 for t in data['transactions'] if not t.get('category'))
no_payee = sum(1 for t in data['transactions'] if not t.get('payee'))
transfers = sum(1 for t in data['transactions'] if t.get('category') == 'Transfer')
splits = sum(1 for t in data['transactions'] if 'splits' in t)

print(f"\nTransactions without category: {uncategorized:,}")
print(f"Transactions without payee: {no_payee:,}")
print(f"Transfer transactions: {transfers:,}")
print(f"Split transactions: {splits:,}")

print("\n" + "=" * 80)
print("END OF REPORT")
print("=" * 80)

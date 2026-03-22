# QIF Data Parsing Summary

## Overview
Successfully parsed the complete Quicken QIF file (`qdata.qif`) from 2013 and converted it to structured JSON format for easy analysis.

## Files Created

### 1. `qdata.json` (9.06 MB)
- Complete financial data in JSON format
- All 32,547 transactions parsed with proper date formatting
- All 51 accounts with metadata
- Structured for easy programmatic analysis

### 2. `parse_qif.py`
- Python script for parsing QIF files
- Handles multiple date formats (MM/DD'YY, MM/DD/YY, MM/DD/YYYY)
- Extracts all transaction details including splits
- Converts amounts to proper numeric values
- Identifies transfers vs. regular transactions

### 3. `data_summary.py`
- Generates comprehensive financial analysis reports
- Provides account summaries, spending categories, top payees, etc.

## Data Structure

### JSON Format
```json
{
  "metadata": {
    "source_file": "path",
    "parse_date": "ISO timestamp",
    "total_accounts": count,
    "total_transactions": count
  },
  "accounts": [
    {
      "name": "Account Name",
      "type": "Bank|CCard|Cash|Oth A|Oth L",
      "description": "Account details",
      "credit_limit": numeric or null,
      "balance": numeric or null
    }
  ],
  "transactions": [
    {
      "account": "Account Name",
      "date": "YYYY-MM-DD",
      "amount": numeric (negative = debit, positive = credit),
      "cleared": boolean,
      "check_number": "string or null",
      "payee": "Payee name",
      "memo": "Memo text",
      "category": "Category name",
      "transfer_account": "Account name (if transfer)",
      "splits": [
        {
          "category": "Category",
          "memo": "Split memo",
          "amount": numeric,
          "transfer_account": "Account (if transfer)"
        }
      ]
    }
  ]
}
```

## Key Statistics

### Accounts (51 total)
- **Bank Accounts**: 4 (BA Checking x2, Fleet Checking, Wachovia Checking)
- **Credit Cards**: 34 (AmEx, Chase, Citi, Discover, Capital One, etc.)
- **Cash Accounts**: 3 (Bills, Cash, Makisupa)
- **Other Assets**: 1 (My House)
- **Other Liabilities**: 9 (Various loans including Student Loan, Car Loans, etc.)

### Transactions (32,547 total)
- **Date Range**: December 1, 1995 → January 1, 2030
- **Peak Year**: 2024 with 1,711 transactions
- **Total Money Out**: $4,506,551.39
- **Total Money In**: $4,503,405.00
- **Net Flow**: -$3,146.39

### Most Active Accounts
1. BA Checking: 8,788 transactions
2. AmEx Blue: 6,275 transactions
3. Visa Amazon: 3,095 transactions
4. Cash: 2,437 transactions
5. Wachovia Checking: 1,656 transactions

### Top Spending Categories
1. Utilities:Rent - $368,002.23
2. Food:Groceries - $204,404.46
3. Food:Dining - $164,733.55
4. Fees:Finance Chrg - $133,899.38
5. Baby - $112,515.99
6. Addictions:Alcohol - $88,771.70
7. Various - $84,849.09
8. Loan:Interest - $78,390.77
9. Medical:Doctor - $73,998.72
10. Misc - $64,279.34

### Top Payees by Spending
1. AmEx Blue - $448,213.78
2. Opening Balance - $394,021.54
3. Withdrawal - $197,975.00
4. Student Loan - $155,911.77
5. Harris Teeter - $127,982.89

## Data Quality

- **Categorized**: 32,515 transactions (99.9%)
- **Uncategorized**: 32 transactions (0.1%)
- **Split Transactions**: 2,726 (8.4%)
- **Transfer Transactions**: 8,049 (24.7%)
- **All transactions have payees**: Yes

## QIF Format Details Captured

The parser successfully extracted:
- ✓ Account definitions (Name, Type, Description, Credit Limits)
- ✓ Transaction dates (multiple formats supported)
- ✓ Transaction amounts (debit/credit)
- ✓ Cleared status
- ✓ Check numbers
- ✓ Payees
- ✓ Memos
- ✓ Categories and subcategories
- ✓ Split transactions with multiple line items
- ✓ Transfer transactions between accounts
- ✓ Split memos and amounts

## Quicken-Specific Elements Excluded

The following Quicken software oddities were cleaned up:
- Internal account IDs preserved only where relevant
- Account type codes converted to readable names
- Date formats standardized to ISO 8601 (YYYY-MM-DD)
- Amounts converted to simple numeric values (no currency symbols)
- Transfer indicators (brackets) preserved but clearly marked
- Opening balance transactions retained but identifiable

## Usage Examples

### Load the data in Python:
```python
import json

with open('qdata.json', 'r') as f:
    data = json.load(f)

# Access accounts
for account in data['accounts']:
    print(account['name'], account['type'])

# Access transactions
for trans in data['transactions']:
    print(trans['date'], trans['payee'], trans['amount'])
```

### Filter transactions by date:
```python
from datetime import datetime

# Get all 2020 transactions
transactions_2020 = [
    t for t in data['transactions']
    if t['date'] and t['date'].startswith('2020')
]
```

### Calculate spending by category:
```python
from collections import defaultdict

spending = defaultdict(float)
for trans in data['transactions']:
    if trans['amount'] < 0:  # Negative = spending
        category = trans.get('category', 'Uncategorized')
        spending[category] += abs(trans['amount'])
```

## Next Steps for Analysis

Now that the data is in JSON format, you can easily:
1. Analyze spending trends over time
2. Identify unusual transactions or patterns
3. Calculate monthly/yearly budgets
4. Track specific category spending
5. Analyze credit card usage patterns
6. Examine debt payoff progress
7. Create visualizations and charts
8. Export to other formats (CSV, Excel, database)
9. Build custom financial reports
10. Integrate with other financial tools

## Technical Notes

- All dates converted to ISO 8601 format (YYYY-MM-DD)
- Two-digit years: 00-30 = 2000s, 31-99 = 1900s
- Negative amounts = money out (debits)
- Positive amounts = money in (credits)
- Transfer transactions marked with "Transfer" category and include transfer_account field
- Split transactions include a "splits" array with detailed breakdowns
- All monetary values are in USD (no currency conversion performed)

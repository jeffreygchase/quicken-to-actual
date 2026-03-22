import json
import re
from datetime import datetime
from typing import Dict, List, Any, Optional

class QIFParser:
    """Parser for Quicken Interchange Format (QIF) files"""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.accounts = []
        self.transactions = []
        self.current_account = None

    def parse_date(self, date_str: str) -> Optional[str]:
        """Parse QIF date format to ISO format"""
        if not date_str:
            return None

        # QIF dates are typically in format: MM/DD'YY or MM/DD/YY or MM/DD/YYYY
        # Examples: "12/19' 3" means Dec 19, 2003
        # "1/ 1' 4" means Jan 1, 2004
        # "1/ 1/96" means Jan 1, 1996

        # Clean up the date string
        date_str = date_str.strip()

        # Handle format like "12/19' 3" (month/day' year with apostrophe)
        match = re.match(r"(\d{1,2})/\s*(\d{1,2})'\s*(\d{1,2})", date_str)
        if match:
            month, day, year = match.groups()
            # Assume years 0-30 are 2000s, 31-99 are 1900s
            year_int = int(year)
            if year_int <= 30:
                full_year = 2000 + year_int
            else:
                full_year = 1900 + year_int
            return f"{full_year}-{int(month):02d}-{int(day):02d}"

        # Handle format like "12/19/03" or "1/ 1/96" (with or without spaces)
        match = re.match(r"(\d{1,2})/\s*(\d{1,2})/\s*(\d{2,4})", date_str)
        if match:
            month, day, year = match.groups()
            year_int = int(year)
            if year_int < 100:
                # For 2-digit years: 00-30 = 2000s, 31-99 = 1900s
                if year_int <= 30:
                    full_year = 2000 + year_int
                else:
                    full_year = 1900 + year_int
            else:
                full_year = year_int
            return f"{full_year}-{int(month):02d}-{int(day):02d}"

        return date_str  # Return as-is if we can't parse it

    def parse_amount(self, amount_str: str) -> float:
        """Parse amount string to float"""
        if not amount_str:
            return 0.0
        # Remove commas and convert to float
        return float(amount_str.replace(',', ''))

    def parse_account(self, lines: List[str], start_idx: int) -> tuple[Dict[str, Any], int]:
        """Parse account definition"""
        account = {
            'name': '',
            'type': '',
            'description': '',
            'credit_limit': None,
            'balance': None
        }

        idx = start_idx
        while idx < len(lines) and lines[idx] != '^':
            line = lines[idx]
            if line.startswith('N'):
                account['name'] = line[1:].strip()
            elif line.startswith('T'):
                account['type'] = line[1:].strip()
            elif line.startswith('D'):
                account['description'] = line[1:].strip()
            elif line.startswith('L'):
                # This could be credit limit or balance
                try:
                    account['credit_limit'] = self.parse_amount(line[1:].strip())
                except:
                    account['balance'] = line[1:].strip()
            idx += 1

        return account, idx

    def parse_transaction(self, lines: List[str], start_idx: int, account_name: str) -> tuple[Dict[str, Any], int]:
        """Parse transaction"""
        transaction = {
            'account': account_name,
            'date': None,
            'amount': 0.0,
            'cleared': False,
            'check_number': None,
            'payee': '',
            'memo': '',
            'category': '',
            'splits': []
        }

        current_split = None
        idx = start_idx

        while idx < len(lines) and lines[idx] != '^':
            line = lines[idx]

            if line.startswith('D'):
                transaction['date'] = self.parse_date(line[1:].strip())
            elif line.startswith('T'):
                transaction['amount'] = self.parse_amount(line[1:].strip())
            elif line.startswith('U'):
                # U is typically the same as T, we'll use T as authoritative
                pass
            elif line.startswith('C'):
                status = line[1:].strip()
                transaction['cleared'] = status in ['X', 'x', 'R', 'r', '*']
            elif line.startswith('N'):
                transaction['check_number'] = line[1:].strip()
            elif line.startswith('P'):
                transaction['payee'] = line[1:].strip()
            elif line.startswith('M'):
                transaction['memo'] = line[1:].strip()
            elif line.startswith('L'):
                category = line[1:].strip()
                # Check if it's a transfer (enclosed in brackets)
                if category.startswith('[') and category.endswith(']'):
                    transaction['category'] = 'Transfer'
                    transaction['transfer_account'] = category[1:-1]
                else:
                    transaction['category'] = category
            elif line.startswith('S'):
                # Start of a split transaction
                if current_split:
                    transaction['splits'].append(current_split)
                current_split = {
                    'category': line[1:].strip(),
                    'memo': '',
                    'amount': 0.0
                }
                # Check if it's a transfer
                if current_split['category'].startswith('[') and current_split['category'].endswith(']'):
                    current_split['transfer_account'] = current_split['category'][1:-1]
                    current_split['category'] = 'Transfer'
            elif line.startswith('E'):
                # Split memo
                if current_split:
                    current_split['memo'] = line[1:].strip()
            elif line.startswith('$'):
                # Split amount
                if current_split:
                    current_split['amount'] = self.parse_amount(line[1:].strip())

            idx += 1

        # Add the last split if exists
        if current_split:
            transaction['splits'].append(current_split)

        # Clean up the transaction
        if not transaction['splits']:
            del transaction['splits']

        return transaction, idx

    def parse(self) -> Dict[str, Any]:
        """Parse the entire QIF file"""
        with open(self.filepath, 'r', encoding='utf-8', errors='ignore') as f:
            lines = [line.rstrip('\n\r') for line in f.readlines()]

        idx = 0
        current_account_name = None
        current_type = None

        while idx < len(lines):
            line = lines[idx].strip()

            if line.startswith('!Account'):
                # Parse account definition
                idx += 1
                account, new_idx = self.parse_account(lines, idx)
                if account['name']:
                    self.accounts.append(account)
                    current_account_name = account['name']
                idx = new_idx + 1  # Skip the '^'

            elif line.startswith('!Type:'):
                # Transaction type indicator
                current_type = line.split(':')[1].strip()
                idx += 1

            elif line.startswith('!Option:') or line.startswith('!Clear:'):
                # Skip option lines
                idx += 1

            elif line == '^':
                # End of record marker
                idx += 1

            elif line.startswith('D') and current_type:
                # This is the start of a transaction
                transaction, new_idx = self.parse_transaction(lines, idx, current_account_name or 'Unknown')
                if transaction['date']:  # Only add if it has a date
                    self.transactions.append(transaction)
                idx = new_idx + 1  # Skip the '^'

            else:
                idx += 1

        # Organize data
        data = {
            'metadata': {
                'source_file': self.filepath,
                'parse_date': datetime.now().isoformat(),
                'total_accounts': len(self.accounts),
                'total_transactions': len(self.transactions)
            },
            'accounts': self.accounts,
            'transactions': sorted(self.transactions, key=lambda x: x['date'] or '0000-00-00')
        }

        return data

    def save_json(self, output_path: str):
        """Parse and save to JSON"""
        data = self.parse()
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return data


if __name__ == '__main__':
    parser = QIFParser(r'c:\claude\quicken\qdata.qif')
    print("Parsing QIF file...")

    data = parser.save_json(r'c:\claude\quicken\qdata.json')

    print(f"\nParsing complete!")
    print(f"Total accounts: {data['metadata']['total_accounts']}")
    print(f"Total transactions: {data['metadata']['total_transactions']}")
    print(f"\nData saved to: c:\\claude\\quicken\\qdata.json")

    # Print summary
    print("\n=== ACCOUNTS SUMMARY ===")
    account_types = {}
    for account in data['accounts']:
        acc_type = account['type']
        if acc_type not in account_types:
            account_types[acc_type] = []
        account_types[acc_type].append(account['name'])

    for acc_type, names in sorted(account_types.items()):
        print(f"\n{acc_type} ({len(names)} accounts):")
        for name in sorted(names):
            print(f"  - {name}")

    # Print date range
    if data['transactions']:
        dates = [t['date'] for t in data['transactions'] if t['date']]
        if dates:
            print(f"\n=== TRANSACTION DATE RANGE ===")
            print(f"First transaction: {min(dates)}")
            print(f"Last transaction: {max(dates)}")

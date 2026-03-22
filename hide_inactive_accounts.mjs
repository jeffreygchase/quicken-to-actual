import * as api from '@actual-app/api';
import { mkdirSync } from 'fs';

const PASSWORD = process.argv[2];
const BUDGET_ID = '2849db81-be50-429f-a43e-826e85ddeb1a';
const DATA_DIR = './actual_api_cache';

mkdirSync(DATA_DIR, { recursive: true });

const INACTIVE = new Set([
  'AmEx', 'BA MasterCard', 'Bills', 'CR-V Loan', 'Capital 1 Visa',
  'CareCredit', 'Cathy Loan', 'Chase', 'Chase Plat MC', 'Chase Slate',
  'Chase Visa', 'CitiCards MC', 'Citibank Visa', 'Corolla Loan',
  'First Card Visa', 'Fleet Cash Rsv', 'Fleet Checking', 'Good Year',
  'Grayson', 'Honda Pilot', 'Juniper', 'MBNA MasterCard', 'MBNA Plat Visa',
  'Macys', 'Makisupa', 'Makisupa Loan', 'My House', 'Optima', 'Optima - Old',
  'Parental Loan', 'Target', 'Wachovia Cash Reserve', 'Wachovia Checking', 'Western'
]);

await api.init({
  dataDir: DATA_DIR,
  serverURL: 'http://localhost:5007',
  password: PASSWORD,
});
await api.downloadBudget(BUDGET_ID);

const accounts = await api.getAccounts();
let closed = 0;

for (const acct of accounts) {
  if (INACTIVE.has(acct.name)) {
    await api.updateAccount(acct.id, { closed: true });
    console.log(`  Closed: ${acct.name}`);
    closed++;
  }
}

console.log(`\nDone. ${closed} accounts closed.`);
await api.shutdown();

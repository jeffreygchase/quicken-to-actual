/**
 * Import gap transactions (after 2025-11-19) into Actual Budget.
 * These are the Nov 2025 – Mar 2026 transactions from QDATA_mar2026.QIF.
 */
import * as api from '@actual-app/api';
import { mkdirSync, readFileSync } from 'fs';

const PASSWORD = process.argv[2];
const BUDGET_ID = '2849db81-be50-429f-a43e-826e85ddeb1a';
const DATA_DIR = './actual_api_cache';
const CUTOFF = '2025-11-19';
const SKIP_CATEGORIES = new Set(['Transfer', 'VOID', '']);

mkdirSync(DATA_DIR, { recursive: true });

console.log('Loading qdata.json...');
const data = JSON.parse(readFileSync('./qdata.json', 'utf-8'));

console.log('Connecting...');
await api.init({
  dataDir: DATA_DIR,
  serverURL: 'http://localhost:5007',
  password: PASSWORD,
});
await api.downloadBudget(BUDGET_ID);
console.log('Budget loaded.');

// Get category map
const existingGroups = await api.getCategoryGroups();
const catIdMap = new Map();
for (const g of existingGroups) {
  for (const c of (g.categories || [])) {
    catIdMap.set(`${g.name}:${c.name}`, c.id);
    catIdMap.set(c.name, c.id);
  }
}
console.log(`Categories available: ${catIdMap.size}`);

// Get accounts
const accounts = await api.getAccounts();
const accountMap = new Map(accounts.map(a => [a.name, a.id]));
console.log(`Accounts: ${accounts.length}`);

// Group gap transactions by account
const byAccount = new Map();
for (const t of data.transactions) {
  if (!t.date || t.date <= CUTOFF) continue;
  if (!byAccount.has(t.account)) byAccount.set(t.account, []);
  byAccount.get(t.account).push(t);
}

const totalGap = [...byAccount.values()].reduce((s, a) => s + a.length, 0);
console.log(`Gap transactions to import: ${totalGap}`);

// Import per account
let totalImported = 0;
for (const [acctName, txns] of byAccount) {
  const acctId = accountMap.get(acctName);
  if (!acctId) { console.log(`  SKIP (no match): ${acctName}`); continue; }

  const toImport = txns.map(t => {
    const cat = t.category?.trim();
    const parts = cat?.split(':') || [];
    const lookupKey = parts.length > 1 ? cat : cat;
    const catId = cat && !SKIP_CATEGORIES.has(cat) ? catIdMap.get(lookupKey) : undefined;
    const amount = Math.round((t.amount || 0) * 100);

    return {
      date: t.date,
      payee_name: t.payee || '',
      notes: t.memo || '',
      amount,
      category: catId,
      cleared: t.cleared ? true : false,
    };
  });

  const CHUNK = 500;
  for (let i = 0; i < toImport.length; i += CHUNK) {
    await api.importTransactions(acctId, toImport.slice(i, i + CHUNK));
  }
  totalImported += toImport.length;
  console.log(`  ${acctName}: ${toImport.length} transactions`);
}

console.log(`\nDone. Total imported: ${totalImported}`);
await api.shutdown();

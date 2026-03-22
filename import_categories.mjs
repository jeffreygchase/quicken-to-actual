/**
 * Re-imports transactions with categories into Actual Budget.
 * Uses importTransactions (batch) instead of updateTransaction (one-by-one).
 * Actual Budget deduplicates on import so existing transactions get updated.
 */
import * as api from '@actual-app/api';
import { mkdirSync, readFileSync } from 'fs';

const PASSWORD = process.argv[2];
const BUDGET_ID = '2849db81-be50-429f-a43e-826e85ddeb1a';
const DATA_DIR = './actual_api_cache';
const SKIP_CATEGORIES = new Set(['Transfer', 'VOID', '']);

mkdirSync(DATA_DIR, { recursive: true });

console.log('Loading qdata.json...');
const data = JSON.parse(readFileSync('./qdata.json', 'utf-8'));

// Build category hierarchy
const groupMap = new Map();
for (const t of data.transactions) {
  const cat = t.category?.trim();
  if (!cat || SKIP_CATEGORIES.has(cat)) continue;
  const parts = cat.split(':');
  const group = parts.length > 1 ? parts[0] : 'General';
  const name = parts.length > 1 ? parts[1] : parts[0];
  if (!groupMap.has(group)) groupMap.set(group, new Set());
  groupMap.get(group).add(name);
}

console.log('Connecting...');
await api.init({
  dataDir: DATA_DIR,
  serverURL: 'http://localhost:5007',
  password: PASSWORD,
});
await api.downloadBudget(BUDGET_ID);
console.log('Budget loaded.');

// Get or create category groups/categories
const existingGroups = await api.getCategoryGroups();
const existingGroupIds = new Map(existingGroups.map(g => [g.name.toLowerCase(), g.id]));
const existingCatIds = new Map();
for (const g of existingGroups) {
  for (const c of (g.categories || [])) {
    existingCatIds.set(`${g.name.toLowerCase()}:${c.name.toLowerCase()}`, c.id);
  }
}

const catIdMap = new Map();
for (const [groupName, catNames] of groupMap) {
  let groupId = existingGroupIds.get(groupName.toLowerCase());
  if (!groupId) {
    groupId = await api.createCategoryGroup({ name: groupName });
  }
  for (const catName of catNames) {
    const key = `${groupName.toLowerCase()}:${catName.toLowerCase()}`;
    let catId = existingCatIds.get(key);
    if (!catId) {
      catId = await api.createCategory({ name: catName, group_id: groupId });
    }
    catIdMap.set(`${groupName}:${catName}`, catId);
    if (groupName === 'General') catIdMap.set(catName, catId);
  }
}
console.log(`Categories ready: ${catIdMap.size} entries`);

// Get accounts
const accounts = await api.getAccounts();
const accountMap = new Map(accounts.map(a => [a.name, a.id]));
console.log(`Accounts: ${accounts.length}`);

// Group qdata transactions by account
const byAccount = new Map();
for (const t of data.transactions) {
  if (!t.date || t.date > '2025-11-19') continue;
  if (!byAccount.has(t.account)) byAccount.set(t.account, []);
  byAccount.get(t.account).push(t);
}

// Re-import per account with categories
let totalImported = 0;
for (const [acctName, txns] of byAccount) {
  const acctId = accountMap.get(acctName);
  if (!acctId) { console.log(`  SKIP (no match): ${acctName}`); continue; }

  const toImport = txns.map(t => {
    const cat = t.category?.trim();
    const parts = cat?.split(':') || [];
    const lookupKey = parts.length > 1 ? cat : cat;
    const catId = cat && !SKIP_CATEGORIES.has(cat) ? catIdMap.get(lookupKey) : undefined;

    // amount in cents (Actual Budget stores cents)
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

  // Send in chunks to avoid PayloadTooLarge
  const CHUNK = 500;
  for (let i = 0; i < toImport.length; i += CHUNK) {
    await api.importTransactions(acctId, toImport.slice(i, i + CHUNK));
  }
  totalImported += toImport.length;
  console.log(`  ${acctName}: ${toImport.length} transactions`);
}

console.log(`\nDone. Total imported: ${totalImported}`);
await api.shutdown();

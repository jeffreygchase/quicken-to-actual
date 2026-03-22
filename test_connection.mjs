import * as api from '@actual-app/api';
import { mkdirSync } from 'fs';

const DATA_DIR = './actual_api_cache';
mkdirSync(DATA_DIR, { recursive: true });

await api.init({
  dataDir: DATA_DIR,
  serverURL: 'http://localhost:5007',
  password: process.argv[2],
});

const budgets = await api.getBudgets();
console.log('Full budget objects:');
console.log(JSON.stringify(budgets, null, 2));

await api.shutdown();

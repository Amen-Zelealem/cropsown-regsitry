import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { FULL_EXPORT_PERMISSIONS, reasonIsValid } from '../ui/staff-ui/overrides/src/oan/fullExport.ts';

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');

test('a full export needs a real reason', () => {
  assert.equal(reasonIsValid(''), false);
  assert.equal(reasonIsValid('   short    '), false);
  assert.equal(reasonIsValid('Audit of Bensa woreda'), true);
  assert.equal(reasonIsValid('x'.repeat(501)), false);
});

test('the portal and the staff API ask for the same permissions and lengths', () => {
  const api = read('cropsown-extension/src/openg2p_registry_cropsown_extension/full_export_controller.py');
  const log = read('cropsown-extension/src/openg2p_registry_cropsown_extension/full_export.py');
  assert.deepEqual([...FULL_EXPORT_PERMISSIONS], ['register:export', 'register:export_full']);
  assert.match(log, /PERMISSION = "register:export_full"/);
  assert.match(api, /PERMISSIONS = \{"register:export", PERMISSION\}/);
  assert.match(api, /min_length=10, max_length=500/);
});

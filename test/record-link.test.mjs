import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { recordPath } from '../ui/staff-ui/overrides/src/oan/widgets/recordLink.ts';

const register = readFileSync(new URL('../ui/staff-ui/overrides/src/oan/widgets/register.ts', import.meta.url), 'utf8');

const rows = [
  { functional_record_id: 'R-1', internal_record_id: 'id-1', record_name: 'Sample & one' },
  { functional_record_id: 'R-2', internal_record_id: 'a/b?c#d' },
  { functional_record_id: 'R-3' },
  { functional_record_id: 'R-4', internal_record_id: 'id-4' },
  { functional_record_id: 'R-4', internal_record_id: 'id-5' },
];
const path = (value, list = rows) => recordPath('sample', list, 'functional_record_id', value);

test('the row with the record number gives the address the search list uses', () => {
  assert.equal(path('R-1'), '/register/sample/id-1?record_name=Sample%20%26%20one');
});

test('the id goes into the address encoded', () => {
  assert.equal(path('R-2'), '/register/sample/a%2Fb%3Fc%23d');
});

test('the order of the rows and their number do not matter', () => {
  const many = Array.from({ length: 200 }, (_, i) => ({ functional_record_id: `N-${i}`, internal_record_id: `id-${i}` }));
  assert.equal(path('N-150', many), '/register/sample/id-150');
  assert.equal(path('N-150', [...many].reverse()), '/register/sample/id-150');
});

test('no id, two rows with the number, no such row or no rows give plain text', () => {
  for (const value of ['R-3', 'R-4', 'R-9', '', null, undefined]) assert.equal(path(value), null, String(value));
  assert.equal(path('R-1', null), null);
});

test('the link is registered under the one name a read-only table cell looks up', () => {
  assert.match(register, /register\(\{ widget: 'parent-lookup', component: RecordLinkWidget/);
});

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  TOGGLE_ATTR,
  VIEW_TOGGLE_CSS,
  readView,
  storeView,
} from '../ui/staff-ui/overrides/src/oan/viewToggle.ts';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const page = read('ui/staff-ui/overrides/src/app/[locale]/intake-form/[type]/page.tsx');
const toggle = read('ui/staff-ui/overrides/src/oan/ListCardToggle.tsx');
const list = read('ui/staff-ui/overrides/src/oan/SwitchedListPage.tsx');
const KEY = 'intakeFormListView';

const memory = (initial = {}) => {
  const data = { ...initial };
  return { data, getItem: (k) => (k in data ? data[k] : null), setItem: (k, v) => { data[k] = v; } };
};

test('a list opens in the view chosen before, else in the one it asks for (G2R-918)', () => {
  assert.equal(readView(KEY, 'list', memory()), 'list');
  assert.equal(readView(KEY, 'list', memory({ [KEY]: 'card' })), 'card');
  assert.equal(readView(KEY, 'list', memory({ [KEY]: 'grid' })), 'list');
  assert.equal(readView(KEY, 'list', undefined), 'list');
  assert.equal(readView(KEY, 'list', { getItem: () => { throw new Error('blocked'); } }), 'list');
});

test('the choice is kept under the key the platform list reads', () => {
  const storage = memory();
  storeView('card', KEY, storage);
  assert.deepEqual(storage.data, { [KEY]: 'card' });
  assert.doesNotThrow(() => storeView('list', KEY, { setItem: () => { throw new Error('full'); } }));
});

test('the switch sits after the pagination and replaces the three-dot menu on this page only', () => {
  assert.match(VIEW_TOGGLE_CSS, new RegExp(`\\[${TOGGLE_ATTR}\\] \\{ order: 1; \\}`));
  assert.match(VIEW_TOGGLE_CSS, /\[data-oan-view-toggle\] ~ div:has\(> button\[aria-haspopup="true"\] > svg\.lucide-ellipsis-vertical\) \{ display: none; \}/);
  assert.match(toggle, /<style>\{VIEW_TOGGLE_CSS\}<\/style>/);
});

test('two buttons, the active one pressed and highlighted, one click to switch', () => {
  assert.match(toggle, /role="group"/);
  assert.match(toggle, /aria-pressed=\{active\}/);
  assert.match(toggle, /if \(!active\) onChange\(value\);/);
  assert.match(toggle, /t\.has\('list_view'\)/);
  assert.match(toggle, /t\.has\('card_view'\)/);
});

test('switching keeps search, sort and page: only the list is opened again in the new view', () => {
  assert.match(list, /<EntityListPage<T>\s+\{\.\.\.props\}\s+key=\{view\}\s+defaultView=\{view\}\s+viewStorageKey=\{viewStorageKey\}/);
  assert.match(list, /\{actions\}\s+<ListCardToggle view=\{view\} onChange=\{changeView\} \/>/);
  assert.match(list, /const changeView = \(next: ListView\) => \{\s+storeView\(next, viewStorageKey\);\s+setView\(next\);/);
  // search, sort and page are the page's own state, not the list's
  assert.match(page, /const \[searchQuery, setSearchQuery\] = useState/);
  assert.match(page, /const \[currentPage, setCurrentPage\] = useState\(1\)/);
});

test('Submissions take the list with the switch, List first', () => {
  assert.match(page, /import EntityListPage from '@\/oan\/SwitchedListPage';/);
  assert.match(page, /defaultView="list"\s+viewStorageKey="intakeFormListView"/);
});

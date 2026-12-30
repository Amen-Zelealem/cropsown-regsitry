import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { attributeValues, seasonDateCells, seasonDates, seasonWindow } from '../ui/staff-ui/overrides/src/oan/widgets/seasonDates.ts';

const root = new URL('../', import.meta.url);
const sections = readFileSync(
  new URL('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql', root),
  'utf8',
);
const select = readFileSync(new URL('ui/staff-ui/overrides/src/oan/widgets/CascadingSelectWidget.tsx', root), 'utf8');
const twin = readFileSync(new URL('ui/staff-ui/overrides/src/oan/widgets/EthiopianTwinWidget.tsx', root), 'utf8');

const season = {
  'widget-id': 'cs_planning_details_table-dlg-2-season',
  'column-key': 'season',
  'oan-season-dates': { start: 'start_gc', end: 'end_gc', year: '6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year' },
};
const MEHER = { start_month: 6, start_day: 1, end_month: 9, end_day: 30 };

test('the Start and End cells are the same row dialog cells of the named columns', () => {
  assert.deepEqual(seasonDateCells(season), {
    start: 'cs_planning_details_table-dlg-2-start_gc',
    end: 'cs_planning_details_table-dlg-2-end_gc',
    yearPath: '6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year',
  });
});

test('outside a row dialog, or without the mark, nothing is filled', () => {
  assert.equal(seasonDateCells({ ...season, 'widget-id': 'season' }), null);
  assert.equal(seasonDateCells({ ...season, 'oan-season-dates': undefined }), null);
});

test('a season gets its start and end in the crop year', () => {
  assert.deepEqual(seasonWindow(MEHER, '2026'), { start: '2026-06-01', end: '2026-09-30' });
});

test('a season that runs past the year end ends in the next year', () => {
  assert.deepEqual(seasonWindow({ start_month: 10, start_day: 1, end_month: 1, end_day: 31 }, 2026),
    { start: '2026-10-01', end: '2027-01-31' });
});

test('29 February is the 28th in a year without it', () => {
  assert.deepEqual(seasonWindow({ start_month: 2, start_day: 29, end_month: 5, end_day: 31 }, '2027'),
    { start: '2027-02-28', end: '2027-05-31' });
  assert.equal(seasonWindow({ start_month: 2, start_day: 29, end_month: 5, end_day: 31 }, '2028').start, '2028-02-29');
});

test('without dates in Master Data, or without a crop year, nothing is filled', () => {
  assert.equal(seasonWindow(undefined, '2026'), null);
  assert.equal(seasonWindow({ start_month: 6 }, '2026'), null);
  assert.equal(seasonWindow({ ...MEHER, end_day: 31 }, '2026'), null); // 31 September is not a day
  assert.equal(seasonWindow(MEHER, ''), null);
  assert.equal(seasonWindow(MEHER, 'next year'), null);
});

test('the values list is found however the answer is wrapped', () => {
  const values = [{ value_code: 'SEASON_MEHER', attributes: MEHER }];
  assert.deepEqual(attributeValues(values), values);
  assert.deepEqual(attributeValues({ attribute_values: values }), values);
  assert.deepEqual(attributeValues({ response_payload: { attribute_values: values } }), values);
  assert.deepEqual(attributeValues(null), []);
});

const IRRIGATION = { start_month: 10, start_day: 1, end_month: 1, end_day: 31 };
const meher = (year) => ({ start: `${year}-06-01`, end: `${year}-09-30` });
const row = (given) => seasonDates({ changed: false, attributes: MEHER, cropYear: '2026', start: '', end: '', ...given });

test('a changed season sets its dates, and empties the old ones when it has none', () => {
  assert.deepEqual(row({ changed: true, previous: IRRIGATION, start: '2026-10-01', end: '2027-01-31' }), meher(2026));
  // The new season has no dates, or the Season was cleared: the previous season's dates go.
  for (const attributes of [undefined, {}]) {
    assert.deepEqual(row({ changed: true, attributes, previous: IRRIGATION, start: '2026-10-01', end: '2027-01-31' }),
      { start: null, end: null });
  }
  // A date typed over one of them stays.
  assert.deepEqual(row({ changed: true, attributes: undefined, previous: MEHER, start: '2026-06-01', end: '2026-10-15' }),
    { start: null });
  assert.equal(row({ changed: true, attributes: undefined, previous: undefined, start: '2026-06-05', end: '2026-10-15' }), null);
});

test('a changed crop year moves the season\'s own dates, and never a typed one', () => {
  assert.deepEqual(row({ cropYear: '2027', ...meher(2026) }), meher(2027));
  assert.equal(row({ ...meher(2026) }), null);
  assert.equal(row({ cropYear: '2027', start: '2026-06-05', end: '2026-09-30' }), null);
  assert.equal(row({ cropYear: '2027', start: '2026-06-01', end: '2026-10-15' }), null);
  assert.equal(row({ start: '2026-06-05', end: '' }), null);
});

test('an unchanged season fills empty dates, and without Master Data dates touches nothing', () => {
  assert.deepEqual(row({}), meher(2026));
  assert.equal(row({ attributes: undefined, start: '2026-06-05', end: '2026-09-01' }), null);
  assert.equal(row({ attributes: undefined }), null);
});

test('every Season column that sits with Start and End dates fills them, and they can still be typed', () => {
  const marks = sections.match(/"oan-season-dates": \{"start": "start_gc", "end": "end_gc", "year": "[^"]+"\}/g) ?? [];
  assert.equal(marks.length, 4);
  for (const key of ['start_gc', 'end_gc']) {
    const columns = sections.match(new RegExp(`"widget-readonly": (true|false),\\s*"widget-data-path": "${key}"`, 'g')) ?? [];
    assert.equal(columns.length, 4);
    assert.ok(columns.every((column) => column.includes('false')), key);
  }
});

test('all four season tables place display-only Ethiopian twins after both filled dates', () => {
  for (const field of ['start_gc', 'end_gc']) {
    const twins = [...sections.matchAll(new RegExp(
      `"widget": "oan-ethiopian-twin",\\s*"column-key": "${field}_ec",\\s*"widget-gregorian-field": "${field}",\\s*"widget-type": "input",\\s*"widget-label": "${field === 'start_gc' ? 'start_gc_ec' : 'end_gc_ec'}",\\s*"widget-readonly": true,\\s*"widget-data-path": "${field}_ec",\\s*"column-group": "${field === 'start_gc' ? 'Start date' : 'End date'}",\\s*"column-visible-in-table": false`,
      'g'))];
    assert.equal(twins.length, 4, field);
    assert.doesNotMatch(twins[0][0], /widget-twin-save/);
  }
  assert.match(twin, /const date = path\s*\? getValueByPath\(values, source\)\s*: values\[widgetId\.slice/);
  assert.match(twin, /formatInCalendar\(String\(date\), 'ethiopic'\)/);
});

test('the select override runs the season fill', () => {
  assert.match(select, /useSeasonDates\(config\)/);
});

test("a picked plan's dates are kept: dates set together with the season are not replaced (G2R-924)", async () => {
  const { datesCameWithSeason } = await import('../ui/staff-ui/overrides/src/oan/widgets/seasonDates.ts');
  const before = { season: '', start: '', end: '' };
  assert.equal(datesCameWithSeason(before, { season: 'SEASON_MEHER', start: '2026-06-10', end: '2026-10-05' }), true);
  // The user picks a season: the dates have not changed with it, so the season fills them.
  assert.equal(datesCameWithSeason(before, { season: 'SEASON_MEHER', start: '', end: '' }), false);
  const filled = { season: 'SEASON_MEHER', start: '2026-06-01', end: '2026-09-30' };
  assert.equal(datesCameWithSeason(filled, { season: 'SEASON_BELG', start: '2026-06-01', end: '2026-09-30' }), false);
  assert.equal(datesCameWithSeason(null, filled), false);
  assert.equal(datesCameWithSeason(filled, filled), false);
  // A plan may hold only one of the two dates; that one is kept too.
  assert.equal(datesCameWithSeason(before, { season: 'SEASON_MEHER', start: '2026-06-10', end: '' }), true);
  assert.equal(datesCameWithSeason(before, { season: 'SEASON_MEHER', start: '', end: '2026-10-05' }), true);
  const hook = readFileSync(new URL('../ui/staff-ui/overrides/src/oan/widgets/useSeasonDates.ts', import.meta.url), 'utf8');
  assert.match(hook, /if \(changed && datesCameWithSeason\(lastRender\.current, \{ season, start, end \}\)\) \{/);
});

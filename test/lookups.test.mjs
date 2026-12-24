import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  CROP_SOWN_REGISTER,
  FARMER_REGISTER,
  PLANNING_REGISTER,
  cellsToClear,
  exactRecord,
  farmerDetails,
  isCompleteId,
  isStaleFill,
  isYes,
  normalizeId,
  otherId,
  planCells,
  planChoices,
  planLabel,
  rowPrefix,
  rowsOf,
  sameSeason,
} from '../ui/staff-ui/overrides/src/oan/widgets/lookups.ts';
import { farmerPlans, findFarmer } from '../ui/staff-ui/overrides/src/oan/widgets/lookups.ts';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const sections = read('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql');

// Records as the routes give them: search results carry display fields, section data whole rows.
const abebe = {
  internal_record_id: 'farmer-1', farmer_id: 'FR-9000000001', fayda_fan_id: '9000000000000001',
  farmer_name: 'Abebe Kebede Tadesse', gender: 'MALE', region_name: 'Sidama', woreda_name: 'Dara', status: 'ACTIVE',
};
const almaz = { ...abebe, internal_record_id: 'farmer-2', farmer_id: 'FR-9000000002', fayda_fan_id: '9000000000000002', farmer_name: 'Almaz Bekele Haile' };
const cropSown = {
  internal_record_id: 'cs-1', farmer_id: 'FR-9000000002', fayda_fan_id: '9000000000000002', crop_year: '2026', production_season: 'SEASON_MEHER',
};
const cropSownOld = { ...cropSown, internal_record_id: 'cs-0', crop_year: '2025' };
const plans = [
  { internal_record_id: 'p-1', land_id: 'DEMO-LAND-0002', season: 'SEASON_MEHER', commodity: 'CROP_MAIZE', planned_area: '2', land_area: '2',
    region: 'ET16', woreda: 'ET160407', start_gc: '2026-06-01', end_gc: '2026-09-30', scientific_name: 'Zea mays', record_status: 'ACTIVE',
    planned_date: '2026-06-15', expected_yield: '30' },
  { internal_record_id: 'p-2', land_id: 'DEMO-LAND-0003', season: 'SEASON_MEHER', commodity: 'CROP_TEFF', planned_area: '0.75', record_status: 'ACTIVE' },
  { internal_record_id: 'p-3', land_id: 'DEMO-LAND-0004', season: 'SEASON_MEHER', commodity: 'CROP_TEFF', record_status: 'INACTIVE' },
];

function fakeRoutes({ farmers = [], cropSowns = [], plansOf = {} }) {
  const calls = [];
  const request = async (service, endpoint, method, params) => {
    calls.push([service, endpoint, params]);
    assert.equal(service, 'register');
    assert.equal(method, 'POST');
    const pool = params.register_id === FARMER_REGISTER ? farmers : cropSowns;
    if (endpoint === 'records') {
      const hits = pool.filter((r) => Object.values(r).some((v) => String(v).includes(params.search_text)));
      return { records: hits.map((r) => ({ internal_record_id: r.internal_record_id, display_fields: [{ field_name: 'farmer_id', value: r.farmer_id }] })), pagination: {} };
    }
    if (endpoint === 'section-data') {
      if (params.section_register_id === PLANNING_REGISTER) return plansOf[params.internal_record_id] ?? [];
      return pool.filter((r) => r.internal_record_id === params.internal_record_id);
    }
    throw new Error(`unexpected ${endpoint}`);
  };
  return { request, calls };
}

test('Farmer ID and FAN are complete only in their own shape (G2R-922)', () => {
  assert.equal(isCompleteId('farmer_id', ' fr-9000000001 '), true);
  assert.equal(isCompleteId('farmer_id', 'FR-90000'), false);
  assert.equal(isCompleteId('fayda_fan_id', '9000 0000 0000 0001'), true);
  assert.equal(isCompleteId('fayda_fan_id', '900000000000000'), false);
  assert.equal(normalizeId('fayda_fan_id', '9000 0000 0000 0001'), '9000000000000001');
});

test('either identifier finds the farmer already in Crop, by an exact match only', async () => {
  const { request } = fakeRoutes({ farmers: [abebe, almaz] });
  assert.equal((await findFarmer(request, 'farmer_id', 'FR-9000000001')).farmer_name, 'Abebe Kebede Tadesse');
  assert.equal((await findFarmer(request, 'fayda_fan_id', '9000 0000 0000 0002')).farmer_name, 'Almaz Bekele Haile');
  assert.equal(await findFarmer(request, 'farmer_id', 'FR-9000000009'), undefined);
});

test("a farmer known only from a Crop sown record is found there", async () => {
  const { request, calls } = fakeRoutes({ farmers: [], cropSowns: [cropSown] });
  assert.equal((await findFarmer(request, 'farmer_id', 'FR-9000000002')).internal_record_id, 'cs-1');
  assert.deepEqual(calls.filter((c) => c[1] === 'records').map((c) => c[2].register_id), [FARMER_REGISTER, CROP_SOWN_REGISTER]);
});

test('the found farmer fills the empty identifier and shows name, gender and place', () => {
  const details = farmerDetails(abebe);
  assert.deepEqual(details, {
    farmer_id: 'FR-9000000001', fayda_fan_id: '9000000000000001', name: 'Abebe Kebede Tadesse',
    gender: 'MALE', place: 'Sidama, Dara', status: 'ACTIVE',
  });
  assert.equal(otherId('farmer_id', details, ''), '9000000000000001');
  assert.equal(otherId('fayda_fan_id', details, null), 'FR-9000000001');
  assert.equal(otherId('farmer_id', details, '9999999999999999'), null);
  assert.equal(farmerDetails({ first_name: 'Dawit', last_name: 'Gebre' }).name, 'Dawit Gebre');
});

test("the farmer's plans are those of the intake's crop year and season (G2R-924)", async () => {
  const { request } = fakeRoutes({ cropSowns: [cropSown, cropSownOld], plansOf: { 'cs-1': plans, 'cs-0': [{ land_id: 'OLD' }] } });
  const found = await farmerPlans(request, 'farmer_id', 'FR-9000000002', '2026', 'SEASON_MEHER');
  assert.deepEqual(found.map((p) => p.land_id), ['DEMO-LAND-0002', 'DEMO-LAND-0003', 'DEMO-LAND-0004']);
  assert.deepEqual(await farmerPlans(request, 'farmer_id', 'FR-9000000002', '2026', 'SEASON_BELG'), []);
  assert.equal(sameSeason(cropSown, '', ''), true);
});

test('several plans: the user picks one by plot, season and crop; inactive plans are not offered', () => {
  const labels = { SEASON_MEHER: 'Meher', CROP_MAIZE: 'Maize', CROP_TEFF: 'Teff' };
  assert.equal(planLabel(plans[0], labels), 'Land DEMO-LAND-0002 · Meher · Maize · 2 ha');
  assert.deepEqual(planChoices(plans, labels).map((c) => c.label), [
    'Land DEMO-LAND-0002 · Meher · Maize · 2 ha',
    'Land DEMO-LAND-0003 · Meher · Teff · 0.75 ha',
  ]);
});

test("the picked plan fills the row's plan fields; actual date, growth duration and crop area stay the user's", () => {
  const mark = planMark();
  const cells = planCells(plans[0], 'cs_cultivation_details_table-dlg-1-', mark.fill);
  assert.deepEqual(cells, {
    'cs_cultivation_details_table-dlg-1-land_id': 'DEMO-LAND-0002',
    'cs_cultivation_details_table-dlg-1-commodity': 'CROP_MAIZE',
    'cs_cultivation_details_table-dlg-1-land_area': '2',
    'cs_cultivation_details_table-dlg-1-region': 'ET16',
    'cs_cultivation_details_table-dlg-1-woreda': 'ET160407',
    'cs_cultivation_details_table-dlg-1-season': 'SEASON_MEHER',
    'cs_cultivation_details_table-dlg-1-start_gc': '2026-06-01',
    'cs_cultivation_details_table-dlg-1-end_gc': '2026-09-30',
    'cs_cultivation_details_table-dlg-1-scientific_name': 'Zea mays',
  });
  for (const column of ['actual_cultivation_date', 'actual_growth_duration_days', 'actual_crop_area', 'planned_date', 'expected_yield']) {
    assert.ok(!mark.fill.includes(column), column);
  }
});

test('helpers: dialog row prefix, Yes, and the routes\' rows', () => {
  assert.equal(rowPrefix({ 'widget-id': 'cs_cultivation_details_table-dlg-3-land_id', 'column-key': 'land_id' }), 'cs_cultivation_details_table-dlg-3-');
  assert.equal(rowPrefix({ 'widget-id': 'land_id', 'column-key': 'land_id' }), null);
  assert.equal(isYes(true) && isYes('true') && !isYes(false) && !isYes(''), true);
  assert.deepEqual(rowsOf({ records: [1] }), [1]);
  assert.deepEqual(rowsOf([2]), [2]);
  assert.deepEqual(rowsOf({}), []);
  assert.equal(exactRecord([abebe, abebe], 'farmer_id', 'FR-9000000001'), undefined);
});

test('a corrected Farmer ID or FAN drops what was filled from the old one', () => {
  const filled = { source: 'farmer_id', from: 'FR-9000000001', value: '9000000000000001' };
  const stale = (last, value, other) => isStaleFill(last, 'farmer_id', 'farmer_id', value, other);
  assert.equal(stale(filled, 'FR-9000000002', '9000000000000001'), true);
  assert.equal(stale(filled, '', '9000000000000001'), true);
  assert.equal(stale(filled, ' fr-9000000001 ', '9000000000000001'), false);
  assert.equal(stale(filled, 'FR-9000000002', '9999999999999999'), false);
  assert.equal(stale(undefined, 'FR-9000000002', '9000000000000001'), false);
  // The last fill went the other way (from the FAN), so the Farmer ID field drops nothing.
  assert.equal(stale({ ...filled, source: 'fayda_fan_id' }, '', '9000000000000001'), false);
  const component = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.match(component, /if \(isStaleFill\(lookupFills\.get\(pair\)[\s\S]*?dispatch\(setValues\(\{ \[mark\.other\]: '' \}/);
  assert.match(component, /const filled = \{ source: widgetId, from: normalizeId\(mark\.kind, value\), value: fill \};\s*lookupFills\.set\(pair, filled\);/);
});

test('picking another plan empties what only the previous one filled, not what the user changed', () => {
  const columns = planMark().fill;
  const first = planCells({ ...plans[0], seed_variety: 'BH-661', latitude: '7.1' }, 'r-', columns);
  const second = planCells(plans[1], 'r-', columns);
  const row = { ...first, 'r-latitude': '7.2' };
  const cleared = cellsToClear(first, second, row);
  assert.equal(cleared['r-seed_variety'], '');
  assert.equal(cleared['r-scientific_name'], '');
  assert.ok(!('r-latitude' in cleared), 'typed over');
  assert.ok(!('r-land_id' in cleared), 'set again by the second plan');
  const component = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.match(component, /setValues\(\{ \.\.\.cellsToClear\(previous, cells, values\), \.\.\.cells \}/);
});

function planMark() {
  const at = sections.indexOf("'cropsown_cultivation_details_section_01','c9ee1d48");
  const land = sections.indexOf('"column-key": "land_id",', at);
  const line = sections.slice(land).split('\n')[1].trim();
  assert.ok(line.startsWith('"oan-plan-pick": '), line);
  return JSON.parse(line.slice('"oan-plan-pick": '.length).replace(/,$/, ''));
}

test('the marks: Farmer ID and FAN on the farmer look-up section, the plan pick on Cultivation Land ID', () => {
  const lookup = sections.slice(sections.indexOf("'crop_farmer_lookup','6b06a95a"), sections.indexOf("'cropsown_intake_record_section_01'"));
  assert.match(lookup, /"widget-id": "farmer_id",\s*"oan-farmer-lookup": \{"kind": "farmer_id", "other": "fayda_fan_id"\},/);
  assert.match(lookup, /"widget-id": "fayda_fan_id",\s*"oan-farmer-lookup": \{"kind": "fayda_fan_id", "other": "farmer_id"\},/);
  const mark = planMark();
  assert.deepEqual([mark.when, mark.farmer, mark.fan, mark.year, mark.season],
    ['is_planning_record_created', 'farmer_id', 'fayda_fan_id', 'crop_year', 'production_season']);
  assert.ok(['land_id', 'commodity', 'season', 'start_gc', 'end_gc', 'crop_category', 'local_name', 'scientific_name', 'cropping_system', 'latitude', 'longitude'].every((c) => mark.fill.includes(c)));
  const register = read('ui/staff-ui/overrides/src/oan/widgets/register.ts');
  assert.match(register, /widgetRegistry\.register\(\{ widget: 'text', component: OanTextWidget as never \}\);/);
});

test('what the look-up filled is kept for the page, so a reload still lets a corrected ID empty it', async () => {
  const { fillKey, readFill, writeFill, isStaleFill } = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');
  const data = {};
  const storage = { getItem: (k) => (k in data ? data[k] : null), setItem: (k, v) => { data[k] = v; }, removeItem: (k) => { delete data[k]; } };
  const key = fillKey('/en/intake-form/cropsown/new/f1?sid=s1', 'farmer_id|fayda_fan_id');
  assert.equal(key, 'oan-lookup-fill:/en/intake-form/cropsown/new/f1?sid=s1:farmer_id|fayda_fan_id');
  const filled = { source: 'farmer_id', from: 'FR-9000000002', value: '9000000000000002' };
  writeFill(storage, key, filled);
  // After a reload the memory is empty, the session storage is not.
  const kept = readFill(storage, key);
  assert.deepEqual(kept, filled);
  assert.equal(isStaleFill(kept, 'farmer_id', 'farmer_id', 'FR-9000000001', '9000000000000002'), true);
  writeFill(storage, key, undefined);
  assert.equal(readFill(storage, key), undefined);
  assert.equal(readFill({ getItem: () => '{bad' }, key), undefined);
  assert.equal(readFill(undefined, key), undefined);
  const widget = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.match(widget, /const kept = readFill\(session\(\), stored\);/);
  assert.match(widget, /writeFill\(session\(\), fillKey\(pageKey\(\), pair\), filled\);/);
});

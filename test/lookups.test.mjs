import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import test from 'node:test';

// The app's build adds the extension; Node does not.
registerHooks({ resolve: (name, context, next) => next(name === './rowRules' ? `${name}.ts` : name, context) });
const {
  CROP_SOWN_REGISTER,
  FARMER_REGISTER,
  PLANNING_REGISTER,
  cellsToClear,
  exactRecord,
  farmerDetails,
  isCompleteId,
  lastId,
  lateOtherId,
  missingLookupStatus,
  onIdChange,
  isYes,
  normalizeId,
  otherId,
  planCells,
  planChoices,
  planLabel,
  rowPrefix,
  rowsOf,
  sameSeason,
  farmerPlans,
  findFarmer,
} = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');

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
  assert.equal(otherId('farmer_id', details, '9999999999999999'), null, 'a filled field is never overwritten');
  assert.equal(otherId('farmer_id', details, '9000 0000 0000 0001'), null);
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
  assert.equal(planLabel(plans[0], labels), 'Land DEMO-LAND-0002 · Meher · Maize · 2 hectares');
  assert.deepEqual(planChoices(plans, labels).map((c) => c.label), [
    'Land DEMO-LAND-0002 · Meher · Maize · 2 hectares',
    'Land DEMO-LAND-0003 · Meher · Teff · 0.75 hectares',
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

test('a failed request is not read as "not in Crop" or "no plan"', async () => {
  const { listLabels } = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');
  const failing = async () => null; // the staff portal's handler answers null on an error
  await assert.rejects(findFarmer(failing, 'farmer_id', 'FR-9000000001'));
  await assert.rejects(farmerPlans(failing, 'farmer_id', 'FR-9000000001', '2026', 'SEASON_MEHER'));
  await assert.rejects(listLabels(failing, 'CROP_SEASON'));
});

test("every crop record of the farmer is searched for plans, not only the first five", async () => {
  const old = Array.from({ length: 7 }, (_, i) => ({ ...cropSown, internal_record_id: `old-${i}`, crop_year: String(2019 + i) }));
  const { request, calls } = fakeRoutes({ cropSowns: [...old, { ...cropSown, internal_record_id: 'now' }], plansOf: { now: plans } });
  const paged = async (service, endpoint, method, params) => {
    const answer = await request(service, endpoint, method, params);
    return endpoint === 'records' ? { records: answer.records.slice(0, params.page_size) } : answer;
  };
  assert.equal((await farmerPlans(paged, 'farmer_id', 'FR-9000000002', '2026', 'SEASON_MEHER')).length, 3);
  assert.ok(calls.length > 7);
});

test('after a row is reopened, the plan it holds is the one its cells match, not the first of the Land ID', async () => {
  const { heldPlan } = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');
  const columns = planMark().fill;
  const maize = { ...plans[0], seed_variety: 'BH-661' };
  const teff = { ...plans[1], land_id: maize.land_id, seed_variety: 'QUNCHO' };
  const row = planCells(teff, 'r-', columns);
  assert.equal(heldPlan([maize, teff], row, 'r-', columns), teff);
  assert.equal(heldPlan([maize, teff], { 'r-land_id': 'OTHER' }, 'r-', columns), undefined);
});

test('the plan names and the gender are in the words of the screen', () => {
  assert.equal(planLabel(plans[0], {}, 'የመሬት መለያ'), 'የመሬት መለያ DEMO-LAND-0002 · SEASON_MEHER · CROP_MAIZE · 2 hectares');
  const widget = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.match(widget, /details\.gender && say\(t, details\.gender, details\.gender\)/);
  assert.match(widget, /say\(t, 'Land ID', 'Land'\)/);
});

test('the not-found note says when the Farmer Registry is asked: at Submit, not at the next step', () => {
  const files = [
    'translation/domain.json',
    'ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx',
    'cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/registry-configurations/registry_languages.sql',
  ];
  for (const file of files) assert.doesNotMatch(read(file), /at the next step/, file);
});

test('a filled or cleared identifier is written where the field is shown and saved from', async () => {
  const { shownValue, fieldWrite } = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');
  // A saved section holds its values under the field's data path as well as under the field id.
  const values = { sec: { farmer_id: 'FR-9000000002', fayda_fan_id: '9000000000000001' }, fayda_fan_id: '' };
  assert.equal(shownValue(values, 'sec.farmer_id', 'fayda_fan_id'), '9000000000000001');
  assert.deepEqual(fieldWrite(values, 'sec.farmer_id', 'fayda_fan_id', ''),
    { fayda_fan_id: '', sec: { farmer_id: 'FR-9000000002', fayda_fan_id: '' } });
  assert.deepEqual(fieldWrite({}, 'sec.farmer_id', 'fayda_fan_id', 'x'), { fayda_fan_id: 'x', sec: { fayda_fan_id: 'x' } });
  assert.deepEqual(fieldWrite({}, '', 'fayda_fan_id', 'x'), { fayda_fan_id: 'x' });
  assert.equal(shownValue({ fayda_fan_id: 'x' }, '', 'fayda_fan_id'), 'x');
  const widget = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.match(widget, /fieldWrite\(now\(\), path, mark\.other, next\)/);
});

test('the hectare unit and the season and crop names of a plan are in the words of the screen', () => {
  assert.equal(planLabel(plans[0], { SEASON_MEHER: 'መኸር' }, 'Land', 'ሄክታር'), 'Land DEMO-LAND-0002 · መኸር · CROP_MAIZE · 2 ሄክታር');
  const widget = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.match(widget, /say\(t, 'oan_unit_hectare', 'hectares'\)/);
  assert.match(widget, /\[code, say\(t, name, name\)\]/);
  const sql = read('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/registry-configurations/registry_languages.sql');
  assert.equal(sql.match(/"oan_unit_hectare":/g).length, 4);
  assert.equal(JSON.parse(read('translation/domain.json')).oan_unit_hectare, 'hectares');
});

// The two fields as the widget runs them: on a change, onIdChange before the look-up, then lastId.
// `saved` is what Next would send.
const FIELDS = ['farmer_id', 'fayda_fan_id'];
const ID = { farmer_id: 'FR-9000000001', fayda_fan_id: '9000000000000001' };
const TO = { farmer_id: 'FR-9000000002', fayda_fan_id: '9000000000000002' };
const NOBODY = { farmer_id: 'FR-9000000009', fayda_fan_id: '9000000000000009' };
const beside = (kind) => FIELDS.find((f) => f !== kind);
const pairOf = (farmer) => ({ farmer_id: farmer.farmer_id, fayda_fan_id: farmer.fayda_fan_id });

function openForm(held = { farmer_id: '', fayda_fan_id: '' }, { fails = false } = {}) {
  const saved = { ...held };
  const last = {};
  const routes = fakeRoutes({ farmers: [abebe, almaz] });
  const form = { saved, fails };
  const note = (kind, typed) => { last[kind] = lastId(kind, last[kind], saved[kind], saved[beside(kind)], typed); };
  async function changed(kind, typed) {
    const other = beside(kind);
    const canClearFarmerId = kind === 'fayda_fan_id' && form.lookupWroteFarmerId === String(saved.farmer_id ?? '').replace(/\s+/g, '').toUpperCase();
    if (kind === 'farmer_id' && typed) form.lookupWroteFarmerId = undefined;
    const step = onIdChange(kind, last[kind], saved[kind], saved[other], typed, canClearFarmerId);
    if (step.empty) {
      saved[other] = '';
      if (kind === 'fayda_fan_id') form.lookupWroteFarmerId = undefined;
    }
    note(kind, typed);
    note(other, false);
    form.whileLooking = { ...saved };
    if (!step.lookUp) return;
    const record = await findFarmer(form.fails ? async () => null : routes.request, kind, saved[kind]).catch(() => undefined);
    const fill = record && otherId(kind, farmerDetails(record), saved[other]);
    if (fill) {
      saved[other] = fill;
      if (other === 'farmer_id') form.lookupWroteFarmerId = fill.replace(/\s+/g, '').toUpperCase();
      note(kind, typed);
      await changed(other, false);
    }
  }
  form.type = async (kind, value) => { saved[kind] = value; await changed(kind, true); };
  // The values arrive with the form; nobody is in a field.
  form.load = async () => { for (const kind of FIELDS) await changed(kind, false); return form; };
  return form;
}

// How the form comes to hold farmer one's pair: typed now, or saved before and opened again
// (after a reload, from the Submissions list, in another tab), with nothing remembered.
const OPENED = {
  'new intake': async () => { const form = openForm(); await form.type('farmer_id', ID.farmer_id); return form; },
  reload: () => openForm(pairOf(abebe)).load(),
  'reopened draft': () => openForm(pairOf(abebe)).load(),
  'new tab': () => openForm(pairOf(abebe)).load(),
};

for (const [name, open] of Object.entries(OPENED)) {
  for (const kind of FIELDS) {
    const other = beside(kind);
    test(`${name}: a changed ${kind} never keeps the other identifier of the farmer before`, async () => {
      for (const [outcome, value, expected] of [
        ['found', TO[kind], TO[other]], ['not found', NOBODY[kind], ''], ['failed look-up', TO[kind], ''],
      ]) {
        const form = await open();
        assert.deepEqual(form.saved, pairOf(abebe), outcome);
        form.fails = outcome === 'failed look-up';
        await form.type(kind, value);
        const actual = kind === 'fayda_fan_id' ? { farmer_id: ID.farmer_id, fayda_fan_id: value } : { [kind]: value, [other]: expected };
        assert.deepEqual(form.saved, actual, outcome);
      }
    });
  }
}

test('while the look-up runs, the old identifier is already gone', async () => {
  const form = await OPENED['reopened draft']();
  form.fails = true;
  await form.type('farmer_id', TO.farmer_id);
  assert.equal(form.whileLooking.fayda_fan_id, '');
});

test('a changed identifier typed one character at a time empties the other once complete', async () => {
  const form = await OPENED['reopened draft']();
  for (const value of ['FR-900000000', '', 'FR-9', 'FR-9000000009']) await form.type('farmer_id', value);
  assert.deepEqual(form.saved, { farmer_id: NOBODY.farmer_id, fayda_fan_id: '' });
});

test('a Farmer ID and a FAN typed by hand one after the other both stay', async () => {
  for (const [first, fails] of [['farmer_id', false], ['fayda_fan_id', false], ['farmer_id', true], ['fayda_fan_id', true]]) {
    const form = openForm(undefined, { fails });
    for (const kind of [first, beside(first)]) {
      await form.type(kind, NOBODY[kind].slice(0, -1));
      await form.type(kind, NOBODY[kind]);
    }
    assert.deepEqual(form.saved, NOBODY, `${first} first, fails: ${fails}`);
  }
});

test('hand-typed for one farmer, then both typed for another: the new pair stays', async () => {
  const form = openForm({ ...NOBODY });
  await form.load();
  await form.type('farmer_id', 'FR-9000000008');
  assert.equal(form.saved.fayda_fan_id, '');
  await form.type('fayda_fan_id', '9000000000000008');
  assert.deepEqual(form.saved, { farmer_id: 'FR-9000000008', fayda_fan_id: '9000000000000008' });
});

test('a hand-typed identifier is kept when a look-up finds a different farmer', async () => {
  const form = openForm();
  await form.type('fayda_fan_id', NOBODY.fayda_fan_id);
  await form.type('farmer_id', ID.farmer_id);
  assert.deepEqual(form.saved, { farmer_id: ID.farmer_id, fayda_fan_id: NOBODY.fayda_fan_id });
});

test('a second identifier typed while the first look-up runs is not overwritten by the late answer', () => {
  const details = farmerDetails(abebe);
  assert.equal(lateOtherId('farmer_id', details, ''), ID.fayda_fan_id, 'empty field');
  assert.equal(lateOtherId('farmer_id', details, TO.fayda_fan_id), null, 'another FAN typed');
  assert.equal(lateOtherId('fayda_fan_id', details, TO.farmer_id), null, 'the other way round');
  const widget = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.match(widget, /lateOtherId\(mark\.kind, details, shownValue\(now\(\)/);
});

test('a lookup-written Farmer ID is replaced after a FAN change; a draft Farmer ID is kept', async () => {
  const found = openForm();
  await found.type('fayda_fan_id', ID.fayda_fan_id);
  assert.equal(found.saved.farmer_id, ID.farmer_id);
  await found.type('fayda_fan_id', TO.fayda_fan_id);
  assert.deepEqual(found.saved, pairOf(almaz));

  const draft = await OPENED['reopened draft']();
  await draft.type('fayda_fan_id', TO.fayda_fan_id);
  assert.deepEqual(draft.saved, { farmer_id: ID.farmer_id, fayda_fan_id: TO.fayda_fan_id });
});

test('a typed Farmer ID is kept in either typing order when the other farmer is found', async () => {
  for (const first of FIELDS) {
    const form = openForm();
    await form.type(first, first === 'farmer_id' ? ID.farmer_id : TO.fayda_fan_id);
    await form.type(beside(first), first === 'farmer_id' ? TO.fayda_fan_id : ID.farmer_id);
    assert.equal(form.saved.farmer_id, ID.farmer_id, `${first} first`);
    assert.equal(form.saved.fayda_fan_id, first === 'farmer_id' ? TO.fayda_fan_id : ID.fayda_fan_id, `${first} first`);
  }
});

test('the widget keeps lookup provenance only for its mounted page', () => {
  const widget = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');
  assert.doesNotMatch(widget, /sessionStorage|location\.pathname/);
  assert.match(widget, /onIdChange\(mark\.kind, last\.current, value,[\s\S]*?if \(step\.empty\) \{/);
  assert.match(widget, /last\.current = lastId\(mark\.kind, last\.current/);
});

test("a plan's area is shown and filled without the digits the database adds", () => {
  const plan = { land_id: 'LAND-1', planned_area: '10.1300000000000007815970093361102044582366943359375' };
  assert.equal(planLabel(plan), 'Land LAND-1 · 10.13 hectares');
  assert.equal(planLabel({ land_id: 'LAND-1', planned_area: '0.125' }), 'Land LAND-1 · 0.125 hectares');
  assert.deepEqual(planCells(plan, '', ['planned_area']), { planned_area: '10.13' });
});


test('a known Crop Farmer ID does not show the not-in-Crop note for a missing FAN', () => {
  assert.equal(missingLookupStatus('fayda_fan_id', true, true, 'FARMER_NOT_FOUND'), 'idle');
  assert.equal(missingLookupStatus('fayda_fan_id', true, true, 'UNAVAILABLE'), 'idle', 'an unavailable Farmer Registry cannot say the Crop farmer is missing');
  assert.equal(missingLookupStatus('fayda_fan_id', true, true, undefined), 'idle', 'no registry result cannot say the Crop farmer is missing');
  assert.equal(missingLookupStatus('fayda_fan_id', false, true, 'FARMER_NOT_FOUND'), 'registryMissing');
  assert.equal(missingLookupStatus('farmer_id', true, true, 'FARMER_NOT_FOUND'), 'registryMissing');
});

// The search matches the full identifiers; its results show them as the masking rule of the field says.
const LISTED = {
  'partly hidden': (row) => ({ farmer_id: `${row.farmer_id.slice(0, 8)}*****`, fayda_fan_id: `${row.fayda_fan_id.slice(0, 8)}********` }),
  'fully hidden': () => ({ farmer_id: '****', fayda_fan_id: '****' }),
};
for (const [how, listed] of Object.entries(LISTED)) {
  const masked = (routes) => async (service, endpoint, method, params) => {
    const answer = await routes.request(service, endpoint, method, params);
    if (endpoint !== 'records') return answer;
    const whole = [abebe, almaz, cropSown, otherCrop];
    return { records: answer.records.map(({ internal_record_id }) => ({
      internal_record_id,
      display_fields: Object.entries(listed(whole.find((row) => row.internal_record_id === internal_record_id)))
        .map(([field_name, value]) => ({ field_name, value })),
    })) };
  };
  // Another farmer's crop record that the search also finds: it has Almaz's identifiers in another field.
  const otherCrop = {
    ...cropSown, internal_record_id: 'cs-2', farmer_id: 'FR-9000000001', fayda_fan_id: '9000000000000001',
    remarks: 'Shares land with FR-9000000002, 9000000000000002',
  };

  test(`a farmer is found when the list shows the IDs ${how}`, async () => {
    const inFarmers = masked(fakeRoutes({ farmers: [abebe, almaz] }));
    assert.equal((await findFarmer(inFarmers, 'farmer_id', 'FR-9000000002')).farmer_name, 'Almaz Bekele Haile');
    assert.equal((await findFarmer(inFarmers, 'fayda_fan_id', '9000000000000001')).farmer_name, 'Abebe Kebede Tadesse');
    assert.equal(await findFarmer(inFarmers, 'farmer_id', 'FR-9000000009'), undefined);

    const inCrops = masked(fakeRoutes({ cropSowns: [otherCrop, cropSown] }));
    assert.equal((await findFarmer(inCrops, 'farmer_id', 'FR-9000000002')).internal_record_id, 'cs-1');
    const onlyOther = masked(fakeRoutes({ cropSowns: [otherCrop] }));
    assert.equal(await findFarmer(onlyOther, 'farmer_id', 'FR-9000000002'), undefined, 'another farmer is not taken for this one');
  });

  test(`the farmer's plans are found when the list shows the IDs ${how}`, async () => {
    const request = masked(fakeRoutes({
      cropSowns: [otherCrop, cropSown], plansOf: { 'cs-1': plans, 'cs-2': [{ internal_record_id: 'p-other', land_id: 'OTHER-FARMER' }] },
    }));
    assert.deepEqual(await farmerPlans(request, 'farmer_id', 'FR-9000000002', '2026', 'SEASON_MEHER'), plans);
    assert.deepEqual(await farmerPlans(request, 'fayda_fan_id', '9000000000000002', '2026', 'SEASON_MEHER'), plans);
  });
}

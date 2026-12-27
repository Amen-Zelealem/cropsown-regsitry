import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import test from 'node:test';
import {
  answerCells,
  asksFirst,
  canPick,
  changeFill,
  cropLabel,
  earlierCells,
  earlierLandCells,
  earlierLands,
  earlierRecords,
  emptyRows,
  fillsKey,
  heldFill,
  isEmptyPart,
  isGrey,
  keepFill,
  landCells,
  landKey,
  landLabel,
  landOfRow,
  matchedFill,
  mayFill,
  openPrefix,
  overlooked,
  plain,
  readFills,
  recordsOn,
  rowOf,
  rowParts,
  rowsWithSeason,
  tablesWithRows,
  whoAsks,
  wordOf,
} from '../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts';
import { overLimitMessage } from '../ui/staff-ui/overrides/src/oan/widgets/rowLimit.ts';

// The app's build adds the extension; Node does not.
registerHooks({ resolve: (name, context, next) => next(name === './rowRules' ? `${name}.ts` : name, context) });
const { fieldWrite, onIdChange } = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');

const col = (key, more = {}) => ({ 'column-key': key, ...more });
const fill = (key, mark, more = {}) => col(key, { 'oan-fill': mark, ...more });
const clustered = { 'widget-data-options': { action: 'show', condition: { field: 'cluster_status', value: 'CLUSTERED', operator: 'contains' } } };

const cultivation = [
  col('is_planning_record_created', { 'oan-earlier-stages': ['planning'] }),
  col('land_id', { 'oan-land-picker': true }),
  fill('is_plot_not_registered', 'registered'),
  ...['land_area', 'ownership_type', 'soil_fertility_type', 'region', 'zone', 'woreda', 'kebele', 'latitude', 'longitude'].map((k) => fill(k, 'land')),
  fill('season', 'season'),
  fill('start_gc', 'earlier'),
  fill('end_gc', 'earlier'),
  fill('crop_category', 'earlier'),
  fill('plot_category', 'earlier'),
  col('commodity'),
  fill('seed_variety', 'earlier'),
  fill('crop_map', 'earlier', { 'oan-row-paths': { latitude: 'crop_latitude' } }),
  fill('crop_latitude', 'earlier'),
  // Marked by mistake: they stay the user's.
  fill('actual_cultivation_date', 'earlier'),
  fill('actual_crop_area', 'earlier'),
  fill('actual_growth_duration_days', 'earlier'),
  fill('actual_yield', 'earlier'),
  fill('actual_seed_qty', 'earlier'),
  fill('actual_fertilizer_type', 'earlier'),
];
const [part] = rowParts(cultivation);

const sowing = [
  col('cluster_status'),
  col('is_cluster_land_recorded', { 'oan-earlier-stages': ['cultivation', 'planning'], ...clustered }),
  col('cluster_land_id', { 'oan-land-picker': true, ...clustered }),
  fill('cluster_kebele', 'land', clustered),
  fill('cluster_name', 'earlier', clustered),
  fill('agro_ecological_zone', 'earlier', clustered),
  col('is_land_recorded', { 'oan-earlier-stages': ['cultivation', 'planning'] }),
  col('land_id', { 'oan-land-picker': true }),
  fill('land_area', 'land'),
  col('commodity'),
];
const [cluster, single] = rowParts(sowing);

const LAND = {
  record_id: 'x1', land_id: 'LAND-1', land_area: 1.5, ownership_type: 'OWNED', soil_fertility_type: 'FERTILE',
  region: 'ET01', zone: 'ET0101', woreda: 'ET010101', kebele: 'ET01010101', latitude: null, longitude: null, land_use: 'CROPLAND',
};
const NAME_ONLY = { ...LAND, land_id: 'LAND-2', region: null, zone: null, woreda: null, kebele: 'Made-up kebele', soil_fertility_type: 'rather good', land_use: 'mixed' };
const words = { landId: 'Land ID', noLandId: 'No Land ID', unit: 'ha', name: (code) => ({ OWNED: 'Owned', CROP_COMMODITY_TEFF: 'Teff' })[code] ?? code };

const plan = (id, more = {}) => ({
  internal_record_id: id, record_status: 'ACTIVE', land_id: 'LAND-1', land_area: 1.5, region: 'ET01', kebele: 'ET01010101',
  commodity: 'CROP_COMMODITY_TEFF', crop_category: 'CEREALS', start_gc: '2025-06-01', planned_area: 1, last_approved_at: '2025-05-01T00:00:00', ...more,
});
const stages = (planning, more = []) => [...more, { stage: 'planning', rows: planning }];
const records = (...rows) => earlierRecords(stages(rows), part);

test('the marks name the columns of the land, the question, the crop and what is filled', () => {
  assert.equal(part.landId, 'land_id');
  assert.equal(part.question, 'is_planning_record_created');
  assert.deepEqual(part.stages, ['planning']);
  assert.equal(part.crop, 'commodity');
  assert.equal(part.registered, 'is_plot_not_registered');
  assert.ok(part.land.includes('kebele') && !part.land.includes('season'));
  assert.deepEqual(rowParts([col('land_id')]), [], 'a table without marks');
});

test('actual date, area, duration, yield, seed and fertilizer are never filled, whatever is marked', () => {
  assert.deepEqual(part.earlier, ['start_gc', 'end_gc', 'crop_category', 'plot_category', 'seed_variety', 'crop_map', 'crop_latitude']);
  for (const key of ['actual_cultivation_date', 'planned_date', 'sowing_date', 'harvest_date', 'cluster_harvest_date', 'planned_area', 'actual_crop_area',
    'area_sown', 'cluster_area_sown', 'area_harvested', 'growth_duration_days', 'actual_yield', 'expected_yield', 'planned_seed_qty', 'actual_seed_class',
    'seed_source', 'fertilizer_type', 'planned_fertilizer_qty', 'qty_harvested']) assert.ok(!mayFill(key), key);
  for (const key of ['land_area', 'cluster_area_hectare', 'start_gc', 'seed_variety', 'water_source']) assert.ok(mayFill(key), key);
  const cells = earlierCells(records(plan('p1', { actual_yield: 9, actual_crop_area: 3 }))[0], part);
  assert.ok(!Object.keys(cells).some((key) => key.startsWith('actual_')));
});

test('a Sowing row has two lands; the clustered one has no crop of its own', () => {
  assert.equal(cluster.prefix, 'cluster_');
  assert.equal(cluster.question, 'is_cluster_land_recorded');
  assert.equal(cluster.crop, null);
  assert.deepEqual(cluster.earlier, ['cluster_name', 'agro_ecological_zone']);
  assert.equal(single.question, 'is_land_recorded');
  assert.equal(single.crop, 'commodity');
  assert.deepEqual(single.earlier, []);
});

test('the open row window is found in the form values', () => {
  const values = { 't-dlg-1-land_id': undefined, 't-dlg-2-land_id': 'A', 't-dlg-2-commodity': null, 't-dlg-9-else': 1, land_id: 'B' };
  assert.equal(openPrefix(values, 't', cultivation), 't-dlg-2-');
  assert.equal(openPrefix({ land_id: 'B' }, 't', cultivation), null);
  assert.equal(rowOf(values, 't-dlg-2-', cultivation).land_id, 'A');
});

test('a land with all codes fills region to kebele at once; no point is made up', () => {
  const cells = landCells(LAND, part);
  assert.deepEqual([cells.region, cells.zone, cells.woreda, cells.kebele], ['ET01', 'ET0101', 'ET010101', 'ET01010101']);
  assert.equal(cells.latitude, null);
  assert.equal(cells.longitude, null);
  assert.equal(cells.is_plot_not_registered, false);
  assert.ok(!('plot_category' in cells), 'the crop life cycle is not land data');
  assert.ok(!('commodity' in cells) && !('season' in cells));
});

test('a land with a kebele name only: the levels above stay empty, the name stays as it is', () => {
  const cells = landCells(NAME_ONLY, part);
  assert.deepEqual([cells.region, cells.zone, cells.woreda, cells.kebele], [null, null, null, 'Made-up kebele']);
  assert.equal(cells.soil_fertility_type, 'rather good');
  // The next form gets it from this row.
  const [earlier] = records(plan('p1', { land_id: 'LAND-2', region: null, kebele: 'Made-up kebele', plot_category: 'ANNUAL_CROP' }));
  const next = earlierCells(earlier, part);
  assert.deepEqual([next.region, next.kebele, next.plot_category], [null, 'Made-up kebele', 'ANNUAL_CROP']);
});

test('a changed land leaves nothing of the one before', () => {
  const change = changeFill(landCells(LAND, part), landCells(NAME_ONLY, part), landCells(LAND, part));
  assert.equal(change.region, null);
  assert.equal(change.land_id, 'LAND-2');
  // From a record to one that lacks a value: that value goes, unless the user changed it.
  const first = { ...landCells(LAND, part), plot_category: 'ANNUAL_CROP' };
  assert.equal(changeFill(first, landCells(LAND, part), first).plot_category, null);
  assert.ok(!('plot_category' in changeFill(first, landCells(LAND, part), { ...first, plot_category: 'PERENNIAL_CROP' })));
});

test('lands are listed with Land ID, size and ownership; those without Land ID can be told apart', () => {
  assert.equal(landLabel(LAND, words), 'Land ID LAND-1 · 1.5 ha · Owned');
  assert.equal(landLabel({ land_area: 2, ownership_type: 'OWNED' }, words), 'No Land ID · 2 ha · Owned');
  assert.equal(landKey({ land_id: ' land-1 ' }), landKey(LAND));
  assert.notEqual(landKey({ land_area: 2, kebele: 'A' }), landKey({ land_area: 2, kebele: 'B' }));
  assert.equal(landKey({ land_area: 2.0 }), landKey({ land_area: '2.00' }));
  assert.equal(landKey({}), '');
});

test('no land, no intake: a land without a Land ID is listed but cannot be picked', () => {
  const pickable = (lands) => lands.filter(canPick).map((land) => land.land_id);
  assert.deepEqual(pickable([]), [], 'a farmer without land');
  assert.deepEqual(pickable([{ ...LAND, land_id: null }, { ...LAND, land_id: ' ' }]), [], 'no land has a Land ID');
  assert.deepEqual(pickable([{ ...LAND, land_id: null }, LAND]), ['LAND-1'], 'one of each');
});

test('an older record without a Land ID is found but cannot be taken over', () => {
  const found = records(plan('p1', { land_id: null }));
  assert.equal(found.length, 1);
  assert.equal(canPick(found[0].row), false);
  assert.equal(canPick(records(plan('p2'))[0].row), true);
});

test('empty area, soil and location do not stop a land from being picked', () => {
  assert.ok(canPick({ land_id: 'LAND-1', land_area: null, soil_fertility_type: null, region: null, kebele: null }));
});

test('only approved, active rows; the newest on top', () => {
  const found = records(
    plan('old', { land_id: 'A', last_approved_at: '2025-01-01' }),
    plan('new', { land_id: 'B', last_approved_at: '2025-04-01' }),
    plan('off', { land_id: 'C', record_status: 'INACTIVE' }),
    plan('bare', { land_id: 'D', commodity: null }),
  );
  assert.deepEqual(found.map((item) => item.row.internal_record_id), ['new', 'old']);
});

test('the nearest stage wins for each land and crop, not for the whole farmer', () => {
  const found = earlierRecords([
    { stage: 'cultivation', rows: [plan('c1', { commodity: 'CROP_TEFF' })] },
    { stage: 'planning', rows: [plan('p1'), plan('p2', { commodity: 'CROP_COMMODITY_MAIZE' })] },
  ], part);
  assert.deepEqual(found.map((item) => item.key).sort(), ['cultivation:c1', 'planning:p2']);
});

test('two crops on one land: one land to pick, then both crops', () => {
  const found = records(plan('p1'), plan('p2', { commodity: 'CROP_COMMODITY_MAIZE' }), plan('p3', { land_id: 'LAND-9' }));
  assert.equal(earlierLands(found).length, 2);
  assert.deepEqual(recordsOn(found, landKey(LAND)).map((item) => item.crop), ['TEFF', 'MAIZE']);
  assert.equal(cropLabel(found[0], found, words), 'Teff');
  const land = earlierLandCells(found[0].row, part);
  assert.ok(!('commodity' in land), 'the crop is still to be chosen');
});

test('the same land and crop twice: area and date tell them apart', () => {
  const found = records(plan('p1', { planned_date: '2025-06-01' }), plan('p2', { planned_area: 0.5, planned_date: '2025-06-20' }));
  assert.equal(found.length, 2);
  assert.deepEqual(found.map((item) => cropLabel(item, found, words)).sort(), ['Teff · 0.5 ha · 2025-06-20', 'Teff · 1 ha · 2025-06-01']);
});

test('Yes: what the record has is filled and grey, what it lacks stays open', () => {
  const [item] = records(plan('p1', { seed_variety: null }));
  const cells = earlierCells(item, part);
  assert.equal(cells.commodity, 'CROP_COMMODITY_TEFF');
  assert.equal(cells.start_gc, '2025-06-01');
  assert.ok(!('seed_variety' in cells) && !('end_gc' in cells));
  const held = { source: 'earlier', key: item.key, cells };
  const row = { ...cells, seed_variety: 'V1' };
  const grey = (key) => isGrey(cultivation.find((c) => c['column-key'] === key), row, held);
  assert.ok(grey('start_gc') && grey('crop_category'));
  assert.ok(!grey('end_gc') && !grey('seed_variety'));
  assert.ok(grey('region') && grey('longitude') && grey('season'), 'land and season, also when empty');
  assert.ok(!grey('actual_crop_area') && !grey('actual_cultivation_date'));
});

test('the crop map is grey with the coordinates it sets', () => {
  const map = cultivation.find((c) => c['column-key'] === 'crop_map');
  const cells = { crop_latitude: '9.1' };
  assert.ok(isGrey(map, cells, { source: 'earlier', key: 'k', cells }));
  assert.ok(!isGrey(map, {}, null));
});

test('the crop life cycle is grey when the earlier record gave it, never from the land', () => {
  const cycle = cultivation.find((c) => c['column-key'] === 'plot_category');
  const [item] = records(plan('p1', { plot_category: 'ANNUAL_CROP' }));
  const cells = earlierCells(item, part);
  assert.ok(isGrey(cycle, cells, { source: 'earlier', key: item.key, cells }));
  const land = { source: 'land', key: 'land:x1', cells: landCells(LAND, part) };
  assert.ok(!isGrey(cycle, { ...land.cells, plot_category: 'ANNUAL_CROP' }, land));
});

test('the names Master Data gives a crop are grey', () => {
  assert.ok(isGrey(col('local_name'), { local_name: 'Tef' }, null, { local_name: 'Tef' }));
  assert.ok(!isGrey(col('local_name'), { local_name: null }, null, { local_name: null }));
});

test('No for a land and crop that has a record is noticed', () => {
  const found = records(plan('p1'));
  const row = { ...landCells(LAND, part), commodity: 'CROP_TEFF' };
  assert.equal(overlooked(found, row, part)?.key, 'planning:p1');
  assert.equal(overlooked(found, { ...row, commodity: 'CROP_COMMODITY_MAIZE' }, part), undefined);
  assert.equal(overlooked(found, { ...row, land_id: 'LAND-7' }, part), undefined);
  assert.equal(overlooked(found, { commodity: 'CROP_TEFF' }, part), undefined, 'no land yet');
});

test('a clustered land takes the newest record of the nearest stage', () => {
  const found = earlierRecords([
    { stage: 'cultivation', rows: [{ internal_record_id: 'c', land_id: 'CL-1', kebele: 'K', cluster_name: 'North', agro_ecological_zone: 'DEGA', last_approved_at: '2025-01-01' }] },
    { stage: 'planning', rows: [{ internal_record_id: 'p', land_id: 'CL-1', kebele: 'K', last_approved_at: '2025-04-01' }] },
  ], cluster);
  assert.deepEqual(found.map((item) => item.key), ['cultivation:c']);
  assert.deepEqual(earlierCells(found[0], cluster), { cluster_land_id: 'CL-1', cluster_kebele: 'K', cluster_name: 'North', agro_ecological_zone: 'DEGA' });
  assert.equal(overlooked(found, { cluster_land_id: 'CL-1' }, cluster)?.key, 'cultivation:c');
});

test('a sown row gives Harvest its clustered land and its single land apart', () => {
  const row = { internal_record_id: 's', cluster_status: ['CLUSTERED', 'INDEPENDENT'], land_id: 'L1', commodity: 'CROP_TEFF', cluster_land_id: 'CL-1', cluster_kebele: 'K' };
  assert.equal(earlierRecords([{ stage: 'sowing', rows: [row] }], cluster)[0].landKey, 'id:CL-1');
  assert.equal(earlierRecords([{ stage: 'sowing', rows: [row] }], single)[0].landKey, 'id:L1');
  const alone = { ...row, cluster_status: ['INDEPENDENT'] };
  assert.deepEqual(earlierRecords([{ stage: 'sowing', rows: [alone] }], cluster), []);
});

test('a new answer empties what the old one brought', () => {
  const held = { source: 'land', key: 'land:x1', cells: landCells(LAND, part) };
  const row = { ...held.cells, commodity: 'CROP_COMMODITY_MAIZE', start_gc: '2025-06-10' };
  const yes = answerCells(true, held, row, part);
  assert.equal(yes.land_id, null);
  assert.equal(yes.commodity, null);
  assert.ok(!('start_gc' in yes), 'the dates of the season stay until a record brings its own');
  const no = answerCells(false, held, row, part);
  assert.equal(no.region, null);
  assert.ok(!('commodity' in no), 'a crop the user chose stays with No');
});

test('what was filled is remembered over a reload', () => {
  const kept = new Map();
  const storage = { getItem: (k) => kept.get(k) ?? null, setItem: (k, v) => kept.set(k, v) };
  const key = fillsKey('/en/intake-form/cultivation/new/1', 'table:');
  const first = { source: 'land', key: 'land:x1', cells: landCells(LAND, part) };
  const second = { source: 'land', key: 'land:x2', cells: landCells(NAME_ONLY, part) };
  keepFill(storage, key, first);
  keepFill(storage, key, second);
  keepFill(storage, key, first);
  assert.equal(readFills(storage, key).length, 2);
  assert.equal(heldFill(readFills(storage, key), { ...landCells(NAME_ONLY, part), commodity: 'X' }).key, 'land:x2');
  assert.equal(heldFill(readFills(storage, key), { land_id: 'LAND-3' }), null);
  assert.deepEqual(readFills({ getItem: () => 'not json' }, key), []);
  assert.doesNotThrow(() => keepFill({ getItem: () => null, setItem: () => { throw new Error('full'); } }, key, first));
});

test('a saved row opened in another browser finds its record again', () => {
  const found = records(plan('p1'));
  const row = { ...earlierCells(found[0], part), start_gc: '2025-07-01' };
  const match = matchedFill(found, row, part);
  assert.equal(match.key, 'planning:p1');
  assert.ok(!('start_gc' in match.cells), 'a date that differs stays editable');
  assert.equal(matchedFill(found, { land_id: 'LAND-9' }, part), null);
});

test('a row just added is empty; one with a land is not', () => {
  assert.ok(isEmptyPart({ season: 'MEHER' }, part));
  assert.ok(!isEmptyPart(landCells(LAND, part), part));
  assert.equal(landOfRow({ cluster_land_id: 'CL-1', cluster_kebele: 'K' }, cluster).kebele, 'K');
});

test('changing the farmer, crop year or season asks only when there are rows', () => {
  const rows = [{ edit_action: 'ADD', land_id: 'A' }, { internal_record_id: '7', land_id: 'B' }];
  const values = { reg: { records: rows }, table: rows, other: { records: [] }, farmer_id: 'x' };
  assert.deepEqual(tablesWithRows(values), ['reg']);
  assert.ok(asksFirst('FR-1', 'FR-2', values));
  assert.ok(!asksFirst('', 'FR-2', values), 'the first value');
  assert.ok(!asksFirst('FR-1', 'FR-1', values));
  assert.ok(!asksFirst('FR-1', 'FR-2', { reg: { records: [{ edit_action: 'DELETE' }] } }));
  const left = [{ internal_record_id: '7', land_id: 'B', edit_action: 'DELETE' }];
  assert.deepEqual(emptyRows(values), { reg: { records: left }, table: left });
});

test('Harvest rows show the season of the crop record, single and clustered', () => {
  const data = { harvest: { records: [{ land_id: 'A' }, { land_id: 'B', season: 'BELG' }] } };
  assert.deepEqual(rowsWithSeason(data, 'harvest', 'MEHER').harvest.records, [
    { land_id: 'A', season: 'MEHER', cluster_season: 'MEHER' },
    { land_id: 'B', season: 'BELG', cluster_season: 'MEHER' },
  ]);
  assert.equal(rowsWithSeason(data, 'harvest', null), null);
  assert.equal(rowsWithSeason({}, 'harvest', 'MEHER'), null);
  assert.ok(!('season' in data.harvest.records[0]), 'the given data is not changed');
});

test('a code is shown by its word, however it is written, and stored as it came; an unknown one as it is', () => {
  const list = [{ value: 'SF_MEDIUM', label: 'Medium' }, { value: 'crop_share', label: 'Crop sharing' }];
  assert.equal(wordOf(list, 'SF_MEDIUM'), 'Medium');
  assert.equal(wordOf(list, 'CROP_SHARE'), 'Crop sharing');
  assert.equal(wordOf(list, 'SOMETHING_NEW'), undefined);
  assert.equal(wordOf(undefined, 'SF_MEDIUM'), undefined);
  assert.equal(landCells({ ...LAND, ownership_type: 'crop_share' }, part).ownership_type, 'crop_share');
  assert.match(landLabel({ ...LAND, ownership_type: 'NEW_KIND' }, words), /NEW_KIND$/);
  assert.ok(!landLabel(LAND, words).includes('CROPLAND'), 'the land use is not shown');
});

test('a copied land keeps the values the Farmer Registry has, codes or words', () => {
  const copied = {
    record_id: 'made-up', land_id: 'LAND-70', land_area: 0.5, ownership_type: 'family_gift', soil_fertility_type: 'Medium',
    region: 'ET07', zone: 'ET0701', woreda: 'ET070112', kebele: '100104888028',
  };
  const cells = landCells(copied, part);
  for (const key of ['ownership_type', 'soil_fertility_type', 'region', 'zone', 'woreda', 'kebele']) {
    if (part.land.includes(key)) assert.equal(cells[key], copied[key], key);
  }
  assert.equal(cells.soil_fertility_type, 'Medium');
  const soils = [{ value: 'SF_MEDIUM', label: 'Medium' }, { value: 'SF_LOW', label: 'Low' }];
  assert.equal(wordOf(soils, 'Medium'), undefined, 'not in the list: the field shows it as it is');
  assert.equal(landLabel(copied, words, 'Region Seven, Zone Seven'), 'Land ID LAND-70 · 0.5 ha · family_gift · Region Seven, Zone Seven');
});

// The Farmer ID and FAN with rows in the form, as useRowsGuard.tsx and OanTextWidget.tsx run them.
const CROP = '6b06a95a-9a6c-5a33-a33d-c1625716c59c';
const A = { farmer_id: 'FR-9000000001', fayda_fan_id: '9000000000000001' };
const B = { farmer_id: 'FR-9000000002', fayda_fan_id: '9000000000000002' };
const FORM = () => ({ [CROP]: { ...A }, ...A, reg: { records: [{ land_id: 'L', edit_action: 'ADD' }] } });

test('a reopened form with rows: a changed Farmer ID asks once, though the look-up changes the FAN too', () => {
  let values = FORM();
  const kept = { id: { own: A.farmer_id, other: A.fayda_fan_id }, fan: { own: A.fayda_fan_id, other: A.farmer_id } };
  let asked = { id: null, fan: null };
  const look = () => {
    const { farmer_id: id, fayda_fan_id: fan } = values[CROP];
    asked = {
      id: whoAsks(kept.id, { own: id, other: fan }, values, true, asked.id),
      fan: whoAsks(kept.fan, { own: fan, other: id }, values, false, asked.fan),
    };
    return asked;
  };
  assert.deepEqual(look(), { id: null, fan: null });
  values = { ...values, ...fieldWrite(values, `${CROP}.farmer_id`, 'farmer_id', B.farmer_id) };
  assert.deepEqual(look(), { id: 'own', fan: 'other' });
  assert.deepEqual(onIdChange('farmer_id', A.farmer_id, B.farmer_id, A.fayda_fan_id, true), { empty: true, lookUp: true });
  for (const fan of ['', B.fayda_fan_id]) {
    values = { ...values, ...fieldWrite(values, `${CROP}.farmer_id`, 'fayda_fan_id', fan) };
    assert.deepEqual(look(), { id: 'own', fan: 'other' }, 'the filled FAN does not ask a second time');
  }
  // "Change and empty": the rows go, and Next saves the new pair from the section.
  values = { ...values, ...emptyRows(values) };
  assert.deepEqual(look(), { id: null, fan: null });
  assert.deepEqual(values[CROP], B);
  assert.deepEqual(values.reg.records, []);
});

test('the FAN asks when it was the one changed, and both changed at once ask once', () => {
  const now = { own: B.fayda_fan_id, other: A.farmer_id };
  assert.equal(whoAsks({ own: A.fayda_fan_id, other: A.farmer_id }, now, FORM(), false, null), 'own');
  const both = [[A.farmer_id, A.fayda_fan_id, B.farmer_id, B.fayda_fan_id, true], [A.fayda_fan_id, A.farmer_id, B.fayda_fan_id, B.farmer_id, false]];
  assert.deepEqual(both.map(([own, other, a, b, first]) => whoAsks({ own, other }, { own: a, other: b }, FORM(), first, null)), ['own', 'other']);
});

test('a FAN filled in for the first time does not ask, and is what Next saves', () => {
  let values = { ...FORM(), fayda_fan_id: '', [CROP]: { farmer_id: A.farmer_id, fayda_fan_id: '' } };
  values = { ...values, ...fieldWrite(values, `${CROP}.farmer_id`, 'fayda_fan_id', A.fayda_fan_id) };
  assert.equal(whoAsks({ own: '', other: A.farmer_id }, { own: A.fayda_fan_id, other: A.farmer_id }, values, false, null), null);
  assert.deepEqual(values[CROP], A);
  assert.equal(values.reg.records.length, 1);
});

test('a land without area and soil: empty cells, and no limit from the area', () => {
  const bare = { ...LAND, land_area: null, soil_fertility_type: null, land_use: null };
  const cells = landCells(bare, part);
  assert.equal(cells.land_area, null);
  assert.equal(cells.soil_fertility_type, null);
  assert.equal(landLabel(bare, words), 'Land ID LAND-1 · Owned');
  const limited = { 'widget-id': 't-dlg-1-planned_area', 'column-key': 'planned_area', 'oan-max-column': 'land_area' };
  assert.equal(overLimitMessage(limited, 5, cells.land_area), null);
  assert.ok(overLimitMessage(limited, 5, 1.5));
});

// --- the digits the database adds to a decimal ---------------------------------------------

const NOISY = '10.1300000000000007815970093361102044582366943359375';

test('only the digits past what a float holds go; real decimals, codes and whole numbers stay', () => {
  assert.equal(plain(NOISY), '10.13');
  assert.equal(plain('0.289999999999999980015985556747182272374629974365234375'), '0.29');
  assert.equal(plain('-0.289999999999999980015985556747182272374629974365234375'), '-0.29');
  assert.equal(plain(0.1 + 0.2), 0.3);
  for (const value of ['0.125', 0.125, '1.50', '2', 10.13, '0.33333333', '1000000000000001', 'ET01.0203', 'LAND-1', '', null, undefined, true]) assert.equal(plain(value), value);
  assert.equal(plain('0.000000100000000000000004'), '0.000000100000000000000004', 'never 1e-7');
});

test('an area reads 10.13 in the list of lands and of crops, and is written so', () => {
  const words = { landId: 'Land ID', noLandId: 'No Land ID', unit: 'ha', name: (code) => code };
  const land = { land_id: 'LAND-1', land_area: NOISY };
  assert.equal(landLabel(land, words), 'Land ID LAND-1 · 10.13 ha');
  assert.equal(landLabel({ ...land, land_area: '0.125' }, words), 'Land ID LAND-1 · 0.125 ha');
  const part = { prefix: '', landId: 'land_id', land: ['land_area'], earlier: ['total_area'] };
  assert.equal(landCells(land, part).land_area, '10.13');
  const row = { ...land, total_area: NOISY, area_sown: NOISY, commodity: 'TEFF', sowing_date: '2025-06-01' };
  assert.equal(earlierLandCells(row, part).land_area, '10.13');
  assert.equal(earlierCells({ row }, part).total_area, '10.13');
  const item = { landKey: 'id:LAND-1', crop: 'TEFF', row };
  assert.equal(cropLabel(item, [item, { ...item }], words), 'TEFF · 10.13 ha · 2025-06-01');
});

test('a saved row, which the database gives back with the digits, is still known as filled', () => {
  const fill = { source: 'land', key: 'land-1', cells: { land_id: 'LAND-1', land_area: 10.13 } };
  assert.equal(heldFill([fill], { land_id: 'LAND-1', land_area: NOISY }), fill);
  assert.equal(landKey({ kebele: 'K', latitude: '9.0299999999999993605115378159098327159881591796875' }), landKey({ kebele: 'K', latitude: 9.03 }));
});

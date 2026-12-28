// The rows the real columns of the four forms fill are the ones the server's checks are tested with:
// cropsown-extension/tests/test_forms_together.py reads the same file. The land, the earlier records and the
// filled rows are in filled_rows.json; the columns come from the section metadata.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  HIDE_WHEN_EMPTY,
  bareCrop, canPick, changeFill, clusterPlanCells, clusterPlanLabel, earlierCells, earlierRecords, isGrey, landCells, landKey, matchedFill,
  planOfRow, recordsOn, rowParts, rowWindowColumns,
} from '../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts';
import { shownColumns, withoutFormerFields } from '../ui/staff-ui/overrides/src/oan/widgets/ownRows.ts';

const read = (path) => readFileSync(new URL(`../cropsown-extension/${path}`, import.meta.url), 'utf8');
const { land, earlier, filled } = JSON.parse(read('tests/fixtures/filled_rows.json'));
const metadata = read('src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql');

function tablesOf() {
  const schemas = [...metadata.matchAll(/'(\{(?:[^']|'')*\})'/g)].map((found) => JSON.parse(found[1].replaceAll("''", "'")));
  const tables = [];
  const walk = (node) => {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node['widget-data-columns'])) tables.push(node['widget-data-columns']);
    Object.values(node).forEach(walk);
  };
  schemas.forEach(walk);
  return tables;
}

function columnsOf(stage) {
  const tables = tablesOf();
  const own = { planning: 'planned_area', cultivation: 'actual_crop_area', sowing: 'area_sown', harvest: 'area_harvested' }[stage];
  const [columns, ...others] = tables.filter((table) => table.some((c) => c['column-key'] === own) && rowParts(table).length);
  assert.ok(columns && !others.length, stage);
  return columns;
}

// What each part of a form's row gets: from the land, and from each earlier record.
function fillAll(stage) {
  const parts = rowParts(columnsOf(stage));
  return Object.fromEntries(parts.map((part) => {
    const register = part.prefix ? 'clustered' : 'independent';
    const records = earlierRecords(part.stages.map((name) => ({ stage: name, rows: earlier[register][name] ?? [] })), part);
    return [register, {
      land: landCells(land, part),
      earlier: Object.fromEntries(records.map((item) => [item.crop || 'ALL', earlierCells(item, part)])),
    }];
  }));
}

for (const stage of Object.keys(filled)) {
  test(`the ${stage} columns fill the rows the server is tested with`, () => {
    assert.ok(canPick(land));
    assert.deepEqual(fillAll(stage), filled[stage]);
  });
}

test('two crops of one land come as two records, each with its own crop', () => {
  for (const stage of ['cultivation', 'sowing', 'harvest']) {
    const rows = filled[stage].independent.earlier;
    assert.deepEqual(Object.keys(rows).sort(), ['FABA_BEAN', 'TEFF']);
    for (const [crop, cells] of Object.entries(rows)) assert.equal(bareCrop(cells.commodity), crop);
    assert.equal(new Set(Object.values(rows).map((cells) => cells.land_id)).size, 1);
  }
});

test('a crop without a variety leaves the Variety open, not grey', () => {
  const columns = columnsOf('cultivation');
  const variety = columns.find((column) => column['column-key'] === 'seed_variety');
  const { FABA_BEAN: without, TEFF: withOne } = filled.cultivation.independent.earlier;
  assert.ok(!('seed_variety' in without));
  assert.equal(isGrey(variety, without, { source: 'earlier', key: 'k', cells: without }), false);
  assert.equal(isGrey(variety, withOne, { source: 'earlier', key: 'k', cells: withOne }), true);
});

// --- the cluster table of Cultivation: the picked land brings its approved cluster plan ------

const TYPED = ['cluster_area_timad', 'cluster_area_hectare', 'cluster_plan', 'collected_land', 'collected_quintal', 'collected_by_combiner', 'establishing_date'];
const DETAILS = {
  cluster_id: 'CLTR/2026/00007', cluster_name: 'North cluster', reference: 'REF-1', fpc_type: 'GREEN', sub_kebele: 'Sub 1',
  agro_ecological_zone: 'WET_LOWLAND', start_gc: '2026-06-10', end_gc: '2026-11-20', primary_commodity: 'CROP_COMMODITY_TEFF',
  secondary_commodity: 'CROP_COMMODITY_MAIZE', water_source: 'RIVER', water_source_method: 'FURROW', water_source_frequency: 'WEEKLY',
  number_of_smallholders: 12, leader: 'Leader', co_leader: 'Co-leader', coordinator: 'Coordinator', secretary: 'Secretary',
};
const planRow = (more = {}) => ({
  internal_record_id: 'p1', record_status: 'ACTIVE', land_id: 'LAND-1', region: 'PLAN-REGION', ...DETAILS, season: 'MEHER',
  last_approved_at: '2026-05-01T00:00:00', ...Object.fromEntries(TYPED.map((key) => [key, key === 'establishing_date' ? '2026-06-12' : 3])), ...more,
});
const clusterTable = tablesOf().find((table) => table.some((c) => c['oan-cluster-plan']));
const [cluster] = rowParts(clusterTable);
const farmerLand = { land_id: 'LAND-1', region: 'ET01', zone: 'ET0101', woreda: 'ET010101', kebele: 'ET01010101', latitude: '9.1', longitude: '38.7' };
const plansOf = (...rows) => earlierRecords([{ stage: 'planning', rows }], cluster);
// As RowFill.tsx: the cells written into the row, and the row after it.
function pick(row, land, plan, before = {}) {
  const own = landCells(land, cluster);
  const cells = plan ? clusterPlanCells(own, plan, cluster, row, before) : own;
  return { cells, row: { ...row, ...changeFill(before, cells, row) } };
}

test('only the cluster table of Cultivation takes a cluster plan; it stores no question', () => {
  const marked = tablesOf().filter((table) => rowParts(table).some((part) => part.clusterPlan));
  assert.equal(marked.length, 1);
  assert.ok(marked[0].some((c) => c['widget-label'] === 'Actual planned area (hectares)'));
  assert.equal(cluster.question, null);
  assert.deepEqual(cluster.stages, ['planning']);
});

test('an approved plan fills all its details and its Cluster ID in grey; the place stays the Farmer Registry\'s', () => {
  const [plan] = plansOf(planRow());
  const { cells, row } = pick({ season: 'MEHER' }, farmerLand, plan);
  assert.deepEqual(row, { season: 'MEHER', ...farmerLand, ...DETAILS });
  const fill = { source: 'land', key: 'land:1', cells, plan: plan.key };
  for (const column of clusterTable.filter((c) => c['column-key'] in DETAILS)) assert.equal(isGrey(column, row, fill), true, column['column-key']);
  for (const column of clusterTable.filter((c) => TYPED.includes(c['column-key']))) {
    assert.ok(!('oan-fill' in column) && !isGrey(column, { ...row, [column['column-key']]: 3 }, fill), column['column-key']);
  }
  assert.equal(clusterTable.filter((c) => TYPED.includes(c['column-key'])).length, TYPED.length);
});

test('what the plan leaves empty stays open', () => {
  const [plan] = plansOf(planRow({ leader: null, water_source: '' }));
  const { cells } = pick({}, farmerLand, plan);
  assert.ok(!('leader' in cells) && !('water_source' in cells));
});

test('an inactive plan and a plan of another land do not count', () => {
  assert.equal(plansOf(planRow({ record_status: 'INACTIVE' })).length, 0);
  assert.equal(recordsOn(plansOf(planRow({ land_id: 'LAND-2' })), landKey(farmerLand)).length, 0);
});

test('several plans of one land are all offered, by names a person can tell apart', () => {
  const plans = recordsOn(plansOf(planRow(), planRow({ internal_record_id: 'p2', cluster_id: 'CLTR/2026/00008', cluster_name: null, last_approved_at: '2026-05-02T00:00:00' })), landKey(farmerLand));
  assert.deepEqual(plans.map((plan) => clusterPlanLabel(plan)), [
    'REF-1 · CLTR/2026/00008', 'North cluster · CLTR/2026/00007',
  ]);
});

test('cluster plan labels leave out establishment and approval dates', () => {
  const [first] = plansOf(planRow());
  const dated = { ...first, row: { ...first.row, start_gc: '2025-06-01', last_approved_at: '2026-05-02T00:00:00' } };
  assert.equal(clusterPlanLabel(dated), 'North cluster · CLTR/2026/00007');
});

test('the approved cluster plan list is rendered directly below the Land ID choices', () => {
  const fields = readFileSync(new URL('../ui/staff-ui/overrides/src/oan/widgets/RowFields.tsx', import.meta.url), 'utf8');
  const picker = fields.indexOf('<Choices');
  const plans = fields.indexOf('{part.plans.length > 1 && (');
  const label = fields.indexOf('{clusterPlanLabel(item)}');
  assert.ok(picker >= 0 && plans > picker && label > plans);
  assert.match(fields.slice(plans, label), /fieldset className="mt-2 min-w-0 text-sm"/);
  assert.match(fields.slice(plans, label), /break-words/);
});

test('Sowing pest occurrence fields are optional selects with the same boolean values and row rules', () => {
  const columns = tablesOf().flatMap((table) => table).filter((column) =>
    ['has_pest_disease', 'cluster_has_pest_disease'].includes(column['column-key']));
  assert.equal(columns.length, 2);
  for (const column of columns) {
    assert.equal(column.widget, 'select');
    assert.equal(column['widget-required'] ?? false, false);
    assert.deepEqual(column['widget-data-source'].options, [
      { label: 'Yes', value: true }, { label: 'No', value: false },
    ]);
    assert.equal(column['widget-data-options'].condition.operator, 'contains');
  }
});

test('another plan changes the Cluster ID and the details; what the first alone had goes', () => {
  const [first] = plansOf(planRow());
  const [second] = plansOf(planRow({ internal_record_id: 'p2', cluster_id: 'CLTR/2026/00008', cluster_name: 'South cluster', leader: null }));
  const one = pick({}, farmerLand, first);
  const two = pick(one.row, farmerLand, second, one.cells);
  assert.equal(two.row.cluster_id, 'CLTR/2026/00008');
  assert.equal(two.row.cluster_name, 'South cluster');
  assert.equal(two.row.leader, null);
});

test('another land without a plan empties the plan\'s values and its Cluster ID, not what was typed', () => {
  const [plan] = plansOf(planRow());
  const one = pick({ leader: 'Typed leader' }, farmerLand, plan);
  assert.equal(one.row.leader, 'Typed leader');
  assert.equal(one.cells.leader, undefined, 'a typed value is not taken for the plan\'s');
  const typed = { ...one.row, cluster_plan: 2, establishing_date: '2026-06-15' };
  const two = pick(typed, { ...farmerLand, land_id: 'LAND-2', region: 'ET07' }, null, one.cells);
  for (const key of Object.keys(DETAILS).filter((key) => key !== 'leader')) assert.equal(two.row[key], null, key);
  assert.deepEqual([two.row.leader, two.row.cluster_plan, two.row.establishing_date, two.row.land_id, two.row.region],
    ['Typed leader', 2, '2026-06-15', 'LAND-2', 'ET07']);
});

test('the plan\'s dates replace those of the season, its Cluster ID the one the server gave', () => {
  const [plan] = plansOf(planRow());
  const { row } = pick({ start_gc: '2026-06-01', end_gc: '2026-11-30', cluster_id: 'CLTR/2026/00020' }, farmerLand, plan);
  assert.deepEqual([row.start_gc, row.end_gc, row.cluster_id], [DETAILS.start_gc, DETAILS.end_gc, DETAILS.cluster_id]);
});

test('a start or end date the user typed is replaced by the plan\'s; other typed values stay', () => {
  const [plan] = plansOf(planRow());
  const typed = { start_gc: '2026-07-01', end_gc: '2026-12-15', leader: 'Typed leader' };
  assert.deepEqual(Object.keys(typed).map((key) => pick(typed, farmerLand, plan).row[key]), [DETAILS.start_gc, DETAILS.end_gc, 'Typed leader']);
  const open = plansOf(planRow({ start_gc: null, end_gc: null }))[0];
  assert.equal(pick(typed, farmerLand, open).row.start_gc, '2026-07-01', 'a plan without dates leaves them');
});

test('a saved row is known by the Cluster ID it keeps; one typed without a plan stays open', () => {
  const plans = plansOf(planRow());
  const saved = { ...pick({}, farmerLand, plans[0]).row, cluster_plan: 2 };
  assert.equal(matchedFill(planOfRow(plans, saved), saved, cluster).cells.cluster_name, 'North cluster');
  const typed = { ...saved, cluster_id: 'CLTR/2026/00021' };
  assert.equal(matchedFill(planOfRow(plans, typed), typed, cluster), null);
});

test('Sowing takes over the Cluster ID with the clustered land', () => {
  const column = columnsOf('sowing').find((c) => c['column-key'] === 'cluster_id');
  const part = rowParts(columnsOf('sowing')).find((p) => p.prefix);
  const cells = earlierCells({ key: 'k', row: planRow() }, part);
  assert.equal(cells.cluster_id, DETAILS.cluster_id);
  assert.equal(isGrey(column, cells, { source: 'earlier', key: 'k', cells }), true);
});

// --- Region, Zone and Woreda hidden when empty across all four forms -----------------------

// Matches registry-widgets evaluateCondition/shouldShowWidget for the operators these columns use.
function platformShows(options, values) {
  const rules = options?.actions ?? (options?.action && options?.condition ? [options] : []);
  let visible = true;
  for (const rule of rules) {
    const { field, operator, value } = rule.condition ?? {};
    const current = values?.[field];
    const match = operator === 'notEmpty'
      ? current !== null && current !== undefined && current !== ''
      : operator === 'contains'
        ? (typeof current === 'string' ? current.includes(value) : Array.isArray(current) && current.includes(value))
        : false;
    if (rule.action === 'show') visible = match;
    if (rule.action === 'hide') visible = !match;
  }
  return visible;
}

const dialogVisible = (columns, row) =>
  new Set(rowWindowColumns(columns, row, platformShows)
    .filter((column) => platformShows(column['widget-data-options'], row))
    .map((column) => column['column-key']));

const saveDialogRow = (columns, current, typed) => {
  const raw = { ...current, ...typed };
  const shown = dialogVisible(columns, raw);
  const cleaned = {};
  for (const column of columns) {
    const key = column['column-key'];
    if (!shown.has(key)) continue;
    const val = raw[key];
    cleaned[key] = val === null || val === undefined || val === '' ? null : val;
  }
  const merged = { ...current, ...cleaned, edit_action: current.edit_action ?? 'UPDATE' };
  for (const column of columns) {
    if (!(column['column-key'] in cleaned)) delete merged[column['column-key']];
  }
  return merged;
};

const ALL_PLACE_TABLES = [
  ['planning crop', () => columnsOf('planning'), ['region', 'zone', 'woreda', 'kebele', 'other_kebele', 'latitude', 'longitude'], {}],
  ['planning cluster', () => tablesOf().find((t) => t.some((c) => c['column-key'] === 'cluster_area_hectare') && !t.some((c) => c['oan-cluster-plan'])), ['region', 'zone', 'woreda', 'kebele', 'latitude', 'longitude'], {}],
  ['cultivation crop', () => columnsOf('cultivation'), ['region', 'zone', 'woreda', 'kebele', 'other_kebele', 'latitude', 'longitude'], {}],
  ['cultivation cluster', () => clusterTable, ['region', 'zone', 'woreda', 'kebele', 'latitude', 'longitude'], {}],
  ['sowing crop', () => columnsOf('sowing'), ['region', 'zone', 'woreda', 'kebele', 'other_kebele', 'latitude', 'longitude'], { cluster_status: ['INDEPENDENT'] }],
  ['sowing cluster', () => columnsOf('sowing'), ['cluster_region', 'cluster_zone', 'cluster_woreda', 'cluster_kebele', 'cluster_latitude', 'cluster_longitude'], { cluster_status: ['CLUSTERED'] }],
  ['harvest crop', () => columnsOf('harvest'), ['region', 'zone', 'woreda', 'kebele', 'other_kebele', 'latitude', 'longitude'], { cluster_status: ['INDEPENDENT'] }],
  ['harvest cluster', () => columnsOf('harvest'), ['cluster_region', 'cluster_zone', 'cluster_woreda', 'cluster_kebele', 'cluster_latitude', 'cluster_longitude'], { cluster_status: ['CLUSTERED'] }],
];

test('Region, Zone, Woreda, Kebele, Kebele (other) and land coordinates hide when empty across all four forms; area, sub-kebele and crop point stay', () => {
  const withAll = { region: 'ET01', zone: 'ET0101', woreda: 'ET010101', kebele: 'ET01010101', other_kebele: 'Other K', latitude: '9.1', longitude: '38.7' };
  const coordsOnly = { region: null, zone: null, woreda: null, kebele: null, other_kebele: null, latitude: '9.1', longitude: '38.7' };
  const otherOnly = { region: null, zone: null, woreda: null, kebele: null, other_kebele: 'Other K', latitude: null, longitude: null };
  const none = { region: null, zone: null, woreda: null, kebele: null, other_kebele: null, latitude: null, longitude: null };
  for (const [name, getColumns, keys, base] of ALL_PLACE_TABLES) {
    const columns = getColumns();
    const prefix = keys[0].startsWith('cluster_') ? 'cluster_' : '';
    const mapValues = (row) => Object.fromEntries(Object.entries(row).map(([k, v]) => [`${prefix}${k}`, v]));
    const full = { ...base, ...mapValues(withAll) };
    const onlyCoords = { ...base, ...mapValues(coordsOnly) };
    const onlyOther = { ...base, ...mapValues(otherOnly) };
    const empty = { ...base, ...mapValues(none) };
    const shownFull = dialogVisible(columns, full);
    const shownCoords = dialogVisible(columns, onlyCoords);
    const shownOther = dialogVisible(columns, onlyOther);
    const shownEmpty = dialogVisible(columns, empty);
    for (const key of keys) {
      const bare = key.replace(/^cluster_/, '');
      assert.ok(shownFull.has(key), `${name}: ${key} shown with value`);
      assert.equal(shownCoords.has(key), bare === 'latitude' || bare === 'longitude', `${name}: ${key} with coords only`);
      assert.equal(shownOther.has(key), bare === 'other_kebele', `${name}: ${key} with Kebele (other) only`);
      assert.ok(!shownEmpty.has(key), `${name}: ${key} hidden with none`);
      const column = columns.find((c) => c['column-key'] === key);
      assert.equal(column['widget-readonly'], true, `${name}: ${key} stays read-only`);
      if (prefix || 'cluster_status' in base) assert.equal(column[HIDE_WHEN_EMPTY], true, `${name}: ${key}`);
      else assert.deepEqual(column['widget-data-options'], { action: 'show', condition: { field: key, operator: 'notEmpty' } }, `${name}: ${key}`);
    }
    for (const keep of (prefix ? ['cluster_sub_kebele'] : ['land_area', 'sub_kebele', 'crop_map_location', 'crop_latitude', 'crop_longitude'])) {
      if (!columns.some((c) => c['column-key'] === keep)) continue;
      assert.ok(shownEmpty.has(keep), `${name}: ${keep} stays visible when empty`);
    }
  }
});

test('changing land in both directions and reopening a saved draft keeps only the current land place', () => {
  const fullLand = { land_id: 'LAND-1', region: 'ET01', zone: 'ET0101', woreda: 'ET010101', kebele: 'K1', other_kebele: 'Other K', latitude: '9.1', longitude: '38.7' };
  const kebeleLand = { land_id: 'LAND-2', region: null, zone: null, woreda: null, kebele: 'K2', other_kebele: null, latitude: null, longitude: null };
  for (const [name, getColumns, keys, base] of ALL_PLACE_TABLES) {
    const columns = getColumns();
    const part = rowParts(columns).find((p) => keys[0].startsWith('cluster_') ? p.prefix === 'cluster_' : p.prefix === '');
    const draft = { ...base, ...landCells(fullLand, part), internal_record_id: 'r1' };
    // Reopened draft keeps showing region, zone and woreda.
    for (const key of keys) assert.ok(dialogVisible(columns, draft).has(key), `${name}: reopened ${key}`);
    const once = new Set(shownColumns(draft, columns, platformShows));
    // Switch from all -> kebele only.
    const toKebele = saveDialogRow(columns, draft, landCells(kebeleLand, part));
    for (const key of keys) {
      if (key === `${part.prefix}kebele`) assert.equal(toKebele[key], 'K2', `${name}: ${key} updated`);
      else assert.ok(!(key in toKebele), `${name}: ${key} omitted after switching to kebele-only land`);
    }
    const sentToKebele = withoutFormerFields(toKebele, once, columns, platformShows);
    for (const key of keys) {
      if (key === `${part.prefix}kebele`) continue;
      assert.equal(sentToKebele[key], null, `${name}: ${key} cleared on server after switching to kebele-only land`);
    }
    // Switch to a land with nothing -> kebele hidden and cleared too.
    const emptyLand = { land_id: 'LAND-3', region: null, zone: null, woreda: null, kebele: null, other_kebele: null, latitude: null, longitude: null };
    const toEmpty = saveDialogRow(columns, draft, landCells(emptyLand, part));
    for (const key of keys) assert.ok(!(key in toEmpty), `${name}: ${key} omitted for empty land`);
    const sentToEmpty = withoutFormerFields(toEmpty, once, columns, platformShows);
    for (const key of keys) assert.equal(sentToEmpty[key], null, `${name}: ${key} cleared on server for empty land`);
    // Switch back from kebele only -> all three.
    const toFull = saveDialogRow(columns, { ...sentToKebele, ...base }, landCells(fullLand, part));
    for (const key of keys) {
      assert.ok(dialogVisible(columns, toFull).has(key), `${name}: ${key} reappears`);
      assert.equal(toFull[key], fullLand[key.replace(/^cluster_/, '')], `${name}: ${key} saved again`);
    }
  }
});

test('switching Sowing and Harvest between clustered and independent never shows or saves the other place', () => {
  for (const stage of ['sowing', 'harvest']) {
    const columns = columnsOf(stage);
    const clusteredWithPlace = {
      cluster_status: ['CLUSTERED'],
      cluster_region: 'ET01', cluster_zone: 'ET0101', cluster_woreda: 'ET010101',
      region: 'ET02', zone: 'ET0202', woreda: 'ET020202',
    };
    const asClustered = dialogVisible(columns, clusteredWithPlace);
    for (const key of ['cluster_region', 'cluster_zone', 'cluster_woreda']) assert.ok(asClustered.has(key), `${stage}: ${key}`);
    for (const key of ['region', 'zone', 'woreda']) assert.ok(!asClustered.has(key), `${stage}: ${key} hidden while clustered`);
    const savedIndependent = saveDialogRow(columns, clusteredWithPlace, { cluster_status: ['INDEPENDENT'] });
    for (const key of ['cluster_region', 'cluster_zone', 'cluster_woreda']) {
      assert.ok(!(key in savedIndependent), `${stage}: ${key} not saved when switched to independent`);
    }
    for (const key of ['region', 'zone', 'woreda']) assert.equal(savedIndependent[key], clusteredWithPlace[key]);
    const savedClustered = saveDialogRow(columns, { ...clusteredWithPlace, cluster_status: ['INDEPENDENT'] }, { cluster_status: ['CLUSTERED'] });
    for (const key of ['region', 'zone', 'woreda']) {
      assert.ok(!(key in savedClustered), `${stage}: ${key} not saved when switched to clustered`);
    }
  }
});

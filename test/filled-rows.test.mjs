// The rows the real columns of the four forms fill are the ones the server's checks are tested with:
// cropsown-extension/tests/test_forms_together.py reads the same file. The land, the earlier records and the
// filled rows are in filled_rows.json; the columns come from the section metadata.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  bareCrop, canPick, changeFill, clusterPlanCells, clusterPlanLabel, earlierCells, earlierRecords, isGrey, landCells, landKey, matchedFill,
  planOfRow, recordsOn, rowParts,
} from '../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts';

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
  const words = { name: (code) => ({ CROP_COMMODITY_TEFF: 'Teff' })[code] ?? code };
  assert.deepEqual(plans.map((plan) => clusterPlanLabel(plan, words)), [
    'REF-1 · CLTR/2026/00008 · Teff · 2026-05-02', 'North cluster · CLTR/2026/00007 · Teff · 2026-05-01',
  ]);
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

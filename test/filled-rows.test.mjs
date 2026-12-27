// The rows the real columns of the four forms fill are the ones the server's checks are tested with:
// cropsown-extension/tests/test_forms_together.py reads the same file. The land, the earlier records and the
// filled rows are in filled_rows.json; the columns come from the section metadata.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { bareCrop, canPick, earlierCells, earlierRecords, isGrey, landCells, rowParts } from '../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts';

const read = (path) => readFileSync(new URL(`../cropsown-extension/${path}`, import.meta.url), 'utf8');
const { land, earlier, filled } = JSON.parse(read('tests/fixtures/filled_rows.json'));
const metadata = read('src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql');

function columnsOf(stage) {
  const schemas = [...metadata.matchAll(/'(\{(?:[^']|'')*\})'/g)].map((found) => JSON.parse(found[1].replaceAll("''", "'")));
  const tables = [];
  const walk = (node) => {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node['widget-data-columns'])) tables.push(node['widget-data-columns']);
    Object.values(node).forEach(walk);
  };
  schemas.forEach(walk);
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

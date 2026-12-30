import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  CROP_FILTER,
  canFilter,
  cropCells,
  cropDetails,
  cropFits,
  cropList,
  cropOptions,
  isCropBlocked,
} from '../ui/staff-ui/overrides/src/oan/widgets/cropFilter.ts';
import { OAN_REQUIRED, isGrey, rowWindowColumns } from '../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts';
import { categoryOfCrop, isVarietyBlocked, varietyFits } from '../ui/staff-ui/overrides/src/oan/widgets/varietyFilter.ts';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const sections = read('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql');
const select = read('ui/staff-ui/overrides/src/oan/widgets/CascadingSelectWidget.tsx');

// As in the pinned ETH-OAN CROP_COMMODITY list.
const crops = [
  { value_code: 'CROP_MAIZE', value_display: 'Maize', attributes: { category: 'cereals', scientific_name: 'Zea mays' } },
  { value_code: 'CROP_TEFF', value_display: 'Teff', attributes: { category: 'cereals', scientific_name: 'Eragrostis tef' } },
  { value_code: 'CROP_WHEAT', value_display: 'Wheat', attributes: { category: 'cereals' } },
  { value_code: 'CROP_HARICOT', value_display: 'Haricot bean', attributes: { category: 'pulses', scientific_name: 'Phaseolus vulgaris', cropping_system: 'CS_MONO' } },
];

const mark = { category: 'crop_category', fill: { scientific_name: 'scientific_name', local_name: 'local_name' }, fill_if_defined: { cropping_system: 'cropping_system' } };
const config = { 'widget-id': 'cs_planning_details_table-dlg-2-commodity', 'column-key': 'commodity', [CROP_FILTER]: mark };

test('the Crop column works with the category and detail cells of the same dialog row (G2R-921)', () => {
  assert.deepEqual(cropCells(config), {
    category: 'cs_planning_details_table-dlg-2-crop_category',
    fill: {
      'cs_planning_details_table-dlg-2-scientific_name': 'scientific_name',
      'cs_planning_details_table-dlg-2-local_name': 'local_name',
    },
    fillIfDefined: { 'cs_planning_details_table-dlg-2-cropping_system': 'cropping_system' },
  });
  assert.equal(cropCells({ ...config, 'widget-id': 'commodity' }), null);
  assert.equal(cropCells({ ...config, [CROP_FILTER]: undefined }), null);
});

test('the Crop list shows only the crops of the chosen category', () => {
  assert.deepEqual(cropOptions(crops, 'cereals'), [
    { value: 'CROP_MAIZE', label: 'Maize' },
    { value: 'CROP_TEFF', label: 'Teff' },
    { value: 'CROP_WHEAT', label: 'Wheat' },
  ]);
  assert.deepEqual(cropOptions(crops, 'pulses'), [{ value: 'CROP_HARICOT', label: 'Haricot bean' }]);
  assert.deepEqual(cropOptions(crops, 'fruits'), []);
});

test('no category, no crops; an older row keeps its own crop listed', () => {
  assert.deepEqual(cropOptions(crops, ''), []);
  assert.deepEqual(cropOptions(crops, null, 'CROP_TEFF'), [{ value: 'CROP_TEFF', label: 'Teff' }]);
});

test('a category change keeps a crop of that category and clears any other', () => {
  assert.equal(cropFits(crops, 'CROP_MAIZE', 'cereals'), true);
  assert.equal(cropFits(crops, 'CROP_MAIZE', 'pulses'), false);
  assert.equal(cropFits(crops, 'CROP_UNKNOWN', 'cereals'), false);
  assert.equal(cropFits(crops, null, 'pulses'), true);
});

test('a crop fills its details and clears those Master Data has none for; cropping system only if defined', () => {
  const cells = cropCells(config);
  assert.deepEqual(cropDetails(crops, 'CROP_MAIZE', cells.fill, cells.fillIfDefined), {
    'cs_planning_details_table-dlg-2-scientific_name': 'Zea mays',
    'cs_planning_details_table-dlg-2-local_name': null,
  });
  assert.deepEqual(cropDetails(crops, 'CROP_WHEAT', cells.fill, cells.fillIfDefined), {
    'cs_planning_details_table-dlg-2-scientific_name': null,
    'cs_planning_details_table-dlg-2-local_name': null,
  });
  assert.deepEqual(cropDetails(crops, 'CROP_HARICOT', cells.fill, cells.fillIfDefined), {
    'cs_planning_details_table-dlg-2-scientific_name': 'Phaseolus vulgaris',
    'cs_planning_details_table-dlg-2-local_name': null,
    'cs_planning_details_table-dlg-2-cropping_system': 'CS_MONO',
  });
});

test('values without attributes leave the platform list and the row alone', () => {
  // As Master Data answers where it returns no attributes on code values.
  const bare = crops.map(({ value_code, value_display }) => ({ value_code, value_display }));
  assert.equal(canFilter(bare), false);
  assert.equal(canFilter(crops), true);
  assert.equal(canFilter([]), false);
  // Such a list is never taken up: with no list, the hook changes neither the options nor a cell.
  const hook = read('ui/staff-ui/overrides/src/oan/widgets/useCropFilter.ts');
  assert.match(hook, /if \(current && canFilter\(list\)\) setCrops\(list\);/);
});

test('the list is read from the attribute values answer', () => {
  assert.deepEqual(cropList({ attribute_values: crops }), crops);
  assert.deepEqual(cropList({ response_payload: { attribute_values: crops } }), crops);
  assert.deepEqual(cropList(crops), crops);
  assert.deepEqual(cropList(null), []);
});

function marked(table) {
  const at = sections.indexOf(`"widget-id": "${table}"`);
  assert.ok(at > 0, table);
  const crop = sections.indexOf('"column-key": "commodity",', at);
  const line = sections.slice(crop).split('\n')[1].trim();
  assert.ok(line.startsWith(`"${CROP_FILTER}": `), `${table}: ${line}`);
  return JSON.parse(line.slice(CROP_FILTER.length + 4).replace(/,$/, ''));
}

test('Add crop planning and Add cultivation carry the mark; planned date and area are not filled', () => {
  const planning = marked('cs_planning_details_table');
  assert.equal(planning.category, 'crop_category');
  assert.deepEqual(Object.keys(planning.fill), ['scientific_name', 'local_name', 'growth_duration_days']);
  assert.deepEqual(planning.fill_if_defined, { cropping_system: 'cropping_system' });
  const cultivation = marked('cs_cultivation_details_table');
  assert.deepEqual(Object.keys(cultivation.fill), ['scientific_name', 'local_name']);
  for (const mark of [planning, cultivation]) {
    for (const column of ['planned_date', 'planned_area', 'actual_growth_duration_days']) {
      assert.ok(!(column in mark.fill) && !(column in mark.fill_if_defined), column);
    }
  }
});

test('the select override applies the crop filter before anything else', () => {
  assert.match(select, /import \{ useCropFilter \} from '\.\/useCropFilter';/);
  assert.match(select, /export function CascadingSelectWidget\(\{ config: given \}[^)]*\) \{\s*\/\/[^\n]*\n\s*const \{ config, blocked: cropBlocked \} = useCropFilter\(given\);/);
});

test('a new category\'s crops reach the select, which loads its options only once', () => {
  const hook = read('ui/staff-ui/overrides/src/oan/widgets/useCropFilter.ts');
  assert.match(hook, /useOptions\(widgetId, options\);/);
  // The platform's own load of the full list may answer last: the store is watched, not written once.
  const options = read('ui/staff-ui/overrides/src/oan/widgets/useOptions.ts');
  assert.match(options, /if \(options && !sameOptions\(current, options\)\) dispatch\(setDataSource\(/);
  assert.match(options, /\}, \[current, dispatch, options, widgetId\]\);/);
  // While the crops are being read there is no crop to choose either.
  assert.match(hook, /cropOptions\(crops \?\? \[\], category, crop\)/);
});

test("a picked plan's crop and details are kept, not replaced by Master Data's (G2R-924)", async () => {
  const { fromPick, keepPicked } = await import('../ui/staff-ui/overrides/src/oan/widgets/cropFilter.ts');
  const cells = { 'r-commodity': 'CROP_MAIZE', 'r-crop_category': 'cereals', 'r-local_name': 'Bokolo', 'r-scientific_name': 'Zea mays L.' };
  const pick = (cropChanged, crop = 'CROP_MAIZE', category = 'cereals') =>
    fromPick(cells, 'r-commodity', 'r-crop_category', crop, category, cropChanged);
  assert.equal(pick(true), true);
  assert.equal(pick(true, 'CROP_MAIZE', ''), true, 'a plan without a category keeps its crop');
  assert.equal(pick(false, 'CROP_MAIZE', 'pulses'), false, 'the user changed the category afterwards');
  assert.equal(pick(true, 'CROP_TEFF'), false, 'the user chose another crop');
  assert.equal(fromPick(undefined, 'r-commodity', 'r-crop_category', 'CROP_MAIZE', 'cereals', true), false);
  const details = { 'r-local_name': null, 'r-scientific_name': 'Zea mays', 'r-cropping_system': 'CS_MONO' };
  assert.deepEqual(keepPicked(details, cells, cells), { 'r-cropping_system': 'CS_MONO' });
  const hook = read('ui/staff-ui/overrides/src/oan/widgets/useCropFilter.ts');
  assert.match(hook, /keepPicked\(/);
});

test('crop category is required on the screen only in Planning and Cultivation crop rows', () => {
  const schemas = [...sections.matchAll(/'(\{(?:[^']|'')*\})'/g)].map((f) => JSON.parse(f[1].replaceAll("''", "'")));
  const tables = [];
  const walk = (n) => { if (!n || typeof n !== 'object') return; if (Array.isArray(n['widget-data-columns'])) tables.push(n); Object.values(n).forEach(walk); };
  schemas.forEach(walk);
  for (const id of ['cs_planning_details_table', 'cs_cultivation_details_table']) {
    const table = tables.find((t) => t['widget-id'] === id);
    assert.ok(table, id);
    const column = table['widget-data-columns'].find((c) => c['column-key'] === 'crop_category');
    assert.ok(column, id);
    assert.equal(column[OAN_REQUIRED], true, `${id}: oan-required`);
    assert.equal(column['widget-required'], undefined, `${id}: no widget-required in metadata`);
    assert.doesNotMatch(JSON.stringify(column['widget-data-options'] ?? {}), /"require"/, `${id}: no require rule`);
    const [screenColumn] = rowWindowColumns([column], {}, () => true);
    assert.equal(screenColumn['widget-required'], true, `${id}: screen copy is required`);
  }
});

test('Crop and Variety block with their prompts only when the parent choice is empty and no value is held', () => {
  assert.equal(isCropBlocked(true, false, false, '', ''), true);
  assert.equal(isCropBlocked(true, false, false, null, null), true);
  assert.equal(isCropBlocked(true, false, false, 'cereals', ''), false);
  // Older saved record without category keeps its crop visible and unblocked; fitting category keeps it.
  assert.equal(isCropBlocked(true, false, false, '', 'CROP_TEFF'), false);
  assert.deepEqual(cropOptions(crops, '', 'CROP_TEFF'), [{ value: 'CROP_TEFF', label: 'Teff' }]);
  assert.equal(cropFits(crops, 'CROP_TEFF', 'cereals'), true);
  assert.equal(cropFits(crops, 'CROP_TEFF', 'pulses'), false);
  // Earlier plan/cultivation without category: when Master Data gives nothing, category stays open (not grey) and crop stays.
  assert.equal(isCropBlocked(true, false, true, '', 'CROP_UNKNOWN'), false);
  assert.equal(categoryOfCrop(crops, 'CROP_UNKNOWN'), '');
  assert.equal(isGrey({ 'column-key': 'crop_category', 'oan-fill': 'earlier' }, { commodity: 'CROP_UNKNOWN' }, { source: 'earlier', key: 'p1', cells: { commodity: 'CROP_UNKNOWN' } }, {}), false);
  // Master Data unavailable or uncategorized: full list is never blocked.
  assert.equal(isCropBlocked(true, true, false, '', ''), false);
  // Variety waits for a crop unless unavailable or holding a saved value.
  assert.equal(isVarietyBlocked(true, false, '', ''), true);
  assert.equal(isVarietyBlocked(true, false, 'CROP_TEFF', ''), false);
  assert.equal(isVarietyBlocked(true, false, '', 'VAR_1'), false);
  assert.equal(isVarietyBlocked(true, true, '', ''), false);
  assert.equal(varietyFits([{ value_code: 'VAR_1', attributes: { crop: 'CROP_TEFF' } }], 'VAR_1', ''), false);
  assert.match(select, /oan_crop_category_short/);
  assert.match(select, /oan_crop_category_first/);
  assert.match(select, /oan_variety_crop_short/);
  assert.match(select, /oan_variety_crop_first/);
  assert.match(select, /oan_variety_none/);
  assert.match(select, /<Note>\{say\('oan_crop_category_first', 'Choose a crop category first\.'\)\}<\/Note>/);
  assert.match(select, /<Note>\{say\('oan_variety_crop_first', 'Choose a crop first\.'\)\}<\/Note>/);
});

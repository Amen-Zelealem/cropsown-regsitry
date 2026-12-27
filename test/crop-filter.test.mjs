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
} from '../ui/staff-ui/overrides/src/oan/widgets/cropFilter.ts';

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
  assert.match(select, /export function CascadingSelectWidget\(\{ config: given \}[^)]*\) \{\s*\/\/[^\n]*\n\s*const config = useCropFilter\(given\);/);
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

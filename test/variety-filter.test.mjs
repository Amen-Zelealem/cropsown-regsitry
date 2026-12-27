import assert from 'node:assert/strict';
import test from 'node:test';
import { cropFits, cropOptions } from '../ui/staff-ui/overrides/src/oan/widgets/cropFilter.ts';
import {
  categoryOfCrop,
  everyOption,
  namesCrops,
  sameOptions,
  varietyFits,
  varietyOptions,
} from '../ui/staff-ui/overrides/src/oan/widgets/varietyFilter.ts';

// Shaped as New Dev answers CROP_COMMODITY and SEED_VARIETY: 153 crops, 61 of them with varieties, 794 varieties.
const crops = Array.from({ length: 153 }, (_, i) => ({
  value_code: i === 0 ? 'CROP_COMMODITY_TEFF' : `CROP_COMMODITY_C${i}`,
  value_display: i === 0 ? 'Teff' : `Crop ${i}`,
  attributes: { category: i < 20 ? 'CEREALS' : 'OTHER' },
}));
const varieties = Array.from({ length: 794 }, (_, i) => ({
  value_code: `V${i}`,
  value_display: `Variety ${i}`,
  attributes: { crop: i < 60 ? 'CROP_COMMODITY_TEFF' : `CROP_COMMODITY_C${1 + (i % 60)}` },
}));

test('after Teff only its 60 varieties of the 794 are listed', () => {
  const listed = varietyOptions(varieties, 'CROP_COMMODITY_TEFF');
  assert.equal(listed.length, 60);
  assert.deepEqual(listed[0], { value: 'V0', label: 'Variety 0' });
  assert.equal(varietyOptions(varieties, 'teff').length, 60, 'the crop code is compared without its prefix');
});

test('without a crop no variety is listed; a saved one stays', () => {
  assert.deepEqual(varietyOptions(varieties, null), []);
  assert.deepEqual(varietyOptions(varieties, '', 'V3').map((o) => o.value), ['V3']);
  assert.deepEqual(varietyOptions(varieties, 'CROP_COMMODITY_C1', 'V3')[0].value, 'V3');
});

test('a changed crop or category empties the variety', () => {
  assert.ok(varietyFits(varieties, 'V3', 'CROP_COMMODITY_TEFF'));
  assert.ok(!varietyFits(varieties, 'V3', 'CROP_COMMODITY_C1'));
  assert.ok(!varietyFits(varieties, 'V3', null), 'the category change emptied the crop');
  assert.ok(varietyFits(varieties, null, 'CROP_COMMODITY_C1'));
  assert.ok(!cropFits(crops, 'CROP_COMMODITY_TEFF', 'OTHER'));
});

test('92 crops have no variety: an empty list, for the note', () => {
  const none = crops.filter((crop) => varietyOptions(varieties, crop.value_code).length === 0);
  assert.equal(none.length, 92);
});

test('no crop is listed before a category is chosen', () => {
  assert.deepEqual(cropOptions(crops, null), []);
  assert.equal(cropOptions(crops, 'CEREALS').length, 20);
  assert.equal(everyOption(crops).length, 153);
});

test('Master Data that names no crops keeps the full list', () => {
  assert.ok(namesCrops(varieties));
  assert.ok(!namesCrops([{ value_code: 'V', attributes: null }]));
});

test('the category of an earlier record without one is that of its crop', () => {
  assert.equal(categoryOfCrop(crops, 'CROP_TEFF'), 'CEREALS');
  assert.equal(categoryOfCrop(crops, 'UNKNOWN'), '');
});

test('lists are compared by what they hold', () => {
  const list = [{ value: 'A', label: 'a' }];
  assert.ok(sameOptions([{ value: 'A', label: 'a' }], list));
  assert.ok(!sameOptions(everyOption(crops), list));
  assert.ok(!sameOptions(undefined, []));
});

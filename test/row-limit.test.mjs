import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { rowWindowColumns } from '../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts';
import { asNumber, limitCellId, overLimitMessage } from '../ui/staff-ui/overrides/src/oan/widgets/rowLimit.ts';

const root = new URL('../', import.meta.url);
const sections = readFileSync(
  new URL('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql', root),
  'utf8',
);
const register = readFileSync(new URL('ui/staff-ui/overrides/src/oan/widgets/register.ts', root), 'utf8');

const planned = {
  'widget-id': 'planning-dlg-3-planned_area',
  'column-key': 'planned_area',
  'oan-max-column': 'land_area',
  'oan-max-message': 'Planned crop area ({value} hectares) cannot be greater than Total land area ({max} hectares).',
};

test('the limit is the same row dialog cell of the named column', () => {
  assert.equal(limitCellId(planned), 'planning-dlg-3-land_area');
});

test('outside a row dialog, or without a mark, there is no limit', () => {
  assert.equal(limitCellId({ ...planned, 'widget-id': 'planned_area' }), null);
  assert.equal(limitCellId({ ...planned, 'oan-max-column': undefined }), null);
});

test('a planned area above the total land area gets the sentence at once', () => {
  assert.equal(
    overLimitMessage(planned, 5, 1),
    'Planned crop area (5 hectares) cannot be greater than Total land area (1 hectares).',
  );
});

test('independent harvest and sowing areas use the row land area, including a plain 100000000', () => {
  for (const [label, column] of [['Area harvested', 'area_harvested'], ['Area sown', 'area_sown']]) {
    const config = {
      ...planned,
      'column-key': column,
      'oan-max-message': `${label} ({value} hectares) cannot be greater than Total land area ({max} hectares).`,
    };
    assert.equal(overLimitMessage(config, 100000001, 100000000), `${label} (100000001 hectares) cannot be greater than Total land area (100000000 hectares).`);
    assert.equal(overLimitMessage(config, 100000000, 100000000), null);
    assert.equal(overLimitMessage(config, 99999999, 100000000), null);
    assert.equal(overLimitMessage(config, '100000000', '100000000'), null);
    assert.equal(overLimitMessage(config, 5, null), null);
  }
});

test('equal, lower, empty or missing limits show nothing', () => {
  assert.equal(overLimitMessage(planned, 1, 1), null);
  assert.equal(overLimitMessage(planned, 0.5, 1), null);
  assert.equal(overLimitMessage(planned, null, 1), null);
  assert.equal(overLimitMessage(planned, 5, undefined), null);
  assert.equal(overLimitMessage(planned, 5, ''), null);
  assert.equal(overLimitMessage(planned, 5, 0), null);
});

test('values held as text, with separators, or as {value} objects compare as numbers', () => {
  assert.equal(asNumber('1,250.5'), 1250.5);
  assert.equal(asNumber({ value: '2' }), 2);
  assert.equal(asNumber('abc'), null);
  assert.ok(overLimitMessage(planned, '12', '2'));
});

test('the planning row marks Planned crop area against Total land area and the number widget is registered', () => {
  assert.match(sections, /"oan-max-column": "land_area"/);
  assert.doesNotMatch(sections, /"max": \{"value": \{"path": "land_area"\}/);
  assert.match(register, /widgetRegistry\.register\(\{ widget: 'number', component: OanNumberWidget as never \}\);/);
});

test('the row window gives the platform the land area as the highest value of the area', () => {
  const column = { ...planned, 'widget-data-validation': { min: 0 } };
  const validation = (land_area) => rowWindowColumns([column], { land_area }, () => true)[0]['widget-data-validation'];
  for (const land of [0.1, '0.1', '1,250.5']) {
    const { min, max } = validation(land);
    assert.equal(min, 0);
    // The platform's check and the sentence agree on what is too much.
    for (const area of [0.1, 0.11, 1250.5, 1250.51]) assert.equal(area > max, overLimitMessage(planned, area, land) !== null, `${area} on ${land}`);
  }
  for (const land of [null, undefined, '', 0, '0']) assert.deepEqual(validation(land), { min: 0 });
  assert.deepEqual(column['widget-data-validation'], { min: 0 }, 'the section itself is not changed');
});

test('an area as large as a land whose stored value lost a digit is accepted', () => {
  assert.equal(overLimitMessage(planned, 0.3, 0.29999999), null);
  assert.ok(overLimitMessage(planned, 0.31, 0.29999999));
});

test('cultivation rows mark Actual crop area against Total land area', () => {
  assert.match(sections, /"column-key": "actual_crop_area"[^{}]*\{[^{}]*\}[^{}]*\{[^{}]*\},\s*"oan-max-column": "land_area",\s*"oan-max-message": "Actual crop area \(\{value\} hectares\) cannot be greater than Total land area \(\{max\} hectares\)\."/);
});

test('independent harvest and sowing rows mark their area against Total land area', () => {
  assert.match(sections, /"column-key": "area_harvested"[\s\S]*?"oan-max-column": "land_area"[\s\S]*?"oan-max-message": "Area harvested \(\{value\} hectares\) cannot be greater than Total land area \(\{max\} hectares\)\."/);
  assert.match(sections, /"column-key": "area_sown"[\s\S]*?"oan-max-column": "land_area"[\s\S]*?"oan-max-message": "Area sown \(\{value\} hectares\) cannot be greater than Total land area \(\{max\} hectares\)\."/);
});

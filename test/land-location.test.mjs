import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import test from 'node:test';

// The app's build adds the extension; Node does not.
registerHooks({ resolve: (name, context, next) => next(name === './geoChain' ? `${name}.ts` : name, context) });
const { landLocation, registerOf, rowsLeft } = await import('../ui/staff-ui/overrides/src/oan/widgets/landLocation.ts');

const LEVELS = [
  { level_id: 'l1', level_mnemonic: 'REGION', parent_level_id: null },
  { level_id: 'l2', level_mnemonic: 'ZONE', parent_level_id: 'l1' },
  { level_id: 'l3', level_mnemonic: 'WOREDA', parent_level_id: 'l2' },
  { level_id: 'l4', level_mnemonic: 'KEBELE', parent_level_id: 'l3' },
];
const CHILDREN = { 'l1|': ['R1', 'R2'], 'l2|R1': ['Z1'], 'l3|Z1': ['W1', 'W2'], 'l4|W1': ['K1'], 'l2|R2': ['Z2'] };
const unit = (level_value_id) => ({ level_value_id, level_value_mnemonic: `Name ${level_value_id}` });
const masterData = () => {
  const asked = [];
  const post = async (url, body) => {
    asked.push(url);
    const payload = url.endsWith('get-all-g2p-geo-levels')
      ? LEVELS
      : (CHILDREN[`${body.level_id}|${body.parent_level_value_id}`] ?? []).map(unit);
    return { status: 200, json: async () => ({ response_payload: payload }) };
  };
  return { asked, post };
};
const land = { land_id: 'LAND-1', region: 'R1', zone: 'Z1', woreda: 'W1', kebele: 'K1', latitude: 9.5, longitude: '38.5' };
const EMPTY = {
  region: null, region_name: null, zone: null, zone_name: null, woreda: null, woreda_name: null, kebele: null, kebele_name: null,
  geo_lowest_level_value_id: null, geo_code_hierarchy_json: null, latitude: null, longitude: null,
};
const units = (place) => place.geo_code_hierarchy_json.hierarchy.map((entry) => entry.level_value_id);

test('the place of the land: the chain as an object with names, the coordinates as text', async () => {
  const place = await landLocation([land], undefined, masterData().post);
  assert.equal(place.geo_lowest_level_value_id, 'K1');
  // The server takes an object only: a text would be refused when the intake is approved.
  assert.equal(typeof place.geo_code_hierarchy_json, 'object');
  assert.equal(place.geo_code_hierarchy_json.lowest_level_value_id, 'K1');
  assert.deepEqual(units(place), ['R1', 'Z1', 'W1', 'K1']);
  assert.equal(place.geo_code_hierarchy_json.hierarchy[3].level_value_mnemonic, 'Name K1');
  assert.deepEqual([place.latitude, place.longitude], ['9.5', '38.5']);
});

test('a land with some levels only gives those, and the levels below are sent empty', async () => {
  const place = await landLocation([{ ...land, kebele: null }], undefined, masterData().post);
  assert.deepEqual(units(place), ['R1', 'Z1', 'W1']);
  assert.deepEqual([place.kebele, place.kebele_name], [null, null]);
});

test('the first row that has a place counts, and without one everything is sent empty', async () => {
  const none = { land_id: 'LAND-9', region: null, zone: '', latitude: '1' };
  assert.equal((await landLocation([none, land], undefined, masterData().post)).geo_lowest_level_value_id, 'K1');
  const { asked, post } = masterData();
  assert.deepEqual(await landLocation([none], { geo_lowest_level_value_id: 'K1' }, post), EMPTY);
  assert.deepEqual(await landLocation([], undefined, post), EMPTY);
  assert.deepEqual(asked, []);
});

test('Master Data fails, does not answer or lacks the unit: no place, and nothing is thrown', async () => {
  const saved = { geo_lowest_level_value_id: 'W2', geo_code_hierarchy_json: { hierarchy: [unit('W2')] } };
  const refused = async () => ({ status: 503, json: async () => ({}) });
  const broken = async () => { throw new Error('network'); };
  const silent = () => new Promise(() => {});
  for (const post of [refused, broken, silent]) assert.deepEqual(await landLocation([land], saved, post, 20), EMPTY);
  assert.deepEqual(await landLocation([{ ...land, kebele: 'K9' }], undefined, masterData().post), EMPTY);
});

test('the same unit keeps the saved chain without asking, also one saved as text', async () => {
  const chain = { hierarchy: [unit('R1'), unit('K1')], lowest_level_value_id: 'K1' };
  const never = async () => assert.fail('Master Data was asked');
  for (const stored of [chain, JSON.stringify(chain)]) {
    const place = await landLocation([land], { geo_lowest_level_value_id: 'K1', geo_code_hierarchy_json: stored }, never);
    assert.deepEqual(place.geo_code_hierarchy_json, chain);
  }
  const { asked, post } = masterData();
  await landLocation([land], { geo_lowest_level_value_id: 'K1', geo_code_hierarchy_json: null }, post);
  assert.ok(asked.length);
});

test('a land added, saved and removed again no longer gives the place', async () => {
  const other = { ...land, internal_record_id: 'b', land_id: 'LAND-2', region: 'R2', zone: 'Z2', woreda: null, kebele: null };
  // The table leaves such a row out; one that came with the draft is sent as deleted.
  for (const sent of [[{ ...other, edit_action: 'ADD' }], [{ ...land, internal_record_id: 'a', edit_action: 'DELETE' }, other]]) {
    const rows = rowsLeft(sent);
    assert.deepEqual(rows.map((row) => row.land_id), ['LAND-2']);
    assert.deepEqual(units(await landLocation(rows, { geo_lowest_level_value_id: 'K1' }, masterData().post)), ['R2', 'Z2']);
  }
});

test('only the location of Planning is marked, with the sections of its own form', () => {
  const read = (name) => readFileSync(new URL(`../cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/${name}`, import.meta.url), 'utf8');
  const sql = read('g2p_register_sections.sql');
  assert.equal(sql.split('"oan-from-land"').length, 2);
  const sources = JSON.parse(/"oan-from-land": (\[[^\]]*\])/.exec(sql)[1]);
  const links = read('g2p_intake_form_ui_tab_sections.sql').split('\n');
  const tabsOf = (id) => links.filter((line) => line.includes(`'${id}'`)).map((line) => line.split("','")[1]);
  const target = tabsOf('cropsown_cropsown_location_section_03');
  assert.equal(target.length, 1);
  for (const source of sources) assert.deepEqual(tabsOf(source), target, source);
});

test('the register of a section is read from its table or its place', () => {
  const table = { panels: [{ widgets: [{ widget: 'dialog-table', 'widget-data-path': 'plan.records' }] }] };
  const geo = { panels: [{ widgets: [{ widget: 'geo-hierarchy', 'widget-data-path': { value: 'crop.geo_lowest_level_value_id' } }] }] };
  assert.equal(registerOf(table, 'dialog-table'), 'plan');
  assert.equal(registerOf(geo, 'geo-hierarchy'), 'crop');
  assert.equal(registerOf(table, 'geo-hierarchy'), undefined);
});

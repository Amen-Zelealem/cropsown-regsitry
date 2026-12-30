import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import test from 'node:test';

// The app's build adds the extension; Node does not.
registerHooks({ resolve: (name, context, next) => next(name === './geoChain' ? `${name}.ts` : name, context) });
const { landLocation, landPlaceSave, landPlaceSteps, registerOf, rowsLeft } = await import('../ui/staff-ui/overrides/src/oan/widgets/landLocation.ts');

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

test('the land place is omitted from filling and submitted steps, and submitted saves stay plain', async () => {
  const ordinary = { 'section-id': 'rows' };
  const place = { 'section-id': 'place', 'oan-from-land': ['rows'] };
  const sections = [ordinary, place, { 'section-id': 'other' }];
  assert.deepEqual(landPlaceSteps(sections), [ordinary, sections[2]]);

  let saved = 0;
  const plain = async () => { saved += 1; };
  const fromLand = async () => { saved += 100; };
  await landPlaceSave(true, plain, fromLand)({ section_id: 'rows' });
  assert.equal(saved, 100);
  saved = 0;
  await landPlaceSave(false, plain, fromLand)({ section_id: 'rows' });
  assert.equal(saved, 1);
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

test('Master Data fails or does not answer: no chain, nothing is thrown, kebele name is kept', async () => {
  const saved = { geo_lowest_level_value_id: 'W2', geo_code_hierarchy_json: { hierarchy: [unit('W2')] } };
  const refused = async () => ({ status: 503, json: async () => ({}) });
  const broken = async () => { throw new Error('network'); };
  const silent = () => new Promise(() => {});
  for (const post of [refused, broken, silent]) {
    assert.deepEqual(await landLocation([land], saved, post, 20), { ...EMPTY, kebele_name: 'K1' });
  }
  // When woreda exists and kebele is unknown, keep the chain down to woreda and keep kebele_name.
  const unknown = await landLocation([{ ...land, kebele: 'K9' }], undefined, masterData().post);
  assert.deepEqual(units(unknown), ['R1', 'Z1', 'W1']);
  assert.equal(unknown.geo_lowest_level_value_id, 'W1');
  assert.equal(unknown.kebele, null);
  assert.equal(unknown.kebele_name, 'K9');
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

test('for a kebele name Master Data is always asked, and saved chain is reused only when Master Data fails', async () => {
  const levels = [
    { level_id: 'l0', level_mnemonic: 'country', parent_level_id: null },
    { level_id: 'l1', level_mnemonic: 'region', parent_level_id: 'l0' },
    { level_id: 'l2', level_mnemonic: 'zone', parent_level_id: 'l1' },
    { level_id: 'l3', level_mnemonic: 'woreda', parent_level_id: 'l2' },
    { level_id: 'l4', level_mnemonic: 'kebele', parent_level_id: 'l3' },
  ];
  const fullChain = {
    lowest_level_value_id: '41703888011',
    hierarchy: [
      { level_id: 'l0', level: 'country', level_mnemonic: 'country', level_value_id: 'ET', level_value_mnemonic: 'Ethiopia' },
      { level_id: 'l1', level: 'region', level_mnemonic: 'region', level_value_id: 'ET04', level_value_mnemonic: 'Oromiya' },
      { level_id: 'l2', level: 'zone', level_mnemonic: 'zone', level_value_id: 'ET0417', level_value_mnemonic: 'Mirab Arsi' },
      { level_id: 'l3', level: 'woreda', level_mnemonic: 'woreda', level_value_id: 'ET041703', level_value_mnemonic: 'Arsi Negele' },
      { level_id: 'l4', level: 'kebele', level_mnemonic: 'kebele', level_value_id: '41703888011', level_value_mnemonic: 'Gorbi Arba' },
    ],
  };
  const savedResolved = { geo_lowest_level_value_id: '41703888011', geo_code_hierarchy_json: fullChain, kebele_name: 'Gorbi Arba', latitude: '7.3', longitude: '38.6' };
  const down = async () => ({ status: 503, json: async () => ({}) });

  // Master Data fails or times out: keep the saved chain of the same land (here: the same point and kebele name).
  const kept = await landLocation([{ kebele: '  gorbi   arba ', latitude: 7.3, longitude: 38.6 }], savedResolved, down, 20);
  assert.deepEqual(kept.geo_code_hierarchy_json, fullChain);
  assert.equal(kept.kebele_name, null);

  const woredaChain = { lowest_level_value_id: 'ET041703', hierarchy: fullChain.hierarchy.slice(0, 4) };
  const savedPartial = { geo_lowest_level_value_id: 'ET041703', geo_code_hierarchy_json: woredaChain, kebele_name: 'Bensa 01' };
  const unchanged = { region: 'ET04', zone: 'ET0417', woreda: 'ET041703', kebele: 'Bensa 01' };
  const keptPartial = await landLocation([unchanged], savedPartial, down, 20);
  assert.deepEqual(keptPartial.geo_code_hierarchy_json, woredaChain);
  assert.equal(keptPartial.kebele_name, 'Bensa 01');

  // Changed kebele or woreda never keeps anything of the old place when Master Data is down.
  assert.deepEqual(await landLocation([{ ...unchanged, kebele: 'Other' }], savedPartial, down, 20), { ...EMPTY, kebele_name: 'Other' });
  assert.deepEqual(await landLocation([{ ...unchanged, woreda: 'ET010104' }], savedPartial, down, 20), { ...EMPTY, kebele_name: 'Bensa 01' });
  // When kebele is dropped, the woreda code matches the saved lowest unit and kebele_name is cleared.
  const droppedKebele = await landLocation([{ ...unchanged, kebele: null }], savedPartial, down, 20);
  assert.equal(droppedKebele.geo_lowest_level_value_id, 'ET041703');
  assert.equal(droppedKebele.kebele_name, null);
  assert.deepEqual(await landLocation([{ kebele: 'Other' }], savedResolved, down, 20), { ...EMPTY, kebele_name: 'Other' });

  // Saved place of a full land in "Selam", changed to kebele-only "Selam" which occurs twice: must ask Master Data and return no chain.
  const selamChain = {
    lowest_level_value_id: '99900000001',
    hierarchy: [
      ...fullChain.hierarchy.slice(0, 4),
      { level_id: 'l4', level: 'kebele', level_mnemonic: 'kebele', level_value_id: '99900000001', level_value_mnemonic: 'Selam' },
    ],
  };
  let asked = 0;
  const twoSelams = async (url, body) => {
    asked += 1;
    if (url.endsWith('get-all-g2p-geo-levels')) return { status: 200, json: async () => levels };
    if (body.level_id === 'l4') {
      return {
        status: 200,
        json: async () => [
          { level_value_id: '99900000001', level_id: 'l4', level_value_mnemonic: 'Selam', parent_level_value_id: 'ET041703' },
          { level_value_id: '99900000002', level_id: 'l4', level_value_mnemonic: 'Selam', parent_level_value_id: 'ET010104' },
        ],
      };
    }
    return { status: 200, json: async () => [] };
  };
  const changedToDup = await landLocation(
    [{ kebele: 'Selam' }],
    { geo_lowest_level_value_id: '99900000001', geo_code_hierarchy_json: selamChain, kebele_name: 'Selam' },
    twoSelams,
  );
  assert.ok(asked > 0);
  assert.deepEqual(changedToDup, { ...EMPTY, kebele_name: 'Selam' });
});

test('full kebele list is requested only for kebele-only rows, cached per page, and rejects cut-off lists', async () => {
  const levels = [
    { level_id: 'l0', level_mnemonic: 'Country', parent_level_id: null },
    { level_id: 'l1', level_mnemonic: 'region', parent_level_id: 'l0' },
    { level_id: 'l2', level_mnemonic: 'ZONE', parent_level_id: 'l1' },
    { level_id: 'l3', level_mnemonic: 'Woreda', parent_level_id: 'l2' },
    { level_id: 'l4', level_mnemonic: 'kebele', parent_level_id: 'l3' },
  ];
  const all = {
    l0: [{ level_value_id: 'ET', level_id: 'l0', level_value_mnemonic: 'Ethiopia', parent_level_value_id: null }],
    l1: [{ level_value_id: 'ET04', level_id: 'l1', level_value_mnemonic: 'Oromiya', parent_level_value_id: 'ET' }],
    l2: [{ level_value_id: 'ET0417', level_id: 'l2', level_value_mnemonic: 'Mirab Arsi', parent_level_value_id: 'ET04' }],
    l3: [{ level_value_id: 'ET041703', level_id: 'l3', level_value_mnemonic: 'Arsi Negele', parent_level_value_id: 'ET0417' }],
    l4: [
      { level_value_id: '41703888011', level_id: 'l4', level_value_mnemonic: 'Gorbi Arba', parent_level_value_id: 'ET041703' },
      { level_value_id: '41703888014', level_id: 'l4', level_value_mnemonic: 'Gorbi Darera', parent_level_value_id: 'ET041703' },
    ],
  };
  const asked = [];
  const post = async (url, body) => {
    asked.push({ url, body });
    const payload = url.endsWith('get-all-g2p-geo-levels') ? levels : (all[body.level_id] ?? []);
    return { status: 200, json: async () => payload };
  };
  const first = await landLocation([{ kebele: 'Gorbi Arba' }], undefined, post);
  assert.deepEqual(units(first), ['ET', 'ET04', 'ET0417', 'ET041703', '41703888011']);
  assert.equal(first.kebele_name, null);
  const fullCallsFirst = asked.filter((c) => c.url.endsWith('geo-level-values')).length;
  assert.equal(fullCallsFirst, 5);
  assert.ok(asked.filter((c) => c.url.endsWith('geo-level-values')).every((c) => c.body.page_size >= 50000));

  // Second save on the same page finds a different unique kebele and a standalone code without reloading full lists.
  const second = await landLocation([{ kebele: 'Gorbi Darera' }], undefined, post);
  assert.deepEqual(units(second), ['ET', 'ET04', 'ET0417', 'ET041703', '41703888014']);
  assert.equal(asked.filter((c) => c.url.endsWith('geo-level-values')).length, fullCallsFirst);
  const byCode = await landLocation([{ kebele: '41703888011' }], undefined, post);
  assert.deepEqual(units(byCode), ['ET', 'ET04', 'ET0417', 'ET041703', '41703888011']);
  assert.equal(asked.filter((c) => c.url.endsWith('geo-level-values')).length, fullCallsFirst);

  // Input rows are never mutated.
  const input = { kebele: '  Gorbi Arba  ' };
  const snap = { ...input };
  await landLocation([input], undefined, post);
  assert.deepEqual(input, snap);

  // A cut-off response (by pagination metadata or exactly page_size rows) counts as unknown, never found once.
  const cutByMeta = async (url, body) => {
    if (url.endsWith('get-all-g2p-geo-levels')) return { status: 200, json: async () => levels };
    return {
      status: 200,
      json: async () => ({
        response_payload: [all.l4[0]],
        pagination_response: { number_of_pages: 2, number_of_items: 21257 },
      }),
    };
  };
  assert.deepEqual(await landLocation([{ kebele: 'Gorbi Arba' }], undefined, cutByMeta), { ...EMPTY, kebele_name: 'Gorbi Arba' });

  const cutBySize = async (url, body) => {
    if (url.endsWith('get-all-g2p-geo-levels')) return { status: 200, json: async () => levels };
    const list = [all.l4[0]];
    while (list.length < body.page_size) list.push({ level_value_id: `x${list.length}`, level_id: 'l4', level_value_mnemonic: `Other ${list.length}`, parent_level_value_id: 'ET041703' });
    return { status: 200, json: async () => list };
  };
  assert.deepEqual(await landLocation([{ kebele: 'Gorbi Arba' }], undefined, cutBySize), { ...EMPTY, kebele_name: 'Gorbi Arba' });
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

test('useLandPlace chains row saves in order and keeps failures from blocking the queue', () => {
  const source = readFileSync(new URL('../ui/staff-ui/overrides/src/oan/widgets/useLandPlace.ts', import.meta.url), 'utf8');
  assert.match(source, /const run = queue\.current\.then\(async \(\) => \{/);
  assert.match(source, /queue\.current = run\.catch\(\(\) => \{\}\);/);
  assert.match(source, /return run;/);
  assert.doesNotMatch(source, /waitForSubmit|createPlaceQueue/);
});

test('the code of a kebele is never shown as its name when Master Data does not answer', async () => {
  const down = async () => { throw new Error('down'); };
  assert.deepEqual(await landLocation([{ ...land, kebele: '01010496_pula_new' }], undefined, down), EMPTY);
  assert.deepEqual(await landLocation([{ ...land, kebele: 'e_OTHER_KEBELE' }], undefined, down), EMPTY);
  for (const name of ['Bensa 01', '3 (140303103103)']) {
    assert.equal((await landLocation([{ kebele: name }], undefined, down)).kebele_name, name);
  }
});

test('without Master Data, another land in a kebele of the same name never keeps the earlier place', async () => {
  const down = async () => { throw new Error('down'); };
  const entry = (level, id, name) => ({ level_id: level, level, level_mnemonic: level, level_value_id: id, level_value_mnemonic: name });
  const chain = { lowest_level_value_id: '40404888003', hierarchy: [
    entry('region', 'ET04', 'Oromia'), entry('zone', 'ET0404', 'Zone'), entry('woreda', 'ET040404', 'Woreda'), entry('kebele', '40404888003', '01')] };
  const saved = { geo_lowest_level_value_id: '40404888003', geo_code_hierarchy_json: chain, latitude: '9.5', longitude: '38.5' };
  const from = async (row) => landLocation([row], saved, down);
  for (const other of [{ kebele: '01', latitude: 7.1, longitude: 40.2 }, { kebele: '01' }, { region: 'ET04', kebele: '01' }, { region: 'ET04', kebele: '01', latitude: 7.1, longitude: 38.5 }]) {
    const place = await from(other);
    assert.deepEqual([place.geo_code_hierarchy_json, place.geo_lowest_level_value_id, place.kebele_name], [null, null, '01']);
  }
  for (const same of [{ kebele: '01', latitude: 9.5, longitude: '38.50' }, { woreda: 'ET040404', kebele: '01' }]) {
    assert.equal((await from(same)).geo_lowest_level_value_id, '40404888003');
  }
});

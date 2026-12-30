import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import test from 'node:test';

// The app's build adds the extension; Node does not.
registerHooks({ resolve: (name, context, next) => next(['./lookups', './rowRules'].includes(name) ? `${name}.ts` : name, context) });
const {
  HARVEST_REGISTER,
  STAGE_REGISTERS,
  farmerLands,
  farmerPairCheck,
  forgetFarmerPair,
  submitUnlessMismatch,
  submitWithFarmerPair,
  landsIdentity,
  landsAnswerIsCurrent,
  farmerStages,
  forgetLands,
  isOtherFarmer,
  placeOf,
  searchAll,
  shared,
  stagesKeyOf,
  topValue,
  topWrite,
} = await import('../ui/staff-ui/overrides/src/oan/widgets/farmRows.ts');
const { CROP_SOWN_REGISTER, FARMER_REGISTER } = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');
const { earlierRecords, rowParts } = await import('../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts');

const FARMER = 'FR-0000000001';
const FAN = '1234567890123456';

// The staff portal's register, with made-up records: {id, record, sections: {register: rows}}.
function register(records, farmers = []) {
  const calls = [];
  const request = async (service, endpoint, method, params) => {
    calls.push([endpoint, params]);
    if (endpoint === 'records') {
      const all = params.register_id === FARMER_REGISTER ? farmers : records;
      const hits = all.filter((r) => Object.values(r.record).some((v) => String(v).includes(params.search_text)));
      const from = (params.current_page - 1) * params.page_size;
      return { records: hits.slice(from, from + params.page_size).map((r) => ({ internal_record_id: r.id, farmer_id: r.record.farmer_id })) };
    }
    const all = params.register_id === FARMER_REGISTER ? farmers : records;
    const hit = all.find((r) => r.id === params.internal_record_id);
    return params.section_register_id === params.register_id ? [hit.record] : hit.sections?.[params.section_register_id] ?? [];
  };
  return { request, calls };
}
const cropRecord = (id, more = {}, sections = {}) => ({
  id,
  record: { farmer_id: FARMER, fayda_fan_id: FAN, crop_year: '2018', production_season: 'MEHER', record_status: 'ACTIVE', ...more },
  sections,
});
const rows = STAGE_REGISTERS.planning.rows;

test('all records of the farmer are read, page after page', async () => {
  const records = Array.from({ length: 120 }, (_, i) =>
    cropRecord(`r${i}`, i === 119 ? {} : { crop_year: '2010' }, { [rows]: [{ land_id: `L${i}` }] }));
  const { request, calls } = register(records);
  const [planning] = await farmerStages(request, 'farmer_id', FARMER, '2018', 'MEHER', ['planning'], false);
  assert.deepEqual(planning, { stage: 'planning', rows: [{ land_id: 'L119' }] });
  assert.deepEqual(calls.filter(([e]) => e === 'records').map(([, p]) => p.current_page), [1, 2, 3]);
});

test('more records than can be read is an error, not a part of them', async () => {
  await assert.rejects(searchAll(async () => ({ records: Array(50).fill({}) }), 'x', FARMER));
});

test('a failed request is an error, not "no record"', async () => {
  await assert.rejects(farmerStages(async () => null, 'farmer_id', FARMER, '2018', 'MEHER', ['planning'], false));
});

test('only the same crop year and season, and only active records', async () => {
  const at = (land) => ({ [rows]: [{ land_id: land }] });
  const { request } = register([
    cropRecord('a', {}, at('RIGHT')),
    cropRecord('b', { crop_year: '2017' }, at('OTHER-YEAR')),
    cropRecord('c', { production_season: 'BELG' }, at('OTHER-SEASON')),
    cropRecord('d', { record_status: 'INACTIVE' }, at('INACTIVE')),
    cropRecord('e', { farmer_id: 'FR-00000000011' }, at('OTHER-FARMER')),
  ]);
  const [planning] = await farmerStages(request, 'farmer_id', FARMER, '2018', 'MEHER', ['planning'], false);
  assert.deepEqual(planning.rows.map((r) => r.land_id), ['RIGHT']);
});

for (const [how, farmer_id, fayda_fan_id] of [['partly hidden', 'FR-00000*****', '12345678********'], ['fully hidden', '****', '****']]) {
  test(`the earlier stages are found when the list shows the IDs ${how}`, async () => {
    const at = (land) => ({ [rows]: [{ land_id: land }] });
    const { request } = register([
      cropRecord('a', {}, at('RIGHT')),
      // Another farmer's record that the search also finds: it has the identifiers in another field.
      cropRecord('b', { farmer_id: 'FR-0000000002', fayda_fan_id: '1234567890123457', remarks: `${FARMER} ${FAN}` }, at('OTHER-FARMER')),
    ]);
    const masked = async (service, endpoint, method, params) => {
      const answer = await request(service, endpoint, method, params);
      return endpoint === 'records' ? { records: answer.records.map((r) => ({ ...r, farmer_id, fayda_fan_id })) } : answer;
    };
    for (const [kind, id] of [['farmer_id', FARMER], ['fayda_fan_id', FAN]]) {
      const [planning] = await farmerStages(masked, kind, id, '2018', 'MEHER', ['planning'], false);
      assert.deepEqual(planning.rows.map((r) => r.land_id), ['RIGHT'], kind);
    }
  });
}

test('the stages come in the order of the question; clustered land has its own registers', async () => {
  const { request, calls } = register([cropRecord('a')]);
  const stages = await farmerStages(request, 'farmer_id', FARMER, '2018', 'MEHER', ['sowing', 'cultivation', 'planning'], true);
  assert.deepEqual(stages.map((s) => s.stage), ['sowing', 'cultivation', 'planning']);
  const asked = calls.map(([, p]) => p.section_register_id);
  for (const id of [STAGE_REGISTERS.sowing.rows, STAGE_REGISTERS.cultivation.cluster, STAGE_REGISTERS.planning.cluster]) assert.ok(asked.includes(id));
  assert.ok(!asked.includes(HARVEST_REGISTER));
});

test('a Farmer ID and FAN of two farmers are noticed', async () => {
  const farmers = [
    { id: 'f1', record: { farmer_id: FARMER, fayda_fan_id: FAN } },
    { id: 'f2', record: { farmer_id: 'FR-0000000002', fayda_fan_id: '6543210987654321' } },
  ];
  const { request } = register([], farmers);
  assert.equal(await isOtherFarmer(request, FARMER, FAN), false);
  assert.equal(await isOtherFarmer(request, FARMER, '6543210987654321'), true);
  assert.equal(await isOtherFarmer(request, 'FR-0000000009', FAN), true);
  assert.equal(await isOtherFarmer(request, 'FR-0000000009', '1111111111111111'), false, 'neither is known in Crop');
  assert.equal(await isOtherFarmer(request, FARMER, ''), false);
});

test('a Crop copy without a FAN asks the Farmer Registry about the complete pair', async () => {
  const farmerWithoutFan = cropRecord('no-fan', { fayda_fan_id: '' });
  const { request } = register([], [farmerWithoutFan]);
  assert.equal(await isOtherFarmer(request, FARMER, FAN), false, 'Crop has no FAN to compare');
  let sent;
  const answer = await farmerLands(async (_url, body) => {
    sent = body;
    return { status: 409, json: async () => ({ code: 'FARMER_MISMATCH' }) };
  }, 'farmer_id', FARMER, undefined, FAN);
  assert.deepEqual(sent, { farmer_id: '0000000001', fan: FAN });
  assert.deepEqual(answer, { code: 'FARMER_MISMATCH' });
});

// Codes as the Farmer Registry has them; the names are made up.
const PLACES = {
  'l1|': [['ET07', 'Region Seven']], 'l2|ET07': [['ET0701', 'Zone Seven']], 'l3|ET0701': [['ET070112', 'Woreda Seven']],
  'l4|ET070112': Array.from({ length: 30 }, (_, i) => [String(100104888000 + i), `Kebele ${i}`]),
};
const places = (calls = []) => async (service, endpoint, method, params) => {
  calls.push(params);
  // The staff portal's route gives 20 values unless asked for more.
  return (PLACES[`${params.level_id}|${params.parent_level_value_id}`] ?? []).slice(0, params.page_size ?? 20)
    .map(([level_value_id, level_value_mnemonic]) => ({ level_value_id, level_value_mnemonic }));
};
const PLACE = { region: 'ET07', zone: 'ET0701', woreda: 'ET070112', kebele: '100104888028' };

test('the place of a land is shown by its names, also the 29th kebele of a woreda', async () => {
  const calls = [];
  assert.equal(await placeOf(places(calls), PLACE), 'Region Seven, Zone Seven, Woreda Seven, Kebele 28');
  assert.equal(await placeOf(places(calls), PLACE), 'Region Seven, Zone Seven, Woreda Seven, Kebele 28');
  assert.equal(calls.length, 4, 'each list is read once');
});

test('a place no list names is shown as it is; an unread list shows no code', async () => {
  assert.equal(await placeOf(places(), { kebele: 'Made-up kebele' }), 'Made-up kebele');
  assert.equal(await placeOf(places(), { ...PLACE, kebele: 'Other kebele' }), 'Region Seven, Zone Seven, Woreda Seven, Other kebele');
  assert.equal(await placeOf(async () => null, { region: 'Other region', zone: 'ET9901' }), 'Other region');
  assert.equal(await placeOf(places(), {}), '');
});

const answer = (status, body) => ({ status, json: async () => body });
const LAND = { record_id: 'x', land_id: 'LAND-1', kebele: 'Made-up kebele' };

test('the lands are asked once per farmer for all rows', async () => {
  let asked = 0;
  const post = async (url, body) => {
    asked += 1;
    assert.equal(url, '/api/farmer-registry/lands');
    assert.deepEqual(body, { farmer_id: '1000000001' });
    return answer(200, { lands: [LAND] });
  };
  const all = await Promise.all([1, 2, 3].map(() => farmerLands(post, 'farmer_id', 'FR-1000000001')));
  assert.equal(asked, 1);
  assert.deepEqual(all[2], { lands: [LAND] });
});

test('a FAN is sent by itself, and Farmer ID and FAN keep separate answers', async () => {
  const sent = [];
  const post = async (_url, body) => { sent.push(body); return answer(200, { lands: [LAND] }); };
  await farmerLands(post, 'farmer_id', 'FR-1000000091');
  await farmerLands(post, 'fayda_fan_id', '9000000000000091');
  assert.deepEqual(sent, [{ farmer_id: '1000000091' }, { fan: '9000000000000091' }]);
  assert.deepEqual(landsIdentity('', '9000000000000091'), { kind: 'fayda_fan_id', value: '9000000000000091' });
  assert.deepEqual(landsIdentity('FR-1000000091', '9000000000000092'), { kind: 'farmer_id', value: 'FR-1000000091', fan: '9000000000000092' });
  assert.equal(landsIdentity('', ''), null);
  assert.equal(landsAnswerIsCurrent('fayda_fan_id:9000000000000091', 'fayda_fan_id:9000000000000092'), false);
  assert.equal(landsAnswerIsCurrent('fayda_fan_id:9000000000000091', 'fayda_fan_id:9000000000000091'), true);
});

test('both identifiers go to the lands route and a kept answer is not reused for another pair', async () => {
  const sent = [];
  const post = async (_url, body) => {
    sent.push(body);
    return sent.length === 1 ? answer(409, { code: 'FARMER_MISMATCH' }) : answer(200, { lands: [LAND] });
  };
  assert.deepEqual(await farmerLands(post, 'farmer_id', 'FR-3000000001', undefined, '9000000000000001'), { code: 'FARMER_MISMATCH' });
  assert.deepEqual(await farmerLands(post, 'farmer_id', 'FR-3000000001', undefined, '9000000000000001'), { code: 'FARMER_MISMATCH' });
  assert.deepEqual(await farmerLands(post, 'farmer_id', 'FR-3000000001', undefined, '9000000000000002'), { lands: [LAND] });
  assert.deepEqual(sent, [
    { farmer_id: '3000000001', fan: '9000000000000001' },
    { farmer_id: '3000000001', fan: '9000000000000002' },
  ]);
});

test('each refusal has its own code, and is asked again on "Try again"', async () => {
  const cases = [
    [400, { code: 'BAD_FARMER_ID' }, 'BAD_FARMER_ID'],
    [403, { code: 'NO_ACCESS' }, 'NO_ACCESS'],
    [404, { code: 'FARMER_NOT_FOUND' }, 'FARMER_NOT_FOUND'],
    [409, { code: 'FARMER_MISMATCH' }, 'FARMER_MISMATCH'],
    [404, null, 'UNAVAILABLE'], // a portal without the route
    [502, { code: 'UNAVAILABLE' }, 'UNAVAILABLE'],
    [200, {}, 'UNAVAILABLE'],
  ];
  for (const [i, [status, body, code]] of cases.entries()) {
    const id = `FR-200000000${i}`;
    const answerPost = async () => answer(status, body);
    assert.deepEqual(await farmerLands(answerPost, 'farmer_id', id), { code });
    if (code === 'FARMER_MISMATCH') assert.deepEqual(await farmerLands(async () => answer(200, { lands: [] }), 'farmer_id', id), { code }, 'a mismatch is kept');
    else assert.deepEqual(await farmerLands(async () => answer(200, { lands: [] }), 'farmer_id', id), { lands: [] });
  }
  const offline = async () => { throw new TypeError('offline'); };
  assert.deepEqual(await farmerLands(offline, 'farmer_id', 'FR-2000000009'), { code: 'UNAVAILABLE' });
});

test('an expired sign-in is renewed by one call to Crop, then the lands are asked once more', async () => {
  const urls = [];
  let renewed = false;
  const post = async (url) => {
    urls.push(url);
    if (url !== '/api/farmer-registry/lands') {
      renewed = true;
      return answer(200, {});
    }
    return renewed ? answer(200, { lands: [LAND] }) : answer(401, { code: 'SIGN_IN' });
  };
  assert.deepEqual(await farmerLands(post, 'farmer_id', 'FR-3000000001'), { lands: [LAND] });
  assert.equal(urls.length, 3);
});

test('signed out for good: the user is asked to sign in, after one retry only', async () => {
  let asked = 0;
  const post = async () => { asked += 1; return answer(401, { code: 'SIGN_IN' }); };
  assert.deepEqual(await farmerLands(post, 'farmer_id', 'FR-3000000002'), { code: 'SIGN_IN' });
  assert.equal(asked, 3);
});

test('Try again forgets the cached answer for a FAN', async () => {
  let asked = 0;
  const post = async () => answer(200, { lands: [{ ...LAND, land_id: `LAND-${++asked}` }] });
  assert.equal((await farmerLands(post, 'fayda_fan_id', '9000000000000003')).lands[0].land_id, 'LAND-1');
  forgetLands('', '9000000000000003');
  assert.equal((await farmerLands(post, 'fayda_fan_id', '9000000000000003')).lands[0].land_id, 'LAND-2');
});

test('an expired sign-in is renewed for a FAN lookup', async () => {
  const sent = [];
  const post = async (url, body) => {
    sent.push([url, body]);
    return url === '/api/farmer-registry/lands' && sent.filter(([u]) => u === url).length === 1
      ? answer(401, { code: 'SIGN_IN' }) : answer(200, { lands: [LAND] });
  };
  assert.deepEqual(await farmerLands(post, 'fayda_fan_id', '9000000000000004'), { lands: [LAND] });
  assert.deepEqual(sent, [
    ['/api/farmer-registry/lands', { fan: '9000000000000004' }],
    ['/api/attributes/values', { attribute_id: 'CROP_SEASON', page_size: 1 }],
    ['/api/farmer-registry/lands', { fan: '9000000000000004' }],
  ]);
});

test('a field at the top is read from its section, else from its own id, and written to both', () => {
  assert.equal(topValue({ farmer_id: 'A' }, 'farmer_id'), 'A');
  assert.equal(topValue({ farmer_id: 'A', [CROP_SOWN_REGISTER]: { farmer_id: 'B' } }, 'farmer_id'), 'B');
  assert.equal(topValue({ farmer_id: 'A', [CROP_SOWN_REGISTER]: { farmer_id: '' } }, 'farmer_id'), 'A');
  assert.deepEqual(topWrite({ [CROP_SOWN_REGISTER]: { x: 1 } }, 'crop_year', '2018'), {
    crop_year: '2018',
    [CROP_SOWN_REGISTER]: { x: 1, crop_year: '2018' },
  });
});

// A Farmer Registry whose lands change while the page stays open, and a clock.
function openPage(lands) {
  const world = { lands, asked: 0, at: 0 };
  const post = async () => { world.asked += 1; return answer(200, { lands: world.lands }); };
  world.read = async (farmer) => (await farmerLands(post, 'farmer_id', farmer, () => world.at)).lands.map((land) => land.land_id);
  return world;
}

test('an answer without a land to pick is asked again, so an added land is found', async () => {
  for (const [farmer, before] of [['FR-0000000101', []], ['FR-0000000102', [{ record_id: 'a', land_id: null }]]]) {
    const world = openPage(before);
    assert.ok(!(await world.read(farmer)).some(Boolean));
    world.lands = [LAND];
    assert.deepEqual(await world.read(farmer), ['LAND-1']);
    assert.equal(world.asked, 2);
  }
});

test('an empty answer is given to all who wait for it, with one request', async () => {
  const world = openPage([]);
  assert.deepEqual(await Promise.all([1, 2, 3].map(() => world.read('FR-0000000103'))), [[], [], []]);
  assert.equal(world.asked, 1);
});

test('an answer with lands is shared for a minute, then asked again', async () => {
  const world = openPage([LAND]);
  await world.read('FR-0000000104');
  world.at = 59_000;
  await world.read('FR-0000000104');
  assert.equal(world.asked, 1);
  world.lands = [LAND, { ...LAND, land_id: 'LAND-2' }];
  world.at = 60_001;
  assert.deepEqual(await world.read('FR-0000000104'), ['LAND-1', 'LAND-2']);
  assert.equal(world.asked, 2);
});

test('"Try again" asks again, also while an answer with other lands is kept', async () => {
  const world = openPage([LAND]);
  await world.read('FR-0000000105');
  world.lands = [LAND, { ...LAND, land_id: 'LAND-2' }];
  assert.deepEqual(await world.read('FR-0000000105'), ['LAND-1']);
  forgetLands('FR-0000000105');
  assert.deepEqual(await world.read('FR-0000000105'), ['LAND-1', 'LAND-2']);
  assert.equal(world.asked, 2);
});

test('earlier records: an empty list and a failure are asked again, a filled one is shared', async () => {
  const answers = new Map();
  const given = [[], new Error('down'), ['record'], ['not asked for']];
  let asked = 0;
  const read = () => shared(answers, 'key', async () => { const next = given[asked++]; if (next instanceof Error) throw next; return next; }, (list) => list.length > 0);
  assert.deepEqual(await read(), []);
  await assert.rejects(read());
  assert.deepEqual(await read(), ['record']);
  assert.deepEqual(await read(), ['record']);
  assert.equal(asked, 3);
});

// --- all tables that fill themselves, open in one form ------------------------------------------

// The parts of every marked table of the section metadata.
function realParts() {
  const metadata = readFileSync(new URL('../cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql', import.meta.url), 'utf8');
  const parts = [];
  const walk = (node) => {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node['widget-data-columns'])) parts.push(...rowParts(node['widget-data-columns']));
    Object.values(node).forEach(walk);
  };
  for (const [, schema] of metadata.matchAll(/'(\{(?:[^']|'')*\})'/g)) walk(JSON.parse(schema.replaceAll("''", "'")));
  return parts.filter((part) => part.stages.length);
}

// As RowFill.tsx: one store of answers for all rows of the page.
function onePage(request) {
  const answers = new Map();
  return async (part) => {
    const asked = ['farmer_id', FARMER, '2018', 'MEHER', part.stages, part.clustered];
    const found = await shared(answers, stagesKeyOf(...asked), () => farmerStages(request, ...asked), (list) => earlierRecords(list, part).length > 0);
    return found.map(({ stage, rows: list }) => [stage, list.map((row) => row.from)]);
  };
}

test('each table gets the rows of its own register, whichever is opened first', async () => {
  const sections = Object.fromEntries(Object.entries(STAGE_REGISTERS).flatMap(([stage, { rows: own, cluster }]) => [
    [own, [{ from: `${stage} crop`, land_id: 'L1', commodity: 'CROP_COMMODITY_TEFF' }]],
    ...(cluster ? [[cluster, [{ from: `${stage} cluster`, land_id: 'L1', cluster_id: 'CLTR/2026/00007' }]]] : []),
  ]));
  const { request } = register([cropRecord('r1', {}, sections)]);
  const parts = realParts();
  assert.deepEqual(parts.filter((part) => part.stages.join() === 'planning').map((part) => part.clustered).sort(), [false, true], 'the crop and the cluster table of Cultivation');
  assert.ok(parts.some((part) => part.stages.length > 1 && part.clustered) && parts.some((part) => part.stages.length > 1 && !part.clustered), 'Sowing and Harvest');
  for (const first of parts) {
    for (const second of parts) {
      const read = onePage(request);
      for (const part of [first, second]) {
        const wanted = part.stages.map((stage) => [stage, [`${stage} ${part.clustered && STAGE_REGISTERS[stage].cluster ? 'cluster' : 'crop'}`]]);
        assert.deepEqual(await read(part), wanted);
      }
    }
  }
});


test('paired answers without a pickable land are asked again while a mismatch is kept', async () => {
  let calls = 0;
  const retryable = async () => { calls += 1; return calls === 1 ? answer(503, { code: 'UNAVAILABLE' }) : answer(200, { lands: [] }); };
  assert.deepEqual(await farmerLands(retryable, 'farmer_id', 'FR-7000000001', undefined, '7000000000000001'), { code: 'UNAVAILABLE' });
  assert.deepEqual(await farmerLands(retryable, 'farmer_id', 'FR-7000000001', undefined, '7000000000000001'), { lands: [] });
  assert.equal(calls, 2, 'unanswered and empty answers are not kept');
  const mismatch = async () => { calls += 1; return answer(409, { code: 'FARMER_MISMATCH' }); };
  const pair = ['FR-7000000002', '7000000000000002'];
  assert.deepEqual(await farmerLands(mismatch, 'farmer_id', pair[0], undefined, pair[1]), { code: 'FARMER_MISMATCH' });
  assert.deepEqual(await farmerLands(mismatch, 'farmer_id', pair[0], undefined, pair[1]), { code: 'FARMER_MISMATCH' });
  assert.equal(calls, 3, 'a mismatch is kept for the same pair');
});

test('Submit stops on mismatch, continues on failure, and gates a second click', async () => {
  const gate = { current: false }; let submits = 0;
  assert.equal(await submitWithFarmerPair('FR-7000000011', '7000000000000011', async () => true, () => { submits += 1; }, gate), true);
  assert.equal(submits, 0);
  assert.equal(await submitWithFarmerPair('FR-7000000012', '7000000000000012', async () => null, () => { submits += 1; }, gate), false);
  assert.equal(submits, 1, 'a failed answer continues as before');
  let release; const waiting = new Promise((resolve) => { release = resolve; });
  const first = submitWithFarmerPair('FR-7000000013', '7000000000000013', () => waiting, () => { submits += 1; }, gate, 20);
  const second = await submitWithFarmerPair('FR-7000000013', '7000000000000013', async () => false, () => { submits += 1; }, gate, 20);
  assert.equal(second, false); assert.equal(submits, 1, 'a second click while the check is pending does not submit');
  release(null); await first; assert.equal(submits, 2);
  await submitWithFarmerPair('', '', async () => true, () => { submits += 1; }, gate);
  assert.equal(submits, 3, 'forms without the pair retain their immediate Submit path');
});


test('the shared pair check drops unanswered and empty comparisons, and keeps a mismatch', async () => {
  let calls = 0; const id = 'FR-7000000021'; const fan = '7000000000000021';
  const first = await farmerPairCheck(undefined, async () => { calls += 1; return answer(503, {}); }, id, fan);
  assert.equal(first, null);
  const same = await farmerPairCheck(undefined, async () => { calls += 1; return answer(200, { lands: [] }); }, id, fan);
  assert.equal(same, null); assert.equal(calls, 2, 'failure and empty list are not held');
  const otherId = 'FR-7000000022'; const otherFan = '7000000000000022';
  const mismatchPost = async () => { calls += 1; return answer(409, { code: 'FARMER_MISMATCH' }); };
  assert.equal(await farmerPairCheck(undefined, mismatchPost, otherId, otherFan), true);
  assert.equal(await farmerPairCheck(undefined, mismatchPost, otherId, otherFan), true);
  assert.equal(calls, 3, 'mismatch is shared for this pair');
  forgetFarmerPair(otherId, otherFan); forgetLands(otherId, otherFan);
  assert.equal(await farmerPairCheck(undefined, async () => { calls += 1; return answer(200, { lands: [LAND] }); }, otherId, otherFan), false);
  assert.equal(calls, 4, 'Try again clears the kept pair check');
});

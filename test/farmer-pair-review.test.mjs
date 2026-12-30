import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import test from 'node:test';

// Shared mutable bindings so each test drives the real useIncidentStop.ts with its own handler and post.
const env = {
  handler: async () => null,
  post: async () => ({ status: 502, json: async () => ({ code: 'UNAVAILABLE' }) }),
  toasts: [],
};
globalThis.__farmerPairTestEnv = env;

const stubs = {
  react: `
    export const useCallback = (fn) => fn;
    export const useRef = (current) => ({ current });
  `,
  '@/shared/services': `
    export const dataSourceRequestHandler = (...args) => globalThis.__farmerPairTestEnv.handler(...args);
  `,
  './RowFill': `
    export const post = (...args) => globalThis.__farmerPairTestEnv.post(...args);
    export const useSay = () => (_key, fallback) => fallback ?? _key;
  `,
  'react-toastify': `
    export const toast = { warn: (message) => globalThis.__farmerPairTestEnv.toasts.push(message) };
  `,
  './IncidentTable': `
    export const MISSING = ['missing', 'Missing incident'];
    export const STALE = ['stale', 'Stale incident'];
  `,
};

registerHooks({
  resolve(specifier, context, next) {
    if (specifier in stubs) {
      return { url: `data:text/javascript,${encodeURIComponent(stubs[specifier])}`, shortCircuit: true };
    }
    if (['./lookups', './rowRules', './farmRows', './incidentRules'].includes(specifier)) {
      return next(`${specifier}.ts`, context);
    }
    return next(specifier, context);
  },
});

const farmRows = await import('../ui/staff-ui/overrides/src/oan/widgets/farmRows.ts');
const { CROP_SOWN_REGISTER, FARMER_REGISTER } = await import('../ui/staff-ui/overrides/src/oan/widgets/lookups.ts');
const { SOWING_REGISTER } = await import('../ui/staff-ui/overrides/src/oan/widgets/incidentRules.ts');
const { canPick } = await import('../ui/staff-ui/overrides/src/oan/widgets/rowRules.ts');
const { useIncidentStop } = await import('../ui/staff-ui/overrides/src/oan/widgets/useIncidentStop.ts');

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
const rowFillSource = read('ui/staff-ui/overrides/src/oan/widgets/RowFill.tsx');
const rowFieldsSource = read('ui/staff-ui/overrides/src/oan/widgets/RowFields.tsx');
const textWidgetSource = read('ui/staff-ui/overrides/src/oan/widgets/OanTextWidget.tsx');

const answer = (status, body) => ({ status, json: async () => body });
const LAND = { record_id: 'land-1', land_id: 'DEMO-LAND-0001', kebele: 'Test kebele' };
const NO_ID_LAND = { record_id: 'land-2', land_id: null, kebele: 'Test kebele' };

// Reads the real LAND_NOTES, CAN_RETRY and addFirst rules from RowFields.tsx so tests check the actual screen notes.
function readRowFieldsNotes() {
  const notFound = rowFieldsSource.match(/export const LAND_FARMER_NOT_FOUND:\s*\[string,\s*string\]\s*=\s*\['([^']+)',\s*'([^']+)'\]/);
  assert.ok(notFound, 'LAND_FARMER_NOT_FOUND exists in RowFields.tsx');
  const notesBlock = rowFieldsSource.match(/const LAND_NOTES:[^=]*=\s*\{([\s\S]*?)\};/);
  assert.ok(notesBlock, 'LAND_NOTES exists in RowFields.tsx');
  const notes = {};
  for (const line of notesBlock[1].split('\n')) {
    const ref = line.match(/^\s*(\w+):\s*LAND_FARMER_NOT_FOUND,/);
    if (ref) notes[ref[1]] = notFound[2];
    const pair = line.match(/^\s*(\w+):\s*\['[^']+',\s*(?:'([^']+)'|"([^"]+)")\],/);
    if (pair) notes[pair[1]] = pair[2] ?? pair[3];
  }
  const canRetryMatch = rowFieldsSource.match(/const CAN_RETRY:[^=]*=\s*\[([^\]]+)\]/);
  assert.ok(canRetryMatch, 'CAN_RETRY exists in RowFields.tsx');
  const canRetry = [...canRetryMatch[1].matchAll(/'([^']+)'/g)].map((m) => m[1]);
  const addFirstMatch = rowFieldsSource.match(/const addFirst = say\('[^']+',\s*'([^']+)'\);/);
  assert.ok(addFirstMatch, 'addFirst exists in RowFields.tsx');
  return { notes, canRetry, addFirst: addFirstMatch[1] };
}

function noteForRow(lands, landList, { notes, canRetry, addFirst }) {
  const choices = landList.map((land) => ({ disabled: !canPick(land) }));
  const readDone = lands === 'ready';
  const none = readDone && choices.every((item) => item.disabled);
  const note = notes[lands] ?? (none ? addFirst : undefined);
  const showTryAgain = canRetry.includes(lands) || none || choices.some((item) => item.disabled);
  const showSignIn = lands === 'SIGN_IN';
  return { note, showTryAgain, showSignIn };
}

// Crop register responder for a single farmer copy (or none).
function cropWith(farmers) {
  const calls = [];
  const handler = async (_service, endpoint, _method, params) => {
    calls.push([endpoint, params]);
    if (endpoint === 'records') {
      const hits = params.register_id === FARMER_REGISTER
        ? farmers.filter((f) => Object.values(f).some((v) => String(v).includes(params.search_text)))
        : [];
      return { records: hits.map((f) => ({ internal_record_id: f.internal_record_id, farmer_id: f.farmer_id })) };
    }
    if (endpoint === 'section-data') {
      return farmers.filter((f) => f.internal_record_id === params.internal_record_id);
    }
    return [];
  };
  return { handler, calls };
}

// --- Point 1: useOtherFarmer pure conversion, row states, notes, and Try again ------------------

test('otherFarmerValue keeps null only while checking and turns finished null into false', () => {
  assert.equal(typeof farmRows.otherFarmerValue, 'function');
  const pair = 'FR-8100000001|8100000000000001';
  assert.equal(farmRows.otherFarmerValue('', null, 0), false);
  assert.equal(farmRows.otherFarmerValue(pair, null, 0), null);
  assert.equal(farmRows.otherFarmerValue(pair, { pair: 'FR-8100000002|8100000000000002', attempt: 0, other: false }, 0), null);
  assert.equal(farmRows.otherFarmerValue(pair, { pair, attempt: 0, other: false }, 1), null, 'retrying stays loading until answered');
  assert.equal(farmRows.otherFarmerValue(pair, { pair, attempt: 0, other: null }, 0), false, 'finished without comparison is false');
  assert.equal(farmRows.otherFarmerValue(pair, { pair, attempt: 0, other: false }, 0), false);
  assert.equal(farmRows.otherFarmerValue(pair, { pair, attempt: 0, other: true }, 0), true);
  assert.match(rowFillSource, /return otherFarmerValue\(pair, answer, attempt\);/);
  assert.match(rowFillSource, /const earlier = earlierStateOf\(/);
  assert.match(rowFillSource, /const lands = landsStateOf\(/);
  assert.match(textWidgetSource, /\{otherFarmer && \(/);
  assert.doesNotMatch(textWidgetSource, /!otherFarmer\s*&&|otherFarmer === false/);
});

const POINT_1_CASES = [
  {
    name: 'no land',
    id: 'FR-8200000001',
    fan: '8200000000000001',
    crop: () => cropWith([]).handler,
    post: async () => answer(200, { lands: [] }),
    landsState: 'ready',
    landList: [],
    note: 'Add the land in the Farmer Registry first.',
    showTryAgain: true,
    showSignIn: false,
  },
  {
    name: 'land without a number to pick',
    id: 'FR-8200000002',
    fan: '8200000000000002',
    crop: () => cropWith([]).handler,
    post: async () => answer(200, { lands: [NO_ID_LAND] }),
    landsState: 'ready',
    landList: [NO_ID_LAND],
    note: 'Add the land in the Farmer Registry first.',
    showTryAgain: true,
    showSignIn: false,
  },
  {
    name: 'UNAVAILABLE',
    id: 'FR-8200000003',
    fan: '8200000000000003',
    crop: () => cropWith([]).handler,
    post: async () => answer(502, { code: 'UNAVAILABLE' }),
    landsState: 'UNAVAILABLE',
    landList: [],
    note: 'The Farmer Registry does not answer.',
    showTryAgain: true,
    showSignIn: false,
  },
  {
    name: 'SIGN_IN',
    id: 'FR-8200000004',
    fan: '8200000000000004',
    crop: () => cropWith([]).handler,
    post: async () => answer(401, { code: 'SIGN_IN' }),
    landsState: 'SIGN_IN',
    landList: [],
    note: 'You are signed out; sign in again in a new tab, then try again; what you entered stays here.',
    showTryAgain: true,
    showSignIn: true,
  },
  {
    name: 'NO_ACCESS',
    id: 'FR-8200000005',
    fan: '8200000000000005',
    crop: () => cropWith([]).handler,
    post: async () => answer(403, { code: 'NO_ACCESS' }),
    landsState: 'NO_ACCESS',
    landList: [],
    note: 'You have no access to the Farmer Registry.',
    showTryAgain: true,
    showSignIn: false,
  },
  {
    name: 'FARMER_NOT_FOUND',
    id: 'FR-8200000006',
    fan: '8200000000000006',
    crop: () => cropWith([]).handler,
    post: async () => answer(404, { code: 'FARMER_NOT_FOUND' }),
    landsState: 'FARMER_NOT_FOUND',
    landList: [],
    note: 'The Farmer Registry shows no active farmer matching the Farmer ID or FAN; check what you entered, or ask your supervisor.',
    showTryAgain: true,
    showSignIn: false,
  },
  {
    name: 'a thrown error',
    id: 'FR-8200000007',
    fan: '8200000000000007',
    crop: () => async () => { throw new Error('crop down'); },
    post: async () => { throw new TypeError('offline'); },
    pairThrows: true,
    landsState: 'UNAVAILABLE',
    landList: [],
    note: 'The Farmer Registry does not answer.',
    showTryAgain: true,
    showSignIn: false,
  },
];

const uiNotes = readRowFieldsNotes();

for (const scenario of POINT_1_CASES) {
  test(`rows leave loading with the right state and note for: ${scenario.name}`, async () => {
    assert.equal(typeof farmRows.otherFarmerValue, 'function');
    assert.equal(typeof farmRows.landsStateOf, 'function');
    assert.equal(typeof farmRows.earlierStateOf, 'function');

    const pair = `${scenario.id}|${scenario.fan}`;
    const landsFor = `farmer_id:${pair}`;
    let checkResult;
    if (scenario.pairThrows) {
      await assert.rejects(farmRows.farmerPairCheck(scenario.crop(), scenario.post, scenario.id, scenario.fan));
      checkResult = null;
    } else {
      checkResult = await farmRows.farmerPairCheck(scenario.crop(), scenario.post, scenario.id, scenario.fan);
      assert.equal(checkResult, null, 'farmerPairCheck itself keeps null when there is no comparison');
    }

    const otherFarmer = farmRows.otherFarmerValue(pair, { pair, attempt: 0, other: checkResult }, 0);
    assert.equal(otherFarmer, false);

    // Because otherFarmer is false, usePart proceeds to ask farmerLands.
    const landsAnswer = await farmRows.farmerLands(scenario.post, 'farmer_id', scenario.id, undefined, scenario.fan);
    const answered = 'lands' in landsAnswer
      ? { farmer: landsFor, code: 'ready' }
      : { farmer: landsFor, code: landsAnswer.code };
    const landsState = farmRows.landsStateOf(true, otherFarmer, landsFor, answered);
    assert.equal(landsState, scenario.landsState);

    const earlierState = farmRows.earlierStateOf(true, otherFarmer, '', '', false);
    assert.equal(earlierState, 'need', 'earlier rows leave loading too');

    const shown = noteForRow(landsState, 'lands' in landsAnswer ? landsAnswer.lands : [], uiNotes);
    assert.equal(shown.note, scenario.note);
    assert.equal(shown.showTryAgain, scenario.showTryAgain);
    assert.equal(shown.showSignIn, scenario.showSignIn);
  });
}

test('Try again asks again for both pair and lands and the rows leave loading after it', async () => {
  assert.equal(typeof farmRows.otherFarmerValue, 'function');
  assert.equal(typeof farmRows.landsStateOf, 'function');
  assert.equal(typeof farmRows.earlierStateOf, 'function');
  assert.match(rowFillSource, /forgetLands\(farmerId, env\.fan\);\s*forgetFarmerPair\(farmerId, env\.fan\);\s*env\.retryPair\(\);/);
  assert.match(rowFillSource, /useOtherFarmer\([^)]*,\s*pairAttempt\)/);

  const id = 'FR-8300000001';
  const fan = '8300000000000001';
  const pair = `${id}|${fan}`;
  const landsFor = `farmer_id:${pair}`;
  let cropCalls = 0;
  let postCalls = 0;
  const crop = async (_s, endpoint, _m, params) => {
    cropCalls += 1;
    return cropWith([]).handler(_s, endpoint, _m, params);
  };
  let registryUp = false;
  const post = async () => {
    postCalls += 1;
    return registryUp ? answer(200, { lands: [LAND] }) : answer(502, { code: 'UNAVAILABLE' });
  };

  // Attempt 0: UNAVAILABLE -> rows leave loading.
  const firstPair = await farmRows.farmerPairCheck(crop, post, id, fan);
  assert.equal(firstPair, null);
  const firstOther = farmRows.otherFarmerValue(pair, { pair, attempt: 0, other: firstPair }, 0);
  assert.equal(firstOther, false);
  const firstLands = await farmRows.farmerLands(post, 'farmer_id', id, undefined, fan);
  assert.equal(farmRows.landsStateOf(true, firstOther, landsFor, { farmer: landsFor, code: firstLands.code }), 'UNAVAILABLE');
  const cropAfterFirst = cropCalls;
  const postAfterFirst = postCalls;

  // Retry (attempt 1): forgets both caches, shows loading while re-running.
  farmRows.forgetLands(id, fan);
  farmRows.forgetFarmerPair(id, fan);
  const retryingOther = farmRows.otherFarmerValue(pair, { pair, attempt: 0, other: firstPair }, 1);
  assert.equal(retryingOther, null);
  assert.equal(farmRows.landsStateOf(true, retryingOther, '', { farmer: '', code: 'idle' }), 'loading');
  assert.equal(farmRows.earlierStateOf(true, retryingOther, '', '', false), 'loading');

  // Attempt 1 settles still UNAVAILABLE -> must leave loading again.
  const secondPair = await farmRows.farmerPairCheck(crop, post, id, fan);
  assert.ok(cropCalls > cropAfterFirst, 'pair check asks Crop again after Try again');
  assert.ok(postCalls > postAfterFirst, 'pair check asks the Farmer Registry again after Try again');
  const secondOther = farmRows.otherFarmerValue(pair, { pair, attempt: 1, other: secondPair }, 1);
  assert.equal(secondOther, false);
  const secondLands = await farmRows.farmerLands(post, 'farmer_id', id, undefined, fan);
  assert.equal(farmRows.landsStateOf(true, secondOther, landsFor, { farmer: landsFor, code: secondLands.code }), 'UNAVAILABLE');

  // Attempt 2: registry recovers -> both asked again and rows reach ready with the pickable land.
  registryUp = true;
  farmRows.forgetLands(id, fan);
  farmRows.forgetFarmerPair(id, fan);
  const cropBeforeThird = cropCalls;
  const postBeforeThird = postCalls;
  const thirdPair = await farmRows.farmerPairCheck(crop, post, id, fan);
  assert.equal(thirdPair, false);
  assert.ok(cropCalls > cropBeforeThird);
  assert.ok(postCalls > postBeforeThird);
  const thirdOther = farmRows.otherFarmerValue(pair, { pair, attempt: 2, other: thirdPair }, 2);
  const thirdLands = await farmRows.farmerLands(post, 'farmer_id', id, undefined, fan);
  assert.equal(farmRows.landsStateOf(true, thirdOther, landsFor, { farmer: landsFor, code: 'ready' }), 'ready');
  assert.deepEqual(thirdLands, { lands: [LAND] });
});

// --- Point 2: Submit asks Crop first with the same handler as the first step --------------------

function runSubmit(id, fan) {
  let submitted = 0;
  const store = { getState: () => ({ widget: { values: { [CROP_SOWN_REGISTER]: { farmer_id: id, fayda_fan_id: fan } } } }) };
  env.toasts = [];
  const submit = useIncidentStop([], undefined, store, () => { submitted += 1; });
  submit();
  return { submitted: () => submitted, toasts: () => env.toasts };
}

async function flush() {
  for (let i = 0; i < 6; i += 1) await new Promise((resolve) => setImmediate(resolve));
}

test('Crop says the pair is right and registry says mismatch: Submit goes through without asking the registry, matching step 1', async () => {
  const id = 'FR-8400000001';
  const fan = '8400000000000001';
  const { handler } = cropWith([{ internal_record_id: 'f1', farmer_id: id, fayda_fan_id: fan }]);
  let registryCalls = 0;
  env.handler = handler;
  env.post = async () => { registryCalls += 1; return answer(409, { code: 'FARMER_MISMATCH' }); };

  const res = runSubmit(id, fan);
  await flush();
  assert.equal(res.submitted(), 1, 'Submit must accept when Crop copy matches');
  assert.equal(res.toasts().length, 0);
  assert.equal(registryCalls, 0, 'Farmer Registry must not be asked when Crop copy matches');

  farmRows.forgetFarmerPair(id, fan);
  const step1 = await farmRows.farmerPairCheck(handler, env.post, id, fan);
  assert.equal(step1, false);
  assert.equal(registryCalls, 0);
});

test('Crop says mismatch: Submit is stopped without asking the registry, matching step 1', async () => {
  const id = 'FR-8400000002';
  const fan = '8400000000000002';
  const { handler } = cropWith([{ internal_record_id: 'f2', farmer_id: id, fayda_fan_id: '8400000000009999' }]);
  let registryCalls = 0;
  env.handler = handler;
  env.post = async () => { registryCalls += 1; return answer(200, { lands: [LAND] }); };

  const res = runSubmit(id, fan);
  await flush();
  assert.equal(res.submitted(), 0, 'Submit must stop when Crop copy mismatches');
  assert.deepEqual(res.toasts(), ['The Farmer ID and the FAN belong to different farmers, so no lands are shown.']);
  assert.equal(registryCalls, 0);

  farmRows.forgetFarmerPair(id, fan);
  const step1 = await farmRows.farmerPairCheck(handler, env.post, id, fan);
  assert.equal(step1, true);
  assert.equal(registryCalls, 0);
});

test('Crop cannot compare: the Farmer Registry decides for both Submit and step 1', async () => {
  const cases = [
    ['registry mismatch', 'FR-8400000003', '8400000000000003', () => answer(409, { code: 'FARMER_MISMATCH' }), 0, true],
    ['registry pickable land', 'FR-8400000004', '8400000000000004', () => answer(200, { lands: [LAND] }), 1, false],
    ['registry unavailable', 'FR-8400000005', '8400000000000005', () => answer(502, { code: 'UNAVAILABLE' }), 1, null],
  ];
  for (const [label, id, fan, reply, expectedSubmitted, expectedStep1] of cases) {
    const { handler, calls } = cropWith([{ internal_record_id: 'fx', farmer_id: id, fayda_fan_id: '' }]);
    let registryCalls = 0;
    env.handler = handler;
    env.post = async () => { registryCalls += 1; return reply(); };

    const res = runSubmit(id, fan);
    await flush();
    assert.ok(calls.length > 0, `${label}: Submit asked Crop first`);
    assert.ok(registryCalls > 0, `${label}: Farmer Registry was asked because Crop could not compare`);
    assert.equal(res.submitted(), expectedSubmitted, `${label}: Submit outcome`);
    assert.equal(res.toasts().length, expectedSubmitted === 0 ? 1 : 0, `${label}: toast`);

    farmRows.forgetFarmerPair(id, fan);
    const step1 = await farmRows.farmerPairCheck(handler, env.post, id, fan);
    assert.equal(step1, expectedStep1, `${label}: step 1 and Submit agree`);
    const step1ForRows = farmRows.otherFarmerValue ? farmRows.otherFarmerValue(`${id}|${fan}`, { pair: `${id}|${fan}`, attempt: 0, other: step1 }, 0) : step1;
    assert.equal(step1ForRows === true, expectedSubmitted === 0, `${label}: mismatch state matches`);
  }
});

test('nobody answers within eight seconds: Submit goes through', async () => {
  const id = 'FR-8400000006';
  const fan = '8400000000000006';
  let cropCalled = 0;
  env.handler = () => { cropCalled += 1; return new Promise(() => {}); };
  env.post = () => new Promise(() => {});

  const incidentStopSource = read('ui/staff-ui/overrides/src/oan/widgets/useIncidentStop.ts');
  assert.match(incidentStopSource, /import \{ dataSourceRequestHandler \} from '@\/shared\/services';/);
  assert.match(incidentStopSource, /farmerPairCheck\(dataSourceRequestHandler,\s*post,\s*farmerId,\s*fan\)/);

  const originalSetTimeout = globalThis.setTimeout;
  const delays = [];
  let fire;
  globalThis.setTimeout = (fn, ms) => {
    delays.push(ms);
    if (ms === 8000) {
      fire = fn;
      return 1;
    }
    return originalSetTimeout(fn, ms);
  };
  try {
    const res = runSubmit(id, fan);
    await flush();
    assert.equal(cropCalled, 1, 'Submit started the Crop check');
    assert.ok(delays.includes(8000), 'Submit waits up to eight seconds');
    assert.equal(res.submitted(), 0, 'does not submit before timeout');
    fire();
    await flush();
    assert.equal(res.submitted(), 1, 'submits once eight seconds pass');
    assert.equal(res.toasts().length, 0);
  } finally {
    globalThis.setTimeout = originalSetTimeout;
  }
});

test('Submit checks the current incident rows after the farmer-pair wait', async () => {
  const id = 'FR-8400000007';
  const fan = '8400000000000007';
  const sql = read('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql');
  const from = sql.indexOf("'{", sql.indexOf("'cropsown_infestation_details_section_01'")) + 1;
  const section = JSON.parse(sql.slice(from, sql.indexOf("\n}',", from) + 2).replaceAll("''", "'"));
  const table = section.panels[0].panels[0].widgets[0];
  let values = { [CROP_SOWN_REGISTER]: { farmer_id: id, fayda_fan_id: fan } };
  let submitted = 0;
  const store = { getState: () => ({ widget: { values } }) };
  const submit = useIncidentStop([{ section_ui_schema: section }], undefined, store, () => { submitted += 1; });
  env.handler = () => new Promise(() => {});
  env.toasts = [];

  const originalSetTimeout = globalThis.setTimeout;
  let fire;
  globalThis.setTimeout = (fn, ms) => ms === 8000 ? (fire = fn, 1) : originalSetTimeout(fn, ms);
  try {
    submit();
    await flush();
    values = {
      ...values,
      [table[SOWING_REGISTER]]: { records: [{ land_id: 'LAND-1', has_pest_disease: true }] },
    };
    fire();
    await flush();
    assert.equal(submitted, 0, 'the latest Sowing rows require an incident');
    assert.deepEqual(env.toasts, ['Missing incident LAND-1']);
  } finally {
    globalThis.setTimeout = originalSetTimeout;
  }
});

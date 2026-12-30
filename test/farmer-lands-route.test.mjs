import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import test, { afterEach, beforeEach } from 'node:test';

// The route imports Next and the platform's _lib, which are fetched only for the image build. These
// stand-ins keep the parts it uses as they are at the pinned commit (ui/staff-ui/deps.json).
const standIns = {
  'next/server': `
    export class NextRequest {}
    export class NextResponse extends Response {
      static json(body, init = {}) {
        return new NextResponse(JSON.stringify(body), { ...init, headers: { 'content-type': 'application/json', ...init.headers } });
      }
    }`,
  '@/app/api/_lib/backend-request': `
    export const createBackendRequest = (payload, origin) => ({
      request_header: { sender_app_mnemonic: 'Registry Staff Portal UI', sender_app_url: origin, request_id: 'r', request_timestamp: 't' },
      request_body: payload,
    });`,
  '@/app/api/_lib/requireAuth': `
    import { NextResponse } from 'next/server';
    export function requireAuth(req) {
      const accessToken = req.cookies.get('X-Access-Token')?.value;
      if (!accessToken) return NextResponse.json({ errors: [] }, { status: req.cookies.get('X-ID-Token') ? 413 : 401 });
      return { accessToken, backendHeaders: { Cookie: 'X-Session-Id=' + req.cookies.get('X-Session-Id')?.value } };
    }`,
};
registerHooks({
  resolve: (specifier, context, next) => (specifier in standIns
    ? { url: `data:text/javascript,${encodeURIComponent(standIns[specifier])}`, shortCircuit: true }
    : next(specifier, context)),
});
const { POST } = await import('../ui/staff-ui/overrides/src/app/api/farmer-registry/lands/route.ts');

const FARMER_REGISTER = 'a1a4d25a-1cd4-4356-abac-985a0b3c6bcd';
const LAND_REGISTER = '493153d5-07ef-4743-8efd-07f4099772b9';
const ADDRESS = 'http://farmer.test';
const SIGNED_IN = { 'X-Access-Token': 'access-secret', 'X-ID-Token': 'id-secret', 'X-CSRF-Token': 'csrf-secret', 'X-Session-Id': 'session-secret' };

const farmer = {
  internal_record_id: 'farmer-1', functional_record_id: 'FR-0000000001', foundational_id: '9000000000000001', record_name: 'Abebe Kebede',
  display_fields: [{ field_name: 'first_name', value: 'Abebe' }],
};
const land = {
  internal_record_id: 'land-1', link_internal_record_id: 'farmer-1', record_status: 'ACTIVE', record_name: 'Abebe Kebede plot', created_by: 'nina.patel',
  land_id: 'DEMO-LAND-0001', area_in_hectare: 1.25, land_size: 5, unit: 'TIMAD', land_ownership_type: 'owner', soil_fertility: 'High',
  current_land_use: 'Rain fed annual crops', land_kebele: 'Bensa 01', other_land_kebele: 'Bensa Gudo', latitude: 6.5, longitude: 38.75, certificate_storage_id: 'certificate-1', documents: [{ url: 'x' }],
  geo_lowest_level_value_id: '160407001001',
  geo_code_hierarchy_json: { hierarchy: [
    { level_mnemonic: 'region', level_value_mnemonic: 'Sidama', level_value_id: 'ET16' },
    { level_mnemonic: 'zone', level_value_mnemonic: 'Sidama Zone', level_value_id: 'ET1604' },
    { level_mnemonic: 'woreda', level_value_mnemonic: 'Dara', level_value_id: 'ET160407' },
    { level_mnemonic: 'kebele', level_value_mnemonic: 'Bensa', level_value_id: '160407001001' },
  ] },
};

const answer = (payload, pages) => Response.json(
  { response_header: { response_status: 'SUCCESS' }, response_body: { response_payload: payload, pagination_response: pages ? { number_of_items: 1, number_of_pages: pages } : null } },
  { headers: { 'set-cookie': 'X-Access-Token=farmer-cookie' } },
);
const refused = (code, message, status = 200) => Response.json(
  { response_header: { response_status: 'ERROR', response_error_code: code, response_error_message: message }, response_body: { response_payload: null } }, { status },
);

let calls;
let logged;
const { fetch: realFetch } = globalThis;
const { error: realError } = console;
const { timeout: realTimeout } = AbortSignal;

// search and lands: the answers page by page, each a list of rows, a Response or a function.
function farmerRegistry({ search = [[farmer]], lands = [[land]] } = {}) {
  globalThis.fetch = async (url, options) => {
    const body = JSON.parse(options.body);
    calls.push({ url, options, body: body.request_body });
    const pages = url.endsWith('/register-data/search_in_a_register') ? search : lands;
    const page = pages[body.request_body.pagination_request.current_page - 1];
    if (typeof page === 'function') return page(options);
    return Array.isArray(page) ? answer(page, pages.length > 1 || pages === search ? pages.length : 0) : page;
  };
}

function request(body = { farmer_id: '0000000001' }, cookies = SIGNED_IN) {
  return {
    headers: new Headers({ host: 'crop.test' }),
    cookies: { get: (name) => (name in cookies ? { name, value: cookies[name] } : undefined) },
    json: async () => (typeof body === 'string' ? JSON.parse(body) : body),
  };
}
async function ask(...args) {
  const response = await POST(request(...args));
  const raw = await response.text();
  assert.doesNotMatch(raw + logged.join(' '), /secret|Abebe|9000000000000001/, 'no token and nothing personal is answered or logged');
  assert.equal(response.headers.get('set-cookie'), null);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  return { status: response.status, body: JSON.parse(raw) };
}

beforeEach(() => {
  calls = [];
  logged = [];
  // Node's own warnings go through console.error too.
  console.error = (...parts) => String(parts[0]).startsWith('(node:') || logged.push(parts.join(' '));
  process.env.FARMER_STAFF_API_URL = ADDRESS;
});
afterEach(() => {
  globalThis.fetch = realFetch;
  console.error = realError;
  AbortSignal.timeout = realTimeout;
  delete process.env.FARMER_STAFF_API_URL;
});

test('a land comes with the land fields only, its places as codes', async () => {
  farmerRegistry();
  assert.deepEqual(await ask(), { status: 200, body: { lands: [{
    record_id: 'land-1', land_id: 'DEMO-LAND-0001', land_area: 1.25, ownership_type: 'owner', soil_fertility_type: 'High',
    region: 'ET16', zone: 'ET1604', woreda: 'ET160407', kebele: '160407001001', other_kebele: 'Bensa Gudo', latitude: 6.5, longitude: 38.75,
    land_use: 'Rain fed annual crops',
  }] } });
});

test('the farmer is searched in the Farmer register, then the lands of that record are read', async () => {
  farmerRegistry();
  await ask();
  assert.deepEqual(calls.map((c) => c.url), [`${ADDRESS}/register-data/search_in_a_register`, `${ADDRESS}/register-data/get_section_records`]);
  assert.equal(calls[0].body.pagination_request.search_text, 'FR-0000000001');
  assert.deepEqual(calls[0].body.request_payload, { register_id: FARMER_REGISTER });
  assert.deepEqual(calls[1].body.request_payload, { subject_register_id: FARMER_REGISTER, subject_record_id: 'farmer-1', section_register_id: LAND_REGISTER });
});

test('a matching Farmer ID and FAN returns lands and neither answer nor log contains the FAN', async () => {
  farmerRegistry();
  const result = await ask({ farmer_id: '0000000001', fan: '9000000000000001' });
  assert.equal(result.status, 200);
  assert.equal(calls.length, 2);
  assert.equal(calls[0].body.pagination_request.search_text, 'FR-0000000001');
  assert.doesNotMatch(JSON.stringify(result) + logged.join(' '), /9000000000000001/);
});

test('a different FAN returns only FARMER_MISMATCH and does not read lands', async () => {
  farmerRegistry();
  assert.deepEqual(await ask({ farmer_id: '0000000001', fan: '9000000000000002' }), { status: 409, body: { code: 'FARMER_MISMATCH' } });
  assert.equal(calls.length, 1);
  assert.doesNotMatch(JSON.stringify(logged), /9000000000000002/);
});

test('when the ID row has no FAN, a unique different FAN owner mismatches; no owner leaves ID lookup unchanged', async () => {
  const withoutFan = { ...farmer };
  delete withoutFan.foundational_id;
  farmerRegistry({ search: [[withoutFan], [{ ...farmer, functional_record_id: 'FR-0000000002', internal_record_id: 'farmer-2', foundational_id: '9000000000000002' }]] });
  assert.deepEqual(await ask({ farmer_id: '0000000001', fan: '9000000000000002' }), { status: 409, body: { code: 'FARMER_MISMATCH' } });
  assert.equal(calls.length, 4, 'the ID and FAN searches page through results; no lands');

  calls = [];
  farmerRegistry({ search: [[withoutFan], []] });
  assert.equal((await ask({ farmer_id: '0000000001', fan: '9000000000000003' })).status, 200);
  assert.equal(calls.length, 5, 'the ID and FAN searches page through results, then lands are read for the ID farmer');
});

test('an unreachable registry with both numbers is UNAVAILABLE and the request is not logged', async () => {
  farmerRegistry({ search: [() => { throw new TypeError('fetch failed'); }] });
  assert.deepEqual(await ask({ farmer_id: '0000000001', fan: '9000000000000004' }), { status: 502, body: { code: 'UNAVAILABLE' } });
  assert.doesNotMatch(logged.join(' '), /0000000001|9000000000000004/);
});

test("the user's sign-in is sent without this portal's session, and follows no redirect", async () => {
  farmerRegistry();
  await ask();
  for (const { options } of calls) {
    assert.deepEqual(options.headers, {
      'Content-Type': 'application/json', accept: 'application/json', Authorization: 'Bearer access-secret',
      Cookie: 'X-ID-Token=id-secret; X-CSRF-Token=csrf-secret', 'X-CSRF-Token': 'csrf-secret',
    });
    assert.equal(options.redirect, 'error');
  }
});

test('a land with nothing filled in gives nulls, and its kebele text when it has no code', async () => {
  farmerRegistry({ lands: [[
    { internal_record_id: 'land-2', record_status: 'ACTIVE', land_id: ' ', land_kebele: 'Bensa 01', area_in_hectare: 0, geo_code_hierarchy_json: null },
    { ...land, internal_record_id: 'land-3', geo_code_hierarchy_json: JSON.stringify({ hierarchy: land.geo_code_hierarchy_json.hierarchy.slice(0, 3) }) },
    { ...land, internal_record_id: 'land-4', geo_code_hierarchy_json: 'not JSON' },
  ]] });
  const { body: { lands } } = await ask();
  assert.deepEqual(lands[0], {
    record_id: 'land-2', land_id: null, land_area: 0, ownership_type: null, soil_fertility_type: null, region: null, zone: null, woreda: null,
    kebele: 'Bensa 01', other_kebele: null, latitude: null, longitude: null, land_use: null,
  });
  assert.deepEqual([lands[1].woreda, lands[1].kebele], ['ET160407', 'Bensa 01']);
  assert.deepEqual([lands[2].woreda, lands[2].kebele], [null, 'Bensa 01']);
});

test('only active lands are given; a farmer without one gets an empty list', async () => {
  const others = ['INACTIVE', 'ARCHIVED', null].map((record_status) => ({ ...land, record_status }));
  farmerRegistry({ lands: [[...others, land]] });
  assert.equal((await ask()).body.lands.length, 1);
  farmerRegistry({ lands: [others] });
  assert.deepEqual(await ask(), { status: 200, body: { lands: [] } });
  farmerRegistry({ lands: [[]] });
  assert.deepEqual(await ask(), { status: 200, body: { lands: [] } });
});

test('the Farmer ID must be 10 digits, with or without FR-', async () => {
  farmerRegistry();
  for (const farmer_id of ['', '000000001', '00000000011', '000000000a', '٠٠٠٠٠٠٠٠٠١', 'HH-0000000001', '%', 1000000001, null, ['0000000001']]) {
    assert.deepEqual(await ask({ farmer_id }), { status: 400, body: { code: 'BAD_FARMER_ID' } }, String(farmer_id));
  }
  for (const body of ['not JSON', null, {}]) assert.equal((await ask(body)).status, 400);
  assert.equal(calls.length, 0);
  assert.equal((await ask({ farmer_id: ' fr-0000000001 ' })).status, 200);
});

test('a farmer ID that only resembles the asked one is not that farmer, nor are two records with it', async () => {
  const near = [{ ...farmer, functional_record_id: 'FR-00000000012' }, { ...farmer, functional_record_id: 'XFR-0000000001' }, { ...farmer, functional_record_id: null }];
  for (const found of [[], near, [farmer, { ...farmer, internal_record_id: 'farmer-2' }]]) {
    calls = [];
    farmerRegistry({ search: [found] });
    assert.deepEqual(await ask(), { status: 404, body: { code: 'FARMER_NOT_FOUND' } });
    assert.equal(calls.length, 1, 'no lands are read');
  }
});

test('a FAN finds one farmer and returns only today\'s land fields', async () => {
  const found = { ...farmer, foundational_id: '9000000000000011' };
  farmerRegistry({ search: [[found]] });
  assert.deepEqual(await ask({ fan: '9000000000000011' }), { status: 200, body: { lands: [{
    record_id: 'land-1', land_id: 'DEMO-LAND-0001', land_area: 1.25, ownership_type: 'owner', soil_fertility_type: 'High',
    region: 'ET16', zone: 'ET1604', woreda: 'ET160407', kebele: '160407001001', other_kebele: 'Bensa Gudo', latitude: 6.5, longitude: 38.75,
    land_use: 'Rain fed annual crops',
  }] } });
  assert.equal(calls[0].body.pagination_request.search_text, '9000000000000011');
  assert.equal(calls[1].body.request_payload.subject_record_id, 'farmer-1');
});

test('a partial FAN hit is not accepted, stored FAN whitespace is ignored, and missing FAN fields are unavailable', async () => {
  farmerRegistry({ search: [[{ ...farmer, foundational_id: '1900000000000011' }]] });
  assert.deepEqual(await ask({ fan: '9000000000000011' }), { status: 404, body: { code: 'FARMER_NOT_FOUND' } });
  farmerRegistry({ search: [[{ ...farmer, foundational_id: '9000 0000 0000 0011' }]] });
  assert.equal((await ask({ fan: '9000000000000011' })).status, 200);
  const withoutFoundationalId = { ...farmer };
  delete withoutFoundationalId.foundational_id;
  farmerRegistry({ search: [[withoutFoundationalId]] });
  assert.deepEqual(await ask({ fan: '9000000000000011' }), { status: 502, body: { code: 'UNAVAILABLE' } });
});

test('unknown and duplicate FANs are not resolved to a farmer', async () => {
  farmerRegistry({ search: [[]] });
  assert.deepEqual(await ask({ fan: '9000000000000012' }), { status: 404, body: { code: 'FARMER_NOT_FOUND' } });
  farmerRegistry({ search: [[farmer, { ...farmer, internal_record_id: 'farmer-2' }]] });
  assert.deepEqual(await ask({ fan: '9000000000000001' }), { status: 404, body: { code: 'FARMER_NOT_FOUND' } });
});

test('a bad Farmer ID with a good FAN and a FAN of the wrong length are refused', async () => {
  farmerRegistry();
  assert.deepEqual(await ask({ farmer_id: 'bad', fan: '9000000000000001' }), { status: 400, body: { code: 'BAD_FARMER_ID' } });
  assert.deepEqual(await ask({ fan: '900000000000001' }), { status: 400, body: { code: 'BAD_FARMER_ID' } });
  assert.equal(calls.length, 0);
});

test('FAN lookups preserve sign-in, access, timeout, and private logging behavior', async () => {
  for (const [reply, status, code] of [
    [refused('G2P-AUT-401', 'Unauthorized', 401), 401, 'SIGN_IN'],
    [refused('G2P-AUT-403', 'Forbidden. Insufficient resource_access roles.', 403), 403, 'NO_ACCESS'],
  ]) {
    farmerRegistry({ search: [reply] });
    assert.deepEqual(await ask({ fan: '9000000000000013' }), { status, body: { code } });
  }
  AbortSignal.timeout = () => AbortSignal.abort(new DOMException('signal timed out', 'TimeoutError'));
  farmerRegistry({ search: [({ signal }) => new Promise((_, reject) => {
    if (signal.aborted) reject(signal.reason);
    else signal.addEventListener('abort', () => reject(signal.reason));
  })] });
  assert.deepEqual(await ask({ fan: '9000000000000013' }), { status: 502, body: { code: 'UNAVAILABLE' } });
  farmerRegistry({ search: [refused('SYS-ERR-001', '9000000000000013')] });
  assert.deepEqual(await ask({ fan: '9000000000000013' }), { status: 502, body: { code: 'UNAVAILABLE' } });
  assert.doesNotMatch(logged.join(' '), /9000000000000013/);
});

test('every page of farmers and lands is read; more pages than the cap is no answer', async () => {
  const other = { ...farmer, internal_record_id: 'farmer-9', functional_record_id: 'FR-0000000009' };
  farmerRegistry({ search: [[other], [farmer]], lands: [[land], [{ ...land, internal_record_id: 'land-2' }], [{ ...land, internal_record_id: 'land-3' }]] });
  assert.deepEqual((await ask()).body.lands.map((l) => l.record_id), ['land-1', 'land-2', 'land-3']);
  assert.equal(calls.length, 5);

  calls = [];
  farmerRegistry({ lands: Array.from({ length: 21 }, () => [land]) });
  assert.deepEqual(await ask(), { status: 502, body: { code: 'UNAVAILABLE' } });
  assert.equal(calls.length, 21, 'one search and 20 pages of lands');
});

test('no sign-in, or one the Farmer Registry no longer takes, asks to sign in', async () => {
  farmerRegistry();
  for (const missing of ['X-Access-Token', 'X-CSRF-Token']) {
    const { [missing]: _, ...cookies } = SIGNED_IN;
    assert.deepEqual(await ask(undefined, cookies), { status: 401, body: { code: 'SIGN_IN' } }, missing);
  }
  assert.equal(calls.length, 0);
  for (const reply of [refused('G2P-AUT-401', 'Unauthorized', 401), new Response('', { status: 401 }), refused('G2P-AUT-401', 'Unauthorized')]) {
    farmerRegistry({ search: [reply] });
    assert.deepEqual(await ask(), { status: 401, body: { code: 'SIGN_IN' } });
  }
});

test('only a missing role or a hidden record is NO_ACCESS, not a refused CSRF token or a failed role look-up', async () => {
  const cases = [
    [refused('G2P-AUT-403', 'Forbidden. Insufficient resource_access roles.', 403), 403, 'NO_ACCESS'],
    [refused('REG-ERR-012', 'RECORD_ACCESS_DENIED'), 403, 'NO_ACCESS'],
    [refused('G2P-AUT-403', 'Forbidden. CSRF token missing or invalid.', 403), 502, 'UNAVAILABLE'],
    [refused('G2P-AUT-403', 'Forbidden. Unable to fetch user permissions.', 403), 502, 'UNAVAILABLE'],
    [refused('G2P-AUT-403', 'Forbidden. keycloak_client_id is not configured.', 403), 502, 'UNAVAILABLE'],
    [new Response('RBAC: access denied', { status: 403 }), 502, 'UNAVAILABLE'],
  ];
  for (const [reply, status, code] of cases) {
    farmerRegistry({ lands: [reply] });
    assert.deepEqual(await ask(), { status, body: { code } });
  }
});

test('an error in the answer, an unusable answer, no address and no connection are UNAVAILABLE', async () => {
  const replies = [
    refused('SYS-ERR-001', 'about Abebe'), refused('REG-ERR-002', 'Record farmer-1 not found'), refused('', '', 500), new Response('<html>', { status: 200 }),
    Response.json({}), answer(null), answer({ records: [] }), () => { throw new TypeError('fetch failed access-secret'); },
  ];
  for (const reply of replies) {
    farmerRegistry({ lands: [reply] });
    assert.deepEqual(await ask(), { status: 502, body: { code: 'UNAVAILABLE' } });
  }
  assert.equal(logged.length, replies.length);

  calls = [];
  for (const unset of ['', ' ', undefined]) {
    if (unset === undefined) delete process.env.FARMER_STAFF_API_URL;
    else process.env.FARMER_STAFF_API_URL = unset;
    assert.deepEqual(await ask(), { status: 502, body: { code: 'UNAVAILABLE' } });
  }
  assert.equal(calls.length, 0);
});

test('one time limit covers all calls, so the form never hangs', async () => {
  const limits = [];
  AbortSignal.timeout = (ms) => {
    limits.push(ms);
    return realTimeout(20);
  };
  const hang = ({ signal }) => new Promise((_, reject) => { signal.addEventListener('abort', () => reject(signal.reason)); });
  // Headers in time, but a body that never ends.
  const stall = ({ signal }) => new Response(new ReadableStream({ start: (c) => signal.addEventListener('abort', () => c.error(signal.reason)) }));
  for (const lands of [[hang], [stall]]) {
    farmerRegistry({ lands });
    // AbortSignal.timeout does not keep Node alive by itself.
    const alive = setTimeout(() => {}, 5000);
    assert.deepEqual(await ask(), { status: 502, body: { code: 'UNAVAILABLE' } });
    clearTimeout(alive);
  }
  assert.deepEqual(limits, [15000, 15000]);
  assert.equal(logged.filter((line) => line.includes('TimeoutError')).length, 2);
});

test('the chart gives the portal the address of the Farmer Registry', () => {
  const values = readFileSync(new URL('../helm/openg2p-cropsown-registry/values.yaml', import.meta.url), 'utf8');
  assert.match(values, /^ {6}FARMER_STAFF_API_URL: http:\/\/farmer-registry-staff-portal-api\.farmer\.svc\.cluster\.local$/m);
});

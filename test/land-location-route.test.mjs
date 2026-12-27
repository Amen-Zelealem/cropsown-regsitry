import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import test, { afterEach, beforeEach } from 'node:test';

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
      if (!accessToken) return NextResponse.json({ errors: [] }, { status: 401 });
      return { accessToken, backendHeaders: { Cookie: 'X-Session-Id=' + req.cookies.get('X-Session-Id')?.value } };
    }`,
};
registerHooks({
  resolve: (specifier, context, next) => {
    if (specifier in standIns) {
      return { url: `data:text/javascript,${encodeURIComponent(standIns[specifier])}`, shortCircuit: true };
    }
    return next(specifier === './geoChain' ? `${specifier}.ts` : specifier, context);
  },
});

const { POST } = await import('../ui/staff-ui/overrides/src/app/api/farmer-registry/lands/route.ts');
const { landLocation } = await import('../ui/staff-ui/overrides/src/oan/widgets/landLocation.ts');

const ADDRESS = 'http://farmer.test';
const SIGNED_IN = { 'X-Access-Token': 'access', 'X-ID-Token': 'id', 'X-CSRF-Token': 'csrf', 'X-Session-Id': 'sess' };
const farmer = { internal_record_id: 'farmer-1', functional_record_id: 'FR-0000000001' };

const VALUES = [
  { level_value_id: 'ET', level_id: 'l0', level_value_mnemonic: 'Ethiopia', parent_level_value_id: null },
  { level_value_id: 'ET01', level_id: 'l1', level_value_mnemonic: 'Tigray', parent_level_value_id: 'ET' },
  { level_value_id: 'ET0101', level_id: 'l2', level_value_mnemonic: 'Semen Mirab', parent_level_value_id: 'ET01' },
  { level_value_id: 'ET010104', level_id: 'l3', level_value_mnemonic: 'Tahtay Qoraro', parent_level_value_id: 'ET0101' },
  { level_value_id: '01010496_pula_new', level_id: 'l4', level_value_mnemonic: 'Wuhdet', parent_level_value_id: 'ET010104' },
  { level_value_id: 'ET04', level_id: 'l1', level_value_mnemonic: 'Oromiya', parent_level_value_id: 'ET' },
  { level_value_id: 'ET0417', level_id: 'l2', level_value_mnemonic: 'Mirab Arsi', parent_level_value_id: 'ET04' },
  { level_value_id: 'ET041703', level_id: 'l3', level_value_mnemonic: 'Arsi Negele', parent_level_value_id: 'ET0417' },
  { level_value_id: '41703888011', level_id: 'l4', level_value_mnemonic: 'Gorbi Arba', parent_level_value_id: 'ET041703' },
  { level_value_id: 'ET16', level_id: 'l1', level_value_mnemonic: 'Sidama', parent_level_value_id: 'ET' },
  { level_value_id: 'ET1604', level_id: 'l2', level_value_mnemonic: 'Sidama Zone', parent_level_value_id: 'ET16' },
  { level_value_id: 'ET160407', level_id: 'l3', level_value_mnemonic: 'Dara', parent_level_value_id: 'ET1604' },
  { level_value_id: '160407001001', level_id: 'l4', level_value_mnemonic: 'Bensa 01', parent_level_value_id: 'ET160407' },
  { level_value_id: '99900000001', level_id: 'l4', level_value_mnemonic: 'Selam', parent_level_value_id: 'ET010104' },
  { level_value_id: '99900000002', level_id: 'l4', level_value_mnemonic: 'Selam', parent_level_value_id: 'ET041703' },
  { level_value_id: '140101101001', level_id: 'l4', level_value_mnemonic: '1', parent_level_value_id: 'ET010104' },
  { level_value_id: '140201102001', level_id: 'l4', level_value_mnemonic: '1', parent_level_value_id: 'ET041703' },
];

const mkLevels = (names) => [
  { level_id: 'l0', level_mnemonic: names[0], parent_level_id: null },
  { level_id: 'l1', level_mnemonic: names[1], parent_level_id: 'l0' },
  { level_id: 'l2', level_mnemonic: names[2], parent_level_id: 'l1' },
  { level_id: 'l3', level_mnemonic: names[3], parent_level_id: 'l2' },
  { level_id: 'l4', level_mnemonic: names[4], parent_level_id: 'l3' },
];

const mkMasterData = (levels) => async (url, body) => {
  if (url.endsWith('get-all-g2p-geo-levels')) {
    return { status: 200, json: async () => levels };
  }
  const rows = VALUES.filter((v) => v.level_id === body.level_id
    && (body.parent_level_value_id ? v.parent_level_value_id === body.parent_level_value_id : true));
  return { status: 200, json: async () => rows };
};

const { fetch: realFetch } = globalThis;
beforeEach(() => { process.env.FARMER_STAFF_API_URL = ADDRESS; });
afterEach(() => {
  globalThis.fetch = realFetch;
  delete process.env.FARMER_STAFF_API_URL;
});

async function throughRoute(serverLandRow) {
  globalThis.fetch = async (url) => Response.json({
    response_header: { response_status: 'SUCCESS' },
    response_body: {
      response_payload: url.endsWith('/search_in_a_register') ? [farmer] : [{ ...serverLandRow, record_status: 'ACTIVE' }],
      pagination_response: null,
    },
  });
  const req = {
    headers: new Headers({ host: 'crop.test' }),
    cookies: { get: (name) => (name in SIGNED_IN ? { name, value: SIGNED_IN[name] } : undefined) },
    json: async () => ({ farmer_id: '0000000001' }),
  };
  const res = await POST(req);
  assert.equal(res.status, 200);
  const { lands } = await res.json();
  return lands;
}

const wuhdetHierarchy = [
  { level_mnemonic: 'country', level_value_id: 'ET', level_value_mnemonic: 'Ethiopia' },
  { level_mnemonic: 'region', level_value_id: 'ET01', level_value_mnemonic: 'Tigray' },
  { level_mnemonic: 'zone', level_value_id: 'ET0101', level_value_mnemonic: 'Semen Mirab' },
  { level_mnemonic: 'woreda', level_value_id: 'ET010104', level_value_mnemonic: 'Tahtay Qoraro' },
  { level_mnemonic: 'kebele', level_value_id: '01010496_pula_new', level_value_mnemonic: 'Wuhdet' },
];
const sidamaWoredaHierarchy = [
  { level_mnemonic: 'country', level_value_id: 'ET', level_value_mnemonic: 'Ethiopia' },
  { level_mnemonic: 'region', level_value_id: 'ET16', level_value_mnemonic: 'Sidama' },
  { level_mnemonic: 'zone', level_value_id: 'ET1604', level_value_mnemonic: 'Sidama Zone' },
  { level_mnemonic: 'woreda', level_value_id: 'ET160407', level_value_mnemonic: 'Dara' },
];
const chainIds = (place) => place.geo_code_hierarchy_json?.hierarchy.map((e) => e.level_value_id) ?? null;

test('whole way (a): hierarchy down to kebele code resolves full chain', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-a', land_id: 'L-A', latitude: 14.1, longitude: 38.2,
    geo_lowest_level_value_id: '01010496_pula_new',
    geo_code_hierarchy_json: { hierarchy: wuhdetHierarchy },
  });
  const place = await landLocation(lands, undefined, mkMasterData(mkLevels(['country', 'region', 'zone', 'woreda', 'kebele'])));
  assert.deepEqual(chainIds(place), ['ET', 'ET01', 'ET0101', 'ET010104', '01010496_pula_new']);
  assert.equal(place.geo_lowest_level_value_id, '01010496_pula_new');
  assert.equal(place.kebele_name, null);
  assert.deepEqual([place.latitude, place.longitude], ['14.1', '38.2']);
});

test('whole way (b): hierarchy down to woreda + unique land_kebele Bensa 01 resolves full chain', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-b', land_id: 'L-B', land_kebele: 'Bensa 01',
    geo_code_hierarchy_json: { hierarchy: sidamaWoredaHierarchy },
  });
  const place = await landLocation(lands, undefined, mkMasterData(mkLevels(['country', 'region', 'zone', 'woreda', 'kebele'])));
  assert.deepEqual(chainIds(place), ['ET', 'ET16', 'ET1604', 'ET160407', '160407001001']);
  assert.equal(place.geo_lowest_level_value_id, '160407001001');
  assert.equal(place.kebele_name, null);
});

test('whole way (c): hierarchy down to woreda + unknown land_kebele keeps woreda chain and kebele_name', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-c', land_id: 'L-C', land_kebele: 'No Such Kebele',
    geo_code_hierarchy_json: { hierarchy: sidamaWoredaHierarchy },
  });
  const place = await landLocation(lands, undefined, mkMasterData(mkLevels(['country', 'region', 'zone', 'woreda', 'kebele'])));
  assert.deepEqual(chainIds(place), ['ET', 'ET16', 'ET1604', 'ET160407']);
  assert.equal(place.geo_lowest_level_value_id, 'ET160407');
  assert.equal(place.kebele, null);
  assert.equal(place.kebele_name, 'No Such Kebele');
});

test('whole way (d): no hierarchy + land_kebele Gorbi Arba resolves full chain across country', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-d', land_id: 'L-D', land_kebele: 'Gorbi Arba',
    geo_code_hierarchy_json: null,
  });
  const place = await landLocation(lands, undefined, mkMasterData(mkLevels(['country', 'region', 'zone', 'woreda', 'kebele'])));
  assert.deepEqual(chainIds(place), ['ET', 'ET04', 'ET0417', 'ET041703', '41703888011']);
  assert.equal(place.geo_lowest_level_value_id, '41703888011');
  assert.equal(place.kebele_name, null);
});

test('whole way (e): no hierarchy + land_kebele known twice sends no chain and keeps kebele_name', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-e', land_id: 'L-E', land_kebele: 'Selam',
    geo_code_hierarchy_json: null,
  });
  const place = await landLocation(lands, undefined, mkMasterData(mkLevels(['country', 'region', 'zone', 'woreda', 'kebele'])));
  assert.equal(place.geo_code_hierarchy_json, null);
  assert.equal(place.geo_lowest_level_value_id, null);
  assert.equal(place.kebele, null);
  assert.equal(place.kebele_name, 'Selam');
});

test('whole way (f): no hierarchy + unknown land_kebele sends no chain and keeps kebele_name', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-f', land_id: 'L-F', land_kebele: 'Nowhere Kebele',
    geo_code_hierarchy_json: null,
  });
  const place = await landLocation(lands, undefined, mkMasterData(mkLevels(['country', 'region', 'zone', 'woreda', 'kebele'])));
  assert.equal(place.geo_code_hierarchy_json, null);
  assert.equal(place.geo_lowest_level_value_id, null);
  assert.equal(place.kebele, null);
  assert.equal(place.kebele_name, 'Nowhere Kebele');
});

test('whole way (g): no hierarchy + single digit kebele never guesses when repeated', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-g', land_id: 'L-G', land_kebele: '1',
    geo_code_hierarchy_json: null,
  });
  const place = await landLocation(lands, undefined, mkMasterData(mkLevels(['country', 'region', 'zone', 'woreda', 'kebele'])));
  assert.equal(place.geo_code_hierarchy_json, null);
  assert.equal(place.kebele, null);
  assert.equal(place.kebele_name, '1');
});

test('whole way (h): letter case, extra blanks, and lower/upper/mixed level mnemonics all match', async () => {
  const lands = await throughRoute({
    internal_record_id: 'l-h', land_id: 'L-H', land_kebele: '  gOrBi   aRbA  ',
    geo_code_hierarchy_json: null,
  });
  for (const names of [
    ['country', 'region', 'zone', 'woreda', 'kebele'],
    ['COUNTRY', 'REGION', 'ZONE', 'WOREDA', 'KEBELE'],
    ['Country', 'Region', 'Zone', 'Woreda', 'Kebele'],
  ]) {
    const place = await landLocation(lands, undefined, mkMasterData(mkLevels(names)));
    assert.deepEqual(chainIds(place), ['ET', 'ET04', 'ET0417', 'ET041703', '41703888011']);
    assert.equal(place.kebele_name, null);
  }
});

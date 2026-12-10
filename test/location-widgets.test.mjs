import assert from 'node:assert/strict';
import test from 'node:test';
import { boundaryUnits, featureUnits, loadBoundaries, unitAt } from '../ui/staff-ui/overrides/src/oan/widgets/boundaries.ts';

const square = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]];
const hole = [[3, 3], [7, 3], [7, 7], [3, 7], [3, 3]];

test('points in a hole and outside the country do not acquire a geographic unit', () => {
  const units = featureUnits({type:'FeatureCollection',features:[
    {properties:{pcode:'A'},geometry:{type:'Polygon',coordinates:[square,hole]}},
  ]});
  assert.equal(unitAt(units, 2, 2)?.properties.pcode, 'A');
  assert.equal(unitAt(units, 5, 5), null);
  assert.equal(unitAt(units, 20, 20), null);
});

test('multipolygon islands retain the source administrative identity', () => {
  const units = featureUnits({type:'FeatureCollection',features:[
    {properties:{pcode:'islands'},geometry:{type:'MultiPolygon',coordinates:[[square],[square.map(([x,y])=>[x+20,y])]]}},
  ]});
  assert.equal(unitAt(units, 2, 22)?.properties.pcode, 'islands');
  assert.equal(unitAt(units, 2, 15), null);
});

test('quantized TopoJSON with reversed arcs decodes geographic coordinates', () => {
  const units = boundaryUnits({type:'Topology',transform:{scale:[1,1],translate:[30,5]},
    arcs:[[[0,0],[10,0],[0,10],[-10,0],[0,-10]]],
    objects:{woreda:{geometries:[{type:'Polygon',arcs:[[-1]],properties:{pcode:'topology'}}]}}});
  assert.equal(unitAt(units, 7, 32)?.properties.pcode, 'topology');
  assert.equal(unitAt(units, 2, 2), null);
});

test('authenticated boundary reads are shared and a failed read can recover', async () => {
  const original = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async (url, options) => {
    calls++;
    assert.equal(options.credentials, 'include');
    return calls === 1 ? {ok:false,status:503} : {ok:true,json:async()=>({type:'FeatureCollection',features:[]})};
  };
  try {
    await assert.rejects(loadBoundaries('/verification-boundary'), /503/);
    const one = loadBoundaries('/verification-boundary');
    const two = loadBoundaries('/verification-boundary');
    assert.equal(one, two);
    assert.deepEqual(await one, []);
    assert.equal(calls, 2);
  } finally { globalThis.fetch = original; }
});

// openg2p-data #97: Gen1 codes do not nest (woreda 100802 is in zone ET0724, zone 705 in
// region ET08), and only some units have polygons.
const square4 = (x, y) => [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]];
const gen1Files = {
  '/b?level=region': [{pcode:'ET07',parent_pcode:'ET',at:[37,7]},{pcode:'ET08',parent_pcode:'ET',at:[36,5]}],
  '/b?level=zone': [{pcode:'ET0724',parent_pcode:'ET07',at:[37,7]}],
  '/b?level=woreda': [{pcode:'100802',parent_pcode:'ET0724',at:[37,7]},{pcode:'70501',parent_pcode:'705',at:[36,5]}],
};
const gen1Load = async (url) => {
  const rows = gen1Files[url];
  if (!rows) throw new Error(`404 ${url}`);
  return featureUnits({type:'FeatureCollection',features:rows.map(({at,...properties}) =>
    ({properties,geometry:{type:'Polygon',coordinates:[square4(...at)]}}))});
};

test('another level is the same boundary URL with its level set', async () => {
  const { boundaryUrl, levelOf } = await import('../ui/staff-ui/overrides/src/oan/widgets/boundaries.ts');
  assert.equal(boundaryUrl('/api/master-data/geo-boundary?level=woreda', 'zone'), '/api/master-data/geo-boundary?level=zone');
  assert.equal(levelOf('/api/master-data/geo-boundary?level=woreda'), 'woreda');
  // A URL without a level serves only itself.
  assert.equal(boundaryUrl('/woredas.json', 'zone'), null);
  assert.equal(levelOf('/woredas.json'), '');
});

test('Gen1: a pin on an undrawn woreda finds its zone, else its region', async () => {
  const { unitUnderPin } = await import('../ui/staff-ui/overrides/src/oan/widgets/boundaries.ts');
  const files = {...gen1Files, '/b?level=woreda': [], '/b?level=zone': [{pcode:'ET0724',parent_pcode:'ET07',at:[37,7]}]};
  const load = async (url) => featureUnits({type:'FeatureCollection',features:(files[url] ?? []).map(({at,...properties}) =>
    ({properties,geometry:{type:'Polygon',coordinates:[square4(...at)]}}))});
  assert.equal((await unitUnderPin('/b?level=woreda', ['zone','region'], 7.5, 37.5, load))?.properties.pcode, 'ET0724');
  assert.equal((await unitUnderPin('/b?level=woreda', ['zone','region'], 5.5, 36.5, load))?.properties.pcode, 'ET08');
  assert.equal(await unitUnderPin('/b?level=woreda', ['zone','region'], 20, 20, load), null);
});

const LEVELS = [
  {level_id:'l0',level_mnemonic:'country',parent_level_id:null},
  {level_id:'l1',level_mnemonic:'region',parent_level_id:'l0'},
  {level_id:'l2',level_mnemonic:'zone',parent_level_id:'l1'},
  {level_id:'l3',level_mnemonic:'woreda',parent_level_id:'l2'},
  {level_id:'l4',level_mnemonic:'kebele',parent_level_id:'l3'},
];
const masterData = (tree) => {
  const calls = [];
  const valuesOf = async (levelId, parent) => {
    calls.push(`${levelId}:${parent}`);
    return (tree[parent] ?? []).map(([id, name]) => ({level_value_id:id, level_value_mnemonic:name}));
  };
  return { valuesOf, calls };
};

test('Gen1: the pin\'s chain is read from Master Data by id, with the polygon\'s parent as the hint', async () => {
  const { masterDataChain, levelsAbove } = await import('../ui/staff-ui/overrides/src/oan/widgets/geoChain.ts');
  const tree = {'':[['ET','Ethiopia']], ET:[['ET07','Central Ethiopia'],['ET08','South Ethiopia']],
    ET07:[['ET0724','Gurage']], ET08:[['705','Ari']], ET0724:[['100802','Fofa']], '705':[['70501','Bako Gazer']]};
  const { valuesOf, calls } = masterData(tree);
  const ids = (chain) => chain.map((entry) => entry.level_value_id);
  assert.deepEqual(ids(await masterDataChain(LEVELS, valuesOf, '100802', ['ET0724'])), ['ET', 'ET07', 'ET0724', '100802']);
  assert.deepEqual(ids(await masterDataChain(LEVELS, valuesOf, '70501', ['705'])), ['ET', 'ET08', '705', '70501']);
  const chain = await masterDataChain(LEVELS, valuesOf, '100802', ['ET0724']);
  assert.deepEqual(chain[3], {level_id:'l3', level:'woreda', level_mnemonic:'woreda', level_value_id:'100802', level_value_mnemonic:'Fofa'});
  // A unit Master Data does not hold, or one with no hint to find it by: nothing, not a guess.
  assert.deepEqual(await masterDataChain(LEVELS, valuesOf, '999999', ['ET0724']), []);
  assert.deepEqual(await masterDataChain(LEVELS, valuesOf, '100802', []), []);
  // A pin on a zone or region polygon (an undrawn woreda) gives that level's chain.
  assert.deepEqual(ids(await masterDataChain(LEVELS, valuesOf, 'ET0724', ['ET07'])), ['ET', 'ET07', 'ET0724']);
  assert.deepEqual(ids(await masterDataChain(LEVELS, valuesOf, 'ET08', ['ET'])), ['ET', 'ET08']);
  assert.ok(calls.length > 0);
  assert.deepEqual(levelsAbove(LEVELS, 'woreda'), ['zone', 'region']);
  assert.deepEqual(levelsAbove(LEVELS, 'region'), []);
});

test('an older pack whose codes nest still finds the chain without a hint', async () => {
  const { masterDataChain } = await import('../ui/staff-ui/overrides/src/oan/widgets/geoChain.ts');
  const { valuesOf } = masterData({'':[['ET','Ethiopia']], ET:[['ET03','Amhara'],['ET04','Oromia']],
    ET04:[['ET0408','Arsi']], ET0408:[['ET040801','Amigna']]});
  assert.deepEqual((await masterDataChain(LEVELS, valuesOf, 'ET040801', [])).map((e) => e.level_value_id),
    ['ET', 'ET04', 'ET0408', 'ET040801']);
});

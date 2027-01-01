// Infestation incidents: which lands and crops they can name, and which lands still need one.
// Run: node --test test/*.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import test from 'node:test';

// The app's bundler finds './lookups' without its extension; Node wants it.
registerHooks({
  resolve: (specifier, context, next) => next(/^\.\.?\//.test(specifier) && !/\.\w+$/.test(specifier) ? `${specifier}.ts` : specifier, context),
});
const {
  ROW_VALIDATION, SOWING_REGISTER, chosenLand, incidentCells, incidentReport, incidentStop, isStale, rowsIn, sowingColumns,
  sowingLands, windowColumns,
} = await import('../ui/staff-ui/overrides/src/oan/widgets/incidentRules.ts');

// The section as it is seeded.
const sql = readFileSync(new URL('../cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql', import.meta.url), 'utf8');
const from = sql.indexOf("'{", sql.indexOf("'cropsown_infestation_details_section_01'")) + 1;
const section = JSON.parse(sql.slice(from, sql.indexOf("\n}',", from) + 2).replaceAll("''", "'"));
const table = section.panels[0].panels[0].widgets[0];
const columns = table['widget-data-columns'];
const column = (key) => columns.find((item) => item['column-key'] === key);
const SOWING = table[SOWING_REGISTER];
const INCIDENTS = table['widget-data-path'].replace('.records', '');

const independent = { edit_action: 'ADD', cluster_status: ['INDEPENDENT'], land_id: 'LAND-1', commodity: 'CROP_COMMODITY_TEFF', has_pest_disease: false };
const clustered = { cluster_status: ['CLUSTERED'], cluster_land_id: 'CL-9', cluster_name: 'North cluster', commodity: null, cluster_has_pest_disease: false };
const incident = { land_id: 'LAND-1', cluster_status: 'INDEPENDENT', cluster_name: null, commodity: 'CROP_COMMODITY_TEFF' };
const form = (sowing, incidents) => ({ [SOWING]: { records: sowing }, ...(incidents ? { [INCIDENTS]: { records: incidents } } : {}) });
const short = (lands) => lands.map((land) => [land.land, land.cluster_status, land.cluster_name, land.commodity]);

test('the section names the Sowing register and what each column takes from it', () => {
  assert.equal(SOWING, 'ee41a5f0-a5b6-5a9c-a853-f5c728e4d4b2');
  assert.deepEqual(sowingColumns(columns), { land: 'land_id', cluster_status: 'cluster_status', cluster_name: 'cluster_name', commodity: 'commodity' });
});

test('one choice for each land and crop, independent and clustered', () => {
  const both = { ...independent, cluster_status: ['CLUSTERED', 'INDEPENDENT'], cluster_land_id: 'CL-9', cluster_name: 'North cluster' };
  assert.deepEqual(short(sowingLands([both, { ...independent, commodity: 'CROP_COMMODITY_MAIZE' }, { ...independent, land_id: ' land-1 ' }])), [
    ['LAND-1', 'INDEPENDENT', '', 'CROP_COMMODITY_TEFF'],
    ['CL-9', 'CLUSTERED', 'North cluster', ''], // the crop of this row is the independent land's
    ['LAND-1', 'INDEPENDENT', '', 'CROP_COMMODITY_MAIZE'],
  ]);
});

test('several rows of the same crop on a land are one choice that knows their sowing dates', () => {
  const on = (sowing_date, more) => ({ ...independent, sowing_date, ...more });
  const sown = (...rows) => sowingLands(rows).map((land) => [land.commodity, land.sown]);
  assert.deepEqual(sown(on('2026-03-12')), [['CROP_COMMODITY_TEFF', ['2026-03-12']]]);
  assert.deepEqual(sown(on('2026-05-20'), on('2026-03-12')), [['CROP_COMMODITY_TEFF', ['2026-03-12', '2026-05-20']]]);
  assert.deepEqual(sown(on('2026-05-20'), on('2026-03-12'), on(null)), [['CROP_COMMODITY_TEFF', ['2026-03-12', '2026-05-20']]]);
  assert.deepEqual(sown(on('2026-03-12'), on('2026-03-12')), [['CROP_COMMODITY_TEFF', ['2026-03-12', '2026-03-12']]]);
  assert.deepEqual(sown(on('2026-03-12'), on('2026-05-20', { commodity: 'CROP_COMMODITY_MAIZE' })), [
    ['CROP_COMMODITY_TEFF', ['2026-03-12']], ['CROP_COMMODITY_MAIZE', ['2026-05-20']],
  ]);
  // The answer of any of the rows counts, whichever comes first.
  assert.deepEqual(sowingLands([on('2026-03-12', { has_pest_disease: true }), on('2026-05-20')]).map((land) => land.pest), [true]);
});

test('a clustered row has no crop, unless it came with one', () => {
  assert.deepEqual(incidentCells(sowingLands([clustered])[0], columns), { land_id: 'CL-9', cluster_status: 'CLUSTERED', cluster_name: 'North cluster', commodity: null });
  assert.equal(sowingLands([{ ...clustered, commodity: 'teff' }])[0].commodity, 'teff');
  assert.equal(sowingLands([{ ...clustered, cluster_land_id: null, land_id: 'CL-8' }])[0].land, 'CL-8');
});

test('older rows without a status, rows without a land, and rows taken out', () => {
  assert.deepEqual(short(sowingLands([{ land_id: 'A' }, { cluster_land_id: 'B' }])), [['A', 'INDEPENDENT', '', ''], ['B', 'CLUSTERED', '', '']]);
  assert.deepEqual(sowingLands([{ cluster_status: ['INDEPENDENT'], land_id: ' ' }, { cluster_status: 'CLUSTERED' }]), []);
  const rows = [{ ...independent, edit_action: 'DELETE' }, { ...independent, record_status: 'INACTIVE' }, { ...independent, record_status: 'ACTIVE' }, null];
  assert.equal(rowsIn(form(rows), SOWING).length, 1);
  assert.deepEqual(rowsIn({}, SOWING), []);
  assert.deepEqual(rowsIn(undefined, SOWING), []);
});

test('Yes needs an incident for that land; No and no answer do not', () => {
  const ask = (sowing, incidents = []) => incidentReport(sowing, incidents, columns);
  assert.deepEqual(ask([{ ...independent, has_pest_disease: true }]).missing, ['LAND-1']);
  assert.deepEqual(ask([{ ...independent, has_pest_disease: 'true' }], [{ land_id: 'land-1' }]).missing, []);
  assert.deepEqual(ask([{ ...independent, has_pest_disease: true }], [{ land_id: 'LAND-2' }]).missing, ['LAND-1']);
  assert.deepEqual(ask([{ ...clustered, cluster_has_pest_disease: true }]).missing, ['CL-9']);
  // two crops on the land: named once
  assert.deepEqual(ask([{ ...independent, has_pest_disease: true }, { ...independent, commodity: 'MAIZE', has_pest_disease: true }]).missing, ['LAND-1']);
  // the answer of the part a row does not have is not asked (ODK sends both)
  assert.deepEqual(ask([{ ...independent, cluster_land_id: 'CL-9', cluster_has_pest_disease: true }]).missing, []);
  for (const answer of [false, null, undefined, 'false']) {
    const report = ask([{ ...independent, has_pest_disease: answer }]);
    assert.deepEqual([report.missing, report.nothingNeeded], [[], true]);
  }
  assert.equal(ask([independent], [incident]).nothingNeeded, false);
  assert.equal(ask([]).nothingNeeded, false);
});

test('the same land and crop twice: Yes in either row counts', () => {
  assert.deepEqual(incidentReport([independent, { ...independent, has_pest_disease: true }], [], columns).missing, ['LAND-1']);
});

test('an incident whose Sowing row changed or went away is named', () => {
  const lands = sowingLands([independent, clustered]);
  assert.equal(chosenLand(incident, lands, columns).land, 'LAND-1');
  assert.equal(isStale(incident, lands, columns), false);
  for (const change of [{ commodity: 'MAIZE' }, { land_id: 'LAND-2' }, { cluster_status: 'CLUSTERED' }]) {
    assert.equal(isStale({ ...incident, ...change }, lands, columns), true, JSON.stringify(change));
    assert.equal(chosenLand({ ...incident, ...change }, lands, columns), undefined);
  }
  assert.equal(isStale({ land_id: 'CL-9', cluster_status: 'CLUSTERED', cluster_name: 'South' }, lands, columns), true);
  assert.deepEqual(incidentReport([clustered], [incident, incident], columns).stale, ['LAND-1']);
});

test('what ODK, a file or iFarm leaves empty is no contradiction', () => {
  const lands = sowingLands([independent]);
  assert.equal(isStale({ land_id: 'LAND-1' }, lands, columns), false);
  assert.equal(isStale({ land_id: 'LAND-1', commodity: 'teff' }, lands, columns), false); // the same crop, written otherwise
  assert.equal(isStale({ land_id: null }, lands, columns), false);
});

test('Submit names the incidents that do not agree with the Sowing rows', () => {
  const ask = (sowing, incidents) => incidentStop([section], form(sowing, incidents)).stale;
  const yes = { ...independent, has_pest_disease: true };
  assert.deepEqual(ask([yes], [incident]), []);
  assert.deepEqual(ask([{ ...yes, commodity: 'CROP_COMMODITY_MAIZE' }], [incident]), ['LAND-1']); // another crop
  assert.deepEqual(ask([{ ...yes, commodity: 'CROP_COMMODITY_MAIZE' }], [{ ...incident, edit_action: 'DELETE' }]), []);
  assert.deepEqual(ask([{ ...clustered, cluster_land_id: 'LAND-1' }], [incident]), ['LAND-1']); // another cluster status
  const north = { land_id: 'CL-9', cluster_status: 'CLUSTERED', cluster_name: 'North cluster', commodity: null };
  assert.deepEqual(ask([clustered], [north]), []);
  assert.deepEqual(ask([{ ...clustered, cluster_name: 'South cluster' }], [north]), ['CL-9']); // another cluster name
  assert.deepEqual(ask([{ ...yes, edit_action: 'DELETE' }], [incident]), ['LAND-1']); // row taken out
  assert.deepEqual(ask([], [incident]), ['LAND-1']);
  // the saved rows count until the form holds them
  assert.deepEqual(incidentStop([section], {}, form([{ ...yes, commodity: 'MAIZE' }], [incident])).stale, ['LAND-1']);
  assert.deepEqual(incidentStop([section], form([yes]), form([{ ...yes, commodity: 'MAIZE' }], [incident])).stale, []);
});

test('an incident that says the same in other words, or less, is not stopped', () => {
  const both = { ...independent, cluster_status: ['CLUSTERED', 'INDEPENDENT'], cluster_land_id: 'CL-9', cluster_name: 'North cluster' };
  const land9 = { land_id: 'CL-9', cluster_status: 'CLUSTERED', cluster_name: 'North cluster' };
  for (const [sowing, row] of [
    [independent, { ...incident, cluster_status: '', cluster_name: '', commodity: '' }], // empty text is null
    [{ ...independent, cluster_name: '' }, { ...incident, land_id: ' land-1 ' }],
    [independent, { ...incident, commodity: 'teff' }],
    [{ ...independent, commodity: 'teff' }, { ...incident, commodity: 'CROP_TEFF' }],
    [independent, { ...incident, cluster_status: 'cluster_status_independent' }],
    [independent, { ...incident, cluster_name: 'left over from another choice' }],
    [clustered, land9],
    [clustered, { ...land9, commodity: '' }],
    [clustered, { ...land9, commodity: 'CROP_TEFF' }], // Sowing asks no crop for clustered land
    [both, { ...land9, commodity: 'CROP_MAIZE' }],
    [clustered, { ...land9, cluster_name: ' north  Cluster' }], // typed twice in ODK
    [{ ...clustered, cluster_name: null }, { ...land9, cluster_name: '' }],
    [{ ...clustered, cluster_status: 'CLUSTER' }, land9], // the older words
    [clustered, { ...land9, cluster_status: 'CLUSTER' }],
    [{ ...clustered, cluster_status: ['CLUSTER_STATUS_CLUSTERED'] }, land9],
    [{ ...independent, cluster_status: 'NON_CLUSTER' }, incident],
    [{ ...clustered, cluster_land_id: null, land_id: 'CL-9' }, land9],
  ]) assert.deepEqual(incidentStop([section], form([sowing], [row])).stale, [], JSON.stringify([sowing, row]));
  // a crop the clustered row came with is compared
  assert.deepEqual(incidentStop([section], form([{ ...clustered, commodity: 'CROP_TEFF' }], [{ ...land9, commodity: 'CROP_MAIZE' }])).stale, ['CL-9']);
});

test('Submit stops only in a form that asks for incidents', () => {
  const missing = (...args) => incidentStop(...args).missing;
  const yes = [{ ...independent, has_pest_disease: true }];
  assert.deepEqual(missing([{ section_ui_schema: section }], form(yes)), ['LAND-1']);
  assert.deepEqual(missing([{ section_ui_schema: section }], form(yes, [incident])), []);
  assert.deepEqual(missing([{ section_ui_schema: section }], form(yes, [{ ...incident, edit_action: 'DELETE' }])), ['LAND-1']);
  assert.deepEqual(missing([{ section_ui_schema: section }], form([independent])), []);
  assert.deepEqual(missing([{ section_ui_schema: { panels: [] } }], form(yes)), []);
  assert.deepEqual(missing(null, {}), []);
});

test('type, date, severity and damage are checked in the row window, not in the form', () => {
  const inWindow = Object.fromEntries(windowColumns(columns).map((item) => [item['column-key'], item['widget-data-validation']]));
  for (const key of ['infestation_type', 'observation_date', 'severity_level']) {
    assert.equal(inWindow[key].required, true, key);
    assert.ok(!column(key)['widget-required'] && !column(key)['widget-data-validation'], key);
  }
  assert.equal(column('estimated_damage_pct')['widget-data-validation'], undefined);
  assert.deepEqual(inWindow.land_id, column('land_id')['widget-data-validation']);
  assert.equal(windowColumns(columns).filter((item) => item[ROW_VALIDATION]).length, 4);
  const { pattern, min, max } = inWindow.estimated_damage_pct;
  assert.deepEqual([min, max], [0, 100]);
  for (const good of ['0', '100', '100.0', '7.5', ' 50 ', '99.99']) assert.match(good, new RegExp(pattern), good);
  for (const bad of ['101', '100.5', '-1', '1000', 'ten', '1.2.3', '%', '5 5', '50%', ' 50 % ', '50.', '.5']) assert.doesNotMatch(bad, new RegExp(pattern), bad);
});

test('a reopened draft: its saved rows count until the form holds them, then what the form holds', () => {
  const yes = form([{ ...independent, has_pest_disease: true }]);
  const ask = (open, saved) => incidentStop([section], open, saved).missing;
  assert.deepEqual(ask({}, yes), ['LAND-1']);
  assert.deepEqual(ask({}, { ...yes, [INCIDENTS]: { records: [incident] } }), []);
  assert.deepEqual(ask(form([independent]), yes), []); // changed to No since
  assert.deepEqual(ask({ [INCIDENTS]: { records: [] } }, { ...yes, [INCIDENTS]: { records: [incident] } }), ['LAND-1']); // incident taken out
});

test('the Submit of every intake form asks for the incidents, on the new form and on a reopened draft', () => {
  const shared = readFileSync(new URL('../ui/staff-ui/overrides/src/features/intake-form/components/IntakeFormSections.tsx', import.meta.url), 'utf8');
  assert.match(shared, /const submit = useIncidentStop\(sectionsConfig, schemaData, widgetStore, onSubmit\);/);
  assert.match(shared, /onClick=\{submit\}/);
  assert.doesNotMatch(shared, /onClick=\{onSubmit\}/);
});

test('Sowing pest select handles Yes, No and Select with incidents present', () => {
  // Mirrors SelectWidget in @openg2p/registry-widgets 1.1.9-dev.17.
  const options = [{ label: 'Yes', value: true }, { label: 'No', value: false }];
  const shown = (value) => (value === undefined || value === null ? '' : String(value));
  const picked = (raw) => {
    if (raw === '') return null;
    const match = options.find((option) => String(option.value) === raw);
    return match ? match.value : raw;
  };
  assert.equal(shown(true), 'true');
  assert.equal(shown(false), 'false');
  assert.equal(shown(null), '');
  assert.equal(shown(undefined), '');
  assert.equal(picked('true'), true);
  assert.equal(picked('false'), false);
  assert.equal(picked(''), null);

  for (const [kind, base, field] of [
    ['independent', independent, 'has_pest_disease'],
    ['clustered', clustered, 'cluster_has_pest_disease'],
  ]) {
    const existing = kind === 'independent'
      ? incident
      : { land_id: 'CL-9', cluster_status: 'CLUSTERED', cluster_name: 'North cluster', commodity: null };
    const sequence = [picked('true'), picked(''), picked('false')];
    for (const answer of sequence) {
      const withIncident = incidentReport([{ ...base, [field]: answer }], [existing], columns);
      assert.deepEqual(withIncident.missing, [], `${kind}: ${String(answer)} with incident`);
      assert.deepEqual(withIncident.stale, [], `${kind}: ${String(answer)} stale`);
      assert.equal(withIncident.nothingNeeded, false, `${kind}: ${String(answer)} keeps existing incident`);
      const withoutIncident = incidentReport([{ ...base, [field]: answer }], [], columns);
      assert.deepEqual(withoutIncident.missing, answer === true ? [kind === 'independent' ? 'LAND-1' : 'CL-9'] : []);
      assert.equal(withoutIncident.nothingNeeded, answer !== true);
    }
  }
});

// The rows of an intake form keep their own id and fields over several saves (ownRows.ts), whatever the
// order the server answers in.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { keepsId, rowsById, shownColumns, tableColumns, withOwnIds, withoutFormerFields } from '../ui/staff-ui/overrides/src/oan/widgets/ownRows.ts';

const sql = readFileSync(new URL('../cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql', import.meta.url), 'utf8');
function schema(section) {
  const start = sql.indexOf('{', sql.indexOf(`'${section}'`));
  let end = start;
  while ((end = sql.indexOf("'", end)) >= 0 && sql[end + 1] === "'") end += 2;
  return JSON.parse(sql.slice(start, end).replaceAll("''", "'"));
}
const SECTIONS = { sowing: 'cropsown_sowing_details_section_01', harvest: 'cropsown_harvest_details_section_01', infestation: 'cropsown_infestation_details_section_01' };
const COLUMNS = Object.fromEntries(Object.entries(SECTIONS).map(([name, id]) => [name, tableColumns(schema(id).panels)]));

// The show rules of these tables, as the portal's shouldShowWidget reads them.
const shows = (options, row) => (options?.actions ?? [options]).filter((rule) => rule?.action === 'show').every(({ condition }) => {
  assert.equal(condition.operator, 'contains');
  return [row[condition.field] ?? []].flat().includes(condition.value);
});
// The row window's Save: hidden columns are left out, the rest of the row stays.
const saveWindow = (row, typed, columns) => {
  const next = { ...row, ...typed, edit_action: row.edit_action === 'ADD' ? 'ADD' : 'UPDATE' };
  return Object.fromEntries(Object.entries(next).filter(([key]) => {
    const column = columns.find((item) => item['column-key'] === key);
    return !column || shows(column['widget-data-options'], next);
  }));
};

// The portal's intakeNormalisedRecords (registry-platform 29d2a239, features/register/utils/index.ts:188).
const portal = (records, ids) => records.map((record, index) => {
  const result = { ...record };
  const existing = ids?.[index];
  if (result.edit_action == null) Object.assign(result, existing ? { edit_action: 'UPDATE', internal_record_id: existing } : { edit_action: 'ADD', internal_record_id: '' });
  else if (!result.internal_record_id && existing) Object.assign(result, { internal_record_id: existing, edit_action: 'UPDATE' });
  return result;
});
// The server's save (intake_form_data_service.py): only the sent fields are written, what is not sent goes.
function server(order) {
  let rows = new Map();
  let next = 0;
  return {
    rows: () => [...rows.values()],
    save(records) {
      const kept = new Map();
      for (const { edit_action, ...data } of records) {
        if (edit_action === 'DELETE') continue;
        const id = data.internal_record_id || `server-${(next += 1)}`;
        kept.set(id, { ...(kept.get(id) ?? rows.get(id)), ...data, internal_record_id: id });
      }
      rows = kept;
      return order([...kept.keys()]);
    },
  };
}
const ORDERS = { given: (ids) => ids, reversed: (ids) => [...ids].reverse(), turned: (ids) => [...ids.slice(1), ...ids.slice(0, 1)] };

function form(columns, order, fixed, stored = []) {
  let count = 0;
  const db = server(order);
  let ids = stored.length ? db.save(stored) : undefined;
  let rows = stored.map((row) => ({ ...row })); // as loaded: no edit_action
  const shown = new Map(stored.map((row) => [row.internal_record_id, new Set(shownColumns(row, columns, shows))]));
  return {
    rows: () => rows,
    change(edit) {
      rows = edit(rows);
      if (fixed) rows = withOwnIds({ REG: { records: rows }, table: rows }, () => `own-${(count += 1)}`)?.REG.records ?? rows;
    },
    save(fails = false) {
      const sent = fixed ? rows.map((row) => {
        const once = shown.get(row.internal_record_id) ?? new Set();
        shown.set(row.internal_record_id, once);
        const cleared = withoutFormerFields(row, once, columns, shows);
        for (const key of shownColumns(row, columns, shows)) once.add(key);
        return keepsId(cleared);
      }) : rows;
      if (!fails) ids = db.save(portal(sent, ids));
    },
    // what is stored and is not on the screen, and the number of rows
    result() {
      const live = rows.filter((row) => row.edit_action !== 'DELETE');
      const filled = (row) => Object.fromEntries(Object.entries(row).filter(([key, value]) => value != null && !['internal_record_id', 'edit_action'].includes(key)));
      const sorted = (list) => list.map((row) => JSON.stringify(Object.entries(filled(row)).sort())).sort();
      return [sorted(db.rows()), sorted(live)];
    },
    db,
  };
}

const weed = { edit_action: 'ADD', infestation_type: 'INFT_WEED', land_id: 'LAND-1' };
const pest = { edit_action: 'ADD', infestation_type: 'INFT_PEST', land_id: 'LAND-1' };
const own = (type) => COLUMNS.infestation.filter((c) => JSON.stringify(c['widget-data-options'] ?? '').includes(type)).map((c) => c['column-key']);
for (const key of own('INFT_WEED')) weed[key] = `weed ${key}`;
for (const key of own('INFT_PEST')) pest[key] = `pest ${key}`;
const independent = { edit_action: 'ADD', cluster_status: ['INDEPENDENT'], land_id: 'LAND-1', commodity: 'TEFF', area_sown: 1 };
const clustered = { edit_action: 'ADD', cluster_status: ['CLUSTERED'], cluster_land_id: 'CL-9', cluster_name: 'North' };
const CASES = { infestation: [weed, pest], sowing: [independent, clustered], harvest: [independent, clustered] };

for (const [name, [first, second]] of Object.entries(CASES)) {
  const columns = COLUMNS[name];
  const runs = {
    'a second row of another kind, saved three times': (f) => { f.change((r) => [...r, first]); f.save(); f.change((r) => [...r, second]); f.save(); f.save(); f.save(); },
    'the first of two new rows deleted after a save': (f) => { f.change(() => [first, second]); f.save(); f.change((r) => r.slice(1)); f.save(); f.save(); },
  };
  for (const [what, run] of Object.entries(runs)) {
    test(`${name}: ${what}`, () => {
      let wrong = 0;
      for (const order of Object.values(ORDERS)) {
        const now = form(columns, order, true);
        run(now);
        assert.deepEqual(...now.result());
        const was = form(columns, order, false);
        run(was);
        const [stored, screen] = was.result();
        wrong += JSON.stringify(stored) !== JSON.stringify(screen);
      }
      assert.ok(wrong, 'without the fix the rows are mixed: the case is a real one');
    });
  }
  for (const edited of [false, true]) {
    test(`${name}: a reopened draft${edited ? ', its row edited,' : ''} gets a new row and is saved twice`, () => {
      const { edit_action, ...stored } = { ...first, internal_record_id: 'stored-1' };
      let wrong = 0;
      let lost = 0;
      for (const order of Object.values(ORDERS)) {
        for (const fixed of [true, false]) {
          const f = form(columns, order, fixed, [stored]);
          f.change(([row]) => [edited ? { ...row, edit_action: 'UPDATE' } : row, second]);
          f.save(); f.save();
          if (fixed) {
            assert.deepEqual(...f.result());
            assert.equal(f.db.rows().find((row) => row.internal_record_id === 'stored-1')?.land_id, first.land_id, 'the row of the draft keeps its id');
          } else {
            wrong += JSON.stringify(f.result()[0]) !== JSON.stringify(f.result()[1]);
            lost += f.db.rows().length < 2;
          }
        }
      }
      assert.ok(edited ? lost : wrong, 'without the fix a row is mixed, or lost');
    });
  }
  test(`${name}: a saved row of another type holds nothing of the former one`, () => {
    for (const order of Object.values(ORDERS)) {
      for (const fixed of [true, false]) {
        const f = form(columns, order, fixed);
        f.change(() => [first]);
        f.save();
        f.change(([row]) => [saveWindow(row, { ...second, edit_action: row.edit_action }, columns)]);
        f.save();
        if (fixed) assert.deepEqual(...f.result());
        else assert.notDeepEqual(...f.result());
      }
    }
  });
}

// A row as the server gives it: every column, hidden ones filled by ODK, a file or iFarm, and columns without a widget.
const HIDDEN = {
  sowing: { cluster_status: ['CLUSTERED'], cluster_land_id: 'CL-9', cluster_name: 'North', commodity: 'TEFF', sowing_date: '2025-06-01', area_sown: 2, land_id: 'LAND-9', land_area: 3, region: 'ET01' },
  harvest: { cluster_status: ['CLUSTERED'], cluster_land_id: 'CL-9', cluster_name: 'North', commodity: 'TEFF', qty_harvested: 4, land_id: 'LAND-9', land_area: 3 },
  infestation: { infestation_type: 'INFT_PEST', land_id: 'LAND-9', cluster_status: ['INDEPENDENT'], cluster_name: 'kept', pest_name: 'P', ...Object.fromEntries(own('INFT_WEED').map((key) => [key, 'from a file'])) },
};
const UNSEEN = { sync_id: 'INGESTED', da_name: 'Agent', supervisor_name: 'Super', created_by: 'x', last_approved_by: 'y', link_internal_record_id: 'crop-1', other: 'z' };

for (const [name, seen] of Object.entries(HIDDEN)) {
  const columns = COLUMNS[name];
  const stored = { ...seen, ...UNSEEN, internal_record_id: 'stored-1' };
  const after = (edit) => {
    const f = form(columns, ORDERS.reversed, true, [stored]);
    f.change(edit);
    f.save(); f.save();
    return f.db.rows()[0];
  };
  test(`${name}: a stored value the user cannot see stays`, () => {
    assert.deepEqual(after((rows) => rows), stored, 'the row was not touched');
    assert.deepEqual(after(([row]) => [saveWindow(row, {}, columns)]), stored, 'the row was opened and saved without a change');
    const visible = name === 'infestation' ? 'pest_name' : 'cluster_name';
    assert.deepEqual(after(([row]) => [saveWindow(row, { [visible]: 'new' }, columns)]), { ...stored, [visible]: 'new' }, 'one visible field was changed');
  });
  test(`${name}: a new type empties the columns of the former type only, never one without a widget`, () => {
    const typed = name === 'infestation' ? { infestation_type: 'INFT_DISEASE' } : { cluster_status: ['INDEPENDENT'] };
    const now = after(([row]) => [saveWindow(row, typed, columns)]);
    for (const [key, value] of Object.entries(UNSEEN)) assert.equal(now[key], value, key);
    const emptied = Object.keys(stored).filter((key) => stored[key] != null && now[key] == null);
    assert.deepEqual(emptied.sort(), name === 'infestation' ? ['pest_name'] : ['cluster_land_id', 'cluster_name']);
    assert.equal(now.land_id, 'LAND-9');
  });
  test(`${name}: no column that can be emptied holds an id, a link, a mark or a person`, () => {
    for (const column of columns.filter((item) => JSON.stringify(item['widget-data-options'] ?? '').includes('"show"'))) {
      assert.doesNotMatch(column['column-key'], /internal|(^|_)link|sync_id|^da_|supervisor|surveyor|collected|entered|approved|created|updated|record_status/);
    }
  });
}

test('the rows of a reopened draft keep their ids when another one is edited', () => {
  const stored = [weed, pest, { ...weed, land_id: 'LAND-3' }].map(({ edit_action, ...row }, n) => ({ ...row, internal_record_id: `stored-${n}` }));
  let wrong = 0;
  for (const order of Object.values(ORDERS)) {
    for (const fixed of [true, false]) {
      const f = form(COLUMNS.infestation, order, fixed, stored);
      for (const land of ['LAND-5', 'LAND-6']) {
        f.change((rows) => rows.map((row, n) => (n === 1 ? { ...row, land_id: land, edit_action: 'UPDATE' } : row)));
        f.save();
      }
      const now = Object.fromEntries(f.db.rows().map(({ internal_record_id, ...row }) => [internal_record_id, row.land_id]));
      if (fixed) assert.deepEqual(now, { 'stored-0': 'LAND-1', 'stored-1': 'LAND-6', 'stored-2': 'LAND-3' });
      else wrong += JSON.stringify(now) !== JSON.stringify({ 'stored-0': 'LAND-1', 'stored-1': 'LAND-6', 'stored-2': 'LAND-3' });
    }
  }
  assert.ok(wrong, 'without the fix they do not');
});

test('a save that failed does not make the form forget the former type', () => {
  const columns = COLUMNS.infestation;
  const f = form(columns, ORDERS.reversed, true);
  f.change(() => [weed]);
  f.save();
  f.change(([row]) => [saveWindow(row, { ...pest, edit_action: row.edit_action }, columns)]);
  f.save(true);
  f.change(([row]) => [saveWindow(row, { infestation_type: 'INFT_DISEASE' }, columns)]);
  f.save(true);
  f.save();
  assert.deepEqual(...f.result());
  assert.equal(f.db.rows()[0].weed_name, null);
});

test('new rows get an id once, the same in both places of the table; other rows keep theirs', () => {
  let n = 0;
  const id = () => `own-${(n += 1)}`;
  const rows = [{ internal_record_id: 'a', edit_action: 'UPDATE' }, { edit_action: 'ADD' }, { edit_action: 'ADD' }, { edit_action: 'ADD', internal_record_id: 'b' }];
  const values = { REG: { records: rows, other: 1 }, table: rows, copy: structuredClone(rows), chosen: ['A'], name: 'x', empty: null };
  const change = withOwnIds(values, id);
  assert.deepEqual(change.table.map((row) => row.internal_record_id), ['a', 'own-1', 'own-2', 'b']);
  assert.equal(change.REG.records, change.table);
  assert.equal(change.REG.other, 1);
  assert.deepEqual(change.copy, change.table);
  assert.equal(change.table[0], rows[0]);
  assert.deepEqual(Object.keys(change).sort(), ['REG', 'copy', 'table']);
  assert.equal(withOwnIds({ ...values, ...change }, id), null);
  assert.deepEqual(rowsById({ REG: { records: rows }, single: { farmer_id: 'x' } }).map(([key]) => key), ['a', 'b']);
});

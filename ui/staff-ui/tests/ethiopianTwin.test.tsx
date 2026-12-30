import { act, createElement, useEffect } from 'react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { Provider } from 'react-redux';
import { afterEach, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { SectionRenderer, WidgetProvider, WidgetRenderer, createWidgetStore, setValues, useWidgetEventBus, widgetRegistry } from '@openg2p/registry-widgets';
import { EthiopianTwinWidget } from '../overrides/src/oan/widgets/EthiopianTwinWidget';
import { OanTableWidget } from '../overrides/src/oan/widgets/IncidentTable';
import { OanDateWidget } from '../overrides/src/oan/widgets/OanDateWidget';
import { installDateEntry } from '../overrides/src/oan/widgets/dateEntry';
import { translateValidationAction } from '../overrides/src/oan/validationMessages';

widgetRegistry.register({ widget: 'oan-ethiopian-twin', component: EthiopianTwinWidget as never });
widgetRegistry.register({ widget: 'date', component: OanDateWidget as never });
widgetRegistry.register({ widget: 'dialog-table', component: OanTableWidget as never });

const FARMER = 'fa120001-0000-4000-8000-000000000001';

function seededSection(mnemonic: string) {
    const sql = readFileSync(resolve(process.cwd(), '../../..', 'cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql'), 'utf8');
    const insert = sql.match(/INSERT INTO "public"\."g2p_register_sections" \(([^)]*)\)\s*VALUES/i);
    if (!insert || insert.index === undefined) throw new Error('Cannot find register section seed INSERT');
    const columns = insert[1].split(',').map((column) => column.trim().replace(/^"|"$/g, ''));
    let cursor = insert.index + insert[0].length;
    while (cursor < sql.length) {
        while (/\s|,/.test(sql[cursor] ?? '')) cursor += 1;
        if (sql[cursor] !== '(') break;
        cursor += 1;
        const values: string[] = [];
        while (cursor < sql.length) {
            while (/\s/.test(sql[cursor] ?? '')) cursor += 1;
            if (sql[cursor] === "'") {
                cursor += 1;
                let value = '';
                while (cursor < sql.length) {
                    if (sql[cursor] === "'" && sql[cursor + 1] === "'") {
                        value += "'";
                        cursor += 2;
                    } else if (sql[cursor] === "'") {
                        cursor += 1;
                        break;
                    } else {
                        value += sql[cursor++];
                    }
                }
                values.push(value);
            } else {
                const start = cursor;
                while (cursor < sql.length && sql[cursor] !== ',' && sql[cursor] !== ')') cursor += 1;
                values.push(sql.slice(start, cursor).trim());
            }
            while (/\s/.test(sql[cursor] ?? '')) cursor += 1;
            if (sql[cursor] === ')') {
                cursor += 1;
                break;
            }
            if (sql[cursor] !== ',') throw new Error('Malformed register section seed row');
            cursor += 1;
        }
        const row = Object.fromEntries(columns.map((column, index) => [column, values[index]]));
        if (row.section_mnemonic === mnemonic) {
            return {
                section: JSON.parse(row.section_ui_schema) as Record<string, any>,
                sectionRegisterId: row.section_register_id as string,
                sectionId: row.section_id as string,
            };
        }
        while (/\s/.test(sql[cursor] ?? '')) cursor += 1;
        if (sql[cursor] === ',') cursor += 1;
        else break;
    }
    throw new Error(`Cannot find seeded section ${mnemonic}`);
}

const SEEDED_FARMER = seededSection('cs_farmer_identity');
const SEEDED_HARVEST = seededSection('cs_harvest_details');
const SEEDED_SOWING = seededSection('cs_sowing_details');

function withIndependentStatusAndDate(seed: ReturnType<typeof seededSection>, dateField: string) {
    const section = structuredClone(seed.section);
    const twinField = `${dateField}_ec`;
    const visit = (value: unknown) => {
        if (!value || typeof value !== 'object') return;
        const record = value as Record<string, any>;
        if (record['column-key'] === 'cluster_status' && record.widget === 'multi-select') {
            record['widget-data-source'] = { type: 'static', options: [{ label: 'Independent', value: 'INDEPENDENT' }] };
        } else if (record.widget === 'date' && record['column-key'] !== dateField) {
            record['widget-data-options'] = { action: 'show', condition: { field: 'cluster_status', value: 'TEST_HIDE', operator: 'contains' } };
        } else if (record.widget === 'oan-ethiopian-twin' && record['column-key'] !== twinField) {
            record['widget-data-options'] = { action: 'show', condition: { field: 'cluster_status', value: 'TEST_HIDE', operator: 'contains' } };
        } else if (record['column-key'] && record['column-key'] !== dateField && record['column-key'] !== twinField) {
            delete record['widget-required'];
            delete record['widget-data-validation'];
            delete record['widget-data-options'];
        } else if (record['column-key'] === dateField || record['column-key'] === twinField) {
            delete record['widget-data-options'];
        }
        Object.values(record).forEach(visit);
    };
    visit(section);
    return { ...seed, section };
}

function mount(config: Record<string, any>, initial: object = {}) {
    const store = createWidgetStore();
    let eventBus: ReturnType<typeof useWidgetEventBus> = null;
    function EventBusProbe() {
        const bus = useWidgetEventBus();
        useEffect(() => { eventBus = bus; }, [bus]);
        return null;
    }
    store.dispatch(setValues(initial as never));
    const provider = createElement(WidgetProvider as never, { store }, createElement('div', null,
        createElement(WidgetRenderer as never, { config }), createElement(EventBusProbe)));
    render(createElement(Provider as never, { store }, provider));
    const set = (values: object, sourceChange?: { widgetId: string; value: unknown }) => act(() => {
        store.dispatch(setValues(values as never));
        if (sourceChange) {
            eventBus?.publish({ type: 'widget:change', ...sourceChange, timestamp: Date.now() });
        }
    });
    return { set, values: () => store.getState().widget.values as any };
}

function mountTwin(config: Record<string, any>, initial: object = {}) {
    const store = createWidgetStore();
    store.dispatch(setValues(initial as never));
    const provider = createElement(WidgetProvider as never, { store }, createElement(EthiopianTwinWidget as never, { config }));
    render(createElement(Provider as never, { store }, provider));
    const set = (values: object) => act(() => store.dispatch(setValues(values as never)));
    return { set, values: () => store.getState().widget.values as any };
}

afterEach(cleanup);

function twin(widgetId: string, dateField: string, path?: string) {
    return {
        widget: 'oan-ethiopian-twin',
        'widget-id': widgetId,
        'column-key': widgetId.endsWith('_ec') ? widgetId.slice(widgetId.lastIndexOf('-') + 1) : 'date_ec',
        'widget-gregorian-field': dateField,
        'widget-data-path': path,
        'widget-readonly': true,
        'widget-twin-save': true,
    };
}

it.each([
    ['2023-09-10', '2015-13-05'],
    ['2023-09-12', '2016-01-01'],
    ['2023-09-11', '2015-13-06'],
    ['2022-09-11', '2015-01-01'],
    ['1984-08-06', '1976-11-30'],
])('a form twin fills %s as %s, changes, clears, and reopens stored values', (gregorian, ethiopian) => {
    const config = twin('birth_date_ec', `${FARMER}.birth_date`, `${FARMER}.birth_date_ec`);
    const { set, values } = mount(config, { [FARMER]: { birth_date: null } });
    set({ [FARMER]: { birth_date: '2002-04-12' } }, { widgetId: 'birth_date', value: '2002-04-12' });
    expect(values()[FARMER].birth_date_ec).toBe('1994-08-04');
    set({ [FARMER]: { birth_date: gregorian } }, { widgetId: 'birth_date', value: gregorian });
    expect(values()[FARMER].birth_date_ec).toBe(ethiopian);
    set({ [FARMER]: { birth_date: null } }, { widgetId: 'birth_date', value: null });
    expect(values()[FARMER].birth_date_ec).toBeNull();
    const reopened = mount(config, { [FARMER]: { birth_date: gregorian, birth_date_ec: ethiopian } });
    expect(reopened.values()[FARMER].birth_date_ec).toBe(ethiopian);
});

it('fills, saves and reopens an Ethiopian twin in a table row dialog', () => {
    const config = {
        widget: 'oan-ethiopian-twin',
        'widget-id': 'harvest-dlg-1-harvest_date_ec',
        'column-key': 'harvest_date_ec',
        'widget-gregorian-field': 'harvest_date',
        'widget-readonly': true,
        'widget-twin-save': true,
    };
    const initial = { 'harvest-dlg-1-harvest_date': null };
    const { set, values } = mount(config, initial);
    set({ 'harvest-dlg-1-harvest_date': '2023-09-12' }, { widgetId: 'harvest-dlg-1-harvest_date', value: '2023-09-12' });
    expect(values()['harvest-dlg-1-harvest_date_ec']).toBe('2016-01-01');
    const reopened = mount(config, values());
    expect(reopened.values()['harvest-dlg-1-harvest_date_ec']).toBe('2016-01-01');
});

it('keeps an explicit null when staff clears a saved twin in a table row', () => {
    const config = {
        widget: 'oan-ethiopian-twin',
        'widget-id': 'harvest-dlg-2-harvest_date_ec',
        'column-key': 'harvest_date_ec',
        'widget-gregorian-field': 'harvest_date',
        'widget-readonly': true,
        'widget-twin-save': true,
    };
    const { set, values } = mount(config, {
        'harvest-dlg-2-harvest_date': '2023-09-12',
        'harvest-dlg-2-harvest_date_ec': '2016-01-01',
    });
    set({ 'harvest-dlg-2-harvest_date': null, 'harvest-dlg-2-harvest_date_ec': '2016-01-01' },
        { widgetId: 'harvest-dlg-2-harvest_date', value: null });
    expect(values()).toHaveProperty('harvest-dlg-2-harvest_date_ec', null);
});

it('updates a saved twin when staff changes the Gregorian date and changes it back', () => {
    const config = {
        widget: 'oan-ethiopian-twin',
        'widget-id': 'harvest-dlg-3-harvest_date_ec',
        'column-key': 'harvest_date_ec',
        'widget-gregorian-field': 'harvest_date',
        'widget-readonly': true,
        'widget-twin-save': true,
    };
    const { set, values } = mount(config, {
        'harvest-dlg-3-harvest_date': '2023-09-12',
        'harvest-dlg-3-harvest_date_ec': '2016-01-01',
    });
    set({ 'harvest-dlg-3-harvest_date': '2023-09-13', 'harvest-dlg-3-harvest_date_ec': '2016-01-01' },
        { widgetId: 'harvest-dlg-3-harvest_date', value: '2023-09-13' });
    expect(values()['harvest-dlg-3-harvest_date_ec']).toBe('2016-01-02');
    set({ 'harvest-dlg-3-harvest_date': '2023-09-12', 'harvest-dlg-3-harvest_date_ec': '2016-01-02' },
        { widgetId: 'harvest-dlg-3-harvest_date', value: '2023-09-12' });
    expect(values()['harvest-dlg-3-harvest_date_ec']).toBe('2016-01-01');
});

it.each([
    [
        twin('birth_date_ec', `${FARMER}.birth_date`, `${FARMER}.birth_date_ec`),
        { [FARMER]: { birth_date: '2023-09-12' } },
        '2016-01-01',
    ],
    [
        {
            widget: 'oan-ethiopian-twin',
            'widget-id': 'harvest-dlg-8-harvest_date_ec',
            'column-key': 'harvest_date_ec',
            'widget-gregorian-field': 'harvest_date',
            'widget-readonly': true,
            'widget-twin-save': true,
        },
        { 'harvest-dlg-8-harvest_date': '2023-09-12' },
        '2016-01-01',
    ],
])('shows but does not add a missing twin to an untouched existing record', (config, initial, displayed) => {
    const before = structuredClone(initial);
    const { values } = mount(config, initial);
    expect(values()).toEqual(before);
    expect(document.body.textContent).toContain(displayed);
});

it.each([
    [twin('birth_date_ec', `${FARMER}.birth_date`, `${FARMER}.birth_date_ec`),
        { [FARMER]: { birth_date: '2023-09-12', birth_date_ec: '2016-01-01' } }],
    [{
        widget: 'oan-ethiopian-twin',
        'widget-id': 'harvest-dlg-10-harvest_date_ec',
        'column-key': 'harvest_date_ec',
        'widget-gregorian-field': 'harvest_date',
        'widget-readonly': true,
        'widget-twin-save': true,
    }, { 'harvest-dlg-10-harvest_date': '2023-09-12', 'harvest-dlg-10-harvest_date_ec': '2016-01-01' }],
])('does not change an existing stored twin on reopen', (config, initial) => {
    const before = structuredClone(initial);
    const { values } = mountTwin(config, initial);
    expect(values()).toEqual(before);
});

it('saves a supported twin only after the Gregorian date changes', () => {
    const config = twin('birth_date_ec', `${FARMER}.birth_date`, `${FARMER}.birth_date_ec`);
    const { set, values } = mount(config, { [FARMER]: { birth_date: '2023-09-12' } });
    expect(values()[FARMER].birth_date_ec).toBeUndefined();
    set({ [FARMER]: { birth_date: '2023-09-13' } }, { widgetId: 'birth_date', value: '2023-09-13' });
    expect(values()[FARMER].birth_date_ec).toBe('2016-01-02');
});

it('updates a saved form twin when staff changes the date and changes it back', () => {
    const config = twin('birth_date_ec', `${FARMER}.birth_date`, `${FARMER}.birth_date_ec`);
    const { set, values } = mount(config, { [FARMER]: { birth_date: '2023-09-12', birth_date_ec: '2016-01-01' } });
    set({ [FARMER]: { birth_date: '2023-09-13', birth_date_ec: '2016-01-01' } },
        { widgetId: 'birth_date', value: '2023-09-13' });
    expect(values()[FARMER].birth_date_ec).toBe('2016-01-02');
    set({ [FARMER]: { birth_date: '2023-09-12', birth_date_ec: '2016-01-02' } },
        { widgetId: 'birth_date', value: '2023-09-12' });
    expect(values()[FARMER].birth_date_ec).toBe('2016-01-01');
});

it('keeps a display-only twin out of form state', () => {
    const config = {
        ...twin('planned_date_ec', `${FARMER}.planned_date`, `${FARMER}.planned_date_ec`),
        'widget-twin-save': false,
    };
    const { set, values } = mount(config, { [FARMER]: { planned_date: '2023-09-12' } });
    set({ [FARMER]: { planned_date: '2023-09-13' } }, { widgetId: 'planned_date', value: '2023-09-13' });
    expect(values()[FARMER].planned_date_ec).toBeUndefined();
    expect(document.body.textContent).toContain('2016-01-02');
});

it.each(['start_gc', 'end_gc'])('a display-only %s twin follows season and crop-year fills and a reopened row', (field) => {
    const row = 'cs_planning_details_table-dlg-4-';
    const config = {
        widget: 'oan-ethiopian-twin',
        'widget-id': `${row}${field}_ec`,
        'column-key': `${field}_ec`,
        'widget-gregorian-field': field,
        'widget-readonly': true,
    };
    const { set, values } = mountTwin(config, { [`${row}${field}`]: '2023-09-12' });
    expect(document.body.textContent).toContain('2016-01-01');
    set({ [`${row}${field}`]: '2023-09-13' });
    expect(document.body.textContent).toContain('2016-01-02');
    expect(values()).not.toHaveProperty(`${row}${field}_ec`);
    const reopened = mountTwin(config, { [`${row}${field}`]: '2023-09-13' });
    expect(document.body.textContent).toContain('2016-01-02');
    expect(reopened.values()).not.toHaveProperty(`${row}${field}_ec`);
});

it('does not retain the table dialog null placeholder for a missing saved twin', () => {
    const config = {
        widget: 'oan-ethiopian-twin',
        'widget-id': 'harvest-dlg-9-harvest_date_ec',
        'column-key': 'harvest_date_ec',
        'widget-gregorian-field': 'harvest_date',
        'widget-readonly': true,
        'widget-twin-save': true,
    };
    const { values } = mount(config, {
        'harvest-dlg-9-harvest_date': '2023-09-12',
        'harvest-dlg-9-harvest_date_ec': null,
    });
    expect(JSON.stringify(values())).toBe(JSON.stringify({ 'harvest-dlg-9-harvest_date': '2023-09-12' }));
    expect(document.body.textContent).toContain('2016-01-01');
});

it('fills, saves and reopens an Ethiopian twin in the intake form', () => {
    const config = twin('birth_date_ec', `${FARMER}.birth_date`, `${FARMER}.birth_date_ec`);
    const { set, values } = mount(config, { [FARMER]: { birth_date: null } });
    set({ [FARMER]: { birth_date: '2023-09-12' } }, { widgetId: 'birth_date', value: '2023-09-12' });
    const reopened = mount(config, values());
    expect(reopened.values()[FARMER].birth_date_ec).toBe('2016-01-01');
});

function renderSeededSection(seed: ReturnType<typeof seededSection>, schemaData?: Record<string, any>, mode?: 'RegistryView' | 'CRView' | 'IntakeForm', dataSourceRequestHandler?: (...args: any[]) => Promise<any>, isDraft?: boolean) {
    const store = createWidgetStore();
    const saveCalls: unknown[] = [];
    const events: Array<{ widgetId: string; value: unknown }> = [];
    function EventProbe() {
        const bus = useWidgetEventBus();
        useEffect(() => bus?.subscribe('widget:change', (event) => events.push({ widgetId: event.widgetId, value: event.value })), [bus]);
        return null;
    }
    const renderTree = (data?: Record<string, any>) => createElement(Provider as never, { store },
        createElement(WidgetProvider as never, { store, schemaData: data, dataSourceRequestHandler },
            createElement('div', null, createElement(SectionRenderer as never, {
                section: seed.section,
                sectionRegisterId: seed.sectionRegisterId,
                dbSectionId: seed.sectionId,
                schemaData: data,
                mode,
                dataSourceRequestHandler,
                isDraft,
                onSectionSave: (change: unknown) => { saveCalls.push(change); },
            }), createElement(EventProbe))));
    const view = render(renderTree(schemaData));
    return {
        view,
        store,
        saveCalls,
        events,
        setData: (data?: Record<string, any>) => view.rerender(renderTree(data)),
    };
}

const farmerOldRecord = {
    [SEEDED_FARMER.sectionRegisterId]: { date_of_birth: '1990-01-02' },
};
const harvestOldRecord = {
    [SEEDED_HARVEST.sectionRegisterId]: {
        records: [{ internal_record_id: 'harvest-old', land_id: 'L1', commodity: 'CROP_TEFF', harvest_date: '2023-09-12', qty_harvested: 1 }],
    },
};

async function editSeededSection(rendered: ReturnType<typeof renderSeededSection>, seed: ReturnType<typeof seededSection>, openHarvestRow: boolean) {
    const sectionSelector = `[data-section-id="${seed.sectionId}"]`;
    expect(rendered.view.container.querySelector(sectionSelector)).not.toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /edit/i }));
    await waitFor(() => expect(rendered.view.container.querySelector(sectionSelector)?.getAttribute('data-edit-mode')).toBe('true'));
    await waitFor(() => expect(document.querySelector(`[data-section-id="${seed.sectionId}-edit"]`)).not.toBeNull());
    if (openHarvestRow) {
        const rowEdit = await screen.findByRole('button', { name: /^edit$/i });
        fireEvent.click(rowEdit);
        await waitFor(() => expect(document.body.textContent).toContain('2016-01-01'));
    }
    await waitFor(() => expect(rendered.view.container.querySelector(sectionSelector)?.getAttribute('data-section-dirty')).toBe('false'));
    if (!openHarvestRow) {
        fireEvent.click(screen.getByRole('button', { name: /^save$/i }));
        await waitFor(() => expect(rendered.saveCalls).toHaveLength(0));
    }
    return rendered;
}

it.each(['loaded before render', 'loaded after first render'])('SectionRenderer keeps a Farmer birth date twin clean when an old record is %s', async (arrival) => {
    const rendered = renderSeededSection(SEEDED_FARMER, arrival === 'loaded before render' ? farmerOldRecord : undefined);
    if (arrival === 'loaded after first render') {
        rendered.setData(farmerOldRecord);
        await waitFor(() => expect(rendered.store.getState().widget.values[SEEDED_FARMER.sectionRegisterId]?.date_of_birth).toBe('1990-01-02'));
    }
    await editSeededSection(rendered, SEEDED_FARMER, false);
    expect(rendered.store.getState().widget.values[SEEDED_FARMER.sectionRegisterId]?.birth_date_ec).toBeUndefined();
    rendered.view.unmount();
});

it.each(['loaded before render', 'loaded after first render'])('SectionRenderer keeps an old Harvest row clean when it is %s', async (arrival) => {
    const rendered = renderSeededSection(SEEDED_HARVEST, arrival === 'loaded before render' ? harvestOldRecord : undefined);
    if (arrival === 'loaded after first render') {
        rendered.setData(harvestOldRecord);
        await waitFor(() => expect(rendered.store.getState().widget.values[SEEDED_HARVEST.sectionRegisterId]?.records?.[0]?.harvest_date).toBe('2023-09-12'));
    }
    await editSeededSection(rendered, SEEDED_HARVEST, true);
    expect(rendered.store.getState().widget.values[SEEDED_HARVEST.sectionRegisterId]?.records?.[0]?.harvest_date_ec).toBeUndefined();
    expect(rendered.saveCalls).toHaveLength(0);
    rendered.view.unmount();
});

it('real Farmer date input saves date of birth and Ethiopian twin from the seeded section', async () => {
    const rendered = renderSeededSection(SEEDED_FARMER);
    fireEvent.click(screen.getByRole('button', { name: /edit/i }));
    // The edit window, with Save, is drawn one frame after the click on Edit.
    const editWindow = `[data-section-id="${SEEDED_FARMER.sectionId}-edit"]`;
    await waitFor(() => expect(document.querySelector(`${editWindow} input[type="date"]`)).not.toBeNull());
    const input = document.querySelector(`${editWindow} input[type="date"]`) as HTMLInputElement;
    fireEvent.change(input, { target: { value: '2023-09-12' } });
    await waitFor(() => expect(rendered.store.getState().widget.values[SEEDED_FARMER.sectionRegisterId]?.birth_date_ec).toBe('2016-01-01'));
    fireEvent.click(screen.getByRole('button', { name: /save/i }));
    await waitFor(() => expect(rendered.saveCalls).toHaveLength(1));
    expect(JSON.stringify(rendered.saveCalls[0])).toContain('2023-09-12');
    expect(JSON.stringify(rendered.saveCalls[0])).toContain('2016-01-01');
});

it('routes an unfinished date in the real edit portal and holds its Save once', async () => {
    const rendered = renderSeededSection(SEEDED_FARMER, farmerOldRecord);
    installDateEntry(rendered.store, {
        fullDateMessage: 'validation_date_full',
        translateAction: (action) => translateValidationAction(action, (key) => key === 'validation_date_full' ? 'Enter the full date' : undefined),
    }, rendered.view.container);
    fireEvent.click(screen.getByRole('button', { name: /edit/i }));
    const editWindow = `[data-section-id="${SEEDED_FARMER.sectionId}-edit"]`;
    await waitFor(() => expect(document.querySelector(`${editWindow} input[type="date"]`)).not.toBeNull());
    const input = document.querySelector(`${editWindow} input[type="date"]`) as HTMLInputElement;
    fireEvent.change(input, { target: { value: '1990-01-03' } });
    await waitFor(() => expect(rendered.store.getState().widget.values[SEEDED_FARMER.sectionRegisterId]?.date_of_birth).toBe('1990-01-03'));
    // Leaving the box makes this the earlier date; the unfinished one below belongs to the next visit.
    fireEvent.blur(input);
    // The short year comes after a whole date with the old year, as a browser reports it.
    fireEvent.change(input, { target: { value: '1990-01-22' } });
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set?.call(input, '0019-01-03');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('focusout', { bubbles: true }));
    await waitFor(() => expect(rendered.store.getState().widget.errors.date_of_birth).toContain('Enter the full date'));
    await waitFor(() => expect(input.value).toBe('1990-01-03'));
    const save = document.querySelector(`${editWindow} .edit-controls-container .edit-controls-buttons button:last-child`) as HTMLButtonElement;
    fireEvent.click(save);
    expect(rendered.saveCalls).toHaveLength(0);
    fireEvent.click(save);
    await waitFor(() => expect(rendered.saveCalls).toHaveLength(1));
    rendered.view.unmount();
});

it('real Farmer date input writes both date values on an old record and clears both', async () => {
    const rendered = renderSeededSection(SEEDED_FARMER, farmerOldRecord);
    const edit = async () => {
        fireEvent.click(screen.getByRole('button', { name: /edit/i }));
        await waitFor(() => expect(rendered.view.container.querySelector('input[type="date"]')).not.toBeNull());
    };
    const dateInput = () => rendered.view.container.querySelector('input[type="date"]') as HTMLInputElement;
    await edit();
    fireEvent.change(dateInput(), { target: { value: '2023-09-12' } });
    await waitFor(() => expect(rendered.store.getState().widget.values[SEEDED_FARMER.sectionRegisterId]).toMatchObject({ date_of_birth: '2023-09-12', birth_date_ec: '2016-01-01' }));
    fireEvent.change(dateInput(), { target: { value: '' } });
    await waitFor(() => expect(rendered.store.getState().widget.values[SEEDED_FARMER.sectionRegisterId]).toMatchObject({ date_of_birth: null, birth_date_ec: null }));
    expect(rendered.saveCalls).toHaveLength(0);
});

it('real Farmer date input writes the Ethiopian twin in intake form mode', async () => {
    const rendered = renderSeededSection(SEEDED_FARMER, undefined, 'IntakeForm');
    await waitFor(() => expect(rendered.view.container.querySelector('input[type="date"]')).not.toBeNull());
    fireEvent.change(rendered.view.container.querySelector('input[type="date"]') as HTMLInputElement, { target: { value: '2023-09-12' } });
    await waitFor(() => expect(rendered.store.getState().widget.values[SEEDED_FARMER.sectionRegisterId]).toMatchObject({ date_of_birth: '2023-09-12', birth_date_ec: '2016-01-01' }));
});

it('real Harvest row date input saves its Ethiopian twin from a new row', async () => {
    const rendered = renderSeededSection(withIndependentStatusAndDate(SEEDED_HARVEST, 'harvest_date'), undefined, 'IntakeForm');
    fireEvent.click(await screen.findByRole('button', { name: /add/i }));
    const statusLabel = await screen.findByText('Cluster / non cluster status');
    fireEvent.click(statusLabel.parentElement?.parentElement?.querySelector('button') ?? statusLabel);
    fireEvent.click(await screen.findByText('Independent'));
    await waitFor(() => expect(document.body.querySelector('input[type="date"]')).not.toBeNull());
    const input = document.body.querySelector('input[type="date"]') as HTMLInputElement;
    fireEvent.change(input, { target: { value: '2023-09-12' } });
    await waitFor(() => expect(rendered.events.some((event) => event.value === '2023-09-12')).toBe(true));
    expect(rendered.events.find((event) => event.value === '2023-09-12')?.widgetId).toMatch(/-harvest_date$/);
    await waitFor(() => expect(Object.entries(rendered.store.getState().widget.values).some(([key, value]) => key.endsWith('-harvest_date_ec') && value === '2016-01-01')).toBe(true));
    fireEvent.click(screen.getAllByRole('button', { name: /save/i }).at(-1)!);
    await waitFor(() => expect(document.body.querySelector('input[type="date"]')).toBeNull());
    expect(JSON.stringify(rendered.store.getState().widget.values)).toContain('2016-01-01');
});

it('real Harvest date input updates both values when editing an old row', async () => {
    const oldHarvestRow = {
        [SEEDED_HARVEST.sectionRegisterId]: {
            records: [{ internal_record_id: 'harvest-old', land_id: 'L1', cluster_status: ['INDEPENDENT'], commodity: 'CROP_TEFF', harvest_date: '2023-09-12', qty_harvested: 1 }],
        },
    };
    const rendered = renderSeededSection(withIndependentStatusAndDate(SEEDED_HARVEST, 'harvest_date'), oldHarvestRow, 'IntakeForm');
    fireEvent.click(await screen.findByRole('button', { name: /^edit$/i }));
    await waitFor(() => expect(document.body.querySelector('input[type="date"]')).not.toBeNull());
    fireEvent.change(document.body.querySelector('input[type="date"]') as HTMLInputElement, { target: { value: '2023-09-13' } });
    await waitFor(() => expect(Object.entries(rendered.store.getState().widget.values).some(([key, value]) => key.endsWith('-harvest_date_ec') && value === '2016-01-02')).toBe(true));
    expect(rendered.events.find((event) => event.value === '2023-09-13')?.widgetId).toMatch(/-harvest_date$/);
});

it('real Sowing row date input shows a display-only Ethiopian date without adding it to row data', async () => {
    const rendered = renderSeededSection(withIndependentStatusAndDate(SEEDED_SOWING, 'sowing_date'), undefined, 'IntakeForm');
    fireEvent.click(await screen.findByRole('button', { name: /add/i }));
    const statusLabel = await screen.findByText('Cluster / non cluster status');
    fireEvent.click(statusLabel.parentElement?.parentElement?.querySelector('button') ?? statusLabel);
    fireEvent.click(await screen.findByText('Independent'));
    await waitFor(() => expect(document.body.querySelector('input[type="date"]')).not.toBeNull());
    fireEvent.change(document.body.querySelector('input[type="date"]') as HTMLInputElement, { target: { value: '2023-09-12' } });
    await waitFor(() => expect(document.body.textContent).toContain('2016-01-01'));
    fireEvent.click(screen.getAllByRole('button', { name: /save/i }).at(-1)!);
    await waitFor(() => expect(document.body.querySelector('input[type="date"]')).toBeNull());
    const savedRows = rendered.store.getState().widget.values[SEEDED_SOWING.sectionRegisterId]?.records;
    expect(savedRows).toHaveLength(1);
    expect(savedRows[0].sowing_date).toBe('2023-09-12');
    expect(Object.prototype.hasOwnProperty.call(savedRows[0], 'sowing_date_ec')).toBe(false);
});

it('saving a Sowing row preserves an existing non-null Ethiopian value', async () => {
    const oldSowingRow = {
        [SEEDED_SOWING.sectionRegisterId]: {
            records: [{ internal_record_id: 'sowing-old', land_id: 'L1', cluster_status: ['INDEPENDENT'], sowing_date: '2023-09-12', sowing_date_ec: '2016-01-01', area_sown: 1 }],
        },
    };
    const rendered = renderSeededSection(withIndependentStatusAndDate(SEEDED_SOWING, 'sowing_date'), oldSowingRow, 'IntakeForm');
    fireEvent.click(await screen.findByRole('button', { name: /^edit$/i }));
    await waitFor(() => expect(document.body.querySelector('input[type="date"]')).not.toBeNull());
    fireEvent.click(screen.getAllByRole('button', { name: /save/i }).at(-1)!);
    await waitFor(() => expect(document.body.querySelector('input[type="date"]')).toBeNull());
    const savedRows = rendered.store.getState().widget.values[SEEDED_SOWING.sectionRegisterId]?.records;
    expect(savedRows[0].sowing_date_ec).toBe('2016-01-01');
});

it('loading Sowing rows with null and stored twins leaves the section unchanged', async () => {
    const loadedRows = {
        [SEEDED_SOWING.sectionRegisterId]: {
            records: [
                { internal_record_id: 'sowing-null', land_id: 'L1', cluster_status: ['INDEPENDENT'], sowing_date: '2023-09-12', sowing_date_ec: null },
                { internal_record_id: 'sowing-saved', land_id: 'L2', cluster_status: ['INDEPENDENT'], sowing_date: '2023-09-13', sowing_date_ec: '2016-01-02' },
            ],
        },
    };
    const before = structuredClone(loadedRows);
    const rendered = renderSeededSection(SEEDED_SOWING, loadedRows);
    const section = rendered.view.container.querySelector(`[data-section-id="${SEEDED_SOWING.sectionId}"]`);
    await waitFor(() => expect(section?.getAttribute('data-section-dirty')).toBe('false'));
    expect(rendered.store.getState().widget.values[SEEDED_SOWING.sectionRegisterId]).toEqual(before[SEEDED_SOWING.sectionRegisterId]);
    expect(rendered.saveCalls).toHaveLength(0);
});

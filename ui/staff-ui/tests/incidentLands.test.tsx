import { act, createElement } from 'react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { Provider } from 'react-redux';
import { afterEach, expect, it } from 'vitest';
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react';
import { WidgetProvider, WidgetRenderer, createWidgetStore, setValues, widgetRegistry } from '@openg2p/registry-widgets';
import { OanTableWidget } from '../overrides/src/oan/widgets/IncidentTable';
import { OanTextWidget } from '../overrides/src/oan/widgets/OanTextWidget';

widgetRegistry.register({ widget: 'dialog-table', component: OanTableWidget as never });
widgetRegistry.register({ widget: 'text', component: OanTextWidget as never });

// The land list of an infestation incident, with the section as it is seeded.
const SQL = readFileSync(resolve(__dirname, '../../../cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql'), 'utf8');
const FROM = SQL.indexOf("'{", SQL.indexOf("'cropsown_infestation_details_section_01'")) + 1;
const TABLE = JSON.parse(SQL.slice(FROM, SQL.indexOf("\n}',", FROM) + 2).replaceAll("''", "'")).panels[0].panels[0].widgets[0];
const SOWING = TABLE['oan-sowing-register'];
const INCIDENTS = TABLE['widget-data-path'].replace('.records', '');

const sowing = (sowing_date: string, commodity = 'TEFF') => ({ edit_action: 'ADD', cluster_status: ['INDEPENDENT'], land_id: 'LAND-1', commodity, sowing_date, has_pest_disease: true });
const incident = { internal_record_id: 'one', land_id: 'LAND-1', cluster_status: 'INDEPENDENT', cluster_name: null, commodity: 'TEFF', infestation_type: 'INFT_PEST', observation_date: '2026-06-01' };

async function open(rows: object[], incidents: object[] = []) {
    const store = createWidgetStore();
    const values = { [SOWING]: { records: rows }, [INCIDENTS]: { records: incidents } };
    store.dispatch(setValues(values as never));
    const lists: Record<string, object[]> = {
        CROP_COMMODITY: [{ value_code: 'TEFF', value_display: 'Teff' }, { value_code: 'MAIZE', value_display: 'Maize' }],
        CLUSTER_STATUS: [{ value_code: 'INDEPENDENT', value_display: 'Independent' }],
    };
    const dataSourceRequestHandler = async (_service: string, _endpoint: string, _method: string, params: Record<string, string>) => lists[params.attribute_id] ?? [];
    const { container } = render(createElement(Provider as never, { store }, createElement(WidgetProvider as never,
        { store, dataSourceRequestHandler, schemaData: values, hostContext: { form_register_id: 'form' } },
        createElement(WidgetRenderer as never, { config: { ...TABLE, 'widget-readonly': false } }))));
    const button = Array.from(container.querySelectorAll('button')).find((one) => (incidents.length ? /edit/i : /add/i).test(`${one.textContent}${one.title}`))!;
    await act(async () => { fireEvent.click(button); });
    const list = () => document.querySelector('.dialog-table-modal select[id$="-land_id"]') as HTMLSelectElement;
    await waitFor(() => expect(Array.from(list().options).some((option) => option.text.includes('Teff'))).toBe(true));
    return { list, choices: () => Array.from(list().options).slice(1).map((option) => option.text), notes: () => Array.from(document.querySelectorAll('.dialog-table-modal [role="status"]')).map((note) => note.textContent) };
}
const LAND = 'Land LAND-1 · Teff · Independent';
afterEach(cleanup);

it('one Sowing row: the choice is as before, without a date', async () => {
    expect((await open([sowing('2026-03-12')])).choices()).toEqual([LAND]);
});

it.each([
    ['two', ['2026-05-20', '2026-03-12'], '12/03/2026, 20/05/2026'],
    ['three', ['2026-05-20', '2026-03-12', '2026-04-01'], '12/03/2026, 01/04/2026, 20/05/2026'],
])('%s rows of the same crop: one choice that names their dates as the form writes them', async (_name, dates, shown) => {
    const page = await open(dates.map((date) => sowing(date)));
    expect(page.choices()).toEqual([`${LAND} · Sowing date ${shown}`]);
    fireEvent.change(page.list(), { target: { value: page.list().options[1].value } });
    await waitFor(() => expect(page.notes()).toEqual([`Sowing date ${shown}`]));
});

it('two different crops: two choices without dates', async () => {
    expect((await open([sowing('2026-03-12'), sowing('2026-05-20', 'MAIZE')])).choices()).toEqual([LAND, LAND.replace('Teff', 'Maize')]);
});

it('a reopened incident shows its choice with the dates', async () => {
    const page = await open([sowing('2026-03-12'), sowing('2026-05-20')], [incident]);
    await waitFor(() => expect(page.list().selectedOptions[0].text).toBe(`${LAND} · Sowing date 12/03/2026, 20/05/2026`));
    expect(page.notes()).toEqual(['Sowing date 12/03/2026, 20/05/2026']);
});

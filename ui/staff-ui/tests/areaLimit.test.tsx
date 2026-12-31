import { act, createElement } from 'react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { Provider } from 'react-redux';
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render } from '@testing-library/react';
import { WidgetProvider, WidgetRenderer, createWidgetStore, setValues, widgetRegistry } from '@openg2p/registry-widgets';
import { OanTableWidget } from '../overrides/src/oan/widgets/IncidentTable';
import { OanNumberWidget } from '../overrides/src/oan/widgets/OanNumberWidget';

widgetRegistry.register({ widget: 'dialog-table', component: OanTableWidget as never });
widgetRegistry.register({ widget: 'number', component: OanNumberWidget as never });

const SECTIONS = readFileSync(resolve(__dirname, '../../../cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql'), 'utf8');

/** The row table of the form that holds this area, with only the land and the area, both always shown. */
function tableWith(area: string): Record<string, any> {
    const schemas = Array.from(SECTIONS.matchAll(/'(\{(?:[^']|'')*\})'/g)).map((found) => JSON.parse(found[1].replaceAll("''", "'")));
    const tables: Record<string, any>[] = [];
    const visit = (value: any) => {
        if (!value || typeof value !== 'object') return;
        if (value.widget === 'dialog-table') tables.push(value);
        Object.values(value).forEach(visit);
    };
    schemas.forEach(visit);
    const table = tables.find((one) => one['widget-data-columns'].some((column: any) => column['column-key'] === area && !column['widget-readonly']))!;
    const columns = ['land_area', area].map((key) => {
        const { 'widget-data-options': _options, ...column } = table['widget-data-columns'].find((one: any) => one['column-key'] === key);
        return column;
    });
    return { ...table, 'widget-readonly': false, 'widget-data-columns': columns, 'widget-data-visible-columns': ['land_area', area] };
}

function open(area: string) {
    const config = tableWith(area);
    const store = createWidgetStore();
    const provider = createElement(WidgetProvider as never, { store }, createElement(WidgetRenderer as never, { config }));
    render(createElement(Provider as never, { store }, provider));
    fireEvent.click(Array.from(document.querySelectorAll('button')).find((button) => /add/i.test(`${button.textContent}${button.title}`))!);
    const cell = (key: string) => `${config['widget-id']}-dlg-1-${key}`;
    const dialog = () => document.querySelector('.dialog-table-modal');
    return {
        // As picking a land writes it into the row.
        land: (value: unknown) => act(() => { store.dispatch(setValues({ [cell('land_area')]: value } as never)); }),
        type: (value: string) => {
            const input = dialog()!.querySelector('input:not([disabled])')!;
            fireEvent.focus(input);
            fireEvent.change(input, { target: { value } });
            fireEvent.blur(input);
        },
        message: () => Array.from(dialog()?.querySelectorAll('p.owt-field-error') ?? []).map((text) => text.textContent).join('|'),
        save: () => { fireEvent.click(dialog()!.querySelector('.mt-6 button:last-child')!); },
        isOpen: () => dialog() !== null,
        stored: () => (Object.values(store.getState().widget.values as Record<string, any>).flatMap((value) => value?.records ?? []).at(-1) ?? {})[area],
        table: () => document.querySelector('tbody')?.textContent,
    };
}

afterEach(cleanup);

describe.each([
    ['planned_area', 'Planned crop area'],
    ['actual_crop_area', 'Actual crop area'],
    ['area_sown', 'Area sown'],
    ['area_harvested', 'Area harvested'],
])('%s in the row window', (area, label) => {
    const over = (value: string, land: string) => `${label} (${value} hectares) cannot be greater than Total land area (${land} hectares).`;

    it('keeps the window open with the sentence while the area is larger than the land', () => {
        const row = open(area);
        row.land(0.1);
        row.type('1');
        expect(row.message()).toBe(over('1', '0.1'));
        row.save();
        expect(row.isOpen()).toBe(true);
        expect(row.message()).toBe(over('1', '0.1'));
        row.save();
        expect(row.isOpen()).toBe(true);
        row.type('0.1');
        expect(row.message()).toBe('');
        row.save();
        expect(row.isOpen()).toBe(false);
    });

    it.each([['equal to', '0.1'], ['below', '0.05']])('saves an area %s the land', (_name, value) => {
        const row = open(area);
        row.land(0.1);
        row.type(value);
        expect(row.message()).toBe('');
        row.save();
        expect(row.isOpen()).toBe(false);
    });

    it.each(['0.025', '0.015', '0.000001'])('saves and shows a small area as it was typed (%s)', (value) => {
        const row = open(area);
        row.land(Number(value));
        row.type(value);
        expect(row.message()).toBe('');
        row.save();
        expect(row.stored()).toBe(Number(value));
        expect(row.table()).toContain(value);
    });

    it.each([null, '', 0])('has no limit on a land without an area (%s)', (land) => {
        const row = open(area);
        row.land(land);
        row.type('1000');
        expect(row.message()).toBe('');
        row.save();
        expect(row.isOpen()).toBe(false);
    });

    it('follows another land picked after the area was typed', () => {
        const row = open(area);
        row.land(2);
        row.type('1');
        expect(row.message()).toBe('');
        row.land(0.5);
        expect(row.message()).toBe(over('1', '0.5'));
        row.save();
        expect(row.isOpen()).toBe(true);
        row.land(3);
        expect(row.message()).toBe('');
        row.save();
        expect(row.isOpen()).toBe(false);
    });

    it('stays held when Save is the first thing after a smaller land was picked', () => {
        const row = open(area);
        row.type('1');
        row.land(0.5);
        row.save();
        expect(row.isOpen()).toBe(true);
        expect(row.message()).toBe(over('1', '0.5'));
    });

    it('still says when the area is below 0', () => {
        const row = open(area);
        row.land(0.1);
        row.type('-1');
        expect(row.message()).toBe('Minimum value is 0');
        row.save();
        expect(row.isOpen()).toBe(true);
    });
});

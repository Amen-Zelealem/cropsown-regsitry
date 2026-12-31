import { act, createElement } from 'react';
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render } from '@testing-library/react';
import { WidgetProvider, WidgetRenderer, createWidgetStore, setValues } from '@openg2p/registry-widgets';
import { installDateEntry } from '../overrides/src/oan/widgets/dateEntry';
import { DATE_BOX, hasParts, leave, leaveUnfinished, partOf, shownDate, typeDate } from './dateBoxes';

// The rules of dateEntry.ts that hold for either date box (see dateBoxes.ts). dateEntry.test.tsx has what only the
// browser's own date box does, dateBox.mjs types into both in a real browser.
const ROOT = 'form';
const FULL = 'Enter the full date';

function open(stored: string | null, more: object = {}) {
    const store = createWidgetStore();
    store.dispatch(setValues({ [ROOT]: { born: stored, note: 'kept', ...more } } as never));
    installDateEntry(store, { message: FULL });
    const config = { widget: 'date', 'widget-type': 'input', 'widget-id': 'born', 'widget-label': 'Born', 'widget-data-path': `${ROOT}.born`, 'widget-data-format': { calendar: 'gregory', inputMethod: 'picker', dateFormat: 'DD/MM/YYYY' } };
    const view = render(createElement(WidgetProvider as never, { store }, createElement('div', null,
        createElement(WidgetRenderer as never, { config }), createElement('button', { className: 'intake-form-save-btn' }, 'Next'))));
    installDateEntry(store, { message: FULL }, view.container);
    const save = view.container.querySelector('.intake-form-save-btn') as HTMLButtonElement;
    const page = {
        box: view.container.querySelector(DATE_BOX) as HTMLInputElement,
        clicks: 0,
        save: () => { fireEvent.click(save); },
        held: () => (store.getState().widget.values as any)[ROOT],
        message: () => (store.getState().widget.errors.born ?? []).join('|'),
        set: (values: object) => act(() => { store.dispatch(setValues({ [ROOT]: values } as never)); }),
    };
    save.addEventListener('click', () => { page.clicks++; });
    return page;
}
const settled = () => act(() => new Promise((done) => setTimeout(done, 20)));
afterEach(cleanup);

describe('an unfinished date in either box', () => {
    it.each(['1990-01-15', null])('gives way to what was there before (%s), and one Save waits', async (stored) => {
        const page = open(stored);
        if (stored) leaveUnfinished(page.box);
        else { typeDate(page.box, '1990-01-15'); leaveUnfinished(page.box); }
        await settled();
        expect(page.held().born || null).toBe(stored);
        expect(shownDate(page.box)).toBe(stored ?? '');
        expect(page.message()).toBe(FULL);
        page.save();
        expect(page.clicks).toBe(0);
        page.save();
        expect(page.clicks).toBe(1);
        expect(page.held().born || null).toBe(stored);
    });

    it('takes a whole date afterwards, and the message goes', async () => {
        const page = open('1990-01-15');
        leaveUnfinished(page.box);
        await settled();
        typeDate(page.box, '1987-03-12');
        leave(page.box);
        await settled();
        expect(page.message()).toBe('');
        page.save();
        expect(page.clicks).toBe(1);
        expect(page.held().born).toBe('1987-03-12');
    });

    it('is emptied without a message', async () => {
        const page = open('1990-01-15');
        typeDate(page.box, '');
        await settled();
        expect(page.held().born || null).toBeNull();
        expect(page.message()).toBe('');
        page.save();
        expect(page.clicks).toBe(1);
    });

    it('leaves the other fields of the form as they are', async () => {
        const page = open('1990-01-15');
        if (!hasParts(page.box)) return;
        fireEvent.change(partOf(page.box, 'DD'), { target: { value: '22' } });
        await settled();
        page.set({ note: 'changed meanwhile' });
        fireEvent.change(partOf(page.box, 'YYYY'), { target: { value: '19' } });
        leave(page.box);
        await settled();
        expect(page.held()).toMatchObject({ born: '1990-01-15', note: 'changed meanwhile' });
    });

    it('is settled on the way to the calendar button, before the calendar opens', async () => {
        const page = open('1990-01-15');
        const button = page.box.parentElement!.querySelector('button');
        if (!hasParts(page.box) || !button) return;
        act(() => partOf(page.box, 'YYYY').focus());
        fireEvent.change(partOf(page.box, 'DD'), { target: { value: '22' } });
        fireEvent.change(partOf(page.box, 'YYYY'), { target: { value: '19' } });
        act(() => button.focus());
        expect(page.held().born).toBe('1990-01-15');
        expect(page.message()).toBe(FULL);
        act(() => button.blur());
        await settled();
        expect(shownDate(page.box)).toBe('1990-01-15');
    });

    it('takes a day that does not exist for unfinished', async () => {
        const page = open('1990-01-15');
        if (!hasParts(page.box)) return; // the browser's own box never reports one
        typeDate(page.box, '1985-02-31');
        leave(page.box);
        await settled();
        expect(page.held().born).toBe('1990-01-15');
        expect(page.message()).toBe(FULL);
    });
});

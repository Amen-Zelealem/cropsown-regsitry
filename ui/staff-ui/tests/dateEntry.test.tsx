import { act, createElement } from 'react';
import { afterEach, describe, expect, it } from 'vitest';
import { DialogTableWidget, WidgetProvider, createWidgetStore, setError, setValues, widgetRegistry, type WidgetStore } from '@openg2p/registry-widgets';
import { createRoot, type Root } from 'react-dom/client';
import { installDateEntry } from '../overrides/src/oan/widgets/dateEntry';
import { translateValidationAction, translatingStore } from '../overrides/src/oan/validationMessages';

const ROOT = 'test-date-root';
let root: Root | undefined;
let host: HTMLElement | undefined;
function config() { return { widget: 'date', 'widget-id': 'start_date', 'widget-label': 'Start date', 'widget-data-path': `${ROOT}.start_date`, 'widget-type': 'input', 'widget-data-format': { calendar: 'gregory', inputMethod: 'picker', dateFormat: 'YYYY-MM-DD' }, 'widget-data-options': { minDate: '1900-01-01', maxDate: '2026-12-30' } }; }
async function mount(store: WidgetStore) {
  host = document.createElement('div'); document.body.append(host); root = createRoot(host);
  installDateEntry(store, { fullDateMessage: 'validation_date_full', translateAction: (a) => translateValidationAction(a, (key) => key === 'validation_date_full' ? 'Enter the full date' : undefined) }, host);
  const DateWidget = widgetRegistry.getAll().find((item) => item.widget === 'date')?.component;
  await act(async () => root!.render(createElement(WidgetProvider as never, { store, t: (key: string) => key }, createElement('div', { 'data-widget-id': 'start_date' }, createElement(DateWidget as never, { config: config() })))));
  return host.querySelector<HTMLInputElement>('input[type="date"]')!;
}
function report(input: HTMLInputElement, value: string, badInput = false) {
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set?.call(input, value);
  // jsdom does not compute badInput for date controls, so this models the browser validity flag directly.
  Object.defineProperty(input, 'validity', { configurable: true, value: { badInput } });
  input.dispatchEvent(new Event('input', { bubbles: true }));
}
function saved(store: WidgetStore) { return (store.getState().widget.values as Record<string, Record<string, unknown>>)[ROOT]?.start_date; }
function translatedStore() { return translatingStore(createWidgetStore(), (key) => key === 'validation_date_full' ? 'Enter the full date' : undefined); }
afterEach(() => { act(() => root?.unmount()); document.body.replaceChildren(); root = undefined; host = undefined; });

describe('date entry', () => {
  it('holds every short-year event, then accepts a full year', async () => {
    const store = createWidgetStore();
    act(() => store.dispatch(setValues({ [ROOT]: { start_date: '1980-01-02' } } as never)));
    const input = await mount(store);
    for (const year of ['0001', '0019', '0198']) { await act(async () => report(input, `${year}-10-05`)); expect(saved(store)).toBe('1980-01-02'); expect(input.value).toBe(`${year}-10-05`); }
    await act(async () => report(input, '1985-10-05')); expect(saved(store)).toBe('1985-10-05');
  });
  it('preserves a stored date when the day is deleted and shows the full-date error on leaving', async () => {
    const store = translatedStore();
    act(() => store.dispatch(setValues({ [ROOT]: { start_date: '1985-10-05' } } as never)));
    const input = await mount(store);
    await act(async () => report(input, '', true)); expect(saved(store)).toBe('1985-10-05');
    await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
    expect(saved(store)).toBe('1985-10-05'); expect(store.getState().widget.errors.start_date).toContain('Enter the full date');
    expect(host!.querySelector('.owt-field-error')?.textContent).toContain('Enter the full date');
    await act(async () => report(input, '1985-10-06'));
    expect(store.getState().widget.errors.start_date ?? []).toHaveLength(0);
  });
  it('drops duplicate range errors after translation and does not redraw forever', async () => {
    const translated = translatedStore();
    const translatedRoot = document.createElement('div'); document.body.append(translatedRoot);
    installDateEntry(translated, { fullDateMessage: 'validation_date_full', translateAction: (a) => translateValidationAction(a, (key) => key === 'validation_date_full' ? 'Enter the full date' : undefined) }, translatedRoot);
    let translatedUpdates = 0; translated.subscribe(() => translatedUpdates++);
    await act(async () => translated.dispatch(setError({ widgetId: 'start_date', errors: ['validation_date_full'] })));
    expect(translated.getState().widget.errors.start_date).toContain('Enter the full date');
    const afterFirst = translatedUpdates;
    await act(async () => translated.dispatch(setError({ widgetId: 'start_date', errors: ['validation_date_full'] })));
    expect(translatedUpdates).toBe(afterFirst);
    const store = createWidgetStore();
    act(() => store.dispatch(setValues({ [ROOT]: { start_date: '2030-01-01' } } as never)));
    let updates = 0; store.subscribe(() => updates++);
    const input = await mount(store);
    expect(input.value).toBe('2030-01-01');
    expect(store.getState().widget.errors.start_date?.length).toBeGreaterThan(0);
    expect(updates).toBeLessThan(8);
  });
  it('keeps the stored date and blocks a save with an unfinished short year, then releases after an intentional clear', async () => {
    const store = createWidgetStore();
    act(() => store.dispatch(setValues({ [ROOT]: { start_date: '1985-10-05' } } as never)));
    const input = await mount(store); const scope = document.createElement('div'); scope.className = 'intake-form-save-btn'; scope.innerHTML = '<button>Next</button>'; host!.append(scope);
    await act(async () => report(input, '0019-10-05')); await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
    let savedClick = false; scope.querySelector('button')!.addEventListener('click', () => { savedClick = true; });
    await act(async () => scope.querySelector('button')!.click()); expect(savedClick).toBe(false);
    await act(async () => report(input, '', false)); await act(async () => scope.querySelector('button')!.click()); expect(savedClick).toBe(true); expect(saved(store)).toBeFalsy();
  });
  it.each([
    ['0019 over stored', '1985-10-05', '0019-10-05', false, '1985-10-05'],
    ['day deleted over stored', '1985-10-05', '', true, '1985-10-05'],
    ['0019 over empty', undefined, '0019-10-05', false, ''],
    ['day deleted over empty', undefined, '', true, ''],
  ] as const)('%s restores or clears visibly and holds exactly one save afterward', async (_name, initial, typed, badInput, afterBlur) => {
    const store = createWidgetStore();
    if (initial) act(() => store.dispatch(setValues({ [ROOT]: { start_date: initial } } as never)));
    const input = await mount(store);
    const button = document.createElement('button'); button.className = 'intake-form-save-btn'; host!.append(button);
    let clicks = 0; button.addEventListener('click', () => clicks++);
    await act(async () => report(input, typed, badInput));
    await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
    await act(async () => {});
    expect(input.value).toBe(afterBlur);
    if (afterBlur === '') Object.defineProperty(input, 'validity', { configurable: true, value: { badInput: false } });
    expect(store.getState().widget.errors.start_date).toContain('Enter the full date');
    await act(async () => button.click()); expect(clicks).toBe(0);
    await act(async () => button.click()); expect(clicks).toBe(1);
  });
  it.each(['1985-10-05', undefined])('removes the date (%s) when all parts are deleted, though only the first deletion is reported', async (initial) => {
    const store = translatedStore();
    if (initial) act(() => store.dispatch(setValues({ [ROOT]: { start_date: initial } } as never)));
    const input = await mount(store);
    const button = document.createElement('button'); button.className = 'intake-form-save-btn'; host!.append(button);
    let clicks = 0; button.addEventListener('click', () => clicks++);
    await act(async () => report(input, '', true));
    // The browser sends nothing more while the other parts are deleted.
    Object.defineProperty(input, 'validity', { configurable: true, value: { badInput: false } });
    await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
    expect(input.value).toBe(''); expect(saved(store)).toBeFalsy();
    expect(store.getState().widget.errors.start_date ?? []).toHaveLength(0);
    await act(async () => button.click()); expect(clicks).toBe(1); expect(saved(store)).toBeFalsy();
  });
  it('takes the message away when a half typed date in an empty field is deleted again', async () => {
    const store = translatedStore(); const input = await mount(store);
    await act(async () => report(input, '', true));
    await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
    expect(store.getState().widget.errors.start_date).toContain('Enter the full date');
    Object.defineProperty(input, 'validity', { configurable: true, value: { badInput: false } });
    await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
    expect(store.getState().widget.errors.start_date ?? []).toHaveLength(0);
  });
  it.each([['1990-01-15', '1990-01-15'], [undefined, '']] as const)('never keeps a mixture of the stored date (%s) and an unfinished one', async (stored, back) => {
      const store = translatedStore();
      if (stored) act(() => store.dispatch(setValues({ [ROOT]: { start_date: stored } } as never)));
      const input = await mount(store);
      const button = document.createElement('button'); button.className = 'intake-form-save-btn'; host!.append(button);
      let clicks = 0; button.addEventListener('click', () => clicks++);
      // 22 11 19 typed: whole dates with the year that stands in the box come first, then the short year.
      for (const value of ['1990-01-22', '1990-11-22', '0001-11-22', '0019-11-22']) await act(async () => report(input, value));
      expect(saved(store)).toBe('1990-11-22');
      await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
      expect(saved(store) || '').toBe(back); expect(input.value).toBe(back);
      await act(async () => button.click()); expect(clicks).toBe(0);
      expect(store.getState().widget.errors.start_date).toContain('Enter the full date');
      await act(async () => button.click()); expect(clicks).toBe(1);
      expect(saved(store) || '').toBe(back); expect(store.getState().widget.errors.start_date ?? []).not.toContain('Enter the full date');
  });
  it('keeps the message and holds every save while the date is half typed', async () => {
      const store = translatedStore(); const input = await mount(store);
      const button = document.createElement('button'); button.className = 'intake-form-save-btn'; host!.append(button);
      let clicks = 0; button.addEventListener('click', () => clicks++);
      await act(async () => report(input, '', true));
      for (let click = 0; click < 3; click++) {
          await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
          expect(store.getState().widget.errors.start_date).toContain('Enter the full date');
          await act(async () => button.click());
          expect(clicks).toBe(0); expect(store.getState().widget.errors.start_date).toContain('Enter the full date');
      }
      await act(async () => report(input, '1985-10-05'));
      expect(store.getState().widget.errors.start_date ?? []).toHaveLength(0);
      await act(async () => button.click()); expect(clicks).toBe(1); expect(saved(store)).toBe('1985-10-05');
  });
  it('shows the message only after the mouse button is up, so the click still meets its button', async () => {
      const store = translatedStore();
      act(() => store.dispatch(setValues({ [ROOT]: { start_date: '1985-10-05' } } as never)));
      const input = await mount(store);
      await act(async () => report(input, '0019-10-05'));
      await act(async () => { input.dispatchEvent(new Event('mousedown', { bubbles: true })); input.dispatchEvent(new Event('focusout', { bubbles: true })); });
      expect(input.value).toBe('1985-10-05'); expect(store.getState().widget.errors.start_date).toBeUndefined();
      await act(async () => { input.dispatchEvent(new Event('mouseup', { bubbles: true })); await new Promise((done) => setTimeout(done, 5)); });
      expect(store.getState().widget.errors.start_date).toContain('Enter the full date');
  });
  /** One click with the mouse. The button moves, and loses the click, if the message changes before the button is up. */
  async function mouseClick(store: WidgetStore, input: HTMLInputElement, button: HTMLButtonElement) {
    const errors = () => JSON.stringify(store.getState().widget.errors.start_date ?? []);
    const before = errors();
    await act(async () => { button.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); input.blur(); });
    const moved = errors() !== before;
    await act(async () => { button.dispatchEvent(new MouseEvent('mouseup', { bubbles: true })); if (!moved) button.click(); await new Promise((done) => setTimeout(done, 5)); });
  }
  async function clickPage(stored?: string) {
    const store = translatedStore();
    if (stored) act(() => store.dispatch(setValues({ [ROOT]: { start_date: stored } } as never)));
    const input = await mount(store); const button = document.createElement('button'); button.className = 'intake-form-save-btn'; host!.append(button);
    const page = { clicks: 0, store, input, click: () => mouseClick(store, input, button), message: () => store.getState().widget.errors.start_date ?? [] };
    button.addEventListener('click', () => page.clicks++);
    act(() => input.focus());
    return page;
  }
  it.each([['short year', '0019-10-05', false], ['deleted parts', '', true]] as const)('lets the second mouse click through after an empty field was left unfinished (%s)', async (_name, typed, badInput) => {
    const page = await clickPage();
    if (!badInput) await act(async () => report(page.input, '1990-10-05'));
    await act(async () => report(page.input, typed, badInput));
    await page.click(); expect(page.clicks).toBe(0); expect(page.message()).toContain('Enter the full date');
    Object.defineProperty(page.input, 'validity', { configurable: true, value: { badInput: false } });
    await page.click(); expect(page.clicks).toBe(1); expect(page.message()).toHaveLength(0); expect(saved(page.store)).toBeFalsy();
  });
  it('lets the first mouse click through when the unfinished parts were deleted after the message', async () => {
    const page = await clickPage();
    await act(async () => report(page.input, '', true)); act(() => page.input.blur());
    expect(page.message()).toContain('Enter the full date');
    act(() => page.input.focus()); Object.defineProperty(page.input, 'validity', { configurable: true, value: { badInput: false } });
    await page.click(); expect(page.clicks).toBe(1); expect(page.message()).toHaveLength(0);
  });
  it('holds the mouse click again when a stored date is left unfinished a second time', async () => {
    const page = await clickPage('1985-10-05');
    for (let time = 0; time < 2; time++) {
      await act(async () => report(page.input, '0019-10-05'));
      await page.click(); expect(page.clicks).toBe(0); expect(page.input.value).toBe('1985-10-05'); expect(page.message()).toContain('Enter the full date');
    }
    await page.click(); expect(page.clicks).toBe(1); expect(saved(page.store)).toBe('1985-10-05'); expect(page.message()).toHaveLength(0);
  });
  it('routes the unfinished-date message to the provider that owns the input', async () => {
    const firstStore = createWidgetStore(); const secondStore = createWidgetStore();
    const first = document.createElement('div'); const second = document.createElement('div');
    document.body.append(first, second);
    installDateEntry(firstStore, { fullDateMessage: 'validation_date_full', translateAction: (a) => translateValidationAction(a, (key) => key === 'validation_date_full' ? 'Enter the full date' : undefined) }, first);
    installDateEntry(secondStore, { fullDateMessage: 'validation_date_full', translateAction: (a) => translateValidationAction(a, (key) => key === 'validation_date_full' ? 'Enter the full date' : undefined) }, second);
    const firstRoot = createRoot(first); const secondRoot = createRoot(second);
    const DateWidget = widgetRegistry.getAll().find((item) => item.widget === 'date')?.component;
    const view = (store: WidgetStore) => createElement(WidgetProvider as never, { store, t: (key: string) => key }, createElement('div', { 'data-widget-id': 'start_date' }, createElement(DateWidget as never, { config: config() })));
    await act(async () => { firstRoot.render(view(firstStore)); secondRoot.render(view(secondStore)); });
    const inputs = document.querySelectorAll<HTMLInputElement>('input[type="date"]');
    await act(async () => report(inputs[1], '0019-10-05'));
    await act(async () => inputs[1].dispatchEvent(new Event('focusout', { bubbles: true })));
    expect(firstStore.getState().widget.errors.start_date).toBeUndefined();
    expect(secondStore.getState().widget.errors.start_date).toContain('Enter the full date');
    await act(async () => { firstRoot.unmount(); secondRoot.unmount(); });
  });
  it('shows the message in a real row dialog and holds its Save once', async () => {
    const store = createWidgetStore();
    host = document.createElement('div'); document.body.append(host); root = createRoot(host);
    installDateEntry(store, { fullDateMessage: 'validation_date_full', translateAction: (a) => translateValidationAction(a, (key) => key === 'validation_date_full' ? 'Enter the full date' : undefined) }, host);
    const table = {
      widget: 'dialog-table', 'widget-id': 'date_rows', 'widget-label': 'Dates', 'widget-data-path': `${ROOT}.date_rows`,
      'widget-data-operations': { add: true, edit: true, remove: true },
      'widget-data-columns': [{
        widget: 'date', 'column-key': 'occurred_on', 'widget-label': 'Date',
        'widget-data-format': { calendar: 'gregory', inputMethod: 'picker', dateFormat: 'YYYY-MM-DD' },
        'widget-data-options': { minDate: '1900-01-01', maxDate: '2026-12-30' },
      }],
    };
    await act(async () => root!.render(createElement(WidgetProvider as never, { store, t: (key: string) => key === 'table.addRecord' ? 'Add New Record' : key }, createElement(DialogTableWidget as never, { config: table }))));
    await act(async () => store.dispatch(setValues({ [ROOT]: { date_rows: [] } } as never)));
    const add = Array.from(host.querySelectorAll('button')).find((button) => /add new record/i.test(button.textContent ?? ''))!;
    await act(async () => add.click());
    const dialog = document.querySelector('.dialog-table-modal') as HTMLElement;
    const input = dialog.querySelector('input[type="date"]') as HTMLInputElement;
    expect(input).toBeTruthy();
    await act(async () => report(input, '0019-10-05'));
    await act(async () => input.dispatchEvent(new Event('focusout', { bubbles: true })));
    await act(async () => {}); expect(Array.from(Object.entries(store.getState().widget.errors)).some(([id, errors]) => id.endsWith('-occurred_on') && errors.includes('Enter the full date'))).toBe(true);
    expect(input.value).toBe('');
    expect(dialog.querySelector('.owt-field-error')?.textContent).toContain('Enter the full date');
    const save = dialog.querySelector('.mt-6 button:last-child') as HTMLButtonElement;
    await act(async () => save.click());
    expect(document.querySelector('.dialog-table-modal')).not.toBeNull();
    await act(async () => save.click());
    expect(document.querySelector('.dialog-table-modal')).toBeNull();
  });
});

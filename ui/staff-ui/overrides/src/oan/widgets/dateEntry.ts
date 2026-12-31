import { setError, setValues } from '@openg2p/registry-widgets';

/**
 * Typing in the browser's date box, for every form, row window and edit window.
 *
 * The browser reports a date after each key. While a year is typed it reports 0001, 0019, 0198; while a part is
 * missing it reports nothing. The package takes the first as 1901, 1919 and draws the box anew, which throws away
 * what is typed. The rule here:
 *   1. While someone types, the page hears only of whole dates, and the message under the box does not change.
 *      A redraw in the middle of a key would put the old date back into the box.
 *   2. When the box is left, or Save is clicked, it is settled once. A whole or empty date stays and the message
 *      goes. An unfinished one gives way to what was there before the typing, with a message, and Save waits once.
 *
 * From package 1.2.0 on, the box is three small text boxes for day, month and year ("parts"); the first one stands
 * for the box here. The package tells the page of every whole date on the way, also of a new day with the old year,
 * and drops an unfinished date without a word. So what the page held before the typing is kept and put back.
 */
type Action = { type?: unknown; payload?: { widgetId?: unknown; errors?: unknown } };
type DateStore = { dispatch: (action: unknown) => unknown; getState: () => { widget: { errors?: Record<string, string[]>; values?: Record<string, unknown> } } };
type Options = { message: string; translateAction?: (action: unknown) => unknown };
type Entry = { store: DateStore; message: string };
/** The message of one field. `shown`: it stands there. `seen`: a save waited for it. `done`: it goes when the mouse button is up. */
type Hold = { input: HTMLInputElement; shown: boolean; seen: boolean; done: boolean; latest?: unknown };

/** The class the package gives the three parts of a date. */
const PART = 'owt-date-segment';

const roots = new Map<Element, Entry>();
const holds = new WeakMap<object, Map<string, Hold>>();
/** The date the page held before the typing began. */
const typedOver = new WeakMap<HTMLInputElement, string>();
/** The same for a box of parts: what each value of the page was that the typing has changed. */
const changedBy = new WeakMap<HTMLInputElement, Map<string, Change>>();
type Change = { path: string[]; before: unknown };
/** The box of parts a key is being pressed in, while the package reports it. */
let typingIn: HTMLInputElement | undefined;
let listening = false;
let speaking = false;
let mouseDown = false;

export function installDateEntry(store: DateStore, options: Options, root?: Element): void {
    if (root) {
        roots.set(root, { store, message: options.message });
        root.setAttribute('data-oan-date-store', '');
    }
    if (!holds.has(store)) {
        holds.set(store, new Map());
        const original = store.dispatch.bind(store);
        store.dispatch = (raw: unknown) => {
            const action = (options.translateAction?.(raw) ?? raw) as Action;
            const id = action?.payload?.widgetId;
            if (action?.type === 'widget/setValue' || action?.type === 'widget/setValues') watch(store, action);
            if (action?.type !== 'widget/setError' || typeof id !== 'string') return original(action);
            const hold = speaking ? undefined : heldField(store, id);
            if (hold) {
                hold.latest = action;
                return action;
            }
            // The package sets the same range error again on every redraw, without end.
            const next = action.payload?.errors;
            const present = store.getState().widget.errors?.[id];
            if (present && Array.isArray(next) && present.length === next.length && present.every((text, index) => text === next[index])) return action;
            return original(action);
        };
    }
    if (listening || typeof document === 'undefined') return;
    listening = true;
    for (const name of ['input', 'change']) document.addEventListener(name, typing, true);
    document.addEventListener('keydown', (event) => { if (/^\d$/.test(event.key)) typingParts(dateInput(event.target)); }, true);
    document.addEventListener('focusout', (event) => {
        const input = dateInput(event.target);
        // From one part to the next is still the same box. Its calendar button is not: the calendar opens on the date that stays.
        if (input && !(isParts(input) && dateInput(event.relatedTarget) === input)) settle(input);
    }, true);
    document.addEventListener('mousedown', () => { mouseDown = true; }, true);
    for (const up of MOUSE_UP) document.addEventListener(up, () => { mouseDown = false; }, true);
    document.addEventListener('pointerup', greySave, true);
    document.addEventListener('keydown', greySave, true);
    document.addEventListener('click', save, true);
}

function dateInput(target: EventTarget | null): HTMLInputElement | null {
    if (!(target instanceof HTMLInputElement)) return null;
    if (isParts(target)) return partsOf(target)[0];
    return target.type === 'date' ? target : null;
}
function isParts(input: HTMLInputElement): boolean {
    return input.classList.contains(PART);
}
function partsOf(input: HTMLInputElement): HTMLInputElement[] {
    return Array.from(input.parentElement?.querySelectorAll<HTMLInputElement>(`input.${PART}`) ?? [input]);
}
/** The date in the box as YYYY-MM-DD, '' when there is none or it is not a whole, real date. */
function dateIn(input: HTMLInputElement): string {
    if (!isParts(input)) return input.value;
    const part = (name: string) => partsOf(input).find((one) => one.placeholder === name)?.value ?? '';
    const [year, month, day] = [part('YYYY'), part('MM').padStart(2, '0'), part('DD').padStart(2, '0')];
    const date = `${year}-${month}-${day}`;
    const real = new Date(`${date}T00:00:00Z`);
    return /^[1-9]\d{3}$/.test(year) && !Number.isNaN(real.getTime()) && real.toISOString().startsWith(date) ? date : '';
}
function idOf(input: HTMLInputElement): string | undefined {
    return input.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
}
function isUnfinished(input: HTMLInputElement): boolean {
    if (isParts(input)) return !dateIn(input) && partsOf(input).some((part) => part.value !== '');
    return /^0\d{3}-/.test(input.value) || (input.value === '' && input.validity.badInput);
}
/** The form a box belongs to. A row or edit window is drawn outside its form and is found by its field. */
function entryFor(node: Element): Entry | undefined {
    for (const root of roots.keys()) if (!root.isConnected) roots.delete(root);
    const local = node.closest('[data-oan-date-store]');
    if (local && roots.has(local)) return roots.get(local);
    const all = Array.from(roots.entries());
    for (let ancestor: Element | null = node; ancestor; ancestor = ancestor.parentElement) {
        const id = (ancestor as HTMLElement).dataset?.widgetId;
        const matches = id ? all.filter(([root]) =>
            Array.from(root.querySelectorAll<HTMLElement>('[data-widget-id]')).some((field) => field.dataset.widgetId === id)) : [];
        if (matches.length === 1) return matches[0][1];
    }
    return all.length === 1 ? all[0][1] : undefined;
}

function typing(event: Event): void {
    const input = dateInput(event.target);
    if (!input) return;
    if (isParts(input)) return typingParts(input);
    // React keeps the date the page holds in the box's value attribute.
    if (!typedOver.has(input)) typedOver.set(input, input.defaultValue);
    if (isUnfinished(input)) event.stopImmediatePropagation();
}
function typingParts(input: HTMLInputElement | null): void {
    if (!input || !isParts(input)) return;
    if (!changedBy.has(input)) {
        changedBy.set(input, new Map());
        // These boxes keep what is typed when the page is redrawn, and the edit window's Save is grey while there is a message.
        const entry = entryFor(input);
        const id = idOf(input);
        if (entry && id) finish(entry.store, id);
    }
    typingIn = input;
    setTimeout(() => { typingIn = undefined; });
}
/** Notes what the values were that a key in a box of parts changes, and lets the message go when a date is picked. */
function watch(store: DateStore, action: Action): void {
    const payload = action.payload as Record<string, unknown> | undefined;
    const next = action.type === 'widget/setValue' ? { [String(payload?.widgetId)]: payload?.value } : payload;
    const values = store.getState().widget.values ?? {};
    const input = typingIn;
    if (!input) {
        for (const [id, hold] of holds.get(store) ?? []) {
            if (isParts(hold.input) && next && id in next && next[id] !== values[id]) finish(store, id);
        }
        return;
    }
    const own = entryFor(input);
    const before = changedBy.get(input);
    if (own?.store !== store || !before) return;
    const compare = (now: unknown, then: unknown, path: string[]): void => {
        if (now === then) return;
        if (isRecord(now) && isRecord(then)) {
            for (const key of Object.keys(now)) compare(now[key], then[key], [...path, key]);
        } else if (!before.has(path.join('\n'))) before.set(path.join('\n'), { path, before: then });
    };
    compare(next, values, []);
}
function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}
/** Puts back what the page held before the typing in this box. */
function putBack(store: DateStore, changes: Map<string, Change>): void {
    const put = (at: unknown, [key, ...rest]: string[], before: unknown): Record<string, unknown> => {
        const held = isRecord(at) ? at : {};
        return { ...held, [key]: rest.length ? put(held[key], rest, before) : before };
    };
    let values = store.getState().widget.values ?? {};
    for (const { path, before } of changes.values()) values = put(values, path, before);
    const changed = Array.from(changes.values(), ({ path }) => [path[0], values[path[0]]]);
    if (changed.length) store.dispatch(setValues(Object.fromEntries(changed) as never));
}
function report(input: HTMLInputElement): void {
    input.dispatchEvent(new Event('input', { bubbles: true }));
    typedOver.delete(input);
}
function settle(input: HTMLInputElement): void {
    const entry = entryFor(input);
    const id = idOf(input);
    const changes = changedBy.get(input);
    const before = typedOver.get(input);
    typedOver.delete(input);
    changedBy.delete(input);
    if (!entry || !id) return;
    if (isUnfinished(input)) {
        if (isParts(input)) putBack(entry.store, changes ?? new Map());
        // The prototype's setter, as a user's change: React keeps its own on the box to notice what the page wrote.
        else {
            Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set?.call(input, before ?? input.defaultValue);
            report(input);
        }
        const hold: Hold = heldField(entry.store, id) ?? { input, shown: false, seen: false, done: false };
        Object.assign(hold, { shown: false, seen: false, done: false });
        holds.get(entry.store)?.set(id, hold);
        afterMouseUp(() => show(entry, id, hold));
    } else if (changes || before !== undefined) {
        // When every part is deleted, the browser reports only the first.
        if (!isParts(input) && !input.value && input.defaultValue) report(input);
        finish(entry.store, id);
    }
}

function heldField(store: DateStore, id: string): Hold | undefined {
    const hold = holds.get(store)?.get(id);
    if (hold && !hold.input.isConnected) holds.get(store)?.delete(id);
    return hold?.input.isConnected ? hold : undefined;
}
function show(entry: Entry, id: string, hold: Hold): void {
    if (hold.done || heldField(entry.store, id) !== hold) return;
    speaking = true;
    entry.store.dispatch(setError({ widgetId: id, errors: [entry.message] }));
    speaking = false;
    hold.shown = true;
}
/** The message goes, and what the package had to say about the field meanwhile comes in its place. */
function finish(store: DateStore, id: string): void {
    const hold = heldField(store, id);
    if (!hold) return;
    hold.done = true;
    afterMouseUp(() => {
        if (!hold.done || heldField(store, id) !== hold) return;
        holds.get(store)?.delete(id);
        store.dispatch(hold.latest ?? setError({ widgetId: id, errors: [] }));
    });
}
/** A Save that turned grey under the mouse, because the earlier date came back, gets no mouseup, only a pointerup. */
const MOUSE_UP = ['pointerup', 'mouseup'];
/** A message that comes or goes between mouse down and mouse up moves the button away from the click. */
function afterMouseUp(run: () => void): void {
    if (!mouseDown) return run();
    const once = new AbortController();
    for (const up of MOUSE_UP) document.addEventListener(up, () => { once.abort(); setTimeout(run); }, { capture: true, signal: once.signal });
}

/** True when a save must wait: once after an unfinished date was taken back. */
function mustWait(input: HTMLInputElement, entry: Entry, id: string): boolean {
    settle(input);
    const hold = heldField(entry.store, id);
    if (!hold) return false;
    if (hold.done || hold.seen) {
        finish(entry.store, id);
        return false;
    }
    hold.seen = true;
    show(entry, id, hold);
    return true;
}
/** True when the date itself is refused, such as one outside its limits. Leaving the box checks it afresh. */
function isRefused(input: HTMLInputElement, entry: Entry, id: string): boolean {
    const refused = () => Boolean(entry.store.getState().widget.errors?.[id]?.length);
    if (!refused() || !dateIn(input) || input.disabled || input.readOnly) return false;
    // The box of parts keeps its message right by itself.
    if (isParts(input)) return true;
    const before = document.activeElement;
    input.focus({ preventScroll: true });
    input.blur();
    if (refused()) return true;
    if (before instanceof HTMLElement) before.focus({ preventScroll: true });
    return false;
}
/** The part of the page a button saves: a section, a row window, or the whole form. */
function savedBy(button: Element): ParentNode | undefined {
    const next = button.closest('.intake-form-save-btn');
    if (next) return next.closest('.intake-form-accordion-item') ?? document;
    const parent = button.parentElement;
    if (parent?.lastElementChild !== button) return undefined;
    if (parent.matches('.edit-controls-container .edit-controls-buttons')) return button.closest('.section') ?? document;
    const dialog = button.closest('.dialog-table-modal');
    if (dialog && parent.classList.contains('mt-6')) return dialog;
    const submit = document.querySelector('.intake-form-accordion-content') &&
        parent.matches('div.flex.gap-4.w-full.justify-center') && button.closest('.fixed.inset-0');
    return submit || parent.matches('.pt-2.gap-3') ? document : undefined;
}
/**
 * From 1.2.0 on, an edit window's Save is grey while there is a message, and gets no click: pressing it is the save that
 * waits. The Tab key passes over it, so there the message goes with the Tab from the button before it.
 */
function greySave(event: Event): void {
    const tab = event instanceof KeyboardEvent;
    if (tab && (event.key !== 'Tab' || event.shiftKey)) return;
    const pressed = (event.target as Element | null)?.closest?.('button');
    const button = (tab ? pressed?.nextElementSibling : pressed) as HTMLButtonElement | null | undefined;
    const scope = button?.disabled ? savedBy(button) : undefined;
    for (const input of Array.from(scope?.querySelectorAll<HTMLInputElement>(`input.${PART}`) ?? [])) {
        const entry = entryFor(input);
        const id = idOf(input);
        if (!entry || !id || dateInput(input) !== input || !heldField(entry.store, id)?.shown) continue;
        if (tab) finish(entry.store, id);
        else setTimeout(() => finish(entry.store, id)); // after this press
    }
}
function save(event: Event): void {
    const button = (event.target as Element | null)?.closest?.('button');
    const scope = button ? savedBy(button) : undefined;
    for (const input of Array.from(scope?.querySelectorAll<HTMLInputElement>(`input[type="date"], input.${PART}`) ?? [])) {
        if (dateInput(input) !== input) continue;
        const entry = entryFor(input);
        const id = idOf(input);
        if (!entry || !id || !(mustWait(input, entry, id) || isRefused(input, entry, id))) continue;
        event.preventDefault();
        event.stopImmediatePropagation();
        input.closest<HTMLElement>('[data-widget-id]')?.scrollIntoView?.({ behavior: 'smooth', block: 'center' });
        // In a part that has the focus already, a click selects nothing, and new digits push the old ones along.
        if (!isParts(input)) input.focus({ preventScroll: true });
        return;
    }
}

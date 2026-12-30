import { setError } from '@openg2p/registry-widgets';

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
 */
type Action = { type?: unknown; payload?: { widgetId?: unknown; errors?: unknown } };
type DateStore = { dispatch: (action: unknown) => unknown; getState: () => { widget: { errors?: Record<string, string[]> } } };
type Options = { message: string; translateAction?: (action: unknown) => unknown };
type Entry = { store: DateStore; message: string };
/** The message of one field. `seen`: a save waited for it. `done`: it goes when the mouse button is up. */
type Hold = { input: HTMLInputElement; seen: boolean; done: boolean; latest?: unknown };

const roots = new Map<Element, Entry>();
const holds = new WeakMap<object, Map<string, Hold>>();
/** The date the page held before the typing began. */
const typedOver = new WeakMap<HTMLInputElement, string>();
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
    document.addEventListener('focusout', (event) => { const input = dateInput(event.target); if (input) settle(input); }, true);
    document.addEventListener('mousedown', () => { mouseDown = true; }, true);
    for (const up of MOUSE_UP) document.addEventListener(up, () => { mouseDown = false; }, true);
    document.addEventListener('click', save, true);
}

function dateInput(target: EventTarget | null): HTMLInputElement | null {
    return target instanceof HTMLInputElement && target.type === 'date' ? target : null;
}
function idOf(input: HTMLInputElement): string | undefined {
    return input.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
}
function isUnfinished(input: HTMLInputElement): boolean {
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
    // React keeps the date the page holds in the box's value attribute.
    if (!typedOver.has(input)) typedOver.set(input, input.defaultValue);
    if (isUnfinished(input)) event.stopImmediatePropagation();
}
function report(input: HTMLInputElement): void {
    input.dispatchEvent(new Event('input', { bubbles: true }));
    typedOver.delete(input);
}
function settle(input: HTMLInputElement): void {
    const entry = entryFor(input);
    const id = idOf(input);
    const before = typedOver.get(input);
    typedOver.delete(input);
    if (!entry || !id) return;
    if (isUnfinished(input)) {
        // The prototype's setter, as a user's change: React keeps its own on the box to notice what the page wrote.
        Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set?.call(input, before ?? input.defaultValue);
        report(input);
        const hold: Hold = heldField(entry.store, id) ?? { input, seen: false, done: false };
        Object.assign(hold, { seen: false, done: false });
        holds.get(entry.store)?.set(id, hold);
        afterMouseUp(() => show(entry, id, hold));
    } else if (before !== undefined) {
        // When every part is deleted, the browser reports only the first.
        if (!input.value && input.defaultValue) report(input);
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
    if (!refused() || !input.value || input.disabled || input.readOnly) return false;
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
function save(event: Event): void {
    const button = (event.target as Element | null)?.closest?.('button');
    const scope = button ? savedBy(button) : undefined;
    for (const input of Array.from(scope?.querySelectorAll<HTMLInputElement>('input[type="date"]') ?? [])) {
        const entry = entryFor(input);
        const id = idOf(input);
        if (!entry || !id || !(mustWait(input, entry, id) || isRefused(input, entry, id))) continue;
        event.preventDefault();
        event.stopImmediatePropagation();
        input.closest<HTMLElement>('[data-widget-id]')?.scrollIntoView?.({ behavior: 'smooth', block: 'center' });
        input.focus({ preventScroll: true });
        return;
    }
}

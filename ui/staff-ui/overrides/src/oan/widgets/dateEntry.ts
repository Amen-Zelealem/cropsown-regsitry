import { setError } from '@openg2p/registry-widgets';

type DateStore = { dispatch: (action: unknown) => unknown; getState: () => { widget: { errors?: Record<string, string[]> } } };
type Options = { translateAction: (action: unknown) => unknown; fullDateMessage: string };
const wrapped = new WeakSet<object>();
type Entry = { store: DateStore; options: Options };
const roots = new Map<Element, Entry>();
let listenersInstalled = false;

function sameMessages(a: unknown, b: unknown): boolean {
    return Array.isArray(a) && Array.isArray(b) && a.length === b.length && a.every((message, index) => message === b[index]);
}
function parts(action: unknown): { type?: unknown; payload?: { widgetId?: unknown; errors?: unknown } } {
    return action as { type?: unknown; payload?: { widgetId?: unknown; errors?: unknown } };
}

export function installDateEntry(store: DateStore, options: Options, root?: Element): void {
    if (root) {
        roots.set(root, { store, options });
        root.setAttribute('data-oan-date-store', '');
    }
    if (!wrapped.has(store)) {
        const original = store.dispatch.bind(store);
        store.dispatch = (action: unknown) => {
            if (keepsMessage(store, action)) return action;
            const translated = options.translateAction(action);
            const actionParts = parts(translated);
            const id = actionParts.payload?.widgetId;
            if (actionParts.type === 'widget/setError' && typeof id === 'string' &&
                sameMessages(store.getState().widget.errors?.[id], actionParts.payload?.errors)) return translated;
            return original(translated);
        };
        wrapped.add(store);
    }
    if (listenersInstalled || typeof document === 'undefined') return;
    listenersInstalled = true;
    document.addEventListener('input', holdUnfinished, true);
    document.addEventListener('change', holdUnfinished, true);
    document.addEventListener('focusout', leaveDate, true);
    document.addEventListener('mousedown', () => { mouseDown = true; }, true);
    document.addEventListener('mouseup', () => { mouseDown = false; }, true);
    document.addEventListener('click', guardSave, true);
}

function entryFor(node: Element | null): Entry | undefined {
    for (const root of roots.keys()) if (!root.isConnected) roots.delete(root);
    const localRoot = node?.closest('[data-oan-date-store]');
    const local = localRoot ? roots.get(localRoot) : undefined;
    if (local) return local;
    for (let ancestor = node; ancestor; ancestor = ancestor.parentElement) {
        const id = (ancestor as HTMLElement).dataset?.widgetId;
        if (!id) continue;
        const matches = Array.from(roots.entries()).filter(([root]) =>
            Array.from(root.querySelectorAll<HTMLElement>('[data-widget-id]')).some((field) => field.dataset.widgetId === id));
        if (matches.length === 1) return matches[0][1];
    }
    const connected = Array.from(roots.entries());
    return connected.length === 1 ? connected[0][1] : undefined;
}
// A box that is left with an unfinished date gets back the date from before it was entered. While day and month are
// typed the browser already reports whole dates with the old year, so the page may hold a mixture by then.
type Visit = { before: string; last: string; partial: boolean };
type Hold = { input: HTMLInputElement; seen: boolean; shown: boolean; over: boolean; latest?: unknown };
const visits = new WeakMap<HTMLInputElement, Visit>();
const holds = new WeakMap<object, Map<string, Hold>>();
let mouseDown = false;

function heldField(store: DateStore, id: unknown): Hold | undefined {
    const hold = typeof id === 'string' ? holds.get(store)?.get(id) : undefined;
    if (hold?.input.isConnected) return hold;
    if (hold) holds.get(store)?.delete(id as string);
    return undefined;
}
/** The message stays until the date is finished or cleared: the package clears it whenever the box is left. */
function keepsMessage(store: DateStore, action: unknown): boolean {
    const { type, payload } = (action ?? {}) as { type?: unknown; payload?: { widgetId?: unknown } };
    const hold = type === 'widget/setError' ? heldField(store, payload?.widgetId) : undefined;
    if (hold) hold.latest = action;
    return !!hold;
}
function release(store: DateStore, id: string): void {
    const hold = heldField(store, id);
    if (!hold) return;
    hold.over = true;
    const clear = () => {
        if (!hold.over || holds.get(store)?.get(id) !== hold) return;
        holds.get(store)?.delete(id);
        store.dispatch(hold.latest ?? setError({ widgetId: id, errors: [] }));
    };
    // A message that goes away between mouse down and mouse up moves the button away from the click.
    if (mouseDown) document.addEventListener('mouseup', () => setTimeout(clear), { once: true, capture: true });
    else clear();
}
function showMessage(entry: Entry, id: string, hold: Hold): void {
    if (hold.shown || heldField(entry.store, id) !== hold) return;
    hold.shown = true;
    holds.get(entry.store)?.delete(id);
    entry.store.dispatch(setError({ widgetId: id, errors: [entry.options.fullDateMessage] }));
    holds.get(entry.store)?.set(id, hold);
}

function dateInput(target: EventTarget | null): HTMLInputElement | null {
    return target instanceof HTMLInputElement && target.type === 'date' ? target : null;
}
function isUnfinished(input: HTMLInputElement): boolean {
    return /^0\d{3}-/.test(input.value) || (input.value === '' && input.validity.badInput);
}
function idOf(input: HTMLInputElement): string | undefined {
    return input.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
}
function report(input: HTMLInputElement): void {
    input.dispatchEvent(new Event('input', { bubbles: true }));
}

/** The typing since the box was last left. React keeps the date the page holds in the box's value attribute. */
function visitOf(input: HTMLInputElement): Visit {
    const visit = visits.get(input) ?? { before: input.defaultValue, last: input.defaultValue, partial: false };
    visits.set(input, visit);
    return visit;
}
function holdUnfinished(event: Event): void {
    const input = dateInput(event.target);
    if (!input) return;
    const visit = visitOf(input);
    if (isUnfinished(input)) {
        visit.partial = true;
        event.stopImmediatePropagation();
        return;
    }
    Object.assign(visit, { last: input.value, partial: false });
    const entry = entryFor(input);
    const id = idOf(input);
    if (entry && id) release(entry.store, id);
}
function leaveDate(event: Event): void {
    const input = dateInput(event.target);
    if (!input) return;
    settle(input);
    visits.delete(input);
}
function settle(input: HTMLInputElement): void {
    const visit = visitOf(input);
    const entry = entryFor(input);
    const id = idOf(input);
    if (!entry || !id) return;
    if (input.value === '' && !input.validity.badInput) {
        // Every part was deleted. The browser reported only the first deletion, so the empty box is reported now.
        if (visit.last || heldField(entry.store, id)) report(input);
        return;
    }
    if (!visit.partial && !isUnfinished(input)) return;
    if (visit.before || visit.last) {
        // The prototype's setter, as a user's change: React keeps its own on the box to notice what the page wrote.
        Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set?.call(input, visit.before);
        report(input);
    }
    const held = heldField(entry.store, id);
    if (held) {
        // Left unfinished once more, with the message still there: the next save waits again.
        if (held.over) Object.assign(held, { over: false, seen: false });
        return;
    }
    const hold: Hold = { input, seen: false, shown: false, over: false };
    if (!holds.has(entry.store)) holds.set(entry.store, new Map());
    holds.get(entry.store)?.set(id, hold);
    // A message that appears between mouse down and mouse up moves the button away from the click.
    if (mouseDown) document.addEventListener('mouseup', () => setTimeout(() => showMessage(entry, id, hold)), { once: true, capture: true });
    else showMessage(entry, id, hold);
}
/** True when a save must wait: always while the date is half typed, once after the earlier date came back. */
function mustWait(input: HTMLInputElement, entry: Entry, id: string): boolean {
    if (isUnfinished(input)) settle(input);
    const hold = heldField(entry.store, id);
    if (!hold) return false;
    if ((hold.seen || hold.over) && !isUnfinished(input)) {
        release(entry.store, id);
        return false;
    }
    hold.seen = true;
    showMessage(entry, id, hold);
    return true;
}
function saveKind(button: Element): Element | 'document' | undefined {
    const next = button.closest('.intake-form-save-btn');
    if (next) return next.closest('.intake-form-accordion-item') ?? next.parentElement ?? 'document';
    const edit = button.closest('.edit-controls-container .edit-controls-buttons');
    if (edit && edit.lastElementChild === button) return button.closest('.section') ?? 'document';
    const dialog = button.closest('.dialog-table-modal');
    if (dialog && button.parentElement?.classList.contains('mt-6') && button.parentElement.lastElementChild === button) return dialog;
    const parent = button.parentElement;
    if (parent?.classList.contains('pt-2') && parent.classList.contains('gap-3') && parent.lastElementChild === button) return 'document';
    if (document.querySelector('.intake-form-accordion-content') && parent?.matches('div.flex.gap-4.w-full.justify-center') &&
        parent.lastElementChild === button && button.closest('.fixed.inset-0')) return 'document';
    return undefined;
}
function cancel(event: Event): void { event.preventDefault(); event.stopPropagation(); event.stopImmediatePropagation(); }
function blockDateErrors(event: Event, scope: Element | 'document'): boolean {
    const before = document.activeElement;
    const fields = scope === 'document' ? Array.from(document.querySelectorAll<HTMLElement>('[data-widget-id]')) :
        Array.from(scope.querySelectorAll<HTMLElement>('[data-widget-id]'));
    for (const field of fields) {
        const input = field.querySelector<HTMLInputElement>('input[type="date"]');
        const owner = entryFor(input ?? field);
        const id = field.dataset.widgetId ?? '';
        if (!input || !owner || !id) continue;
        if (mustWait(input, owner, id)) {
            cancel(event);
            field.scrollIntoView?.({ behavior: 'smooth', block: 'center' });
            input.focus({ preventScroll: true });
            return true;
        }
        const errors = owner.store.getState().widget.errors?.[id];
        if (!errors?.length || !input.value || input.disabled || input.readOnly) continue;
        input.focus({ preventScroll: true });
        input.blur();
        if (!owner.store.getState().widget.errors?.[id]?.length) continue;
        cancel(event);
        field.scrollIntoView?.({ behavior: 'smooth', block: 'center' });
        input.focus({ preventScroll: true });
        return true;
    }
    if (before instanceof HTMLElement && before !== document.activeElement) before.focus({ preventScroll: true });
    return false;
}
function guardSave(event: Event): void {
    const button = (event.target as Element | null)?.closest?.('button');
    if (!button) return;
    const scope = saveKind(button);
    if (scope) blockDateErrors(event, scope);
}


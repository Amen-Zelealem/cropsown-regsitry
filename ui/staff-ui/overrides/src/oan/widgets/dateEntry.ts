import { setError } from '@openg2p/registry-widgets';

type DateStore = { dispatch: (action: unknown) => unknown; getState: () => { widget: { errors?: Record<string, string[]> } } };
type Options = { translateAction: (action: unknown) => unknown; fullDateMessage: string };
const wrapped = new WeakSet<object>();
const roots = new Map<Element, { store: DateStore; options: Options }>();
const unfinished = new WeakSet<HTMLInputElement>();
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
    document.addEventListener('focusout', reportUnfinished, true);
    document.addEventListener('click', guardSave, true);
}

function entryFor(node: Element | null): { store: DateStore; options: Options } | undefined {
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
function dateInput(target: EventTarget | null): HTMLInputElement | null {
    return target instanceof HTMLInputElement && target.type === 'date' ? target : null;
}
function isUnfinished(input: HTMLInputElement): boolean {
    return /^0\d{3}-/.test(input.value) || (input.value === '' && input.validity.badInput);
}
function idOf(input: HTMLInputElement): string | undefined {
    return input.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
}
function showFullDateMessage(input: HTMLInputElement, afterBlur = false): void {
    const owner = entryFor(input);
    const id = idOf(input);
    if (!owner || !id) return;
    queueMicrotask(() => {
        if ((afterBlur || unfinished.has(input)) && input.isConnected && entryFor(input) === owner)
            owner.store.dispatch(setError({ widgetId: id, errors: [owner.options.fullDateMessage] }));
    });
}
function holdUnfinished(event: Event): void {
    const input = dateInput(event.target);
    if (!input) return;
    if (isUnfinished(input)) { unfinished.add(input); event.stopImmediatePropagation(); }
    else unfinished.delete(input);
}
function reportUnfinished(event: Event): void {
    const input = dateInput(event.target);
    if (!input || (!unfinished.has(input) && !isUnfinished(input))) return;
    if (input.value === '' && !input.validity.badInput) {
        // Every part was deleted. The browser reported only the first deletion, so the empty box is reported now.
        const entry = entryFor(input);
        const id = idOf(input);
        if (entry && id && entry.store.getState().widget.errors?.[id]?.length) entry.store.dispatch(setError({ widgetId: id, errors: [] }));
        unfinished.delete(input);
        input.dispatchEvent(new Event('input', { bubbles: true }));
        return;
    }
    unfinished.add(input);
    showFullDateMessage(input);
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
        if (!input || !owner) continue;
        if (isUnfinished(input)) {
            unfinished.add(input);
            showFullDateMessage(input);
            cancel(event);
            field.scrollIntoView?.({ behavior: 'smooth', block: 'center' });
            input.focus({ preventScroll: true });
            return true;
        }
        if (unfinished.has(input)) {
            showFullDateMessage(input, true);
            unfinished.delete(input);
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


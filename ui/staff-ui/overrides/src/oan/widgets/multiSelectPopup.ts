// The open list of the widget library's MultiSelectWidget ("multi-select"), for example Cluster / non cluster
// status and Land preparation method in the crop row dialogs.
//
// Upstream draws the list in document.body with fixed coordinates taken from its field when it opens, and
// works them out again only on a window resize. It closes on a mousedown outside it or on a scroll outside
// it, never on a tick. In Add sowing and Add harvest a tick on Cluster / non cluster status shows the rest
// of the row, the centred dialog grows and the field moves up, but the list stays where it was, over other
// fields. These helpers let OanMultiSelectWidget close the list after a change and, while it is open, move it
// with its field.

// Upstream listens for scroll on window in the capture phase and closes when the target is not inside the
// list. A scroll event on the field itself reaches that listener and closes the list, and nothing else.
export function closeList(field: EventTarget | null | undefined): void {
    field?.dispatchEvent(new Event('scroll'));
}

// The open list, as upstream draws it: a fixed panel straight in document.body (its class is
// "<theme> fixed z-[200] owt-shadow-lg"). If a later version draws it otherwise, the list only stops following
// its field; closing after a tick does not depend on it.
export const OPEN_LIST = 'body > div.fixed.owt-shadow-lg';

// Upstream works the place of the open list out again on a window resize. Nothing is sent while no list is
// open, so a growing dialog does not tell the whole page that the window changed size.
type Page = { querySelector(selector: string): unknown };

export const listIsOpen = (page: Page | null | undefined): boolean => Boolean(page?.querySelector(OPEN_LIST));

export function placeListAgain(view: (EventTarget & { document?: Page }) | null | undefined): boolean {
    if (!view || !listIsOpen(view.document)) return false;
    view.dispatchEvent(new Event('resize'));
    return true;
}

type Place = { top: number; left: number; width: number };

// Whether the field has moved or changed width since the list was placed (a pixel or more).
export function moved(before: Place | null, now: Place): boolean {
    if (!before) return false;
    return Math.abs(before.top - now.top) >= 1 || Math.abs(before.left - now.left) >= 1 || Math.abs(before.width - now.width) >= 1;
}

// A change of the value, not the first value the field is shown with. Values are compared as lists of
// strings, so a list made again with the same items is no change.
export function changed(before: unknown, now: unknown): boolean {
    const list = (value: unknown) => (value === null || value === undefined ? [] : Array.isArray(value) ? value : [value]).map(String);
    const a = list(before);
    const b = list(now);
    return a.length !== b.length || a.some((item, index) => item !== b[index]);
}

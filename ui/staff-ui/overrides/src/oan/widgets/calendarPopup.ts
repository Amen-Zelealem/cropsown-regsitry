// Keeps the open calendar popup of the widget library's
// MultiCalendarDatePicker (Ethiopian calendar dates) from being clipped.
//
// Upstream renders the popup as an absolutely positioned child of the field, so
// an ancestor with overflow (the Add/Edit dialog body, a table scroller) cuts
// it off, and a transformed ancestor traps its stacking. Every date entry that
// shows this popup (the registered "date" widget in plain forms and dialog
// fields, and inline table cells) renders the same element, so it is fixed here
// once. The mounted popup is promoted to the browser top layer (manual popover),
// which no ancestor can clip or stack over, and placed with viewport ("fixed")
// coordinates under, or above when there is no room, its field button. Browsers
// without the popover API get the same placement as plain fixed positioning.
// The popup is not moved in the DOM, so the picker's own outside-click
// handling, focus order, keyboard use, value and validation are untouched.
// Native date inputs (Gregorian) use the browser's own popup.

const SELECTOR = '[role="dialog"][aria-label="Calendar"]';
const GAP = 4;
const MARGIN = 8;
const Z_INDEX = 1000;

type PopoverElement = HTMLElement & { showPopover?: () => void };

// Puts the popup in the top layer. Returns false when the browser has no popover API.
function promote(popup: PopoverElement): boolean {
    if (typeof popup.showPopover !== 'function') return false;
    try {
        if (popup.getAttribute('popover') !== 'manual') popup.setAttribute('popover', 'manual');
        if (!popup.matches(':popover-open')) popup.showPopover();
        return true;
    } catch {
        // A popover that is not open is display:none; drop the attribute so the
        // fixed-position fallback stays visible.
        popup.removeAttribute('popover');
        return false;
    }
}

// Fallback only. A transform, filter, perspective, contain or will-change on an
// ancestor makes it the containing block of fixed descendants, so top/left are
// relative to it and not to the viewport. Returns that ancestor's origin.
function containingBlockOrigin(popup: HTMLElement) {
    for (let el = popup.parentElement; el && el !== document.documentElement; el = el.parentElement) {
        const cs = getComputedStyle(el);
        const willChange = cs.willChange || '';
        const contain = cs.contain || '';
        const creates =
            (cs.transform && cs.transform !== 'none') ||
            (cs.perspective && cs.perspective !== 'none') ||
            (cs.filter && cs.filter !== 'none') ||
            ((cs as CSSStyleDeclaration & { backdropFilter?: string }).backdropFilter || 'none') !== 'none' ||
            /transform|perspective|filter/.test(willChange) ||
            /paint|layout|strict|content/.test(contain);
        if (creates) {
            const r = el.getBoundingClientRect();
            return { x: r.left + el.clientLeft, y: r.top + el.clientTop };
        }
    }
    return { x: 0, y: 0 };
}

function place(popup: HTMLElement) {
    const field = popup.parentElement;
    if (!field) return;
    const inTopLayer = promote(popup);
    const s = popup.style;
    // Measure the natural size: drop the limits set by an earlier placement, so
    // a popup capped in a small viewport grows back after a resize or scroll.
    s.maxHeight = '';
    s.overflowY = '';
    s.maxWidth = `${window.innerWidth - 2 * MARGIN}px`;
    // Reset the popover user-agent styles (centered via margin/inset, own color).
    s.margin = '0';
    s.color = 'inherit';
    const anchor = field.getBoundingClientRect();
    const box = popup.getBoundingClientRect();
    const origin = inTopLayer ? { x: 0, y: 0 } : containingBlockOrigin(popup);
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const width = Math.min(box.width, vw - 2 * MARGIN);

    const below = vh - anchor.bottom - GAP - MARGIN;
    const above = anchor.top - GAP - MARGIN;
    const fitsBelow = box.height <= below;
    const placeAbove = !fitsBelow && above > below;
    const room = Math.max(placeAbove ? above : below, 0);
    const height = Math.min(box.height, room);

    const top = placeAbove ? anchor.top - GAP - height : anchor.bottom + GAP;
    const left = Math.max(MARGIN, Math.min(anchor.left, vw - MARGIN - width));

    s.position = 'fixed';
    s.top = `${Math.round(top - origin.y)}px`;
    s.left = `${Math.round(left - origin.x)}px`;
    s.right = 'auto';
    s.bottom = 'auto';
    s.zIndex = String(Z_INDEX);
    if (height < box.height) {
        s.maxHeight = `${Math.floor(height)}px`;
        s.overflowY = 'auto';
    }
}

export function installCalendarPopupPlacement(): () => void {
    if (typeof document === 'undefined' || typeof MutationObserver === 'undefined') return () => undefined;

    const open = new Set<HTMLElement>();
    const reposition = () => open.forEach(place);

    const scan = () => {
        document.querySelectorAll<HTMLElement>(SELECTOR).forEach((popup) => {
            if (!open.has(popup)) {
                open.add(popup);
                place(popup);
            }
        });
        open.forEach((popup) => {
            if (!popup.isConnected) open.delete(popup);
        });
    };

    const observer = new MutationObserver(scan);
    observer.observe(document.body, { childList: true, subtree: true });
    window.addEventListener('scroll', reposition, true);
    window.addEventListener('resize', reposition);
    scan();

    return () => {
        observer.disconnect();
        window.removeEventListener('scroll', reposition, true);
        window.removeEventListener('resize', reposition);
        open.clear();
    };
}

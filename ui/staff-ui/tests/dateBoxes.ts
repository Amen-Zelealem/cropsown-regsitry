import { act, fireEvent } from '@testing-library/react';

/**
 * The date box of the widget package: the browser's own up to 1.1.9, three small boxes for day, month and year
 * from 1.2.0 on. The first of the three stands for the box.
 */
export const DATE_BOX = ':is(input[type="date"], input[placeholder="DD"])';

export const hasParts = (box: HTMLInputElement) => box.type !== 'date';
export const partOf = (box: HTMLInputElement, name: string) => box.parentElement!.querySelector<HTMLInputElement>(`[placeholder="${name}"]`)!;
const PARTS = ['YYYY', 'MM', 'DD'];

export function shownDate(box: HTMLInputElement): string {
    return hasParts(box) ? PARTS.map((name) => partOf(box, name).value).filter(Boolean).join('-') : box.value;
}
/** Leaves the box, as a click elsewhere does. In a box of parts the focus moves on by itself while typing. */
export function leave(box: HTMLInputElement): void {
    const focused = document.activeElement;
    if (hasParts(box) && focused instanceof HTMLElement && box.parentElement!.contains(focused)) act(() => focused.blur());
    else fireEvent.blur(box);
}
/** Types a date (YYYY-MM-DD), or empties the box. */
export function typeDate(box: HTMLInputElement, date: string): void {
    if (!hasParts(box)) return void fireEvent.change(box, { target: { value: date } });
    const [year = '', month = '', day = ''] = date.split('-');
    [year, month, day].forEach((value, index) => fireEvent.change(partOf(box, PARTS[index]), { target: { value } }));
    // The package tells the page of an emptied box when it is left.
    if (!date) leave(box);
}
/** Types a day, and then the first two digits of the year, and leaves the box. */
export function leaveUnfinished(box: HTMLInputElement): void {
    if (hasParts(box)) {
        fireEvent.change(partOf(box, 'DD'), { target: { value: '22' } });
        fireEvent.change(partOf(box, 'YYYY'), { target: { value: '19' } });
    } else {
        const [year, month] = box.value.split('-');
        // The short year comes after a whole date with the old year, as a browser reports it.
        fireEvent.change(box, { target: { value: `${year}-${month}-22` } });
        Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set?.call(box, `0019-${month}-22`);
        box.dispatchEvent(new Event('input', { bubbles: true }));
    }
    leave(box);
}

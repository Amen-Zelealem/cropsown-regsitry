// Pure helpers for OanNumberWidget (see OanNumberWidget.tsx): the limit a number cell takes
// from another column of the same table row, and the message shown when the value passes it.

type Config = Record<string, any>;

export const MAX_COLUMN = 'oan-max-column';
export const MAX_MESSAGE = 'oan-max-message';

/**
 * The widget id of the column named by "oan-max-column" in the same row dialog, or null
 * outside a row dialog. In a row dialog each cell keeps its value under its own id,
 * `<table>-dlg-<n>-<column>`, so the sibling cell is that id with the column swapped.
 */
export function limitCellId(config: Config): string | null {
    const widgetId = String(config['widget-id'] ?? '');
    const column = String(config['column-key'] ?? '');
    const limit = config[MAX_COLUMN];
    if (!limit || !column || !widgetId.includes('-dlg-') || !widgetId.endsWith(`-${column}`)) return null;
    return `${widgetId.slice(0, widgetId.length - column.length)}${limit}`;
}

/** A cell value as a number, or null when it is empty or not a number. */
export function asNumber(value: unknown): number | null {
    if (value === null || value === undefined || value === '') return null;
    const inner = typeof value === 'object' && 'value' in (value as object) ? (value as { value: unknown }).value : value;
    const number = typeof inner === 'number' ? inner : Number(String(inner).replace(/,/g, ''));
    return Number.isFinite(number) ? number : null;
}

// As LIMIT_MARGIN in rowRules.ts, which gives the platform's own check the same limit.
const MARGIN = 1e-6;

/** The message when value is above limit, else null. {value} and {max} are filled in. */
export function overLimitMessage(config: Config, value: unknown, limit: unknown): string | null {
    const number = asNumber(value);
    const max = asNumber(limit);
    if (number === null || max === null || max <= 0 || number <= max + MARGIN) return null;
    const template = String(config[MAX_MESSAGE] ?? 'The value ({value}) cannot be greater than {max}.');
    return template.replace('{value}', String(number)).replace('{max}', String(max));
}

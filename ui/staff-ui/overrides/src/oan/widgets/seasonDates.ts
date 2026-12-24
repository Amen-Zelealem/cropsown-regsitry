// Pure helpers for the season-dates fill (see useSeasonDates.ts, G2R-923): which cells of a table row
// dialog take the season's Start and End date, and the dates themselves, from the season's Master
// Data attributes (start_month, start_day, end_month, end_day) and the record's crop year.

type Config = Record<string, any>;

/** The mark on a Season column: {"start": <column>, "end": <column>, "year": <crop year data path>}. */
export const SEASON_DATES = 'oan-season-dates';

export type SeasonDateCells = { start: string; end: string; yearPath: string | null };

/**
 * The widget ids of the Start and End cells in the same row dialog as this Season cell, or null outside
 * a row dialog or without the mark. In a row dialog each cell keeps its value under its own id,
 * `<table>-dlg-<n>-<column>`, so a sibling cell is that id with the column swapped.
 */
export function seasonDateCells(config: Config): SeasonDateCells | null {
    const widgetId = String(config['widget-id'] ?? '');
    const column = String(config['column-key'] ?? '');
    const mark = config[SEASON_DATES];
    if (!mark?.start || !mark?.end || !column || !widgetId.includes('-dlg-') || !widgetId.endsWith(`-${column}`)) {
        return null;
    }
    const prefix = widgetId.slice(0, widgetId.length - column.length);
    return { start: `${prefix}${mark.start}`, end: `${prefix}${mark.end}`, yearPath: mark.year ? String(mark.year) : null };
}

const pad = (n: number) => String(n).padStart(2, '0');
const whole = (value: unknown) => (typeof value === 'number' ? value : Number(value));

function realDay(year: number, month: number, day: number): boolean {
    if (!Number.isInteger(month) || !Number.isInteger(day) || month < 1 || month > 12 || day < 1) return false;
    return day <= new Date(Date.UTC(year, month, 0)).getUTCDate();
}

/**
 * {start, end} as YYYY-MM-DD for a season in a crop year, or null when the season has no dates in Master
 * Data or the crop year is not a year. The start is in the crop year; a season whose end comes before its
 * start (Irrigation, October to January) ends in the next year. 29 February falls back to the 28th in a
 * year that has none.
 */
export function seasonWindow(attributes: unknown, cropYear: unknown): { start: string; end: string } | null {
    const a = (attributes ?? {}) as Record<string, unknown>;
    const year = whole(String(cropYear ?? '').trim());
    if (!Number.isInteger(year) || year < 1900 || year > 2200) return null;
    const [sm, sd, em, ed] = [a.start_month, a.start_day, a.end_month, a.end_day].map(whole);
    // Checked against a leap year: the dates are a season's, the same every year.
    if (!realDay(2024, sm, sd) || !realDay(2024, em, ed)) return null;
    const endYear = em < sm || (em === sm && ed < sd) ? year + 1 : year;
    const date = (y: number, m: number, d: number) => `${y}-${pad(m)}-${pad(realDay(y, m, d) ? d : d - 1)}`;
    return { start: date(year, sm, sd), end: date(endYear, em, ed) };
}

const day = (value: unknown) => String(value ?? '').trim().slice(0, 10);

/** Whether a date is the season's Start (or End) date of some year, rather than another date. */
function isSeasonDay(attributes: unknown, value: string, which: 'start' | 'end'): boolean {
    const year = Number(value.slice(0, 4));
    // A season that runs past the year end has its End in the year after its Start.
    return [year, year - 1].some((y) => seasonWindow(attributes, y)?.[which] === value);
}

/**
 * The Start and End cells to write, or null to leave the row alone. Start and End can be typed, so:
 *
 * - a changed season sets its dates; where none can be worked out, a date the previous season gave
 *   is emptied and any other date stays;
 * - an unchanged season fills empty dates, and moves its own pair of dates to the record's crop year
 *   when the crop year has changed. A date a person typed is never replaced.
 */
export function seasonDates(row: {
    changed: boolean;
    previous?: unknown;
    attributes: unknown;
    cropYear: unknown;
    start: unknown;
    end: unknown;
}): { start?: string | null; end?: string | null } | null {
    const start = day(row.start);
    const end = day(row.end);
    const window = seasonWindow(row.attributes, row.cropYear);
    if (window) {
        if (window.start === start && window.end === end) return null;
        const own = seasonWindow(row.attributes, start.slice(0, 4));
        const isOwnPair = !!own && own.start === start && own.end === end;
        return row.changed || (!start && !end) || isOwnPair ? window : null;
    }
    if (!row.changed) return null;
    const cleared: { start?: null; end?: null } = {};
    if (start && isSeasonDay(row.previous, start, 'start')) cleared.start = null;
    if (end && isSeasonDay(row.previous, end, 'end')) cleared.end = null;
    return Object.keys(cleared).length ? cleared : null;
}

/** The values list of a Master Data answer, however the host wraps it. */
export function attributeValues(response: unknown): Record<string, any>[] {
    const body = response as any;
    for (const list of [body, body?.attribute_values, body?.response_payload, body?.response_payload?.attribute_values,
        body?.response_body?.response_payload, body?.response_body?.response_payload?.attribute_values]) {
        if (Array.isArray(list)) return list;
    }
    return [];
}

type Snapshot = { season: unknown; start: unknown; end: unknown };
const filledIn = (value: unknown) => value !== null && value !== undefined && String(value).trim() !== '';

// The season changed together with both dates in one update, so the dates came with it (a picked
// plan, G2R-924); they are kept, not replaced by the season's own window.
export function datesCameWithSeason(before: Snapshot | null, now: Snapshot): boolean {
    if (!before) return false;
    return (
        String(before.season ?? '') !== String(now.season ?? '') &&
        filledIn(now.start) && filledIn(now.end) &&
        String(before.start ?? '') !== String(now.start) &&
        String(before.end ?? '') !== String(now.end)
    );
}

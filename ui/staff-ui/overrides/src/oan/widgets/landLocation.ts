// The place of the crop record, taken from the lands of its rows. A form section marked
// "oan-from-land": [section ids] is linked to the form but not shown (IntakeFormSections.tsx): it is saved
// with the place of the first row that has one, read from the named sections in their order.
import { masterDataChain, type GeoLevel, type GeoValue, type HierarchyEntry } from './geoChain';

type Row = Record<string, any>;
export type Post = (url: string, body: Row, signal: AbortSignal) => Promise<{ status: number; json(): Promise<unknown> }>;
type Chain = { hierarchy: HierarchyEntry[]; lowest_level_value_id: string };

const LEVELS = ['region', 'zone', 'woreda', 'kebele'];
const LIMIT = 5000;
const filled = (value: unknown) => value !== null && value !== undefined && value !== '';
const asText = (value: unknown) => (filled(value) ? String(value) : null);

// The register a section saves to: of its table, or of its place.
export function registerOf(section: unknown, widget: 'dialog-table' | 'geo-hierarchy'): string | undefined {
    if (!section || typeof section !== 'object') return undefined;
    const node = section as Row;
    if (node.widget === widget) {
        const path = node['widget-data-path'];
        return String(typeof path === 'string' ? path : path?.value ?? '').split('.')[0] || undefined;
    }
    for (const value of Object.values(node)) {
        const found = registerOf(value, widget);
        if (found) return found;
    }
    return undefined;
}

// The rows a table has after a save. It sends all of them; one that was added and removed again is not
// among them, and the server deletes rows that are not sent.
export const rowsLeft = (sent: Row[]): Row[] => sent.filter((row) => row.edit_action !== 'DELETE');

// The server writes the levels and their names from the chain and leaves out what the chain has not:
// they are sent empty, so that nothing of an earlier place stays.
const place = (chain: Chain | null, land?: Row) => ({
    ...Object.fromEntries(LEVELS.flatMap((level) => [[level, null], [`${level}_name`, null]])),
    geo_lowest_level_value_id: chain?.lowest_level_value_id ?? null,
    geo_code_hierarchy_json: chain,
    latitude: chain ? asText(land?.latitude) : null,
    longitude: chain ? asText(land?.longitude) : null,
});

const chainOf = (stored: unknown): Chain | null => {
    try {
        const chain = typeof stored === 'string' ? JSON.parse(stored) : stored;
        return chain?.hierarchy?.length ? chain : null;
    } catch {
        return null;
    }
};

/**
 * The place of the first row that has one, with the levels it has. Empty when no row has one, and when
 * Master Data fails or does not answer in time: the rows can be saved all the same. A place that is
 * already saved for the same unit is kept without asking.
 */
export async function landLocation(rows: Row[], saved: Row | undefined, post: Post, limit = LIMIT) {
    const land = rows.find((row) => LEVELS.some((level) => filled(row?.[level])));
    if (!land) return place(null);
    const codes = LEVELS.filter((level) => filled(land[level])).map((level) => String(land[level]));
    const unit = codes[codes.length - 1];
    const kept = String(saved?.geo_lowest_level_value_id ?? '') === unit ? chainOf(saved?.geo_code_hierarchy_json) : null;
    if (kept) return place({ ...kept, lowest_level_value_id: unit }, land);

    const stop = new AbortController();
    const read = async (endpoint: string, body: Record<string, unknown>) => {
        const response = await post(`/api/master-data/${endpoint}`, { current_page: 1, ...body }, stop.signal);
        if (response.status !== 200) throw new Error('Master Data');
        const answer = (await response.json()) as any;
        return answer?.response_payload ?? answer?.response_body?.response_payload ?? answer;
    };
    const look = async (): Promise<Chain | null> => {
        const levels: GeoLevel[] = await read('get-all-g2p-geo-levels', { page_size: 100 });
        const valuesOf = (level_id: string, parent_level_value_id: string): Promise<GeoValue[]> =>
            read('geo-level-values', { page_size: 500, level_id, parent_level_value_id });
        const hierarchy = await masterDataChain(levels, valuesOf, unit, codes);
        return hierarchy.length ? { hierarchy, lowest_level_value_id: unit } : null;
    };
    let timer: ReturnType<typeof setTimeout> | undefined;
    const late = new Promise<null>((resolve) => { timer = setTimeout(() => resolve(null), limit); });
    try {
        return place(await Promise.race([look().catch(() => null), late]), land);
    } finally {
        clearTimeout(timer);
        stop.abort();
    }
}

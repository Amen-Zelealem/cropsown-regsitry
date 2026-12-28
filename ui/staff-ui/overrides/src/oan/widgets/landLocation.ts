// The place of the crop record, taken from the lands of its rows. A form section marked
// "oan-from-land": [section ids] is linked to the form but not shown (IntakeFormSections.tsx): it is saved
// with the place of the first row that has one, read from the named sections in their order.
import { masterDataChain, type GeoLevel, type GeoValue, type HierarchyEntry } from './geoChain';

type Row = Record<string, any>;
export type Post = (url: string, body: Row, signal: AbortSignal) => Promise<{ status: number; json(): Promise<unknown> }>;
type Chain = { hierarchy: HierarchyEntry[]; lowest_level_value_id: string };
type Result = { chain: Chain | null; kebeleName: string | null };
type LevelIndex = { byId: Map<string, GeoValue>; byName: Map<string, GeoValue | null> };
const LEVELS = ['region', 'zone', 'woreda', 'kebele'];
const LIMIT = 5000, FULL_LIST_LIMIT = 10000, CHILD_PAGE_SIZE = 500, ALL_PAGE_SIZE = 50000;
const filled = (value: unknown) => value !== null && value !== undefined && String(value).trim() !== '';
const asText = (value: unknown) => (filled(value) ? String(value).trim() : null);
const normName = (value: unknown) => String(value ?? '').trim().replace(/\s+/g, ' ').toLowerCase();
// Kebele codes: 41703888011, 01010496_pula_new, e_OTHER_KEBELE. Names can hold a number too: "3 (140303103103)".
const IS_CODE = /^\S*(\d{5}|_OTHER_KEBELE)\S*$/;
const fullLevelCache = new WeakMap<Post, Map<string, LevelIndex>>();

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
// they are sent empty, so that nothing of an earlier place stays. When the kebele is not in the chain,
// kebele_name carries the land's name and kebele stays null.
const place = (chain: Chain | null, land?: Row, kebeleName?: string | null) => ({
    ...Object.fromEntries(LEVELS.flatMap((level) => [[level, null], [`${level}_name`, null]])),
    kebele_name: kebeleName && !IS_CODE.test(kebeleName) ? kebeleName : null,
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

const entryOf = (level: GeoLevel, value: GeoValue): HierarchyEntry => ({
    level_id: level.level_id, level: level.level_mnemonic, level_mnemonic: level.level_mnemonic,
    level_value_id: value.level_value_id, level_value_mnemonic: value.level_value_mnemonic ?? value.level_value_id,
});

const indexLevel = (values: GeoValue[]): LevelIndex => {
    const byId = new Map<string, GeoValue>();
    const byName = new Map<string, GeoValue | null>();
    for (const item of values) {
        byId.set(String(item.level_value_id), item);
        const name = normName(item.level_value_mnemonic);
        if (name) byName.set(name, byName.has(name) ? null : item);
    }
    return { byId, byName };
};

const isTruncated = (answer: any, values: unknown[], pageSize: number): boolean => {
    const p = answer?.pagination_response ?? answer?.response_body?.pagination_response ?? answer?.pagination;
    return values.length === pageSize || (!!p && (Number(p.number_of_pages) > 1 || Number(p.number_of_items) > values.length));
};

// The same point on the map; kebele names repeat all over the country.
const samePoint = (land: Row, saved: Row | undefined) => ['latitude', 'longitude'].every((key) =>
    filled(land[key]) && filled(saved?.[key]) && Number(land[key]) === Number(saved?.[key]));

// Only when Master Data fails or times out, and only for a land that is surely in the saved place:
// its own woreda is in it, or it is at the same point.
function fallbackFromSaved(land: Row, saved: Row | undefined, aboveCodes: string[], kebele: string | null): Result {
    const kept = kebele ? chainOf(saved?.geo_code_hierarchy_json) : null;
    const ids = kept && new Set(kept.hierarchy.map((item) => String(item.level_value_id)));
    if (!kept || !ids || !aboveCodes.every((code) => ids.has(code)) || !(filled(land.woreda) || samePoint(land, saved))) return { chain: null, kebeleName: kebele };
    const last = kept.hierarchy[kept.hierarchy.length - 1];
    const isKebele = last?.level_mnemonic?.toLowerCase() === 'kebele';
    const wanted = normName(kebele);
    const lowest = String(saved?.geo_lowest_level_value_id ?? last.level_value_id);
    if (isKebele && normName(last.level_value_mnemonic) === wanted) return { chain: { ...kept, lowest_level_value_id: lowest }, kebeleName: null };
    if (!isKebele && aboveCodes.length && normName(saved?.kebele_name) === wanted) return { chain: { ...kept, lowest_level_value_id: lowest }, kebeleName: kebele };
    return { chain: null, kebeleName: kebele };
}

async function resolveOnlyKebele(levels: GeoLevel[], kebeleLevel: GeoLevel | undefined, allValuesOf: (id: string) => Promise<LevelIndex | null>, kebele: string): Promise<Result> {
    const list = kebeleLevel && await allValuesOf(kebeleLevel.level_id);
    const matched = list && (list.byId.get(kebele) ?? list.byName.get(normName(kebele)));
    if (!kebeleLevel || !matched) return { chain: null, kebeleName: kebele };
    const hierarchy: HierarchyEntry[] = [entryOf(kebeleLevel, matched)];
    let level = kebeleLevel, value = matched;
    const seen = new Set([level.level_id]);
    while (level.parent_level_id) {
        const parentLevel = levels.find((item) => item.level_id === level.parent_level_id);
        const parentValue = parentLevel && !seen.has(parentLevel.level_id) && filled(value.parent_level_value_id)
            ? (await allValuesOf(parentLevel.level_id))?.byId.get(String(value.parent_level_value_id)) : undefined;
        if (!parentLevel || !parentValue) return { chain: null, kebeleName: kebele };
        hierarchy.push(entryOf(parentLevel, parentValue));
        seen.add(parentLevel.level_id);
        level = parentLevel;
        value = parentValue;
    }
    return { chain: { hierarchy: hierarchy.reverse(), lowest_level_value_id: String(matched.level_value_id) }, kebeleName: null };
}

async function resolveUnderParent(
    levels: GeoLevel[], kebeleLevel: GeoLevel | undefined,
    fetchChildren: (levelId: string, parent: string) => Promise<{ values: GeoValue[]; complete: boolean }>,
    aboveCodes: string[], kebele: string,
): Promise<Result> {
    const parentCode = aboveCodes[aboveCodes.length - 1];
    const parentChain = await masterDataChain(levels, async (l, p) => (await fetchChildren(l, p)).values, parentCode, aboveCodes);
    if (!parentChain.length) return { chain: null, kebeleName: kebele };
    const parent = parentChain[parentChain.length - 1];
    if (kebeleLevel && (kebeleLevel.parent_level_id ?? null) === parent.level_id) {
        const { values, complete } = await fetchChildren(kebeleLevel.level_id, parent.level_value_id);
        const matches = complete ? values.filter((item) => normName(item.level_value_mnemonic) === normName(kebele)) : [];
        if (matches.length === 1) {
            return { chain: { hierarchy: [...parentChain, entryOf(kebeleLevel, matches[0])], lowest_level_value_id: String(matches[0].level_value_id) }, kebeleName: null };
        }
    }
    return { chain: { hierarchy: parentChain, lowest_level_value_id: parentCode }, kebeleName: kebele };
}

function makeReader(post: Post, signal: AbortSignal) {
    const readValues = async (level_id: string, parent_level_value_id: string, page_size: number) => {
        const response = await post('/api/master-data/geo-level-values', { current_page: 1, page_size, level_id, parent_level_value_id }, signal);
        if (response.status !== 200) throw new Error('Master Data');
        const answer = (await response.json()) as any;
        const payload = answer?.response_payload ?? answer?.response_body?.response_payload ?? answer;
        if (!Array.isArray(payload)) throw new Error('Master Data');
        return { values: payload as GeoValue[], complete: !isTruncated(answer, payload, page_size) };
    };
    const memo = new Map<string, Promise<{ values: GeoValue[]; complete: boolean }>>();
    const fetchChildren = (levelId: string, parent: string) => {
        const key = `${levelId}|${parent}`;
        const pending = memo.get(key) ?? readValues(levelId, parent, CHILD_PAGE_SIZE);
        memo.set(key, pending);
        return pending;
    };
    const allValuesOf = async (levelId: string): Promise<LevelIndex | null> => {
        const cached = fullLevelCache.get(post)?.get(levelId);
        if (cached) return cached;
        const { values, complete } = await readValues(levelId, '', ALL_PAGE_SIZE);
        if (!complete) return null;
        const index = indexLevel(values);
        const byLevel = fullLevelCache.get(post) ?? new Map<string, LevelIndex>();
        byLevel.set(levelId, index);
        fullLevelCache.set(post, byLevel);
        return index;
    };
    return { fetchChildren, allValuesOf };
}

/**
 * The place of the first row that has one, with the levels it has. A kebele name is matched under its
 * woreda when codes above are given, or across the country (when unique) when only the kebele is given.
 * When the kebele is not in the chain, kebele_name carries it. A saved chain is kept without asking only
 * when its lowest unit matches the land's lowest code; for a name, it is reused only if Master Data fails.
 */
export async function landLocation(rows: Row[], saved: Row | undefined, post: Post, limit?: number) {
    const land = rows.find((row) => LEVELS.some((level) => filled(row?.[level])));
    if (!land) return place(null);
    const kebele = asText(land.kebele);
    const aboveCodes = LEVELS.slice(0, -1).filter((level) => filled(land[level])).map((level) => String(land[level]).trim());
    const codes = kebele ? [...aboveCodes, kebele] : aboveCodes;
    const unit = codes[codes.length - 1];
    const kept = String(saved?.geo_lowest_level_value_id ?? '') === unit ? chainOf(saved?.geo_code_hierarchy_json) : null;
    if (kept) return place({ ...kept, lowest_level_value_id: unit }, land);

    const stop = new AbortController();
    const look = async (): Promise<Result> => {
        const response = await post('/api/master-data/get-all-g2p-geo-levels', { current_page: 1, page_size: 100 }, stop.signal);
        if (response.status !== 200) throw new Error('Master Data');
        const answer = (await response.json()) as any;
        const levels: GeoLevel[] = answer?.response_payload ?? answer?.response_body?.response_payload ?? answer;
        if (!Array.isArray(levels)) throw new Error('Master Data');
        const kebeleLevel = levels.find((item) => item.level_mnemonic.toLowerCase() === 'kebele');
        const { fetchChildren, allValuesOf } = makeReader(post, stop.signal);
        if (kebele && aboveCodes.length === 0) return resolveOnlyKebele(levels, kebeleLevel, allValuesOf, kebele);
        const direct = await masterDataChain(levels, async (l, p) => (await fetchChildren(l, p)).values, unit, codes);
        if (direct.length) return { chain: { hierarchy: direct, lowest_level_value_id: unit }, kebeleName: null };
        return kebele ? resolveUnderParent(levels, kebeleLevel, fetchChildren, aboveCodes, kebele) : { chain: null, kebeleName: null };
    };
    let timer: ReturnType<typeof setTimeout> | undefined;
    const fallback = () => fallbackFromSaved(land, saved, aboveCodes, kebele);
    const late = new Promise<Result>((resolve) => {
        timer = setTimeout(() => resolve(fallback()), limit ?? (kebele && aboveCodes.length === 0 ? FULL_LIST_LIMIT : LIMIT));
    });
    try {
        const result = await Promise.race([look().catch(fallback), late]);
        return place(result.chain, land, result.kebeleName);
    } finally {
        clearTimeout(timer);
        stop.abort();
    }
}
export const landPlaceSteps = (sections: any[]) => {
    const target = sections.find((section) => Array.isArray(section?.['oan-from-land']));
    return target ? sections.filter((section) => section !== target) : sections;
};

export const landPlaceSave = <T>(editing: boolean, save: T, saveBoth: T): T => editing ? saveBoth : save;

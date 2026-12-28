// What the crop rows that fill themselves (rowRules.ts) are read from: the farmer's approved rows of
// the earlier stages, through the staff portal's existing routes, and the farmer's lands in the
// Farmer Registry (POST /api/farmer-registry/lands). Built on the look-ups of lookups.ts.
import {
    CROP_SOWN_REGISTER,
    PLANNING_REGISTER,
    field,
    findFarmer,
    isCompleteId,
    normalizeId,
    rowsOf,
    sameSeason,
    sectionRecords,
    type Handler,
    type IdKind,
} from './lookups';
import { canPick } from './rowRules';

type Row = Record<string, any>;

export const HARVEST_REGISTER = 'c40d0a7c-9f31-5c89-9743-e83d6d6c7683';
// The registers of each stage: the rows of single lands, and those of clustered land.
export const STAGE_REGISTERS: Record<string, { rows: string; cluster?: string }> = {
    planning: { rows: PLANNING_REGISTER, cluster: '62098187-a3f7-517a-be6d-b25da981153e' },
    cultivation: { rows: 'c9ee1d48-93b5-52d5-a8fc-280266a39c10', cluster: '3392fa94-39fa-5eb7-891d-e593ab973e21' },
    sowing: { rows: 'ee41a5f0-a5b6-5a9c-a853-f5c728e4d4b2' }, // clustered land is in the same rows
};

const text = (value: unknown) => (value === null || value === undefined ? '' : String(value).trim());

// A field at the top of the form: from its section once that holds it, else from the field's own id.
export function topValue(values: Row, name: string): unknown {
    const own = values[CROP_SOWN_REGISTER]?.[name];
    return text(own) ? own : values[name];
}

// The change that sets such a field, in both places.
export const topWrite = (values: Row, name: string, value: unknown): Row => ({
    [name]: value,
    [CROP_SOWN_REGISTER]: { ...values[CROP_SOWN_REGISTER], [name]: value },
});

// --- answers shared by the rows ---------------------------------------------------------------

// The portal changes pages without a reload, so an answer is kept for a short time only.
const KEEP_MS = 60_000;
export type Answers<T> = Map<string, { until: number; answer: Promise<T> }>;

// One request for all who ask the same at a time. An answer that is not worth keeping, or a failure,
// is given to those who wait for it and asked again by the next.
export function shared<T>(answers: Answers<T>, key: string, ask: () => Promise<T>, keep: (found: T) => boolean, now: () => number = Date.now): Promise<T> {
    const held = answers.get(key);
    if (held && now() < held.until) return held.answer;
    const entry = { until: Infinity, answer: ask() };
    answers.set(key, entry);
    const drop = () => {
        if (answers.get(key) === entry) answers.delete(key);
    };
    entry.answer.then((found) => {
        if (keep(found)) entry.until = now() + KEEP_MS;
        else drop();
    }, drop);
    return entry.answer;
}

// The portal's handler answers null when a request fails; that is not an empty answer.
const strict = (request: Handler): Handler => async (...call) => {
    const answer = await request(...call);
    if (answer === null || answer === undefined) throw new Error('look-up request failed');
    return answer;
};

// A farmer has a Crop sown record for each crop year and season; all pages are read.
const PAGE_SIZE = 50;
const MAX_PAGES = 40;

// search_in_a_register: all records whose search text has the identifier, page after page.
export async function searchAll(request: Handler, registerId: string, searchText: string): Promise<Row[]> {
    const found: Row[] = [];
    for (let page = 1; page <= MAX_PAGES; page += 1) {
        const rows = rowsOf(await strict(request)('register', 'records', 'POST', {
            register_id: registerId,
            search_text: searchText,
            current_page: page,
            page_size: PAGE_SIZE,
        }));
        found.push(...rows);
        if (rows.length < PAGE_SIZE) return found;
    }
    // Part of the records would look like all of them.
    throw new Error('too many records');
}

// What farmerStages is asked, as the key its answer is shared under. The crop rows and the cluster rows of
// a stage are in two registers, so the two have a key each.
export const stagesKeyOf = (kind: IdKind, value: unknown, cropYear: unknown, season: unknown, stages: string[], clustered: boolean): string =>
    [normalizeId(kind, value), cropYear, season, stages.join(), clustered ? 'clustered' : 'rows'].join('|');

// The farmer's approved rows of the earlier stages for the crop year and season, in the order of
// the stages. The register holds approved records only; an inactive crop record is left out.
export async function farmerStages(
    given: Handler,
    kind: IdKind,
    value: unknown,
    cropYear: unknown,
    season: unknown,
    stages: string[],
    clustered: boolean,
): Promise<{ stage: string; rows: Row[] }[]> {
    const request = strict(given);
    const id = normalizeId(kind, value);
    const recordIds: string[] = [];
    for (const hit of await searchAll(request, CROP_SOWN_REGISTER, id)) {
        const shown = field(hit, kind);
        const recordId = field(hit, 'internal_record_id');
        if (!recordId || (shown && normalizeId(kind, shown) !== id)) continue;
        const [record] = await sectionRecords(request, CROP_SOWN_REGISTER, recordId, CROP_SOWN_REGISTER);
        if (!record || normalizeId(kind, field(record, kind)) !== id || !sameSeason(record, cropYear, season)) continue;
        if (['', 'ACTIVE'].includes(field(record, 'record_status').toUpperCase())) recordIds.push(recordId);
    }
    return Promise.all(stages.filter((stage) => STAGE_REGISTERS[stage]).map(async (stage) => {
        const registers = STAGE_REGISTERS[stage];
        const register = (clustered && registers.cluster) || registers.rows;
        const rows = await Promise.all(recordIds.map((recordId) => sectionRecords(request, CROP_SOWN_REGISTER, recordId, register)));
        return { stage, rows: rows.flat() };
    }));
}

// Whether a typed Farmer ID and FAN are of two farmers, as far as Crop knows them.
export async function isOtherFarmer(given: Handler, farmerId: unknown, fan: unknown): Promise<boolean> {
    if (!isCompleteId('farmer_id', farmerId) || !isCompleteId('fayda_fan_id', fan)) return false;
    const request = strict(given);
    const differs = (record: Row | undefined, kind: IdKind, value: unknown) =>
        !!record && !!field(record, kind) && normalizeId(kind, field(record, kind)) !== normalizeId(kind, value);
    const byId = await findFarmer(request, 'farmer_id', farmerId);
    if (byId && field(byId, 'fayda_fan_id')) return differs(byId, 'fayda_fan_id', fan);
    return differs(await findFarmer(request, 'fayda_fan_id', fan), 'farmer_id', farmerId);
}

// --- the names of a place ------------------------------------------------------------------

const LEVELS = [['region', 'l1'], ['zone', 'l2'], ['woreda', 'l3'], ['kebele', 'l4']] as const;
// The values asked for at once: more than any level has under one parent.
export const LEVEL_VALUES = 500;

const levelNames = new Map<string, Promise<Record<string, string>>>();
function namesUnder(request: Handler, level: string, parent: string): Promise<Record<string, string>> {
    const key = `${level}|${parent}`;
    let names = levelNames.get(key);
    if (!names) {
        names = strict(request)('master-data', 'geo-level-values', 'POST', {
            level_id: level, page_size: LEVEL_VALUES, parent_level_value_id: parent,
        }).then((answer) => Object.fromEntries(rowsOf(answer).map((value) => [text(value.level_value_id), text(value.level_value_mnemonic)])));
        names.catch(() => levelNames.delete(key));
        levelNames.set(key, names);
    }
    return names;
}

// "Region, Zone, Woreda, Kebele" of a land, by name. A value no list names (a name typed in the
// Farmer Registry) is shown as it is; a level whose list could not be read is left out, not its code.
export async function placeOf(request: Handler, land: Row): Promise<string> {
    const words = await Promise.all(LEVELS.map(async ([column, level], index) => {
        const code = text(land[column]);
        const parent = index ? text(land[LEVELS[index - 1][0]]) : '';
        if (!code || (index && !parent)) return code;
        return namesUnder(request, level, parent).then((names) => names[code] || code, () => '');
    }));
    return words.filter(Boolean).join(', ');
}

// --- the farmer's lands in the Farmer Registry ------------------------------------------------

export type LandsCode = 'BAD_FARMER_ID' | 'SIGN_IN' | 'NO_ACCESS' | 'FARMER_NOT_FOUND' | 'UNAVAILABLE';
export type LandsAnswer = { lands: Row[] } | { code: LandsCode };
export type Post = (url: string, body: Record<string, unknown>) => Promise<{ status: number; json(): Promise<unknown> }>;

const LANDS_CODES: Record<number, LandsCode> = { 400: 'BAD_FARMER_ID', 401: 'SIGN_IN', 403: 'NO_ACCESS', 404: 'FARMER_NOT_FOUND' };

export function landsIdentity(farmerId: unknown, fan: unknown): { kind: 'farmer_id' | 'fayda_fan_id'; value: string } | null {
    if (isCompleteId('farmer_id', farmerId)) return { kind: 'farmer_id', value: normalizeId('farmer_id', farmerId) };
    if (isCompleteId('fayda_fan_id', fan)) return { kind: 'fayda_fan_id', value: normalizeId('fayda_fan_id', fan) };
    return null;
}

export const landsAnswerIsCurrent = (answeredIdentity: string, wantedIdentity: string) => !!wantedIdentity && answeredIdentity === wantedIdentity;

async function askLands(post: Post, kind: 'farmer_id' | 'fayda_fan_id', id: string): Promise<LandsAnswer> {
    const response = await post('/api/farmer-registry/lands', kind === 'farmer_id' ? { farmer_id: id } : { fan: id });
    const body = (await response.json().catch(() => null)) as any;
    if (response.status === 200 && Array.isArray(body?.lands)) return { lands: body.lands };
    // A portal without the route also answers 404, without a code.
    const code = LANDS_CODES[response.status];
    return { code: code && (code !== 'FARMER_NOT_FOUND' || body?.code === code) ? code : 'UNAVAILABLE' };
}

const landsOf: Answers<LandsAnswer> = new Map();
const landsKey = (kind: 'farmer_id' | 'fayda_fan_id', value: unknown) => `${kind}:${kind === 'farmer_id' ? normalizeId(kind, value).replace(/^FR-/, '') : normalizeId(kind, value)}`;
// Asked once per farmer for all rows. An answer without a land to pick is not kept: the user may add it.
export function farmerLands(post: Post, kind: 'farmer_id' | 'fayda_fan_id', value: unknown, now?: () => number): Promise<LandsAnswer> {
    const key = landsKey(kind, value);
    const id = kind === 'farmer_id' ? normalizeId(kind, value).replace(/^FR-/, '') : normalizeId(kind, value);
    const ask = async (): Promise<LandsAnswer> => {
        try {
            const first = await askLands(post, kind, id);
            if (!('code' in first) || first.code !== 'SIGN_IN') return first;
            // Any call to Crop itself renews an expired sign-in; then once more.
            await post('/api/attributes/values', { attribute_id: 'CROP_SEASON', page_size: 1 });
            return await askLands(post, kind, id);
        } catch {
            return { code: 'UNAVAILABLE' };
        }
    };
    return shared(landsOf, key, ask, (found) => 'lands' in found && found.lands.some(canPick), now);
}
// "Try again": the next question goes to the Farmer Registry, whatever is kept.
export const forgetLands = (farmerId: unknown, fan?: unknown) => {
    if (isCompleteId('farmer_id', farmerId)) landsOf.delete(landsKey('farmer_id', farmerId));
    if (isCompleteId('fayda_fan_id', fan)) landsOf.delete(landsKey('fayda_fan_id', fan));
};

// What the crop rows that fill themselves (rowRules.ts) are read from: the farmer's approved rows of
// the earlier stages, through the staff portal's existing routes, and the farmer's lands in the
// Farmer Registry (POST /api/farmer-registry/lands). Built on the look-ups of lookups.ts.
import {
    CROP_SOWN_REGISTER,
    PLANNING_REGISTER,
    field,
    findFarmer,
    isCompleteId,
    mayBeId,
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
        if (!recordId || (shown && !mayBeId(kind, shown, id))) continue;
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

// A definite Crop comparison, or null when Crop has no comparable copy of either identifier.
export async function compareFarmerPair(given: Handler, farmerId: unknown, fan: unknown): Promise<boolean | null> {
    if (!isCompleteId('farmer_id', farmerId) || !isCompleteId('fayda_fan_id', fan)) return null;
    const request = strict(given);
    const byId = await findFarmer(request, 'farmer_id', farmerId);
    if (byId && field(byId, 'fayda_fan_id')) return normalizeId('fayda_fan_id', field(byId, 'fayda_fan_id')) !== normalizeId('fayda_fan_id', fan);
    const byFan = await findFarmer(request, 'fayda_fan_id', fan);
    if (byFan && field(byFan, 'farmer_id')) return normalizeId('farmer_id', field(byFan, 'farmer_id')) !== normalizeId('farmer_id', farmerId);
    return null;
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

export type LandsCode = 'BAD_FARMER_ID' | 'SIGN_IN' | 'NO_ACCESS' | 'FARMER_NOT_FOUND' | 'FARMER_MISMATCH' | 'UNAVAILABLE';
export type LandsState = 'idle' | 'loading' | 'ready' | 'NO_FARMER' | 'OTHER_FARMER' | LandsCode;
export type EarlierState = 'idle' | 'need' | 'loading' | 'ready' | 'error' | 'OTHER_FARMER';
export type LandsAnswer = { lands: Row[] } | { code: LandsCode };
export type Post = (url: string, body: Record<string, unknown>) => Promise<{ status: number; json(): Promise<unknown> }>;

const LANDS_CODES: Record<number, LandsCode> = { 400: 'BAD_FARMER_ID', 401: 'SIGN_IN', 403: 'NO_ACCESS', 404: 'FARMER_NOT_FOUND', 409: 'FARMER_MISMATCH' };

export function landsIdentity(farmerId: unknown, fan: unknown): { kind: 'farmer_id' | 'fayda_fan_id'; value: string; fan?: string } | null {
    if (isCompleteId('farmer_id', farmerId)) return {
        kind: 'farmer_id', value: normalizeId('farmer_id', farmerId),
        ...(isCompleteId('fayda_fan_id', fan) ? { fan: normalizeId('fayda_fan_id', fan) } : {}),
    };
    if (isCompleteId('fayda_fan_id', fan)) return { kind: 'fayda_fan_id', value: normalizeId('fayda_fan_id', fan) };
    return null;
}

export const landsAnswerIsCurrent = (answeredIdentity: string, wantedIdentity: string) => !!wantedIdentity && answeredIdentity === wantedIdentity;

async function askLands(post: Post, kind: 'farmer_id' | 'fayda_fan_id', id: string, fan?: string): Promise<LandsAnswer> {
    const requestBody = kind === 'farmer_id' ? { farmer_id: id, ...(fan ? { fan } : {}) } : { fan: id };
    const response = await post('/api/farmer-registry/lands', requestBody);
    const body = (await response.json().catch(() => null)) as any;
    if (response.status === 200 && Array.isArray(body?.lands)) return { lands: body.lands };
    // A portal without the route also answers 404, without a code.
    const code = LANDS_CODES[response.status];
    return { code: code && (code !== 'FARMER_NOT_FOUND' || body?.code === code) ? code : 'UNAVAILABLE' };
}

const landsOf: Answers<LandsAnswer> = new Map();
const landsKey = (kind: 'farmer_id' | 'fayda_fan_id', value: unknown, fan?: unknown) =>
    `${kind}:${kind === 'farmer_id' ? normalizeId(kind, value).replace(/^FR-/, '') : normalizeId(kind, value)}${isCompleteId('farmer_id', value) && isCompleteId('fayda_fan_id', fan) ? `|${normalizeId('fayda_fan_id', fan)}` : ''}`;
// Asked once per farmer for all rows. An answer without a land to pick is not kept: the user may add it.
export function farmerLands(post: Post, kind: 'farmer_id' | 'fayda_fan_id', value: unknown, now?: () => number, fan?: unknown): Promise<LandsAnswer> {
    const key = landsKey(kind, value, fan);
    const id = kind === 'farmer_id' ? normalizeId(kind, value).replace(/^FR-/, '') : normalizeId(kind, value);
    const ask = async (): Promise<LandsAnswer> => {
        try {
            const first = await askLands(post, kind, id, isCompleteId('fayda_fan_id', fan) ? normalizeId('fayda_fan_id', fan) : undefined);
            if (!('code' in first) || first.code !== 'SIGN_IN') return first;
            // Any call to Crop itself renews an expired sign-in; then once more.
            await post('/api/attributes/values', { attribute_id: 'CROP_SEASON', page_size: 1 });
            return await askLands(post, kind, id, isCompleteId('fayda_fan_id', fan) ? normalizeId('fayda_fan_id', fan) : undefined);
        } catch {
            return { code: 'UNAVAILABLE' };
        }
    };
    return shared(landsOf, key, ask, (found) => ('code' in found && found.code === 'FARMER_MISMATCH')
        || ('lands' in found && found.lands.some(canPick)), now);
}
// The shared first-step and Submit check: Crop first, then the paired registry answer when Crop
// cannot compare the pair. Null means there was no real comparison and must not be kept or shown.
export async function checkFarmerPair(request: Handler | undefined, post: Post, farmerId: unknown, fan: unknown): Promise<boolean | null> {
    if (!isCompleteId('farmer_id', farmerId) || !isCompleteId('fayda_fan_id', fan)) return null;
    if (request) {
        const crop = await compareFarmerPair(request, farmerId, fan);
        if (crop !== null) return crop;
    }
    const answer = await farmerLands(post, 'farmer_id', farmerId, undefined, fan);
    if ('code' in answer) return answer.code === 'FARMER_MISMATCH' ? true : null;
    return answer.lands.some(canPick) ? false : null;
}

const farmerPairs: Answers<boolean | null> = new Map();
export function farmerPairCheck(request: Handler | undefined, post: Post, id: unknown, fan: unknown, now?: () => number): Promise<boolean | null> {
    if (!isCompleteId('farmer_id', id) || !isCompleteId('fayda_fan_id', fan)) return Promise.resolve(null);
    const key = normalizeId('farmer_id', id) + '|' + normalizeId('fayda_fan_id', fan);
    return shared(farmerPairs, key, () => checkFarmerPair(request, post, id, fan), (answer) => answer !== null, now);
}
export function forgetFarmerPair(id: unknown, fan: unknown): void { farmerPairs.delete(normalizeId('farmer_id', id) + '|' + normalizeId('fayda_fan_id', fan)); }

// What useOtherFarmer gives its readers: null only while the check is running. A finished check
// without a comparison, or one that failed, is false so rows never stay on loading.
export function otherFarmerValue(
    pair: string,
    settled: { pair: string; attempt: number; other: boolean | null } | null,
    attempt = 0,
): boolean | null {
    if (!pair) return false;
    if (!settled || settled.pair !== pair || settled.attempt !== attempt) return null;
    return settled.other === true;
}

export function landsStateOf(
    wantsLands: boolean,
    otherFarmer: boolean | null,
    landsFor: string,
    answered: { farmer: string; code: LandsState },
): LandsState {
    if (landsFor) return landsAnswerIsCurrent(answered.farmer, landsFor) ? answered.code : 'loading';
    if (wantsLands) return otherFarmer ? 'OTHER_FARMER' : otherFarmer === null ? 'loading' : 'NO_FARMER';
    return 'idle';
}

export function earlierStateOf(
    asks: boolean,
    otherFarmer: boolean | null,
    stagesKey: string,
    stagesKeyAnswered: string,
    hasList: boolean,
): EarlierState {
    if (asks && !stagesKey) return otherFarmer ? 'OTHER_FARMER' : otherFarmer === null ? 'loading' : 'need';
    if (stagesKey) return stagesKeyAnswered !== stagesKey ? 'loading' : hasList ? 'ready' : 'error';
    return 'idle';
}

// The pending check owns the gate through its eight-second limit, so a late answer cannot double-submit.
export async function submitUnlessMismatch(check: () => Promise<boolean | null>, submit: () => void, gate: { current: boolean }, timeoutMs = 8000): Promise<boolean> {
    if (gate.current) return false; gate.current = true; let settled = false;
    const answer = Promise.resolve().then(check).catch(() => null).then((value) => { settled = true; return value; });
    let timer: ReturnType<typeof setTimeout> | undefined;
    const result = await Promise.race([answer, new Promise<null>((resolve) => { timer = setTimeout(() => resolve(null), timeoutMs); })]);
    if (timer) clearTimeout(timer); if (result === true) { gate.current = false; return true; }
    submit(); if (settled) gate.current = false; else void answer.finally(() => { gate.current = false; }); return false;
}

// Forms without a complete pair retain their immediate Submit path.
export function submitWithFarmerPair(id: unknown, fan: unknown, check: () => Promise<boolean | null>, submit: () => void, gate: { current: boolean }, timeoutMs = 8000): Promise<boolean> {
    return isCompleteId('farmer_id', id) && isCompleteId('fayda_fan_id', fan) ? submitUnlessMismatch(check, submit, gate, timeoutMs) : (submit(), Promise.resolve(false));
}

// "Try again": the next question goes to the Farmer Registry, whatever is kept.
export const forgetLands = (farmerId: unknown, fan?: unknown) => {
    if (isCompleteId('farmer_id', farmerId)) landsOf.delete(landsKey('farmer_id', farmerId, fan));
    if (isCompleteId('fayda_fan_id', fan)) landsOf.delete(landsKey('fayda_fan_id', fan));
};

// Farmer look-up (G2R-922, RC02) and picking one of the farmer's plans (G2R-924, RC04, RC10).
//
// Both use OpenG2P's own register look-up, on records already in Crop, through the staff
// portal's existing routes: "register/records" (search_in_a_register) finds a record by its
// search text, "register/section-data" (get_section_records) reads its whole row, or the rows
// of a linked register (a Crop sown record's plans). No server code. A farmer who is not in
// Crop yet is not found here; the Farmer Registry fetch at Next fills them, as before.
// OanTextWidget.tsx shows them; the requests are at the end of this file.

export const FARMER_REGISTER = 'fa120001-0000-4000-8000-000000000001';
export const CROP_SOWN_REGISTER = '6b06a95a-9a6c-5a33-a33d-c1625716c59c';
export const PLANNING_REGISTER = '0c0343ca-bac1-5c41-ae5d-72476fa21033';

export const FARMER_LOOKUP = 'oan-farmer-lookup';
export const PLAN_PICK = 'oan-plan-pick';

type Row = Record<string, any>;
export type IdKind = 'farmer_id' | 'fayda_fan_id';

const text = (value: unknown) => (value === null || value === undefined ? '' : String(value).trim());

// The identifier as stored: Farmer ID without spaces, FAN as its 16 digits.
export function normalizeId(kind: IdKind, value: unknown): string {
    const raw = text(value);
    return kind === 'fayda_fan_id' ? raw.replace(/\s+/g, '') : raw.replace(/\s+/g, '').toUpperCase();
}

export function isCompleteId(kind: IdKind, value: unknown): boolean {
    const id = normalizeId(kind, value);
    return kind === 'fayda_fan_id' ? /^[0-9]{16}$/.test(id) : /^FR-[0-9]{10}$/.test(id);
}

// The rows a route answers, whatever the wrapping (records route: {records}; section data: a list).
export function rowsOf(response: unknown): Row[] {
    const body = response as any;
    for (const list of [body, body?.records, body?.response_payload, body?.records?.records]) {
        if (Array.isArray(list)) return list as Row[];
    }
    return [];
}

// A field of a whole record, or of a search result's display fields.
export function field(row: Row | undefined, name: string): string {
    if (!row) return '';
    if (row[name] !== undefined && row[name] !== null) return text(row[name]);
    const shown = Array.isArray(row.display_fields) ? row.display_fields.find((f: Row) => f?.field_name === name) : undefined;
    return text(shown?.value);
}

// Of whole records, the one whose identifier is exactly this one (the search matches part of a word).
export function exactRecord(records: Row[], kind: IdKind, value: unknown): Row | undefined {
    const id = normalizeId(kind, value);
    const hits = records.filter((record) => normalizeId(kind, field(record, kind)) === id);
    return hits.length === 1 ? hits[0] : undefined;
}

export type FarmerDetails = { farmer_id: string; fayda_fan_id: string; name: string; gender: string; place: string; status: string };

export function farmerDetails(record: Row): FarmerDetails {
    const name =
        field(record, 'farmer_name') ||
        [field(record, 'first_name'), field(record, 'middle_name'), field(record, 'last_name')].filter(Boolean).join(' ');
    const place = ['region_name', 'zone_name', 'woreda_name', 'kebele_name']
        .map((key) => field(record, key))
        .filter(Boolean)
        .join(', ');
    return {
        farmer_id: field(record, 'farmer_id'),
        fayda_fan_id: field(record, 'fayda_fan_id'),
        name,
        gender: field(record, 'gender'),
        place,
        status: field(record, 'status') || field(record, 'record_status'),
    };
}

// The other identifier to fill: the found farmer's, when the field is still empty.
export function otherId(kind: IdKind, details: FarmerDetails, current: unknown): string | null {
    if (text(current)) return null;
    const value = kind === 'farmer_id' ? details.fayda_fan_id : details.farmer_id;
    return value || null;
}

// The last fill of a Farmer ID and FAN pair: the field looked up from, its identifier, and what
// the look-up put in the other field. One per pair, so a later look-up the other way replaces it.
export type Filled = { source: string; from: string; value: string };

// What a look-up filled is kept for the page (the submission), in the browser's session
// storage, so a corrected identifier still empties it after the page is reloaded.
type StorageLike = { getItem(key: string): string | null; setItem(key: string, value: string): void; removeItem(key: string): void };
const FILL_PREFIX = 'oan-lookup-fill:';
export function fillKey(page: string, pair: string): string {
    return `${FILL_PREFIX}${page}:${pair}`;
}
export function readFill(storage: StorageLike | undefined, key: string): Filled | undefined {
    try {
        const raw = storage?.getItem(key);
        const found = raw ? JSON.parse(raw) : undefined;
        return found && typeof found.source === 'string' && typeof found.from === 'string' && typeof found.value === 'string'
            ? found : undefined;
    } catch {
        return undefined;
    }
}
export function writeFill(storage: StorageLike | undefined, key: string, filled: Filled | undefined): void {
    try {
        if (filled) storage?.setItem(key, JSON.stringify(filled));
        else storage?.removeItem(key);
    } catch {
        // a browser that refuses storage keeps the fill for this page view only
    }
}

// The filled identifier no longer belongs once the one it came from changes. Only while the
// field still holds what the look-up put there: a value typed over it is the user's.
export function isStaleFill(filled: Filled | undefined, source: string, kind: IdKind, value: unknown, other: unknown): boolean {
    return filled?.source === source && normalizeId(kind, value) !== filled.from && text(other) === filled.value;
}

// A Crop sown record of the intake's crop year and season (either may be unknown yet).
export function sameSeason(record: Row, cropYear: unknown, season: unknown): boolean {
    const year = text(cropYear);
    const wanted = text(season);
    return (!year || field(record, 'crop_year') === year) && (!wanted || field(record, 'production_season') === wanted);
}

export type Labels = Record<string, string>;

// "Land LAND-1 · Meher · Maize · 1.5 ha": what tells one plan of the farmer from another.
export function planLabel(plan: Row, labels: Labels = {}): string {
    const named = (code: string) => (code ? labels[code] || code : '');
    const area = field(plan, 'planned_area') || field(plan, 'land_area');
    return [
        field(plan, 'land_id') ? `Land ${field(plan, 'land_id')}` : '',
        named(field(plan, 'season')),
        named(field(plan, 'commodity')),
        area ? `${area} ha` : '',
    ]
        .filter(Boolean)
        .join(' · ');
}

// The active plans, with a key each, in the order the register gives them.
export function planChoices(plans: Row[], labels: Labels = {}): { key: string; label: string; plan: Row }[] {
    return plans
        .filter((plan) => !field(plan, 'record_status') || field(plan, 'record_status') === 'ACTIVE')
        .filter((plan) => field(plan, 'land_id'))
        .map((plan, index) => ({ key: field(plan, 'internal_record_id') || `plan-${index}`, label: planLabel(plan, labels), plan }));
}

// The row cells the chosen plan sets: each named column the plan has a value for. The actual
// date, growth duration and crop area are never in the list, so they stay the user's.
export function planCells(plan: Row, prefix: string, columns: string[]): Record<string, unknown> {
    const cells: Record<string, unknown> = {};
    for (const column of columns) {
        const value = plan[column];
        if (value !== undefined && value !== null && text(value) !== '') cells[`${prefix}${column}`] = value;
    }
    return cells;
}

// The cells the previous pick set that the next one does not, emptied. A cell the user has
// changed since is left alone.
export function cellsToClear(
    previous: Record<string, unknown>,
    next: Record<string, unknown>,
    row: Record<string, unknown>,
): Record<string, string> {
    const stale = Object.keys(previous).filter((key) => !(key in next) && text(row[key]) === text(previous[key]));
    return Object.fromEntries(stale.map((key) => [key, '']));
}

// The dialog row prefix of a table cell ("<table>-dlg-<n>-"), or null outside a row dialog.
export function rowPrefix(config: Row): string | null {
    const widgetId = text(config['widget-id']);
    const column = text(config['column-key']);
    if (!column || !widgetId.includes('-dlg-') || !widgetId.endsWith(`-${column}`)) return null;
    return widgetId.slice(0, widgetId.length - column.length);
}

// "Is planning record created?" is Yes.
export const isYes = (value: unknown) => value === true || ['true', 'yes'].includes(text(value).toLowerCase());

// --- the requests, through the staff portal's own routes ---------------------------------

export type Handler = (service: string, endpoint: string, method: string, params: Record<string, unknown>) => Promise<unknown>;

const MAX_CANDIDATES = 5;

// search_in_a_register: the records whose search text has the identifier.
export async function searchRegister(request: Handler, registerId: string, searchText: string): Promise<Row[]> {
    return rowsOf(await request('register', 'records', 'POST', {
        register_id: registerId,
        search_text: searchText,
        current_page: 1,
        page_size: MAX_CANDIDATES,
    }));
}

// get_section_records: the whole rows of sectionRegisterId linked to the record (the record itself
// when both registers are the same).
export async function sectionRecords(request: Handler, registerId: string, recordId: string, sectionRegisterId: string): Promise<Row[]> {
    return rowsOf(await request('register', 'section-data', 'POST', {
        register_id: registerId,
        internal_record_id: recordId,
        section_register_id: sectionRegisterId,
    }));
}

// The farmer with exactly this Farmer ID or FAN, from Crop's Farmer register, else from the
// farmer's Crop sown records (which carry the same identity). Undefined: not in Crop.
export async function findFarmer(request: Handler, kind: IdKind, value: unknown): Promise<Row | undefined> {
    const id = normalizeId(kind, value);
    for (const registerId of [FARMER_REGISTER, CROP_SOWN_REGISTER]) {
        const hits = await searchRegister(request, registerId, id);
        const whole: Row[] = [];
        for (const hit of hits.slice(0, MAX_CANDIDATES)) {
            const shown = field(hit, kind);
            if (shown && normalizeId(kind, shown) !== id) continue;
            const recordId = field(hit, 'internal_record_id');
            if (recordId) whole.push(...(await sectionRecords(request, registerId, recordId, registerId)));
        }
        const found = exactRecord(whole, kind, id);
        if (found) return found;
    }
    return undefined;
}

// The farmer's plans for the intake's crop year and season: the Planning rows of each of the
// farmer's Crop sown records of that year and season.
export async function farmerPlans(
    request: Handler,
    kind: IdKind,
    value: unknown,
    cropYear: unknown,
    season: unknown,
): Promise<Row[]> {
    const id = normalizeId(kind, value);
    const hits = await searchRegister(request, CROP_SOWN_REGISTER, id);
    const plans: Row[] = [];
    for (const hit of hits.slice(0, MAX_CANDIDATES)) {
        const shown = field(hit, kind);
        if (shown && normalizeId(kind, shown) !== id) continue;
        const recordId = field(hit, 'internal_record_id');
        if (!recordId) continue;
        const [record] = await sectionRecords(request, CROP_SOWN_REGISTER, recordId, CROP_SOWN_REGISTER);
        if (!record || normalizeId(kind, field(record, kind)) !== id || !sameSeason(record, cropYear, season)) continue;
        plans.push(...(await sectionRecords(request, CROP_SOWN_REGISTER, recordId, PLANNING_REGISTER)));
    }
    return plans;
}

// Code -> name for the season and crop lists, to name the plans.
const labelLists = new Map<string, Promise<Labels>>();
export function listLabels(request: Handler, attributeId: string): Promise<Labels> {
    let found = labelLists.get(attributeId);
    if (!found) {
        found = request('attributes', 'values', 'POST', { attribute_id: attributeId, page_size: 300 }).then((response) => {
            const body = response as any;
            const list = [body, body?.attribute_values, body?.response_payload?.attribute_values].find(Array.isArray) ?? [];
            return Object.fromEntries((list as Row[]).map((v) => [String(v.value_code ?? ''), String(v.value_display ?? v.value_code ?? '')]));
        });
        found.catch(() => labelLists.delete(attributeId));
        labelLists.set(attributeId, found);
    }
    return found;
}

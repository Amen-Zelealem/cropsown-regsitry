// Farmer look-up (G2R-922, RC02) and picking one of the farmer's plans (G2R-924, RC04, RC10).
//
// Both use OpenG2P's own register look-up, on records already in Crop, through the staff
// portal's existing routes: "register/records" (search_in_a_register) finds a record by its
// search text, "register/section-data" (get_section_records) reads its whole row, or the rows
// of a linked register (a Crop sown record's plans). No server code. A farmer who is not in
// Crop yet is not found here; they are fetched from the Farmer Registry after Submit, as before.
// OanTextWidget.tsx shows them; the requests are at the end of this file.

import { plain } from './rowRules';

export const FARMER_REGISTER = 'fa120001-0000-4000-8000-000000000001';
export const CROP_SOWN_REGISTER = '6b06a95a-9a6c-5a33-a33d-c1625716c59c';
export const PLANNING_REGISTER = '0c0343ca-bac1-5c41-ae5d-72476fa21033';

export const FARMER_LOOKUP = 'oan-farmer-lookup';
export const PLAN_PICK = 'oan-plan-pick';

type Row = Record<string, any>;
export type IdKind = 'farmer_id' | 'fayda_fan_id';

const text = (value: unknown) => (value === null || value === undefined ? '' : String(plain(value)).trim());

// The identifier as stored: Farmer ID without spaces, FAN as its 16 digits.
export function normalizeId(kind: IdKind, value: unknown): string {
    const raw = text(value);
    return kind === 'fayda_fan_id' ? raw.replace(/\s+/g, '') : raw.replace(/\s+/g, '').toUpperCase();
}

export function isCompleteId(kind: IdKind, value: unknown): boolean {
    const id = normalizeId(kind, value);
    return kind === 'fayda_fan_id' ? /^[0-9]{16}$/.test(id) : /^FR-[0-9]{10}$/.test(id);
}

// Whether an identifier a list shows can be this one. The API hides the last digits in lists
// (FR-90000*****), so the caller reads the whole record before trusting a match.
export function mayBeId(kind: IdKind, shown: unknown, id: string): boolean {
    const listed = normalizeId(kind, shown);
    return listed.length === id.length && [...listed].every((char, index) => char === '*' || char === id[index]);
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

// A lookup can complete an empty sibling field; it never replaces something already entered.
export function otherId(kind: IdKind, details: FarmerDetails, current: unknown): string | null {
    const otherKind: IdKind = kind === 'farmer_id' ? 'fayda_fan_id' : 'farmer_id';
    const value = details[otherKind];
    return value && !text(current) ? value : null;
}

// The FAN field should not call a known Crop farmer "not in Crop" after the paired lookup fails.
export function missingLookupStatus(kind: IdKind, pairComplete: boolean, farmerIdInCrop: boolean, code?: string): 'idle' | 'missing' | 'registryMissing' {
    if (kind === 'fayda_fan_id' && pairComplete && farmerIdInCrop && code !== 'FARMER_MISMATCH') return 'idle';
    return code === 'FARMER_NOT_FOUND' ? 'registryMissing' : 'missing';
}

// The same for an answer that took a while: a filled field stays as entered while the request ran.
export function lateOtherId(kind: IdKind, details: FarmerDetails, current: unknown): string | null {
    return otherId(kind, details, current);
}

// Farmer ID and FAN are kept a pair from what the form holds, not from what the page remembers,
// so it works on a reopened draft too. Each field keeps `last`: its complete identifier that
// stood beside the other value. `typed`: the user is in the field; otherwise its value was
// loaded with the form, or written by the other field's look-up.
//
// A changed Farmer ID clears its old FAN. A changed FAN clears its Farmer ID only when this page's
// lookup wrote that ID and the user has not touched it since. A lookup fills only an empty field.
export function onIdChange(
    kind: IdKind, last: string | undefined, value: unknown, other: unknown, typed: boolean, lookupWroteOther = false,
): { empty: boolean; lookUp: boolean } {
    if (!isCompleteId(kind, value)) return { empty: false, lookUp: false };
    const changed = normalizeId(kind, value) !== last;
    const beside = !!text(other);
    const empty = typed && beside && !!last && changed && (kind === 'farmer_id' || lookupWroteOther);
    return { empty, lookUp: empty || !beside || (typed && changed) };
}

// `last` after a change. A field emptied by the other one, or not loaded yet, has none.
export function lastId(
    kind: IdKind, last: string | undefined, value: unknown, other: unknown, typed: boolean,
): string | undefined {
    if (!typed && !text(value)) return undefined;
    return isCompleteId(kind, value) && text(other) ? normalizeId(kind, value) : last;
}

// A field of the same section as dataPath ("<section>.<field>"): the screen shows it, and Next saves it,
// from under that path once the section holds it, else from the field's own id.
export function shownValue(values: Row, dataPath: string, name: string): unknown {
    const section = dataPath.split('.').slice(0, -1).join('.');
    return values[section]?.[name] ?? values[name];
}

// The change that sets such a field, in both places.
export function fieldWrite(values: Row, dataPath: string, name: string, value: unknown): Row {
    const section = dataPath.split('.').slice(0, -1).join('.');
    return section ? { [name]: value, [section]: { ...values[section], [name]: value } } : { [name]: value };
}

// A Crop sown record of the intake's crop year and season (either may be unknown yet).
export function sameSeason(record: Row, cropYear: unknown, season: unknown): boolean {
    const year = text(cropYear);
    const wanted = text(season);
    return (!year || field(record, 'crop_year') === year) && (!wanted || field(record, 'production_season') === wanted);
}

export type Labels = Record<string, string>;

// "Land LAND-1 · Meher · Maize · 1.5 hectares": what tells one plan of the farmer from another.
export function planLabel(plan: Row, labels: Labels = {}, landWord = 'Land', unit = 'hectares'): string {
    const named = (code: string) => (code ? labels[code] || code : '');
    const area = field(plan, 'planned_area') || field(plan, 'land_area');
    return [
        field(plan, 'land_id') ? `${landWord} ${field(plan, 'land_id')}` : '',
        named(field(plan, 'season')),
        named(field(plan, 'commodity')),
        area ? `${area} ${unit}` : '',
    ]
        .filter(Boolean)
        .join(' · ');
}

// The active plans, with a key each, in the order the register gives them.
export function planChoices(plans: Row[], labels: Labels = {}, landWord?: string, unit?: string): { key: string; label: string; plan: Row }[] {
    return plans
        .filter((plan) => !field(plan, 'record_status') || field(plan, 'record_status') === 'ACTIVE')
        .filter((plan) => field(plan, 'land_id'))
        .map((plan, index) => ({ key: field(plan, 'internal_record_id') || `plan-${index}`, label: planLabel(plan, labels, landWord, unit), plan }));
}

// The row cells the chosen plan sets: each named column the plan has a value for. The actual
// date, growth duration and crop area are never in the list, so they stay the user's.
export function planCells(plan: Row, prefix: string, columns: string[]): Record<string, unknown> {
    const cells: Record<string, unknown> = {};
    for (const column of columns) {
        const value = plan[column];
        if (value !== undefined && value !== null && text(value) !== '') cells[`${prefix}${column}`] = plain(value);
    }
    return cells;
}

// The cells each dialog row's last picked plan set, also read by the Crop column (useCropFilter.ts).
export const pickedCells = new Map<string, Record<string, unknown>>();

// The plan a row already holds (filled before this screen was loaded): of the plans of its Land ID,
// the one most of the row's cells match.
export function heldPlan(plans: Row[], row: Record<string, unknown>, prefix: string, columns: string[]): Row | undefined {
    const matches = (plan: Row) =>
        Object.entries(planCells(plan, prefix, columns)).filter(([key, value]) => text(row[key]) === text(value)).length;
    return plans
        .filter((plan) => text(plan.land_id) === text(row[`${prefix}land_id`]))
        .sort((a, b) => matches(b) - matches(a))[0];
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

// A farmer has a Crop sown record for each crop year and season; the plans are in the matching ones.
const MAX_CANDIDATES = 50;

// The staff portal's handler answers null when a request fails; that is not an empty answer.
function answered(response: unknown): unknown {
    if (response === null || response === undefined) throw new Error('look-up request failed');
    return response;
}

// search_in_a_register: the records whose search text has the identifier.
export async function searchRegister(request: Handler, registerId: string, searchText: string): Promise<Row[]> {
    return rowsOf(answered(await request('register', 'records', 'POST', {
        register_id: registerId,
        search_text: searchText,
        current_page: 1,
        page_size: MAX_CANDIDATES,
    })));
}

// get_section_records: the whole rows of sectionRegisterId linked to the record (the record itself
// when both registers are the same).
export async function sectionRecords(request: Handler, registerId: string, recordId: string, sectionRegisterId: string): Promise<Row[]> {
    return rowsOf(answered(await request('register', 'section-data', 'POST', {
        register_id: registerId,
        internal_record_id: recordId,
        section_register_id: sectionRegisterId,
    })));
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
            if (shown && !mayBeId(kind, shown, id)) continue;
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
        if (shown && !mayBeId(kind, shown, id)) continue;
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
            const body = answered(response) as any;
            const list = [body, body?.attribute_values, body?.response_payload?.attribute_values].find(Array.isArray) ?? [];
            return Object.fromEntries((list as Row[]).map((v) => [String(v.value_code ?? ''), String(v.value_display ?? v.value_code ?? '')]));
        });
        found.catch(() => labelLists.delete(attributeId));
        labelLists.set(attributeId, found);
    }
    return found;
}

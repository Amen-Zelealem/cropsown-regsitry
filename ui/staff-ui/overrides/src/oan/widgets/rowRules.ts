// Crop rows that fill themselves: which cells of a table row come from the farmer's land in the
// Farmer Registry or from an earlier approved record, and which of them the user may not type.
// Pure helpers; RowFill.tsx reads and writes the row, lookups.ts holds the requests.
//
// The columns say what they are by marks in the section metadata:
//   "oan-land-picker": true            the Land ID, picked from a list
//   "oan-cluster-plan": true           beside it: the picked land also brings its approved cluster plan
//   "oan-earlier-stages": [...]        the question "Is there an earlier record?", nearest stage first
//   "oan-variety-of": "commodity"      the Variety, listed for the crop in that column
//   "oan-fill": "land"                 always grey: the picked land, or the earlier record
//               "earlier"              grey when the earlier record gave a value, else typed
//               "season"               always grey: the season at the top
//               "registered"           always grey: Yes when the land came from the Farmer Registry
// A Sowing or Harvest row can hold a clustered land as well, in the columns named "cluster_..." or
// shown only for clustered land; they follow the same rules, but have no crop of their own.

export const LAND_PICKER = 'oan-land-picker';
export const CLUSTER_PLAN = 'oan-cluster-plan';
export const FILL = 'oan-fill';
export const EARLIER_STAGES = 'oan-earlier-stages';
export const VARIETY_OF = 'oan-variety-of';
export const HIDE_WHEN_EMPTY = 'oan-hide-when-empty';
export const OAN_REQUIRED = 'oan-required';
export const MAX_COLUMN = 'oan-max-column';

type Row = Record<string, any>;
type Column = Record<string, any>;
export type Cells = Record<string, unknown>;

// The database keeps 10.13 as 10.1300000000000007815970093361102044582366943359375 (the driver writes the
// float digit by digit). Only such digits go, past the 15 a float holds; 0.125 stays 0.125.
export function plain(value: unknown): unknown {
    const raw = String(value ?? '').trim();
    if (!/^-?\d+\.\d+$/.test(raw) || raw.replace(/\D/g, '').length < 16) return value;
    const clean = Number(Number(raw).toPrecision(15));
    if (typeof value === 'number') return clean;
    return String(clean).includes('e') ? value : String(clean);
}

const text = (value: unknown) => (value === null || value === undefined ? '' : String(plain(value)).trim());
const same = (a: unknown, b: unknown) => text(a) === text(b);
const filled = (value: unknown) => text(value) !== '';
export const isNo = (value: unknown) => value === false || ['false', 'no'].includes(text(value).toLowerCase());
export const isBlank = (value: unknown) => value === null || value === undefined || text(value) === '';

// What an area may be above its limit, as on the server: a stored 0.3 can come back as 0.29999999999999999.
export const LIMIT_MARGIN = 1e-6;

// Columns for the open row window: a column marked "oan-required" becomes required on the screen only
// (never in metadata, where the server reads widget-required for every channel), and a column marked
// "oan-hide-when-empty" stays hidden while its cell is empty even when its metadata show rule (e.g.
// cluster_status) matches. That keeps both conditions without replacing the cluster_status rule in
// metadata, where the platform cannot combine two rules. A column marked "oan-max-column" gets the value of
// that column as its highest value, so that the platform's own check holds Save (the sentence it shows is in
// OanNumberWidget.tsx). Without a value there, or with 0, it has no limit, as on the server.
export function rowWindowColumns(columns: Column[], row: Row, shows: (options: any, values: Row) => boolean): Column[] {
    return columns.map((column) => {
        let next = column;
        if (column[OAN_REQUIRED] === true) {
            next = { ...next, 'widget-required': true };
        }
        const highest = column[MAX_COLUMN] ? Number(text(row[column[MAX_COLUMN]]).replace(/,/g, '')) : 0;
        if (highest > 0) {
            next = { ...next, 'widget-data-validation': { ...next['widget-data-validation'], max: highest + LIMIT_MARGIN } };
        }
        if (column[HIDE_WHEN_EMPTY]) {
            const options = column['widget-data-options'];
            if ((!options || shows(options, row)) && isBlank(row[keyOf(column)])) {
                next = {
                    ...next,
                    'widget-data-options': { action: 'show', condition: { field: keyOf(column), operator: 'notEmpty' } },
                };
            }
        }
        return next;
    });
}

// Always the user's own: never filled, whatever the metadata marks.
const NEVER_FILLED = /(^|_)(date|area_sown|crop_area|planned_area|area_harvested|growth_duration_days|yield|seed_qty|seed_class|seed_source|fertilizer_type|fertilizer_qty|qty_harvested)$/;
export const mayFill = (column: string) => !NEVER_FILLED.test(column) && column !== 'expected_yield';

// The word for a code, however it is written (OWNER, owner); undefined when the list does not have it.
export function wordOf(list: { value: unknown; label: unknown }[] | undefined, code: unknown): string | undefined {
    const wanted = text(code);
    const found = list?.find((option) => text(option.value) === wanted)
        ?? list?.find((option) => text(option.value).toLowerCase() === wanted.toLowerCase());
    return wanted && found ? text(found.label) || undefined : undefined;
}

// --- the columns of a row -----------------------------------------------------------------

export type Part = {
    prefix: '' | 'cluster_';
    landId: string;
    question: string | null;
    stages: string[];
    crop: string | null;
    land: string[];
    earlier: string[];
    registered: string | null;
    /** No question: the picked land of the Farmer Registry brings its approved cluster plan. */
    clusterPlan: boolean;
    /** Its earlier records are the cluster rows of a stage, not the crop rows. */
    clustered: boolean;
};

const keyOf = (column: Column) => text(column['column-key']);
const partOf = (column: Column): Part['prefix'] =>
    /(^|_)cluster_(?!status$)/.test(keyOf(column)) || JSON.stringify(column['widget-data-options'] ?? '').includes('"CLUSTERED"') ? 'cluster_' : '';

// The independent and the clustered land of a row, each with a Land ID to pick; none without the mark.
export function rowParts(columns: Column[]): Part[] {
    return columns
        .filter((column) => column[LAND_PICKER])
        .map((picker) => {
            const landId = keyOf(picker);
            const prefix = landId.startsWith('cluster_') ? 'cluster_' : '';
            const clusterPlan = !!picker[CLUSTER_PLAN];
            // A cluster table has one land: "cluster_name" is a column of that one.
            const own = columns.filter((column) => clusterPlan || partOf(column) === prefix);
            const marked = (mark: string) =>
                own.filter((column) => column[FILL] === mark && keyOf(column) !== landId).map(keyOf).filter(mayFill);
            const question = own.find((column) => Array.isArray(column[EARLIER_STAGES]));
            const crop = prefix ? undefined : columns.find((column) => keyOf(column) === 'commodity');
            return {
                prefix,
                landId,
                question: question ? keyOf(question) : null,
                stages: clusterPlan ? ['planning'] : question ? question[EARLIER_STAGES].map(String) : [],
                crop: crop ? keyOf(crop) : null,
                land: marked('land'),
                earlier: marked('earlier').filter((key) => key !== (crop && keyOf(crop))),
                registered: marked('registered')[0] ?? null,
                clusterPlan,
                clustered: clusterPlan || prefix !== '',
            };
        });
}

// The open row window of a table: its cells are kept as "<table>-dlg-<n>-<column>".
export function openPrefix(values: Cells, tableId: string, columns: Column[]): string | null {
    const start = `${tableId}-dlg-`;
    let session = 0;
    for (const key of Object.keys(values)) {
        if (!key.startsWith(start) || values[key] === undefined) continue;
        const n = Number(key.slice(start.length).split('-', 1)[0]);
        if (n > session && columns.some((column) => key === `${start}${n}-${keyOf(column)}`)) session = n;
    }
    return session ? `${start}${session}-` : null;
}

export function rowOf(values: Cells, prefix: string, columns: Column[]): Row {
    return Object.fromEntries(columns.map((column) => [keyOf(column), values[`${prefix}${keyOf(column)}`]]));
}

export const withPrefix = (prefix: string, cells: Cells): Cells =>
    Object.fromEntries(Object.entries(cells).map(([key, value]) => [`${prefix}${key}`, value]));

// A row just added: nothing chosen in it yet.
export const isEmptyPart = (row: Row, part: Part) =>
    ![part.landId, part.question, part.crop, ...part.land].some((key) => key && filled(row[key]));

// --- lands --------------------------------------------------------------------------------

// As POST /api/farmer-registry/lands gives them.
export type Land = Row & { record_id?: unknown; land_id?: unknown };

// What tells one land from another: its Land ID, else its size, owner and place.
export function landKey(land: Row): string {
    if (filled(land.land_id)) return `id:${text(land.land_id).toUpperCase()}`;
    const area = filled(land.land_area) ? String(Number(land.land_area)) : '';
    const parts = [area, ...['ownership_type', 'kebele', 'latitude', 'longitude'].map((key) => text(land[key]))];
    return parts.some(Boolean) ? `no-id:${parts.join('|')}` : '';
}

const baseName = (column: string, part: Part) => (column.startsWith(part.prefix) ? column.slice(part.prefix.length) : column);

// The land a row holds, by the names a land has.
export function landOfRow(row: Row, part: Part): Row {
    const names = [part.landId, ...part.land].filter((key) => key.startsWith(part.prefix));
    return Object.fromEntries(names.map((key) => [baseName(key, part), row[key]]));
}

export type Words = { landId: string; noLandId: string; unit: string; name: (code: string) => string };

// "Land ID LAND-1 · 1.5 hectares · Owned · Region One, Zone One"; place: its names (farmRows.ts)
export function landLabel(land: Row, words: Words, place = ''): string {
    return [
        filled(land.land_id) ? `${words.landId} ${text(land.land_id)}` : words.noLandId,
        filled(land.land_area) ? `${text(land.land_area)} ${words.unit}` : '',
        filled(land.ownership_type) ? words.name(text(land.ownership_type)) : '',
        place,
    ].filter(Boolean).join(' · ');
}

const orNull = (value: unknown) => (filled(value) ? plain(value) : null);

// The cells a land of the Farmer Registry sets. Every land column is written, an unknown one empty.
export function landCells(land: Land, part: Part): Cells {
    const cells: Cells = { [part.landId]: orNull(land.land_id) };
    for (const column of part.land) cells[column] = orNull(land[baseName(column, part)]);
    if (part.registered) cells[part.registered] = false; // the column asks "not registered"
    return cells;
}

// No land, no intake: a land without a Land ID is listed but cannot be picked, also from an earlier record.
export const canPick = (land: Land | undefined) => filled(land?.land_id);

// --- the earlier record -------------------------------------------------------------------

export type Stage = { stage: string; rows: Row[] };
export type Earlier = { key: string; stage: string; landKey: string; crop: string; row: Row };

// One form per crop, as the server compares them: CROP_COMMODITY_TEFF, CROP_TEFF and teff are all TEFF.
export const bareCrop = (code: unknown) =>
    text(code).toUpperCase().replace(/[\s_]+/g, '_').replace(/^CROP_/, '').replace(/^COMMODITY_/, '');

const active = (row: Row) => !filled(row.record_status) || text(row.record_status).toUpperCase() === 'ACTIVE';

// A stage's row by the names a land has, or null when it is not of this part (independent or clustered).
function earlierRow(row: Row, part: Part): Row | null {
    const status = text(row.cluster_status); // a list, or one of the two
    if (part.prefix === '') return status && !status.includes('INDEPENDENT') ? null : row;
    if (status && !status.includes('CLUSTERED')) return null;
    const own = Object.entries(row).filter(([key, value]) => key.startsWith('cluster_') && filled(value));
    return { ...row, ...Object.fromEntries(own.map(([key, value]) => [key.slice('cluster_'.length), value])) };
}

const when = (row: Row) => text(row.last_approved_at) || text(row.created_at);

// The approved and active rows, the nearest stage first for each land and crop (a clustered land: for
// each land), the newest on top.
export function earlierRecords(stages: Stage[], part: Part): Earlier[] {
    const found: Earlier[] = [];
    for (const { stage, rows } of stages) {
        const known = new Set(found.map((item) => `${item.landKey} ${item.crop}`));
        const own = rows.filter(active).flatMap((raw, index) => {
            const row = earlierRow(raw, part);
            const crop = part.crop ? text(row?.commodity) : '';
            if (!row || (part.crop && !crop)) return [];
            const key = `${stage}:${text(raw.internal_record_id) || index}`;
            return [{ key, stage, landKey: landKey(row), crop, row }];
        });
        own.sort((a, b) => when(b.row).localeCompare(when(a.row)));
        found.push(...own.filter((item) => !known.has(`${item.landKey} ${bareCrop(item.crop)}`)).map((item) => ({ ...item, crop: bareCrop(item.crop) })));
    }
    return found.sort((a, b) => when(b.row).localeCompare(when(a.row)));
}

// Each land of the earlier records once, as its newest record has it.
export const earlierLands = (records: Earlier[]): Earlier[] =>
    records.filter((item, index) => records.findIndex((other) => other.landKey === item.landKey) === index);

export const recordsOn = (records: Earlier[], land: string): Earlier[] => records.filter((item) => item.landKey === land);

// "Teff", and with its area and date when the land has the same crop twice.
export function cropLabel(item: Earlier, all: Earlier[], words: Words): string {
    const name = words.name(text(item.row.commodity));
    if (all.filter((other) => other.crop === item.crop && other.landKey === item.landKey).length < 2) return name;
    const area = ['area_sown', 'actual_crop_area', 'planned_area', 'cluster_area_sown'].map((key) => text(item.row[key])).find(Boolean);
    const date = ['sowing_date', 'actual_cultivation_date', 'planned_date'].map((key) => text(item.row[key])).find(Boolean) || when(item.row);
    return [name, area && `${area} ${words.unit}`, date.slice(0, 10)].filter(Boolean).join(' · ');
}

// A plan is identified by its cluster name and ID.
export const clusterPlanLabel = ({ row }: Earlier): string =>
    [text(row.cluster_name) || text(row.reference), text(row.cluster_id)]
        .filter(Boolean).join(' · ');

// The land cells an earlier record sets, before one of its crops is chosen.
export function earlierLandCells(row: Row, part: Part): Cells {
    const cells: Cells = { [part.landId]: orNull(row.land_id) };
    for (const column of part.land) cells[column] = orNull(row[baseName(column, part)]);
    if (part.registered) cells[part.registered] = !isNo(row.is_plot_not_registered);
    return cells;
}

// All cells an earlier record sets. What it does not have stays the user's, unless it is land data.
export function earlierCells(item: Earlier, part: Part): Cells {
    const cells = earlierLandCells(item.row, part);
    if (part.crop) cells[part.crop] = item.row.commodity;
    for (const column of part.earlier) {
        const value = item.row[column] ?? item.row[baseName(column, part)];
        if (filled(value)) cells[column] = plain(value);
    }
    return cells;
}

// The cells a picked land sets with one of its cluster plans: the place as the Farmer Registry has it, the
// marked details from the plan. What the user typed stays; the Cluster ID and the season's dates are not typed.
const NOT_TYPED = ['cluster_id', 'start_gc', 'end_gc'];
export function clusterPlanCells(land: Cells, plan: Earlier, part: Part, row: Row, before: Cells): Cells {
    const free = (key: string) => NOT_TYPED.includes(key) || !filled(row[key]) || same(row[key], before[key]);
    const details = part.earlier.filter((key) => filled(plan.row[key]) && free(key));
    return { ...land, ...Object.fromEntries(details.map((key) => [key, plain(plan.row[key])])) };
}

// The cluster plan a saved row was filled from: the one whose Cluster ID it keeps.
export const planOfRow = (records: Earlier[], row: Row): Earlier[] =>
    records.filter((item) => filled(row.cluster_id) && same(item.row.cluster_id, row.cluster_id));

// The earlier record a row answered with No should have used.
export function overlooked(records: Earlier[], row: Row, part: Part): Earlier | undefined {
    const crop = part.crop ? bareCrop(row[part.crop]) : '';
    const land = landKey(landOfRow(row, part));
    return land && (crop || !part.crop) ? records.find((item) => item.landKey === land && item.crop === crop) : undefined;
}

// --- what was filled ----------------------------------------------------------------------

// A pick and the cells it set. Kept for the page in the browser's session storage, so that a row
// opened again, also after a reload, shows the same cells grey.
export type RowFill = { source: 'land' | 'earlier'; key: string; cells: Cells; plan?: string };

// Writes the next cells and empties what the last pick set and this one does not; a cell changed since stays.
export function changeFill(previous: Cells, next: Cells, row: Row): Cells {
    const stale = Object.keys(previous).filter((key) => !(key in next) && same(row[key], previous[key]));
    return { ...Object.fromEntries(stale.map((key) => [key, null])), ...next };
}

// The columns to empty when the question is answered anew: the last pick and, with Yes, what the
// user chose from the full lists. The dates of the season stay until a record brings its own.
export function answerCells(yes: boolean, fill: RowFill | null, row: Row, part: Part): Cells {
    const columns = [part.landId, ...part.land, part.registered];
    if (yes) columns.push(part.crop, ...part.earlier.filter((column) => !/(^|_)(start|end)_gc$/.test(column)));
    const cells: Cells = Object.fromEntries(columns.filter(Boolean).map((column) => [column as string, null]));
    return changeFill(fill?.cells ?? {}, cells, row);
}

// The pick a row opened again holds: the one whose every cell is still in the row.
export function heldFill(fills: RowFill[], row: Row): RowFill | null {
    const holds = fills.filter((fill) => Object.entries(fill.cells).every(([key, value]) => same(row[key], value)));
    return holds.sort((a, b) => Object.keys(b.cells).length - Object.keys(a.cells).length)[0] ?? null;
}

// The same without a memory (another browser): the earlier record of the row's land and crop.
export function matchedFill(records: Earlier[], row: Row, part: Part): RowFill | null {
    const matches = (item: Earlier) => Object.entries(earlierCells(item, part)).filter(([key, value]) => same(row[key], value));
    const land = landKey(landOfRow(row, part));
    const item = records
        .filter((other) => other.landKey === land && other.crop === (part.crop ? bareCrop(row[part.crop]) : ''))
        .sort((a, b) => matches(b).length - matches(a).length)[0];
    return item ? { source: 'earlier', key: item.key, cells: Object.fromEntries(matches(item)) } : null;
}

// Whether a cell is grey. names: what Master Data gave for the chosen crop.
export function isGrey(column: Column, row: Row, fill: RowFill | null, names: Cells = {}): boolean {
    // A map is as grey as the coordinates it sets.
    const key = text(column['oan-row-paths']?.latitude) || keyOf(column);
    const mark = column[FILL];
    if (['land', 'season', 'registered'].includes(mark)) return true;
    if (!mayFill(key)) return false;
    const holds = (cells: Cells | undefined) => !!cells && filled(cells[key]) && same(cells[key], row[key]);
    if (holds(names)) return true;
    return mark === 'earlier' && holds(fill?.cells);
}

const FILLS_KEPT = 60;
type StorageLike = { getItem(key: string): string | null; setItem(key: string, value: string): void };
export const fillsKey = (page: string, table: string) => `oan-row-fill:${page}:${table}`;

export function readFills(storage: StorageLike | undefined, key: string): RowFill[] {
    try {
        const kept = JSON.parse(storage?.getItem(key) ?? '[]');
        return Array.isArray(kept) ? kept.filter((fill) => fill && typeof fill.cells === 'object' && fill.cells) : [];
    } catch {
        return [];
    }
}

export function keepFill(storage: StorageLike | undefined, key: string, fill: RowFill): void {
    try {
        const others = readFills(storage, key).filter((kept) => JSON.stringify(kept) !== JSON.stringify(fill));
        storage?.setItem(key, JSON.stringify([...others, fill].slice(-FILLS_KEPT)));
    } catch {
        // a browser that refuses storage keeps the fill for this page view only
    }
}

// --- changing the farmer, crop year or season after rows exist ----------------------------

// The tables with rows in the form's values ("<register>.records").
export function tablesWithRows(values: Cells): string[] {
    return Object.keys(values).filter((key) => {
        const rows = (values[key] as Row | null)?.records;
        return Array.isArray(rows) && rows.some((row) => row?.edit_action !== 'DELETE');
    });
}

// The change that empties them, as the table's own Delete does it: a saved row is marked, a new one goes.
export function emptyRows(values: Cells): Cells {
    const change: Cells = {};
    for (const key of tablesWithRows(values)) {
        const rows = (values[key] as Row).records as Row[];
        const left = rows
            .filter((row) => row?.edit_action !== 'ADD' && filled(row?.internal_record_id))
            .map((row) => ({ ...row, edit_action: 'DELETE' }));
        change[key] = { records: left };
        // The table also keeps its rows under its own id.
        for (const id of Object.keys(values)) if (values[id] === rows) change[id] = left;
    }
    return change;
}

// Whether a change of this field asks first: it had another value, and rows were made with it.
export const asksFirst = (kept: unknown, value: unknown, values: Cells) =>
    filled(kept) && !same(kept, value) && tablesWithRows(values).length > 0;

// Farmer ID and FAN are one farmer: the look-up changes the second after the user changed the first.
// Which of the two asks (own: this field), or null. asked: the answer before, kept while the question
// is open, so that the second one does not ask again.
export type Pair = { own: unknown; other?: unknown };
export function whoAsks(kept: Pair, now: Pair, values: Cells, first: boolean, asked: 'own' | 'other' | null): 'own' | 'other' | null {
    const own = asksFirst(kept.own, now.own, values);
    const other = asksFirst(kept.other, now.other, values);
    if (!own && !other) return null;
    return asked ?? (own && (!other || first) ? 'own' : 'other');
}

// --- the season of the crop record --------------------------------------------------------

// Rows without a season of their own (Harvest stores none) show the crop record's. Not stored: the
// Harvest register has no such column. null: nothing to add.
export function rowsWithSeason(data: Cells, register: string, season: unknown): Cells | null {
    const rows = (data[register] as Row | undefined)?.records;
    const missing = (row: Row) => ['season', 'cluster_season'].filter((key) => !filled(row?.[key]));
    if (!filled(season) || !Array.isArray(rows) || !rows.some((row) => missing(row).length)) return null;
    return {
        ...data,
        [register]: { ...(data[register] as Row), records: rows.map((row) => ({ ...row, ...Object.fromEntries(missing(row).map((key) => [key, season])) })) },
    };
}

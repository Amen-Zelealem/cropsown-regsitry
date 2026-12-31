// Infestation incidents and the Sowing rows they belong to: which land and crop an incident can name,
// what it takes from the Sowing row, and which lands still need an incident.
// Pure helpers; IncidentTable.tsx shows them, the intake form asks incidentStop() at Submit.
//
// The section metadata names the parts:
//   on the table   "oan-sowing-register": "<register id>"   the rows the lands come from
//   on a column    "oan-sowing": "land" | "cluster_status" | "cluster_name" | "commodity"
//                                                            what the column takes from the Sowing row
//                  "oan-row-validation": {...}               checks of the row window only. The form checks
//                                                            the columns of every row again at Submit, also
//                                                            rows from ODK, files and iFarm that nobody
//                                                            typed here; these marks leave those alone.
import { isYes } from './lookups';
import { bareCrop } from './rowRules';

export const SOWING_REGISTER = 'oan-sowing-register';
export const SOWING_VALUE = 'oan-sowing';
export const ROW_VALIDATION = 'oan-row-validation';

type Row = Record<string, any>;
type Column = Record<string, any>;

export type SowingValue = 'land' | 'cluster_status' | 'cluster_name' | 'commodity';
/** A land of the Sowing rows with one of its crops. `sown`: the sowing date of each such row, earliest first. */
export type SowingLand = Record<SowingValue, string> & { key: string; pest: boolean; sown: string[] };

const text = (value: unknown) => (value === null || value === undefined ? '' : String(value).trim());
const landOf = (value: unknown) => text(value).toUpperCase();

// The lands a cluster status stands for, also in the older words CLUSTER, NON_CLUSTER and CLUSTER_STATUS_CLUSTERED.
function sidesOf(status: unknown): { independent: boolean; clustered: boolean } {
    const words = text(status).toUpperCase().replaceAll('CLUSTER_STATUS_', '').replace(/NON[_ -]?CLUSTER(ED)?/g, 'INDEPENDENT');
    return { independent: words.includes('INDEPENDENT'), clustered: words.includes('CLUSTER') };
}

const live = (row: Row | null | undefined): row is Row =>
    !!row && row.edit_action !== 'DELETE' && ['', 'ACTIVE'].includes(text(row.record_status).toUpperCase());

// The rows a list section holds under its register ("<register>.records").
export function rowsIn(data: Row | undefined, register: string): Row[] {
    const rows = data?.[register]?.records;
    return Array.isArray(rows) ? rows.filter(live) : [];
}

// The lands of the Sowing rows, once per land, cluster and crop. A row can hold an independent and a
// clustered land; the crop is then that of the independent one, for a clustered land has none in the form.
export function sowingLands(rows: Row[]): SowingLand[] {
    const found = new Map<string, SowingLand>();
    const add = (land: unknown, status: string, name: unknown, crop: unknown, pest: unknown, date?: unknown) => {
        if (!text(land)) return;
        const key = [landOf(land), status, text(name), bareCrop(crop)].join('|');
        const known = found.get(key) ?? { key, land: text(land), cluster_status: status, cluster_name: text(name), commodity: text(crop), pest: false, sown: [] };
        known.pest ||= isYes(pest);
        known.sown = [...known.sown, text(date)].filter(Boolean).sort();
        found.set(key, known);
    };
    for (const row of rows) {
        const stated = text(row.cluster_status); // a list, one of the two, or empty in older rows
        const { independent, clustered } = stated ? sidesOf(stated) : { independent: !!text(row.land_id), clustered: !!text(row.cluster_land_id) };
        if (independent) add(row.land_id, 'INDEPENDENT', '', row.commodity, row.has_pest_disease, row.sowing_date);
        // Older rows, and rows from files, keep the land of a clustered row in either column.
        if (clustered) add(row.cluster_land_id || (independent ? '' : row.land_id), 'CLUSTERED', row.cluster_name, independent ? '' : row.commodity, row.cluster_has_pest_disease);
    }
    return [...found.values()];
}

const VALUES: SowingValue[] = ['land', 'cluster_status', 'cluster_name', 'commodity'];
const comparable = (name: SowingValue, value: unknown) => (name === 'land' ? landOf(value) : name === 'commodity' ? bareCrop(value) : text(value));

// The column that takes each value, from the marks.
export function sowingColumns(columns: Column[]): Partial<Record<SowingValue, string>> {
    return Object.fromEntries(columns.filter((column) => VALUES.includes(column[SOWING_VALUE])).map((column) => [column[SOWING_VALUE], text(column['column-key'])]));
}

// The cells a chosen land sets; what the Sowing row does not have is emptied.
export function incidentCells(land: SowingLand, columns: Column[]): Row {
    return Object.fromEntries(Object.entries(sowingColumns(columns)).map(([name, key]) => [key, land[name as SowingValue] || null]));
}

// The Sowing land an incident names, when all of it agrees.
export function chosenLand(incident: Row, lands: SowingLand[], columns: Column[]): SowingLand | undefined {
    const keys = Object.entries(sowingColumns(columns)) as [SowingValue, string][];
    return lands.find((land) => keys.every(([name, key]) => comparable(name, incident[key]) === comparable(name, land[name])));
}

// Whether an incident's value and the Sowing land's say the same, or one of them does not say it.
function agrees(name: SowingValue, held: unknown, land: SowingLand): boolean {
    if (name === 'land') return landOf(held) === landOf(land.land);
    // What an incident leaves empty is no contradiction: ODK, files and iFarm do not always send it.
    if (!text(held)) return true;
    if (name === 'commodity') {
        // Sowing asks no crop for a clustered land, so an incident that brings one contradicts nothing.
        return (land.cluster_status === 'CLUSTERED' && !land.commodity) || bareCrop(held) === bareCrop(land.commodity);
    }
    if (name === 'cluster_status') return sidesOf(held)[land.cluster_status === 'CLUSTERED' ? 'clustered' : 'independent'];
    // A cluster name is typed twice in ODK; on an independent land it is left over and says nothing.
    const plain = (value: unknown) => text(value).replace(/\s+/g, ' ').toLowerCase();
    return land.cluster_status !== 'CLUSTERED' || plain(held) === plain(land.cluster_name);
}

// Whether an incident says something no Sowing row says (any more).
export function isStale(incident: Row, lands: SowingLand[], columns: Column[]): boolean {
    const keys = Object.entries(sowingColumns(columns)) as [SowingValue, string][];
    if (!landOf(incident[sowingColumns(columns).land ?? ''])) return false; // the Land ID itself is required
    return !lands.some((land) => keys.every(([name, key]) => agrees(name, incident[key], land)));
}

const once = (names: string[]) => names.filter((name, index) => names.findIndex((other) => landOf(other) === landOf(name)) === index);

/** What the section says about its rows. */
export type IncidentReport = {
    lands: SowingLand[];
    /** Lands with Pest / Disease Occurrence Yes and no incident. */
    missing: string[];
    /** Lands of incidents that no longer agree with a Sowing row. */
    stale: string[];
    /** No Sowing row says Yes, and no incident was entered. */
    nothingNeeded: boolean;
};

export function incidentReport(sowing: Row[], incidents: Row[], columns: Column[]): IncidentReport {
    const lands = sowingLands(sowing);
    const landColumn = sowingColumns(columns).land ?? 'land_id';
    const entered = new Set(incidents.map((incident) => landOf(incident[landColumn])));
    return {
        lands,
        missing: once(lands.filter((land) => land.pest && !entered.has(landOf(land.land))).map((land) => land.land)),
        stale: once(incidents.filter((incident) => isStale(incident, lands, columns)).map((incident) => text(incident[landColumn]))),
        nothingNeeded: lands.length > 0 && !incidents.length && !lands.some((land) => land.pest),
    };
}

// The columns as the row window checks them.
export function windowColumns(columns: Column[]): Column[] {
    return columns.map((column) =>
        column[ROW_VALIDATION] ? { ...column, 'widget-data-validation': { ...column['widget-data-validation'], ...column[ROW_VALIDATION] } } : column);
}

// The register an incident table's own rows are kept under.
export const registerOf = (table: Row) => text(table['widget-data-path']).replace(/\.records$/, '');

function markedTables(node: unknown): Row[] {
    if (Array.isArray(node)) return node.flatMap(markedTables);
    if (!node || typeof node !== 'object') return [];
    return (node as Row)[SOWING_REGISTER] ? [node as Row] : Object.values(node).flatMap(markedTables);
}

// At Submit, in the forms that ask for incidents: the lands that need an incident and have none, and the
// lands of incidents that do not agree with the Sowing rows.
// Of a section the form does not hold yet, the saved rows count.
export function incidentStop(sections: unknown, open: Row, saved: Row = {}): Pick<IncidentReport, 'missing' | 'stale'> {
    const values = { ...saved, ...open };
    const reports = markedTables(sections).map((table) =>
        incidentReport(rowsIn(values, text(table[SOWING_REGISTER])), rowsIn(values, registerOf(table)), table['widget-data-columns'] ?? []));
    return { missing: reports.flatMap((report) => report.missing), stale: reports.flatMap((report) => report.stale) };
}

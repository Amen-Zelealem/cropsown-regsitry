'use client';

/*
 * Crop rows that fill themselves (rules in rowRules.ts). Around the platform's row table: while a row
 * window is open, this reads the farmer's lands from the Farmer Registry and the approved records of
 * the earlier stages from Crop, answers "Is there an earlier record?" with Yes when there is one, and
 * writes what the user picks into the row. The cells of the window (OanTextWidget, CascadingSelectWidget,
 * OanNumberWidget, OanDateWidget, GeoPointWidget) ask useRow() whether they are grey and what to offer.
 *
 * The window drops the platform's enable and disable conditions, so grey is decided here. A table
 * without the marks renders exactly as before.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useTranslations } from 'next-intl';
import { DialogTableWidget, getValueByPath, setValueByPath, setValues, shouldShowWidget, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import { withCsrfHeaders } from '@/shared/utils/csrf';
import { farmerLands, farmerStages, forgetLands, isOtherFarmer, landsAnswerIsCurrent, landsIdentity, shared, stagesKeyOf, topValue, type Answers, type LandsCode, type Post } from './farmRows';
import { isCompleteId, isYes, normalizeId, type Handler } from './lookups';
import {
    FILL,
    answerCells,
    canPick,
    changeFill,
    clusterPlanCells,
    earlierCells,
    earlierLandCells,
    earlierLands,
    earlierRecords,
    fillsKey,
    heldFill,
    isEmptyPart,
    isGrey,
    isNo,
    keepFill,
    landCells,
    landKey,
    landOfRow,
    matchedFill,
    openPrefix,
    overlooked,
    planOfRow,
    readFills,
    recordsOn,
    rowOf,
    rowParts,
    rowWindowColumns,
    withPrefix,
    type Cells,
    type Earlier,
    type Land,
    type Part,
    type RowFill,
    type Stage,
} from './rowRules';

type Config = Record<string, any>;
type Row = Record<string, any>;

export type LandsState = 'idle' | 'loading' | 'ready' | 'NO_FARMER' | 'OTHER_FARMER' | LandsCode;
export type EarlierState = 'idle' | 'need' | 'loading' | 'ready' | 'error' | 'OTHER_FARMER';

/** What a cell of an open row window needs to know of its land: independent, or clustered. */
export type PartView = {
    part: Part;
    yes: boolean;
    no: boolean;
    lands: LandsState;
    landList: { key: string; land: Land }[];
    earlier: EarlierState;
    records: Earlier[];
    /** The land the row holds, by the names a land has. */
    held: Row;
    /** The land picked in the list, and the earlier record. */
    land: string;
    record: string;
    /** An opened row shows its saved land; the lands are read only when the user changes it. */
    saved: boolean;
    overlooked?: Earlier;
    /** The approved cluster plans of the picked land, and the chosen one. */
    plans: Earlier[];
    plan: string;
    pickPlan(key: string): void;
    pickLand(key: string): void;
    pickRecord(key: string): void;
    takeEarlier(): void;
    changeLand(): void;
    retry(): void;
};

type RowView = {
    prefix: string;
    parts: PartView[];
    isGrey(config: Config): boolean;
    isFilled(cell: string): boolean;
    /** The cells without those that hold what the earlier record brought. */
    keepFilled(cells: Cells): Cells;
    setNames(cells: Cells): void;
};

const RowContext = createContext<RowView | null>(null);

/** The open row a cell belongs to, or null outside a marked table's row window. */
export function useRow(config: Config): RowView | null {
    const row = useContext(RowContext);
    return row && String(config['widget-id'] ?? '').startsWith(row.prefix) ? row : null;
}

const post: Post = (url, body) =>
    fetch(url, {
        method: 'POST',
        credentials: 'include',
        headers: withCsrfHeaders('POST', { 'Content-Type': 'application/json' }),
        body: JSON.stringify(body),
    });

// Without the query: the first Next adds ?sid= to a new intake's address.
const page = () => (typeof window === 'undefined' ? '' : window.location.pathname);
const storage = () => {
    try {
        return typeof window === 'undefined' ? undefined : window.sessionStorage;
    } catch {
        return undefined;
    }
};

const stageLists: Answers<Stage[]> = new Map();
const farmerChecks: Answers<boolean> = new Map();
const pairOf = (farmerId: unknown, fan: unknown) => `${normalizeId('farmer_id', farmerId)}|${normalizeId('fayda_fan_id', fan)}`;

// What each open row got from an earlier record, by cell. Read at once, before the next render.
const broughtCells = new Map<string, Cells>();

/** Whether the Farmer ID and FAN are of two farmers; null while that is being looked up. */
export function useOtherFarmer(request: Handler | undefined, farmerId: unknown, fan: unknown): boolean | null {
    const both = !!request && isCompleteId('farmer_id', farmerId) && isCompleteId('fayda_fan_id', fan);
    const pair = both ? pairOf(farmerId, fan) : '';
    const [answer, setAnswer] = useState<{ pair: string; other: boolean }>({ pair: '', other: false });
    useEffect(() => {
        if (!pair || !request) return;
        let current = true;
        shared(farmerChecks, pair, () => isOtherFarmer(request, farmerId, fan), (other) => !other)
            .catch(() => false) // the look-up failed: the server still checks the pair
            .then((other) => current && setAnswer({ pair, other }));
        return () => {
            current = false;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [pair, request]);
    return answer.pair === pair ? answer.other : pair ? null : false;
}

type Env = {
    table: string;
    prefix: string | null;
    row: Row;
    columns: Config[];
    farmerId: unknown;
    fan: unknown;
    cropYear: unknown;
    season: unknown;
    otherFarmer: boolean | null;
    request: Handler | undefined;
};

type PartState = { prefix: string | null; fill: RowFill | null; changing: boolean; attempt: number };

function usePart(part: Part | undefined, env: Env): (PartView & { fill: RowFill | null }) | null {
    const dispatch = useDispatch();
    const { prefix, row, request, farmerId, cropYear, season } = env;
    const rowRef = useRef(row);
    rowRef.current = row;

    // The row as it was opened: empty (just added), or with the pick it holds.
    const opened = useRef<{ prefix: string | null; isNew: boolean; held: RowFill | null; auto: boolean }>({ prefix: null, isNew: false, held: null, auto: false });
    const memory = fillsKey(page(), `${env.table}:${part?.prefix ?? ''}`);
    if (part && opened.current.prefix !== prefix) {
        const isNew = !!prefix && isEmptyPart(row, part);
        opened.current = { prefix, isNew, auto: isNew, held: prefix && !isNew ? heldFill(readFills(storage(), memory), row) : null };
    }
    const [kept, setState] = useState<PartState>({ prefix: null, fill: null, changing: false, attempt: 0 });
    const state: PartState = kept.prefix === prefix ? kept : { prefix, fill: opened.current.held, changing: false, attempt: 0 };
    const stateRef = useRef(state);
    stateRef.current = state;
    const update = useCallback((change: Partial<PartState>) => {
        stateRef.current = { ...stateRef.current, ...change };
        setState(stateRef.current);
    }, []);

    const picker = part && env.columns.find((column) => column['column-key'] === part.landId);
    const active = !!part && !!prefix && shouldShowWidget(picker?.['widget-data-options'], row);
    const answer = part?.question ? row[part.question] : false;
    const yes = active && isYes(answer);
    const no = active && isNo(answer);

    // --- the earlier records ---
    const [kind, id] = isCompleteId('farmer_id', farmerId)
        ? (['farmer_id', farmerId] as const)
        : (['fayda_fan_id', env.fan] as const);
    const asks = active && !!part?.stages.length;
    const known = isCompleteId(kind, id) && !!String(cropYear ?? '') && !!String(season ?? '');
    const stagesKey = asks && known && env.otherFarmer === false && request
        ? stagesKeyOf(kind, id, cropYear, season, part!.stages, part!.clustered)
        : '';
    const [stages, setStages] = useState<{ key: string; list: Stage[] | null }>({ key: '', list: null });
    useEffect(() => {
        if (!stagesKey || !request || !part) return;
        let current = true;
        // An empty list is not kept: a record may be approved meanwhile.
        const ask = () => farmerStages(request, kind, id, cropYear, season, part.stages, part.clustered);
        shared(stageLists, stagesKey, ask, (found) => earlierRecords(found, part).length > 0)
            .then((list) => current && setStages({ key: stagesKey, list }))
            .catch(() => current && setStages({ key: stagesKey, list: null }));
        return () => {
            current = false;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [stagesKey, request, state.attempt]);
    const list = stages.key === stagesKey ? stages.list : null;
    const records = useMemo(() => (list && part ? earlierRecords(list, part) : []), [list, part]);
    let earlier: EarlierState = 'idle';
    if (asks && !stagesKey) earlier = env.otherFarmer ? 'OTHER_FARMER' : env.otherFarmer === null ? 'loading' : 'need';
    else if (stagesKey) earlier = stages.key !== stagesKey ? 'loading' : list ? 'ready' : 'error';

    // --- the lands of the Farmer Registry ---
    const wantsLands = no && (opened.current.auto || state.changing);
    const landsIdentityValue = landsIdentity(farmerId, env.fan);
    const landsKind = landsIdentityValue?.kind ?? 'farmer_id';
    const landsValue = landsIdentityValue?.value ?? '';
    const landsFor = wantsLands && env.otherFarmer === false && landsIdentityValue ? `${landsKind}:${landsValue}` : '';
    const [answered, setAnswered] = useState<{ farmer: string; lands: Land[]; code: LandsState }>({ farmer: '', lands: [], code: 'idle' });
    useEffect(() => {
        if (!landsFor) return;
        let current = true;
        setAnswered((before) => (before.farmer === landsFor && before.code === 'ready' ? before : { farmer: landsFor, lands: [], code: 'loading' }));
        farmerLands(post, landsKind, landsValue).then((found) => {
            if (!current) return;
            setAnswered('lands' in found ? { farmer: landsFor, lands: found.lands, code: 'ready' } : { farmer: landsFor, lands: [], code: found.code });
        });
        return () => {
            current = false;
        };
    }, [landsFor, state.attempt]);
    let lands: LandsState = 'idle';
    if (landsFor) lands = landsAnswerIsCurrent(answered.farmer, landsFor) ? answered.code : 'loading';
    else if (wantsLands) lands = env.otherFarmer ? 'OTHER_FARMER' : env.otherFarmer === null ? 'loading' : 'NO_FARMER';
    const landList = useMemo(
        () => (lands === 'ready' ? answered.lands : []).map((land, index) => ({ key: `land:${land.record_id ?? index}`, land })),
        [lands, answered.lands],
    );

    // --- writing ---
    const write = useCallback(
        (cells: Cells) => {
            if (!prefix || !Object.keys(cells).length) return;
            rowRef.current = { ...rowRef.current, ...cells };
            dispatch(setValues(withPrefix(prefix, cells) as never));
        },
        [dispatch, prefix],
    );
    const setFill = useCallback(
        (source: RowFill['source'], key: string, cells: Cells, plan?: string) => {
            if (!prefix) return;
            const fill: RowFill = { source, key, cells, plan };
            const change = changeFill(stateRef.current.fill?.cells ?? {}, cells, rowRef.current);
            // The Crop cell keeps what came with an earlier record (useCropFilter.ts).
            if (source === 'earlier') broughtCells.set(prefix, withPrefix(prefix, cells));
            else broughtCells.delete(prefix);
            keepFill(storage(), memory, fill);
            update({ fill, changing: stateRef.current.changing });
            write(change);
        },
        [memory, prefix, update, write],
    );
    const pickRecord = useCallback(
        (key: string) => {
            const item = records.find((record) => record.key === key);
            if (part && item) setFill('earlier', item.key, earlierCells(item, part));
        },
        [part, records, setFill],
    );
    const landWithPlan = useCallback(
        (key: string, planKey?: string) => {
            const land = landList.find((item) => item.key === key)?.land;
            if (!part || !canPick(land)) return;
            const cells = landCells(land!, part);
            const plans = part.clusterPlan ? recordsOn(records, landKey(land!)) : [];
            // One plan is taken by itself; of several the user chooses.
            const plan = planKey ? plans.find((item) => item.key === planKey) : plans.length === 1 ? plans[0] : undefined;
            if (!plan) setFill('land', key, cells);
            else setFill('land', key, clusterPlanCells(cells, plan, part, rowRef.current, stateRef.current.fill?.cells ?? {}), plan.key);
        },
        [landList, part, records, setFill],
    );
    const pickLand = useCallback(
        (key: string) => {
            if (!part) return;
            if (!yes) {
                landWithPlan(key);
                return;
            }
            const here = recordsOn(records, key).filter((item) => canPick(item.row));
            // One crop, or a clustered land, which has no crop: its record is the newest.
            if (here.length === 1 || (here.length && !part.crop)) pickRecord(here[0].key);
            else if (here.length) setFill('earlier', `on:${key}`, earlierLandCells(here[0].row, part));
        },
        [landWithPlan, part, pickRecord, records, setFill, yes],
    );
    // The plans were read after the land was picked. A land without one stays as it is.
    useEffect(() => {
        const fill = stateRef.current.fill;
        if (!part?.clusterPlan || !fill || fill.plan || !(opened.current.auto || stateRef.current.changing)) return;
        if (recordsOn(records, landKey(landOfRow(rowRef.current, part))).length === 1) landWithPlan(fill.key);
    }, [landWithPlan, part, records]);

    // An earlier record is there: a new row answers Yes by itself, once; the user can change it.
    const answeredFor = useRef<string | null>(null);
    useEffect(() => {
        if (!part?.question || !active || !opened.current.isNew || answeredFor.current === prefix) return;
        if (String(answer ?? '') !== '') answeredFor.current = prefix;
        else if (earlier === 'ready' && records.some((item) => canPick(item.row))) {
            answeredFor.current = prefix;
            write({ [part.question]: true });
        }
    }, [active, answer, earlier, part, prefix, records, write]);

    // A new answer empties what the old one brought.
    const lastAnswer = useRef<{ prefix: string | null; answer: string }>({ prefix: null, answer: '' });
    const wanted = useRef<string | null>(null);
    useEffect(() => {
        const now = yes ? 'yes' : no ? 'no' : '';
        const before = lastAnswer.current;
        lastAnswer.current = { prefix, answer: now };
        if (!part?.question || !prefix || before.prefix !== prefix || before.answer === now) return;
        write(answerCells(yes, stateRef.current.fill, rowRef.current, part));
        broughtCells.delete(prefix);
        opened.current.auto = true;
        update({ fill: null, changing: true });
        if (yes && wanted.current) pickRecord(wanted.current);
        wanted.current = null;
    }, [no, part, pickRecord, prefix, update, write, yes]);

    // The only land, and the only crop on it, are chosen by themselves.
    useEffect(() => {
        if (!yes || earlier !== 'ready' || !opened.current.auto || stateRef.current.fill) return;
        const choices = earlierLands(records).filter((item) => canPick(item.row));
        if (choices.length === 1) pickLand(choices[0].landKey);
    }, [earlier, pickLand, records, state.fill, yes]);

    // A row opened again where its pick is not remembered: the earlier record it matches.
    useEffect(() => {
        if (!part || !(yes || part.clusterPlan) || opened.current.auto || stateRef.current.changing || stateRef.current.fill || !records.length) return;
        const fill = matchedFill(part.clusterPlan ? planOfRow(records, rowRef.current) : records, rowRef.current, part);
        if (fill) update({ fill });
    }, [part, records, update, yes]);

    if (!part || !active || !prefix) return null;
    const held = landOfRow(row, part);
    const heldLand = landKey(held);
    const fill = state.fill;
    return {
        part,
        yes,
        no,
        lands,
        landList,
        earlier,
        records,
        held,
        land: yes
            ? heldLand
            : fill?.source === 'land' && landList.some((item) => item.key === fill.key) ? fill.key : '',
        record: fill?.source === 'earlier' ? fill.key : '',
        saved: no && !opened.current.auto && !state.changing,
        overlooked: no ? overlooked(records, row, part) : undefined,
        plans: part.clusterPlan && fill?.source === 'land' ? recordsOn(records, heldLand) : [],
        plan: fill?.plan ?? '',
        pickPlan: (key) => fill && landWithPlan(fill.key, key),
        pickLand,
        pickRecord,
        takeEarlier: () => {
            const item = overlooked(records, rowRef.current, part);
            if (!item || !part.question) return;
            wanted.current = item.key;
            write({ [part.question]: true });
        },
        changeLand: () => update({ changing: true }),
        retry: () => {
            if (no) forgetLands(farmerId, env.fan);
            if (!no || part.clusterPlan) stageLists.delete(stagesKey);
            if (!records.length) setStages({ key: '', list: null });
            setAnswered({ farmer: '', lands: [], code: 'idle' });
            update({ attempt: state.attempt + 1 });
        },
        fill,
    };
}

const NO_COLUMNS: Config[] = [];

function FillingTable({ config }: { config: Config }) {
    const dispatch = useDispatch();
    const { dataSourceRequestHandler, hostContext } = useWidgetContext() as {
        dataSourceRequestHandler?: Handler;
        hostContext?: Record<string, string | undefined>;
    };
    const values = useSelector((state: WidgetRootState) => state.widget.values as Record<string, any>);
    const table = String(config['widget-id'] ?? '');
    const columns: Config[] = config['widget-data-columns'] ?? NO_COLUMNS;
    const parts = useMemo(() => rowParts(columns), [columns]);
    const prefix = useMemo(() => openPrefix(values, table, columns), [columns, table, values]);
    const row = useMemo(() => (prefix ? rowOf(values, prefix, columns) : {}), [columns, prefix, values]);

    const top = (name: string) => topValue(values, name);
    const farmerId = top('farmer_id');
    const fan = top('fayda_fan_id');
    const season = top('production_season');
    const otherFarmer = useOtherFarmer(prefix && parts.length ? dataSourceRequestHandler : undefined, farmerId, fan);
    const env: Env = {
        table, prefix, row, columns, farmerId, fan, cropYear: top('crop_year'), season, otherFarmer, request: dataSourceRequestHandler,
    };
    // A row has at most two lands: the independent one and the clustered one.
    const own = usePart(parts[0], env);
    const clustered = usePart(parts[1], env);

    // The season at the top is the row's season. A row of an approved record keeps the one it was saved with.
    const seasonColumns = useMemo(() => columns.filter((column) => column[FILL] === 'season').map((column) => String(column['column-key'])), [columns]);
    const isIntake = !!hostContext && 'form_register_id' in hostContext;
    useEffect(() => {
        if (!prefix || !season) return;
        const stale = seasonColumns.filter((key) => (isIntake || !row[key]) && row[key] !== season);
        if (stale.length) dispatch(setValues(withPrefix(prefix, Object.fromEntries(stale.map((key) => [key, season]))) as never));
    }, [dispatch, isIntake, prefix, row, season, seasonColumns]);

    const [names, setNames] = useState<{ prefix: string | null; cells: Cells }>({ prefix: null, cells: {} });
    const filled = useRef<Set<string>>(new Set());
    filled.current = new Set([own, clustered].flatMap((part) =>
        Object.entries(part?.fill?.cells ?? {}).filter(([, value]) => value !== null).map(([key]) => `${prefix}${key}`)));

    const view: RowView | null = prefix
        ? {
            prefix,
            parts: [own, clustered].filter((part) => part !== null),
            isGrey: (column) =>
                [own, clustered, null].some((part) => isGrey(column, row, part?.fill ?? null, names.prefix === prefix ? names.cells : {})),
            isFilled: (cell) => filled.current.has(cell),
            keepFilled: (cells) => {
                const brought = broughtCells.get(prefix) ?? {};
                return Object.fromEntries(Object.entries(cells).filter(([cell]) =>
                    !(cell in brought) || String(brought[cell] ?? '') !== String(values[cell] ?? '')));
            },
            setNames: (cells) => setNames({ prefix, cells: Object.fromEntries(Object.entries(cells).map(([cell, value]) => [cell.slice(prefix.length), value])) }),
        }
        : null;
    const dialogConfig = useMemo(() => {
        if (!prefix) return config;
        const nextColumns = rowWindowColumns(columns, row, shouldShowWidget as never);
        return nextColumns.some((column, index) => column !== columns[index])
            ? { ...config, 'widget-data-columns': nextColumns }
            : config;
    }, [columns, config, prefix, row]);
    return (
        <RowContext.Provider value={view}>
            <DialogTableWidget config={dialogConfig as never} />
        </RowContext.Provider>
    );
}

export function OanDialogTableWidget({ config }: { config: Config }) {
    const dispatch = useDispatch();
    const values = useSelector((state: WidgetRootState) => state.widget.values as Record<string, any>);
    const recordsPath = String(config['widget-data-path'] ?? '');
    const displayOnlyTwins = useMemo<string[]>(
        () => (config['widget-data-columns'] ?? NO_COLUMNS)
            .filter((column: Config) => column.widget === 'oan-ethiopian-twin' && column['widget-twin-save'] !== true)
            .map((column: Config) => String(column['column-key'])),
        [config],
    );
    useEffect(() => {
        if (!recordsPath || !displayOnlyTwins.length) return;
        const rows = getValueByPath(values, recordsPath);
        const hasSavedNullTwin = (row: any) => row && ['ADD', 'UPDATE'].includes(row.edit_action)
            && displayOnlyTwins.some((key) => Object.prototype.hasOwnProperty.call(row, key) && row[key] === null);
        if (!Array.isArray(rows) || !rows.some(hasSavedNullTwin)) return;
        const cleanRows = rows.map((row) => {
            if (!row || typeof row !== 'object' || !hasSavedNullTwin(row)) return row;
            const clean = { ...row };
            displayOnlyTwins.forEach((key) => { if (clean[key] === null) delete clean[key]; });
            return clean;
        });
        dispatch(setValues(setValueByPath({}, recordsPath, cleanRows) as never));
    }, [dispatch, displayOnlyTwins, recordsPath, values]);
    const marked = (config['widget-data-columns'] ?? NO_COLUMNS).some((column: Config) => column[FILL]);
    if (!marked || config['widget-readonly']) return <DialogTableWidget config={config as never} />;
    return <FillingTable config={config} />;
}

/** A text in the language of the screen, else the English one. */
export function useSay() {
    const t = useTranslations();
    return useCallback((key: string, fallback: string = key) => (key && t.has(key) ? t(key) : fallback), [t]);
}

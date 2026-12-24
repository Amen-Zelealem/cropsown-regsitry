'use client';

/*
 * The platform text field, plus two look-ups on records already in Crop (lookups.ts):
 *
 * - "oan-farmer-lookup" on Farmer ID and FAN (G2R-922): a complete Farmer ID or FAN finds the
 *   farmer, fills the other identifier when it is empty, and shows the farmer's name, gender and
 *   place under the field. A farmer not in Crop yet is fetched from the Farmer Registry at Next.
 * - "oan-plan-pick" on a Cultivation row's Land ID (G2R-924): with "Is planning record created?"
 *   Yes, the farmer's plans for the intake's crop year and season are offered; picking one fills
 *   the row's plan fields at once (Land ID, crop, land, season, dates, crop details, location).
 *   The actual date, growth duration and crop area are left to the user.
 *
 * Every text field without a mark renders exactly as before.
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useTranslations } from 'next-intl';
import { TextInputWidget, setValues, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import {
    FARMER_LOOKUP,
    PLAN_PICK,
    cellsToClear,
    farmerDetails,
    fillKey,
    readFill,
    writeFill,
    isCompleteId,
    isStaleFill,
    isYes,
    normalizeId,
    otherId,
    planCells,
    planChoices,
    rowPrefix,
    type FarmerDetails,
    farmerPlans,
    findFarmer,
    listLabels,
    type Filled,
    type Handler,
    type IdKind,
    type Labels,
} from './lookups';

type Config = Record<string, any>;

const DELAY_MS = 400;
// Kept outside the fields, which are mounted again when a section or row dialog reopens:
// what the last look-up of each Farmer ID and FAN pair filled, and the cells each row's last picked plan set.
const lookupFills = new Map<string, Filled>();
// The page (path and submission) the fills belong to, and the browser's session storage for them.
const pageKey = () => (typeof window === 'undefined' ? '' : `${window.location.pathname}${window.location.search}`);
const session = () => {
    try {
        return typeof window === 'undefined' ? undefined : window.sessionStorage;
    } catch {
        return undefined;
    }
};
const pickedCells = new Map<string, Record<string, unknown>>();
const say = (t: ReturnType<typeof useTranslations>, key: string, fallback: string) => (t.has(key) ? t(key) : fallback);

function useHandler(): Handler | undefined {
    return (useWidgetContext() as { dataSourceRequestHandler?: Handler }).dataSourceRequestHandler;
}

function FarmerLookupField({ config }: { config: Config }) {
    const t = useTranslations();
    const dispatch = useDispatch();
    const request = useHandler();
    const mark = config[FARMER_LOOKUP] as { kind: IdKind; other: string };
    const widgetId = String(config['widget-id'] ?? '');
    const value = useSelector((state: WidgetRootState) => (state.widget.values as Record<string, unknown>)[widgetId]);
    const other = useSelector((state: WidgetRootState) => (state.widget.values as Record<string, unknown>)[mark.other]);
    const [state, setState] = useState<{ status: 'idle' | 'looking' | 'found' | 'missing'; details?: FarmerDetails }>({ status: 'idle' });

    const pair = [widgetId, mark.other].sort().join('|');
    const otherRef = useRef(other);
    otherRef.current = other;
    useEffect(() => {
        // A corrected identifier empties what was filled from the old one, then looks up again.
        const stored = fillKey(pageKey(), pair);
        if (!lookupFills.has(pair)) {
            const kept = readFill(session(), stored);
            if (kept) lookupFills.set(pair, kept);
        }
        if (isStaleFill(lookupFills.get(pair), widgetId, mark.kind, value, otherRef.current)) {
            lookupFills.delete(pair);
            writeFill(session(), stored, undefined);
            otherRef.current = '';
            dispatch(setValues({ [mark.other]: '' } as never));
        }
        // Looked up only when this identifier is complete and the other one is still empty, i.e.
        // when the user enters one of them; the identifier the look-up fills does not look up again.
        if (!request || !isCompleteId(mark.kind, value) || String(otherRef.current ?? '').trim()) {
            setState({ status: 'idle' });
            return;
        }
        let current = true;
        const timer = setTimeout(() => {
            setState({ status: 'looking' });
            findFarmer(request, mark.kind, value)
                .then((record) => {
                    if (!current) return;
                    if (!record) return setState({ status: 'missing' });
                    const details = farmerDetails(record);
                    const fill = otherId(mark.kind, details, otherRef.current);
                    if (fill) {
                        const filled = { source: widgetId, from: normalizeId(mark.kind, value), value: fill };
                        lookupFills.set(pair, filled);
                        writeFill(session(), fillKey(pageKey(), pair), filled);
                        dispatch(setValues({ [mark.other]: fill } as never));
                    }
                    setState({ status: 'found', details });
                })
                .catch(() => current && setState({ status: 'idle' }));
        }, DELAY_MS);
        return () => {
            current = false;
            clearTimeout(timer);
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [value, request]);

    const details = state.details;
    return (
        <div data-oan-farmer-lookup="">
            <TextInputWidget config={config as never} />
            {state.status === 'looking' && (
                <p className="mt-1 text-sm text-neutral-first/60">{say(t, 'oan_farmer_lookup_looking', 'Looking for the farmer…')}</p>
            )}
            {state.status === 'found' && details && (
                <div className="mt-1 rounded-[8px] border border-primary-second/40 bg-secondary-first px-3 py-2 text-sm" role="status">
                    <p className="font-medium text-neutral-first">{details.name || details.farmer_id}</p>
                    <p className="text-neutral-first/80">
                        {[details.farmer_id, details.fayda_fan_id && `FAN ${details.fayda_fan_id}`, details.gender, details.place]
                            .filter(Boolean)
                            .join(' · ')}
                    </p>
                </div>
            )}
            {state.status === 'missing' && (
                <p className="mt-1 text-sm text-neutral-first/70" role="status">
                    {say(
                        t,
                        'oan_farmer_lookup_missing',
                        'This farmer is not in Crop yet; the details are fetched from the Farmer Registry at the next step.',
                    )}
                </p>
            )}
        </div>
    );
}

type PlanMark = { when: string; farmer: string; fan: string; year: string; season: string; fill: string[] };

function PlanPickField({ config }: { config: Config }) {
    const t = useTranslations();
    const dispatch = useDispatch();
    const request = useHandler();
    const mark = config[PLAN_PICK] as PlanMark;
    const prefix = rowPrefix(config);
    const values = useSelector((state: WidgetRootState) => state.widget.values as Record<string, unknown>);
    const wanted = prefix ? isYes(values[`${prefix}${mark.when}`]) : false;
    const farmerId = values[mark.farmer];
    const fan = values[mark.fan];
    const [kind, id]: [IdKind, unknown] | [null, null] = isCompleteId('farmer_id', farmerId)
        ? ['farmer_id', farmerId]
        : isCompleteId('fayda_fan_id', fan)
          ? ['fayda_fan_id', fan]
          : [null, null];
    const cropYear = values[mark.year];
    const season = values[mark.season];

    const [plans, setPlans] = useState<Record<string, any>[] | null>(null);
    const [labels, setLabels] = useState<Labels>({});
    useEffect(() => {
        if (!request || !wanted || !kind) {
            setPlans(null);
            return;
        }
        let current = true;
        Promise.all([
            farmerPlans(request, kind, id, cropYear, season),
            listLabels(request, 'CROP_SEASON').catch(() => ({})),
            listLabels(request, 'CROP_COMMODITY').catch(() => ({})),
        ])
            .then(([found, seasons, crops]) => {
                if (!current) return;
                setLabels({ ...seasons, ...crops });
                setPlans(found);
            })
            .catch(() => current && setPlans([]));
        return () => {
            current = false;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [request, wanted, kind, String(id ?? ''), String(cropYear ?? ''), String(season ?? '')]);

    const choices = useMemo(() => planChoices(plans ?? [], labels), [plans, labels]);
    const [chosen, setChosen] = useState('');
    const label = say(t, 'oan_plan_pick', "The farmer's plans");

    return (
        <div data-oan-plan-pick="">
            {prefix && wanted && plans !== null && (
                <div className="mb-2">
                    {choices.length > 0 ? (
                        <label className="flex flex-col gap-1 text-sm">
                            <span className="font-medium text-neutral-first">{label}</span>
                            <select
                                className="h-9 rounded-[8px] border border-primary-second/60 bg-neutral-second px-2 text-sm"
                                value={chosen}
                                onChange={(event) => {
                                    const choice = choices.find((c) => c.key === event.target.value);
                                    setChosen(event.target.value);
                                    if (!choice || !prefix) return;
                                    const cells = planCells(choice.plan, prefix, mark.fill);
                                    // A row filled before this screen was loaded: the plan of its Land ID.
                                    const held = plans?.find((p) => String(p.land_id) === String(values[`${prefix}land_id`]));
                                    const previous = pickedCells.get(prefix) ?? (held ? planCells(held, prefix, mark.fill) : {});
                                    pickedCells.set(prefix, cells);
                                    dispatch(setValues({ ...cellsToClear(previous, cells, values), ...cells } as never));
                                }}
                            >
                                <option value="">{say(t, 'oan_plan_pick_choose', 'Choose a plan (plot, season and crop)')}</option>
                                {choices.map((choice) => (
                                    <option key={choice.key} value={choice.key}>
                                        {choice.label}
                                    </option>
                                ))}
                            </select>
                        </label>
                    ) : (
                        <p className="text-sm text-neutral-first/70" role="status">
                            {say(t, 'oan_plan_pick_none', 'No plan of this farmer for this crop year and season is in Crop yet; enter the Land ID of the plan.')}
                        </p>
                    )}
                </div>
            )}
            <TextInputWidget config={config as never} />
        </div>
    );
}

export function OanTextWidget({ config }: { config: Config }) {
    if (config?.[FARMER_LOOKUP]) return <FarmerLookupField config={config} />;
    if (config?.[PLAN_PICK] && rowPrefix(config)) return <PlanPickField config={config} />;
    return <TextInputWidget config={config as never} />;
}

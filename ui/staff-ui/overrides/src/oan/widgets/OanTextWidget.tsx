'use client';

/*
 * The platform text field, plus two look-ups on records already in Crop (lookups.ts):
 *
 * - "oan-farmer-lookup" on Farmer ID and FAN (G2R-922): a complete Farmer ID or FAN finds the
 *   farmer, fills the other identifier when it is empty, and shows the farmer's name, gender and
 *   place under the field. A farmer not in Crop yet is fetched from the Farmer Registry after Submit.
 * - "oan-plan-pick" on a Cultivation row's Land ID (G2R-924): with "Is planning record created?"
 *   Yes, the farmer's plans for the intake's crop year and season are offered; picking one fills
 *   the row's plan fields at once (Land ID, crop, land, season, dates, crop details, location).
 *   The actual date, growth duration and crop area are left to the user.
 *
 * In a crop row that fills itself (RowFill.tsx) the Land ID marked "oan-land-picker" is picked from a
 * list, and the filled cells are grey; so is an infestation incident's, from the Sowing rows (IncidentTable.tsx).
 * Every text field without a mark renders exactly as before.
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { useDispatch, useSelector, useStore } from 'react-redux';
import { useTranslations } from 'next-intl';
import { TextInputWidget, setValues, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import {
    FARMER_LOOKUP,
    PLAN_PICK,
    cellsToClear,
    farmerDetails,
    fieldWrite,
    heldPlan,
    pickedCells,
    isCompleteId,
    isYes,
    lastId,
    lateOtherId,
    missingLookupStatus,
    onIdChange,
    planCells,
    planChoices,
    rowPrefix,
    shownValue,
    type FarmerDetails,
    farmerPlans,
    findFarmer,
    listLabels,
    type Handler,
    type IdKind,
    type Labels,
} from './lookups';
import { SowingCell, useFromSowing } from './IncidentTable';
import { GreyField, LandPicker, Note, LAND_FARMER_NOT_FOUND } from './RowFields';
import { post, useOtherFarmer, useRow, useSay } from './RowFill';
import { LAND_PICKER } from './rowRules';
import { useRowsGuard } from './useRowsGuard';
import { farmerLands } from './farmRows';

type Config = Record<string, any>;

const DELAY_MS = 400;
const lookupWrittenFarmerIds = new Map<string, string>();
// The cells each row's last picked plan set are kept outside the fields (lookups.ts), which are
// mounted again when a section or row dialog reopens.
const say = (t: ReturnType<typeof useTranslations>, key: string, fallback: string) => (t.has(key) ? t(key) : fallback);
function useHandler(): Handler | undefined {
    return (useWidgetContext() as { dataSourceRequestHandler?: Handler }).dataSourceRequestHandler;
}

function FarmerLookupField({ config }: { config: Config }) {
    const t = useTranslations();
    const dispatch = useDispatch();
    const store = useStore<WidgetRootState>();
    const request = useHandler();
    const mark = config[FARMER_LOOKUP] as { kind: IdKind; other: string };
    const widgetId = String(config['widget-id'] ?? '');
    const path = String(config['widget-data-path'] ?? '');
    const pairScope = path.split('.').slice(0, -1).join('.');
    const values = useSelector((state: WidgetRootState) => state.widget.values as Record<string, unknown>);
    const value = shownValue(values, path, widgetId);
    const other = shownValue(values, path, mark.other);
    const [state, setState] = useState<{ status: 'idle' | 'looking' | 'found' | 'missing' | 'registryMissing'; details?: FarmerDetails }>({ status: 'idle' });

    const box = useRef<HTMLDivElement>(null);
    const last = useRef<string | undefined>(undefined);
    const initialized = useRef(false);
    const typed = () => !!box.current?.contains(document.activeElement);
    // The store as it is now: the other field's effect may just have written to it.
    const now = () => store.getState().widget.values as Record<string, unknown>;
    const writeOther = (next: string) => dispatch(setValues(fieldWrite(now(), path, mark.other, next) as never));

    useEffect(() => {
        setState({ status: 'idle' });
        const currentOther = shownValue(now(), path, mark.other);
        if (!initialized.current) {
            lookupWrittenFarmerIds.delete(pairScope);
            initialized.current = true;
        }
        if (mark.kind === 'farmer_id' && typed()) lookupWrittenFarmerIds.delete(pairScope);
        const canClearFarmerId = mark.kind === 'fayda_fan_id'
            && lookupWrittenFarmerIds.get(pairScope) === String(currentOther ?? '').replace(/\s+/g, '').toUpperCase();
        const step = onIdChange(mark.kind, last.current, value, currentOther, typed(), canClearFarmerId);
        // Emptied before the look-up runs, so the old farmer's identifier cannot be saved with this one.
        if (step.empty) {
            writeOther('');
            lookupWrittenFarmerIds.delete(pairScope);
        }
        if (!request || !step.lookUp) {
            setState({ status: 'idle' });
            return;
        }
        let current = true;
        const timer = setTimeout(() => {
            setState({ status: 'looking' });
            findFarmer(request, mark.kind, value)
                .then(async (record) => {
                    if (!current) return;
                    if (!record) {
                        const farmerId = mark.kind === 'farmer_id' ? value : shownValue(now(), path, mark.other);
                        const fan = mark.kind === 'fayda_fan_id' ? value : shownValue(now(), path, mark.other);
                        const pairComplete = isCompleteId('farmer_id', farmerId) && isCompleteId('fayda_fan_id', fan);
                        const farmerIdInCrop = mark.kind === 'fayda_fan_id' && pairComplete ? !!await findFarmer(request, 'farmer_id', farmerId).catch(() => undefined) : false;
                        const checked = pairComplete ? await farmerLands(post, 'farmer_id', farmerId, undefined, fan) : await farmerLands(post, mark.kind, value);
                        if (!current) return;
                        if ('code' in checked && checked.code === 'FARMER_MISMATCH') return setState({ status: 'idle' });
                        const status = missingLookupStatus(mark.kind, pairComplete, farmerIdInCrop, 'code' in checked ? checked.code : undefined);
                        return setState({ status });
                    }
                    const details = farmerDetails(record);
                    const fill = lateOtherId(mark.kind, details, shownValue(now(), path, mark.other));
                    if (fill) {
                        writeOther(fill);
                        if (mark.kind === 'fayda_fan_id') lookupWrittenFarmerIds.set(pairScope, fill.replace(/\s+/g, '').toUpperCase());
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

    useEffect(() => {
        setState((current) => current.status === 'missing' || current.status === 'registryMissing' ? { status: 'idle' } : current);
    }, [other]);

    // After the effect above, which reads what stood beside before this change.
    useEffect(() => {
        const values = now();
        last.current = lastId(mark.kind, last.current, shownValue(values, path, widgetId), shownValue(values, path, mark.other), typed());
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [value, other]);

    const details = state.details;
    return (
        <div data-oan-farmer-lookup="" ref={box}>
            <TextInputWidget config={config as never} />
            {state.status === 'looking' && (
                <p className="mt-1 text-sm text-neutral-first/60">{say(t, 'oan_farmer_lookup_looking', 'Looking for the farmer…')}</p>
            )}
            {state.status === 'found' && details && (
                <div className="mt-1 rounded-[8px] border border-primary-second/40 bg-secondary-first px-3 py-2 text-sm" role="status">
                    <p className="font-medium text-neutral-first">{details.name || details.farmer_id}</p>
                    <p className="text-neutral-first/80">
                        {[details.farmer_id, details.fayda_fan_id && `FAN ${details.fayda_fan_id}`,
                            details.gender && say(t, details.gender, details.gender), details.place]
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
                        'This farmer is not in Crop yet; the details are fetched from the Farmer Registry after you submit the intake.',
                    )}
                </p>
            )}
            {state.status === 'registryMissing' && (
                <Note alert>{say(t, ...LAND_FARMER_NOT_FOUND)}</Note>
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
            .catch(() => current && setPlans(null)); // the portal has shown the error; Land ID is typed as before
        return () => {
            current = false;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [request, wanted, kind, String(id ?? ''), String(cropYear ?? ''), String(season ?? '')]);

    const landWord = say(t, 'Land ID', 'Land');
    const unit = say(t, 'oan_unit_hectare', 'hectares');
    const choices = useMemo(() => {
        const names = Object.fromEntries(Object.entries(labels).map(([code, name]) => [code, say(t, name, name)]));
        return planChoices(plans ?? [], names, landWord, unit);
    }, [plans, labels, landWord, unit, t]);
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
                                    // A row filled before this screen was loaded: the plan it holds.
                                    const held = heldPlan(plans ?? [], values, prefix, mark.fill);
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

/**
 * Farmer ID or FAN with its look-up, which goes on as without rows. Rows were added for another
 * farmer: one question for the pair. Two of different farmers: one message, under the Farmer ID.
 */
function IdentifierField({ config }: { config: Config }) {
    const say = useSay();
    const request = useHandler();
    const mark = config[FARMER_LOOKUP] as { kind: IdKind; other: string };
    const values = useSelector((state: WidgetRootState) => state.widget.values as Record<string, unknown>);
    const guard = useRowsGuard(config);
    const otherFarmer = useOtherFarmer(
        mark.kind === 'farmer_id' && !guard.asking ? request : undefined,
        values[String(config['widget-id'] ?? '')],
        values[mark.other],
    );
    return (
        <>
            <FarmerLookupField config={config} />
            {otherFarmer && (
                <Note alert>{say('oan_farmer_mismatch', 'The Farmer ID and the FAN belong to different farmers, so no lands are shown.')}</Note>
            )}
            {guard.question}
        </>
    );
}

export function OanTextWidget({ config }: { config: Config }) {
    const row = useRow(config);
    const fromSowing = useFromSowing(config);
    if (fromSowing) return <SowingCell config={config} />;
    if (config?.[FARMER_LOOKUP]) return <IdentifierField config={config} />;
    const land = config[LAND_PICKER] && row?.parts.find((part) => part.part.landId === config['column-key']);
    if (land) return <LandPicker config={config} part={land} />;
    if (row?.isGrey(config)) return <GreyField config={config} />;
    if (config?.[PLAN_PICK] && rowPrefix(config)) return <PlanPickField config={config} />;
    return <TextInputWidget config={config as never} />;
}

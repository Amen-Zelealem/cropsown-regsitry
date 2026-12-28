'use client';

/*
 * The cells of a crop row that is filled (RowFill.tsx): a grey field, the list of lands, the crops of
 * the earlier record, and the short notes under them.
 */
import { useEffect, useState, type ReactNode } from 'react';
import { useSelector } from 'react-redux';
import { formatValue, owtFieldInputClass, useBaseWidget, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import { placeOf } from './farmRows';
import { listLabels, rowPrefix, type Handler } from './lookups';
import { canPick, clusterPlanLabel, cropLabel, earlierLands, landLabel, recordsOn, wordOf, type Words } from './rowRules';
import { useSay, type LandsState, type PartView } from './RowFill';

type Config = Record<string, any>;

/** A field laid out as the platform's own. */
export function Field({ config, required, children }: { config: Config; required?: boolean; children: ReactNode }) {
    const say = useSay();
    const label = say(String(config['widget-label'] ?? ''));
    return (
        <div className="mb-[10px]">
            <div className="flex flex-col sm:flex-row sm:items-start">
                <label
                    htmlFor={String(config['widget-id'])}
                    className="flex items-baseline min-w-0 max-w-full owt-field-label text-base font-medium md:min-w-[120px] sm:pr-4 sm:pt-1 mb-1 sm:mb-0"
                    style={{ fontFamily: 'Roboto, sans-serif' }}
                    title={label}
                >
                    <span className="min-w-0 truncate">{label}</span>
                    {required && <span className="ml-1 shrink-0 owt-field-required" aria-hidden="true">*</span>}
                </label>
                <div className="flex-1 min-w-0">{children}</div>
            </div>
        </div>
    );
}

const inputClass = (disabled: boolean) =>
    owtFieldInputClass({ disabled, className: 'w-full sm:w-[180px] max-w-full h-[30px] px-3 owt-shadow-sm' });

/** A value the user may not type: grey, and empty when there is none. A value no list names is shown as it is. */
export function GreyField({ config }: { config: Config }) {
    const say = useSay();
    const { value, dataSourceOptions, loading } = useBaseWidget({ config: config as never });
    const code = value === null || value === undefined ? '' : String(value);
    const word = wordOf(dataSourceOptions, code);
    const shown = word
        ? say(word)
        : config.widget === 'select'
          ? loading ? '' : say(code)
          : String(formatValue(value, config['widget-data-format'], config.widget) ?? '');
    return (
        <Field config={config}>
            <input id={String(config['widget-id'])} className={inputClass(true)} style={{ borderRadius: '10px' }} value={shown} title={shown} disabled readOnly data-oan-grey="" />
        </Field>
    );
}

export function Note({ children, alert }: { children: ReactNode; alert?: boolean }) {
    return (
        <p className={`mt-1 text-sm ${alert ? 'owt-field-error' : 'text-neutral-first/70'}`} role={alert ? 'alert' : 'status'}>
            {children}
        </p>
    );
}

export function NoteButton({ onClick, children }: { onClick: () => void; children: ReactNode }) {
    return (
        <button type="button" onClick={onClick} className="mt-1 mr-3 text-sm font-medium underline text-neutral-first">
            {children}
        </button>
    );
}

// The words of a land or crop; its codes are named by the list of the given cell, or by the Master
// Data list named when the row has no such cell.
export function useWords(cell: string, missing?: string): Words {
    const say = useSay();
    const { dataSourceRequestHandler: request } = useWidgetContext() as { dataSourceRequestHandler?: Handler };
    const own = useSelector((state: WidgetRootState) => state.widget.dataSources[cell]) as { value: unknown; label: string }[] | undefined;
    const [read, setRead] = useState<{ value: unknown; label: string }[]>([]);
    useEffect(() => {
        if (!missing || !request) return;
        let current = true;
        listLabels(request, missing)
            .then((labels) => current && setRead(Object.entries(labels).map(([value, label]) => ({ value, label }))))
            .catch(() => undefined);
        return () => {
            current = false;
        };
    }, [missing, request]);
    const list = missing ? read : own;
    return {
        landId: say('Land ID', 'Land'),
        noLandId: say('oan_land_no_id', 'No Land ID'),
        unit: say('oan_land_hectares', 'hectares'),
        name: (code) => say(wordOf(list, code) ?? code),
    };
}

// The names of the places of the lands listed, once they are read; codes are not shown meanwhile.
const placeKey = (land: Record<string, any>) => JSON.stringify([land.region, land.zone, land.woreda, land.kebele]);
function usePlaces(lands: Record<string, any>[]): (land: Record<string, any>) => string {
    const { dataSourceRequestHandler: request } = useWidgetContext() as { dataSourceRequestHandler?: Handler };
    const [places, setPlaces] = useState<Record<string, string>>({});
    const wanted = JSON.stringify([...new Set(lands.map(placeKey))]);
    useEffect(() => {
        if (!request) return;
        let current = true;
        for (const key of JSON.parse(wanted) as string[]) {
            const [region, zone, woreda, kebele] = JSON.parse(key);
            void placeOf(request, { region, zone, woreda, kebele }).then((place) => current && setPlaces((known) => ({ ...known, [key]: place })));
        }
        return () => {
            current = false;
        };
    }, [request, wanted]);
    return (land) => places[placeKey(land)] ?? '';
}

type Choice = { value: string; label: string; disabled?: boolean };
// The row window's Save leaves its message for an empty required cell; it goes once something is chosen.
export function SaveError({ config, value }: { config: Config; value: string }) {
    const errors = useSelector((state: WidgetRootState) => state.widget.errors[String(config['widget-id'])]);
    return !value && errors?.length ? <Note alert>{errors[0]}</Note> : null;
}

export function Choices({ config, value, choices, prompt, onPick }: { config: Config; value: string; choices: Choice[]; prompt: string; onPick: (value: string) => void }) {
    return (
        <select
            id={String(config['widget-id'])}
            className={inputClass(!choices.length)}
            style={{ borderRadius: '10px' }}
            value={value}
            disabled={!choices.length}
            title={choices.find((choice) => choice.value === value)?.label}
            onChange={(event) => event.target.value && onPick(event.target.value)}
        >
            <option value="">{prompt}</option>
            {choices.map((choice) => (
                <option key={choice.value} value={choice.value} disabled={choice.disabled}>{choice.label}</option>
            ))}
        </select>
    );
}

export const LAND_FARMER_NOT_FOUND: [string, string] = ['oan_land_farmer_not_found', 'The Farmer Registry shows no active farmer matching the Farmer ID or FAN; check what you entered, or ask your supervisor.'];

const LAND_NOTES: Partial<Record<LandsState, [string, string]>> = {
    loading: ['oan_land_loading', "Looking for the farmer's lands…"],
    NO_FARMER: ['oan_land_no_farmer', "Enter the Farmer ID or FAN first; the farmer's lands are then listed here."],
    BAD_FARMER_ID: ['oan_land_no_farmer', "Enter the Farmer ID or FAN first; the farmer's lands are then listed here."],
    OTHER_FARMER: ['oan_farmer_mismatch', 'The Farmer ID and the FAN belong to different farmers, so no lands are shown.'],
    FARMER_MISMATCH: ['oan_farmer_mismatch', 'The Farmer ID and the FAN belong to different farmers, so no lands are shown.'],
    FARMER_NOT_FOUND: LAND_FARMER_NOT_FOUND,
    NO_ACCESS: ['oan_land_no_access', 'You have no access to the Farmer Registry.'],
    SIGN_IN: ['oan_land_sign_in', 'You are signed out; sign in again in a new tab, then try again; what you entered stays here.'],
    UNAVAILABLE: ['oan_land_unavailable', 'The Farmer Registry does not answer.'],
};
const CAN_RETRY: LandsState[] = ['UNAVAILABLE', 'SIGN_IN', 'NO_ACCESS', 'FARMER_NOT_FOUND'];

// In a new tab, so that what was entered here stays; "Try again" then goes on.
const signIn = () => window.open(`/api/login?redirect_uri=${encodeURIComponent(window.location.origin)}`, '_blank', 'noopener');

/** Land ID: picked from the farmer's lands, or with Yes from the lands of the earlier records. Never typed. */
export function LandPicker({ config, part }: { config: Config; part: PartView }) {
    const say = useSay();
    const ownership = `${part.part.prefix}ownership_type`;
    const words = useWords(`${rowPrefix(config)}${ownership}`, part.part.land.includes(ownership) ? undefined : 'LAND_OWNERSHIP_TYPE');
    const listed = part.yes ? earlierLands(part.records).map((item) => item.row) : part.landList.map((item) => item.land);
    const placeName = usePlaces([part.held, ...listed]);
    const heldLabel = part.land || Object.values(part.held).some((value) => value !== null && value !== undefined && value !== '')
        ? landLabel(part.held, words, placeName(part.held)) : '';
    const again = <NoteButton onClick={part.retry}>{say('oan_try_again', 'Try again')}</NoteButton>;

    if (part.saved) {
        return (
            <Field config={config}>
                <input id={String(config['widget-id'])} className={inputClass(true)} style={{ borderRadius: '10px' }} value={heldLabel} title={heldLabel} disabled readOnly data-oan-grey="" />
                <NoteButton onClick={part.changeLand}>{say('oan_land_change', 'Change land')}</NoteButton>
            </Field>
        );
    }
    // No land, no intake: without a Land ID a land is shown, with the reason, but cannot be picked.
    const addFirst = say('oan_land_none', 'Add the land in the Farmer Registry first.');
    const choice = (value: string, land: Record<string, any>): Choice =>
        canPick(land)
            ? { value, label: landLabel(land, words, placeName(land)) }
            : { value, label: `${landLabel(land, words, placeName(land))} (${addFirst})`, disabled: true };
    const choices = part.yes
        ? earlierLands(part.records).map((item) => choice(item.landKey, item.row))
        : part.landList.map((item) => choice(item.key, item.land));
    // A registry that did not answer is another matter: see LAND_NOTES.
    const read = part.yes ? part.earlier === 'ready' && choices.length > 0 : part.no && part.lands === 'ready';
    const none = read && choices.every((item) => item.disabled);
    // A saved land whose record is no longer found stays shown.
    if (part.yes && part.land && !choices.some((choice) => choice.value === part.land)) choices.push({ value: part.land, label: heldLabel });
    const note = part.no ? LAND_NOTES[part.lands] : undefined;
    return (
        <Field config={config} required={!!config['widget-required']}>
            <Choices
                config={config}
                value={part.land}
                choices={choices}
                prompt={say('oan_land_pick', 'Choose a land')}
                onPick={part.pickLand}
            />
            {part.plans.length > 1 && (
                // Not a list: a field of the row window is too narrow for a name and an ID, and a list cuts them off.
                <fieldset className="mt-2 min-w-0 text-sm">
                    <legend className="mb-1 font-medium">{say('oan_cluster_plan_pick', 'Choose an approved cluster plan')}</legend>
                    {part.plans.map((item) => (
                        <label key={item.key} className="mb-1 flex items-start gap-2">
                            <input
                                type="radio"
                                name={`${config['widget-id']}-plan`}
                                className="mt-1 shrink-0"
                                checked={part.plan === item.key}
                                onChange={() => part.pickPlan(item.key)}
                            />
                            <span className="min-w-0 break-words">{clusterPlanLabel(item)}</span>
                        </label>
                    ))}
                </fieldset>
            )}
            {part.part.clusterPlan && part.earlier === 'error' && (
                <>
                    <Note alert>{say('oan_cluster_plan_error', 'The approved cluster plans could not be read.')}</Note>
                    <NoteButton onClick={part.retry}>{say('oan_try_again', 'Try again')}</NoteButton>
                </>
            )}
            {note && <Note alert={!['loading', 'NO_FARMER'].includes(part.lands)}>{say(...note)}</Note>}
            {none ? <Note alert>{addFirst}</Note> : !note && <SaveError config={config} value={part.land} />}
            {part.no && part.lands === 'SIGN_IN' && <NoteButton onClick={signIn}>{say('oan_sign_in', 'Sign in')}</NoteButton>}
            {part.no && (CAN_RETRY.includes(part.lands) || none || (!part.land && choices.some((item) => item.disabled))) && again}
        </Field>
    );
}

/** Under "Is there an earlier record?": what was found. */
export function EarlierNote({ part }: { part: PartView }) {
    const say = useSay();
    switch (part.earlier) {
        case 'loading':
            return <Note>{say('oan_earlier_looking', 'Looking for earlier records…')}</Note>;
        case 'need':
            return <Note>{say('oan_earlier_need_season', 'Choose the farmer, crop year and season first.')}</Note>;
        case 'OTHER_FARMER':
            return <Note alert>{say('oan_farmer_mismatch', 'The Farmer ID and the FAN belong to different farmers, so no lands are shown.')}</Note>;
        case 'error':
            return (
                <>
                    <Note alert>{say('oan_earlier_error', 'The earlier records could not be read.')}</Note>
                    <NoteButton onClick={part.retry}>{say('oan_try_again', 'Try again')}</NoteButton>
                </>
            );
        case 'ready':
            if (part.records.length) return null;
            return part.yes ? (
                <>
                    <Note alert>{say('oan_earlier_none_yes', 'There is no approved record for this crop year and season; change the answer to go on.')}</Note>
                    <NoteButton onClick={part.retry}>{say('oan_try_again', 'Try again')}</NoteButton>
                </>
            ) : (
                <Note>{say('oan_earlier_none', 'There is no approved record for this crop year and season.')}</Note>
            );
        default:
            return null;
    }
}

/** The crops recorded on the land in the earlier record; one with the same land and crop twice shows area and date. */
export function EarlierCrop({ config, part }: { config: Config; part: PartView }) {
    const say = useSay();
    const words = useWords(String(config['widget-id']));
    const { value } = useBaseWidget({ config: config as never });
    const here = recordsOn(part.records, part.land);
    const choices = here.map((item) => ({ value: item.key, label: cropLabel(item, part.records, words) }));
    let chosen = here.some((item) => item.key === part.record) ? part.record : '';
    // A saved crop whose record is no longer found stays shown.
    if (!chosen && value) {
        chosen = 'saved';
        choices.push({ value: 'saved', label: words.name(String(value)) });
    }
    return (
        <Field config={config} required={!!config['widget-required']}>
            <Choices config={config} value={chosen} choices={choices} prompt={say('oan_crop_pick', 'Choose a crop')} onPick={(key) => key !== 'saved' && part.pickRecord(key)} />
            <SaveError config={config} value={chosen} />
            {!part.land && part.records.length > 0 && <Note>{say('oan_crop_land_first', 'Choose the land first.')}</Note>}
        </Field>
    );
}

/** No was answered for a land and crop that has an earlier record. */
export function OverlookedNote({ part }: { part: PartView }) {
    const say = useSay();
    if (!part.overlooked) return null;
    return (
        <>
            <Note alert>{say('oan_earlier_exists', 'An approved record exists for this land and crop; change the answer to use it.')}</Note>
            <NoteButton onClick={part.takeEarlier}>{say('oan_earlier_use', 'Use the earlier record')}</NoteButton>
        </>
    );
}

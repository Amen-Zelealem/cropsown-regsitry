'use client';

/*
 * The table of infestation incidents (rules in incidentRules.ts). An incident names a land and crop of
 * the Sowing rows: of the same intake form, saved or not, or on the record page of the approved record.
 * The Land ID is picked from them, never typed; cluster and crop come with it and are grey. Under the
 * table: which lands still need an incident, and which incidents no Sowing row agrees with any more.
 */
import { createContext, useContext, useMemo } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { DialogTableWidget, formatValue, setValues, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import {
    SOWING_REGISTER,
    SOWING_VALUE,
    chosenLand,
    incidentCells,
    incidentReport,
    isStale,
    registerOf,
    rowsIn,
    windowColumns,
    type SowingLand,
} from './incidentRules';
import { rowPrefix } from './lookups';
import { Choices, Field, GreyField, Note, SaveError, useWords } from './RowFields';
import { OanDialogTableWidget, useSay } from './RowFill';
import { rowOf, withPrefix } from './rowRules';

type Config = Record<string, any>;

const SowingContext = createContext<{ lands: SowingLand[]; columns: Config[] } | null>(null);

/** Whether a cell is in the row window of a table of incidents, and takes its value from Sowing. */
export const useFromSowing = (config: Config): boolean => !!useContext(SowingContext) && !!config[SOWING_VALUE] && !!rowPrefix(config);

export function IncidentTable({ config }: { config: Config }) {
    const say = useSay();
    const { hostContext, schemaData } = useWidgetContext() as { hostContext?: Record<string, unknown>; schemaData?: Record<string, any> };
    const values = useSelector((state: WidgetRootState) => state.widget.values as Record<string, any>);
    const columns = config['widget-data-columns'] as Config[];
    const register = String(config[SOWING_REGISTER]);
    // On the record page each section is a change request of its own: only what is approved counts.
    const isIntake = !!hostContext && 'form_register_id' in hostContext;
    const sowing = (isIntake ? values : schemaData)?.[register]?.records;
    const incidents = values[registerOf(config)]?.records;
    const report = useMemo(
        () => incidentReport(rowsIn({ of: { records: sowing } }, 'of'), rowsIn({ of: { records: incidents } }, 'of'), columns),
        [columns, incidents, sowing],
    );
    const table = useMemo(() => ({ ...config, 'widget-data-columns': windowColumns(columns) }), [columns, config]);
    const context = useMemo(() => ({ lands: report.lands, columns }), [columns, report.lands]);
    return (
        <SowingContext.Provider value={context}>
            <DialogTableWidget config={table as never} />
            {!report.lands.length && <Note>{say(...NO_LAND)}</Note>}
            {report.nothingNeeded && (
                <Note>{say('validation_incident_none_needed', 'No Sowing row has Pest / Disease Occurrence Yes, so nothing has to be entered here.')}</Note>
            )}
            {report.missing.length > 0 && <Note alert>{`${say(...MISSING)} ${report.missing.join(', ')}`}</Note>}
            {report.stale.length > 0 && (
                <Note alert>
                    {`${say(...STALE)} ${report.stale.join(', ')}`}
                </Note>
            )}
        </SowingContext.Provider>
    );
}

const NO_LAND = ['validation_incident_no_land', 'Enter the land in the Sowing details first; it can then be chosen here.'] as const;
/** Also said by the intake form at Submit. */
export const MISSING = ['validation_incident_missing', 'Pest / Disease Occurrence is Yes in the Sowing details; add at least one infestation incident for Land ID:'] as const;
export const STALE = ['validation_incident_stale', 'These incidents no longer agree with the Sowing details; edit them and choose the land again, or delete them. Land ID:'] as const;

/** The table widget: the incidents where the metadata marks them and rows can be entered, else as before. */
export function OanTableWidget({ config }: { config: Config }) {
    return config[SOWING_REGISTER] && !config['widget-readonly'] ? <IncidentTable config={config} /> : <OanDialogTableWidget config={config} />;
}

/** A cell that comes from the Sowing row: the land is picked, the rest is grey. */
export function SowingCell({ config }: { config: Config }) {
    return config[SOWING_VALUE] === 'land' ? <SowingLandPicker config={config} /> : <GreyField config={config} />;
}

function SowingLandPicker({ config }: { config: Config }) {
    const say = useSay();
    const dispatch = useDispatch();
    const { lands, columns } = useContext(SowingContext)!;
    const prefix = rowPrefix(config)!;
    const values = useSelector((state: WidgetRootState) => state.widget.values as Record<string, any>);
    const row = rowOf(values, prefix, columns);
    const cropColumn = columns.find((column) => column[SOWING_VALUE] === 'commodity')?.['column-key'];
    const words = useWords(`${prefix}${cropColumn}`);
    const statuses = useWords(`${prefix}${columns.find((column) => column[SOWING_VALUE] === 'cluster_status')?.['column-key']}`);
    const dateFormat = columns.find((column) => column.widget === 'date')?.['widget-data-format'];
    // An incident holds only the land and crop. When several Sowing rows have both, the one choice names their dates.
    const sown = (land: SowingLand) =>
        land.sown.length > 1 ? `${say('Sowing date')} ${land.sown.map((date) => formatValue(date, dateFormat, 'date')).join(', ')}` : '';

    const choices = lands.map((land) => ({
        value: land.key,
        label: [
            `${words.landId} ${land.land}`,
            land.commodity && words.name(land.commodity),
            statuses.name(land.cluster_status),
            land.cluster_name,
            sown(land),
        ].filter(Boolean).join(' · '),
    }));
    const chosen = chosenLand(row, lands, columns);
    let value = chosen?.key ?? '';
    const held = String(row[String(config['column-key'])] ?? '').trim();
    // An incident that came another way, or whose Sowing row changed, still shows its land.
    if (!value && held) {
        value = 'saved';
        choices.push({ value, label: `${words.landId} ${held}` });
    }
    return (
        <Field config={config} required={!!config['widget-required']}>
            <Choices
                config={config}
                value={value}
                choices={choices}
                prompt={say('validation_incident_pick', 'Choose a land and crop')}
                onPick={(key) => {
                    const land = lands.find((item) => item.key === key);
                    if (land) dispatch(setValues(withPrefix(prefix, incidentCells(land, columns)) as never));
                }}
            />
            {/* The field is too narrow to show the end of a choice. */}
            {chosen && sown(chosen) && <Note>{sown(chosen)}</Note>}
            {!lands.length && <Note alert>{say(...NO_LAND)}</Note>}
            {lands.length > 0 && isStale(row, lands, columns) && (
                <Note alert>{say('validation_incident_choose_again', 'The Sowing details no longer have this land with this crop and cluster; choose the land again.')}</Note>
            )}
            <SaveError config={config} value={value} />
        </Field>
    );
}

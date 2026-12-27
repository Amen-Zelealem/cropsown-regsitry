'use client';

/*
 * Region -> Zone -> Woreda -> Kebele dropdowns inside a table row ("Add / Edit row"
 * dialog), like the Crop location section's location picker.
 *
 * A column marked "oan-parent-column"
 * lists only the children of the value chosen in that column of the same row, and
 * is cleared when that value changes. The platform select already filters a geo
 * level by its parent (dependsOn + level_id -> parent_level_value_id), but it looks
 * the parent up by name, and in the row dialog each cell's value is kept under the
 * cell's own id (`<table>-dlg-<n>-<column>`). This wrapper points dependsOn at the
 * parent cell's id. Every other select, and the table grid, are unchanged.
 *
 * In a crop row that fills itself (RowFill.tsx) it also shows the filled cells grey, the crops of the
 * earlier record, and the notes of the question, the crop and the variety. What an infestation incident
 * takes from its Sowing row is grey as well (IncidentTable.tsx).
 */
import { useEffect, useMemo, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { SelectWidget, setValues, type WidgetRootState } from '@openg2p/registry-widgets';
import { SowingCell, useFromSowing } from './IncidentTable';
import { Choices, EarlierCrop, EarlierNote, Field, GreyField, Note, OverlookedNote, SaveError } from './RowFields';
import { useRow, useSay } from './RowFill';
import { LEVEL_VALUES } from './farmRows';
import { useCropFilter } from './useCropFilter';
import { useRowsGuard } from './useRowsGuard';
import { useSeasonDates } from './useSeasonDates';
import { useVarietyFilter } from './useVarietyFilter';

type Config = Record<string, any>;

const PARENT_COLUMN = 'oan-parent-column';
// The column's own dependsOn (97b): never set, so the platform's own load of the cell
// waits; replaced here by the parent cell, and dropped outside a row dialog.
const PARENT_PLACEHOLDER = 'oan-parent-cell';

/** The parent cell's widget id in the same dialog row, or null outside a row dialog. */
export function parentCellId(config: Config): string | null {
    const widgetId = String(config['widget-id'] ?? '');
    const column = String(config['column-key'] ?? '');
    const parent = config[PARENT_COLUMN];
    if (!parent || !column || !widgetId.includes('-dlg-') || !widgetId.endsWith(`-${column}`)) return null;
    return `${widgetId.slice(0, widgetId.length - column.length)}${parent}`;
}

export function CascadingSelectWidget({ config: given }: { config: Config }) {
    // A Crop column marked "oan-crop-filter" lists the crops of the row's category (G2R-921).
    const { config, blocked: cropBlocked } = useCropFilter(given);
    const say = useSay();
    const row = useRow(config);
    const fromSowing = useFromSowing(config);
    const grey = !!row?.isGrey(config);
    // Crop year and Production season: changing them after rows were added asks first.
    const guard = useRowsGuard(config);
    const dispatch = useDispatch();
    // A Season column marked "oan-season-dates" also fills the row's Start and End date (G2R-923).
    useSeasonDates(config);
    const widgetId = String(config['widget-id'] ?? '');
    const parentId = parentCellId(config);
    const parentValue = useSelector((state: WidgetRootState) =>
        parentId ? (state.widget.values as Record<string, unknown>)[parentId] : undefined);
    const ownValue = useSelector((state: WidgetRootState) =>
        parentId ? (state.widget.values as Record<string, unknown>)[widgetId] : undefined);

    // A changed parent clears this level, which in turn clears the levels below it.
    // The first value seen (an existing row opened for editing) clears nothing, and
    // neither does a change that set this level together with its parent (the map
    // pin fills Region, Zone and Woreda at once).
    const previous = useRef({ parent: parentValue, own: ownValue });
    useEffect(() => {
        if (!parentId) return;
        const before = previous.current;
        if (before.parent !== undefined && before.parent !== parentValue && before.own === ownValue && !grey) {
            dispatch(setValues({ [widgetId]: null } as never));
        }
        previous.current = { parent: parentValue, own: ownValue };
    }, [dispatch, grey, ownValue, parentId, parentValue, widgetId]);

    // Until the level above is chosen this level offers nothing ("Select" only), like the
    // Farmer registry's location. The platform skips loading when the parent is empty but
    // keeps a list it already had, so an empty list is given explicitly here.
    const parentChosen = parentValue !== undefined && parentValue !== null && String(parentValue).trim() !== '';
    const located = useMemo(() => {
        if (!parentId) {
            const { dependsOn, ...source } = config['widget-data-source'] ?? {};
            return dependsOn === PARENT_PLACEHOLDER ? { ...config, 'widget-data-source': source } : config;
        }
        if (!parentChosen) return { ...config, 'widget-data-source': { type: 'static', options: [] } };
        const source = config['widget-data-source'] ?? {};
        // The route gives 20 values unless asked for more; many woredas have more kebeles.
        const params = { page_size: LEVEL_VALUES, ...source.params };
        return { ...config, 'widget-data-source': { ...source, params, dependsOn: parentId } };
    }, [config, parentId, parentChosen]);
    // A Variety column marked "oan-variety-of" lists the varieties of the row's crop.
    const { config: effective, none: noVariety, blocked: varietyBlocked } = useVarietyFilter(located);

    if (fromSowing) return <SowingCell config={effective} />;
    const select = <SelectWidget config={effective as never} />;
    if (row) {
        const column = String(config['column-key'] ?? '');
        const asked = row.parts.find((part) => part.part.question === column);
        if (asked) return <>{select}<EarlierNote part={asked} /></>;
        const cropParts = row.parts.filter((part) => part.part.crop === column);
        const earlier = cropParts.find((part) => part.yes);
        if (earlier) return <EarlierCrop config={effective} part={earlier} />;
        if (grey) return <GreyField config={effective} />;
        const missed = cropParts.find((part) => part.overlooked);
        if (missed) return <>{select}<OverlookedNote part={missed} /></>;
    }
    if (cropBlocked) {
        return (
            <Field config={effective} required={!!effective['widget-required']}>
                <Choices config={effective} value="" choices={[]} prompt={say('oan_crop_category_short', 'Category first')} onPick={() => undefined} />
                <SaveError config={effective} value="" />
                <Note>{say('oan_crop_category_first', 'Choose a crop category first.')}</Note>
            </Field>
        );
    }
    if (varietyBlocked) {
        return (
            <Field config={effective} required={!!effective['widget-required']}>
                <Choices config={effective} value="" choices={[]} prompt={say('oan_variety_crop_short', 'Crop first')} onPick={() => undefined} />
                <SaveError config={effective} value="" />
                <Note>{say('oan_variety_crop_first', 'Choose a crop first.')}</Note>
            </Field>
        );
    }
    // A crop without varieties: nothing to choose, and nothing required.
    if (noVariety) {
        return <Field config={config}><Note>{say('oan_variety_none', 'No variety is listed for this crop; you can go on without one.')}</Note></Field>;
    }
    return <>{select}{guard.question}</>;
}

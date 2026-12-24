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
 */
import { useEffect, useMemo, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { SelectWidget, setValues, type WidgetRootState } from '@openg2p/registry-widgets';
import { useCropFilter } from './useCropFilter';
import { useSeasonDates } from './useSeasonDates';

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
    const config = useCropFilter(given);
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
        if (before.parent !== undefined && before.parent !== parentValue && before.own === ownValue) {
            dispatch(setValues({ [widgetId]: null } as never));
        }
        previous.current = { parent: parentValue, own: ownValue };
    }, [dispatch, ownValue, parentId, parentValue, widgetId]);

    // Until the level above is chosen this level offers nothing ("Select" only), like the
    // Farmer registry's location. The platform skips loading when the parent is empty but
    // keeps a list it already had, so an empty list is given explicitly here.
    const parentChosen = parentValue !== undefined && parentValue !== null && String(parentValue).trim() !== '';
    const effective = useMemo(() => {
        if (!parentId) {
            const { dependsOn, ...source } = config['widget-data-source'] ?? {};
            return dependsOn === PARENT_PLACEHOLDER ? { ...config, 'widget-data-source': source } : config;
        }
        if (!parentChosen) return { ...config, 'widget-data-source': { type: 'static', options: [] } };
        const source = config['widget-data-source'] ?? {};
        return { ...config, 'widget-data-source': { ...source, dependsOn: parentId } };
    }, [config, parentId, parentChosen]);

    return <SelectWidget config={effective as never} />;
}

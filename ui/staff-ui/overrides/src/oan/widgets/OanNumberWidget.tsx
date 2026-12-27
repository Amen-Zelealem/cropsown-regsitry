'use client';

/*
 * Number cell that may not pass another column of its row, e.g. "Planned crop area" against
 * "Total land area" in the Add crop planning dialog. A column marked "oan-max-column" shows
 * "oan-max-message" as soon as its value is above that column's value, and again when the
 * other column is changed. The platform number widget only takes a fixed `max`, and in a row
 * dialog a `{path}` limit cannot be read, so the cell's own limit is read here.
 *
 * The server still refuses such a row on Next and submit; this only shows the reason at once.
 * Every other number widget, and the table grid, render exactly as before.
 */
import { useEffect, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { NumberInputWidget, setError, type WidgetRootState } from '@openg2p/registry-widgets';
import { GreyField } from './RowFields';
import { useRow } from './RowFill';
import { limitCellId, overLimitMessage } from './rowLimit';

type Config = Record<string, any>;

export function OanNumberWidget({ config }: { config: Config }) {
    const dispatch = useDispatch();
    const widgetId = String(config['widget-id'] ?? '');
    const limitId = limitCellId(config);
    const limit = useSelector((state: WidgetRootState) =>
        limitId ? (state.widget.values as Record<string, unknown>)[limitId] : undefined);
    const value = useSelector((state: WidgetRootState) =>
        limitId ? (state.widget.values as Record<string, unknown>)[widgetId] : undefined);

    // Set only the message this widget owns: clear it once the value is back within the
    // limit, leave the platform's own messages (required, format) alone.
    const shown = useRef<string | null>(null);
    useEffect(() => {
        if (!limitId) return;
        const message = overLimitMessage(config, value, limit);
        if (message) {
            dispatch(setError({ widgetId, errors: [message] }));
            shown.current = message;
        } else if (shown.current) {
            dispatch(setError({ widgetId, errors: [] }));
            shown.current = null;
        }
    }, [config, dispatch, limit, limitId, value, widgetId]);

    // A crop row's filled cell (RowFill.tsx).
    const grey = useRow(config)?.isGrey(config);
    return grey ? <GreyField config={config} /> : <NumberInputWidget config={config as never} />;
}

'use client';

/*
 * Number cell that may not pass another column of its row, e.g. "Planned crop area" against
 * "Total land area" in the Add crop planning dialog. A column marked "oan-max-column" shows
 * "oan-max-message" as soon as its value is above that column's value, and again when the
 * other column is changed. The platform number widget only takes a fixed `max`, and in a row
 * dialog a `{path}` limit cannot be read, so the cell's own limit is read here.
 *
 * Save is held by the platform's own check: rowWindowColumns (rowRules.ts) gives it the other
 * column's value as the highest value. Its "Maximum value is ..." is replaced by the sentence here.
 * The server still refuses such a row on Next and submit.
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

    const error = useSelector((state: WidgetRootState) =>
        limitId ? (state.widget.errors as Record<string, string[] | undefined>)[widgetId]?.[0] : undefined);

    // The platform checks the cell again when it is left and on Save, and then writes its own message or
    // none: the sentence is put back whenever another one stands there. Once the value is within the limit
    // only this sentence is cleared; the platform's own messages (required, format) stay.
    const shown = useRef<string | null>(null);
    useEffect(() => {
        if (!limitId) return;
        const message = overLimitMessage(config, value, limit);
        if (message) {
            if (error !== message) dispatch(setError({ widgetId, errors: [message] }));
        } else if (shown.current && error === shown.current) {
            dispatch(setError({ widgetId, errors: [] }));
        }
        shown.current = message;
    }, [config, dispatch, error, limit, limitId, value, widgetId]);

    // A crop row's filled cell (RowFill.tsx).
    const grey = useRow(config)?.isGrey(config);
    return grey ? <GreyField config={config} /> : <NumberInputWidget config={config as never} />;
}

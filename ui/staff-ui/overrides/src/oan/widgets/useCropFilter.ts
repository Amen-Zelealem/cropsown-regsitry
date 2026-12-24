'use client';

/*
 * Crop by category and the crop's details (G2R-921). For a Crop column marked "oan-crop-filter" in a
 * table row dialog (Add crop planning, Add cultivation): the list offers only the crops of the row's
 * Crop category; a new category clears a crop that is not in it, with the details it filled; a new
 * crop fills its details from Master Data and clears those Master Data has no value for. A row opened
 * for editing keeps what it has until the user changes the category or the crop. Where Master Data
 * gives no crop a category, the platform's full list stays and no cell is touched. See cropFilter.ts.
 * Used by the select override (CascadingSelectWidget); every select without the mark is unchanged.
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { setDataSource, setValues, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import { canFilter, cropCells, cropDetails, cropFits, cropList, cropOptions, type CropValue } from './cropFilter';

type Config = Record<string, any>;
type Handler = (service: string, endpoint: string, method: string, params: Record<string, unknown>) => Promise<unknown>;

const cropLists = new Map<string, Promise<CropValue[]>>();
function loadCrops(request: Handler, source: Config): Promise<CropValue[]> {
    const params = { page_size: 300, ...(source.params ?? {}) };
    const key = JSON.stringify([source.service, source.endpoint, params]);
    let list = cropLists.get(key);
    if (!list) {
        list = request(source.service ?? 'attributes', source.endpoint ?? 'values', source.method ?? 'POST', params)
            .then(cropList);
        list.catch(() => cropLists.delete(key));
        cropLists.set(key, list);
    }
    return list;
}

export function useCropFilter(config: Config): Config {
    const dispatch = useDispatch();
    const { dataSourceRequestHandler } = useWidgetContext() as { dataSourceRequestHandler?: Handler };
    const cells = cropCells(config);
    const widgetId = String(config['widget-id'] ?? '');
    const category = useSelector((state: WidgetRootState) =>
        cells ? (state.widget.values as Record<string, unknown>)[cells.category] : undefined);
    const crop = useSelector((state: WidgetRootState) =>
        cells ? (state.widget.values as Record<string, unknown>)[widgetId] : undefined);

    const [crops, setCrops] = useState<CropValue[] | null>(null);
    const source = config['widget-data-source'];
    useEffect(() => {
        if (!cells || !dataSourceRequestHandler || !source) return;
        let current = true;
        loadCrops(dataSourceRequestHandler, source)
            .then((list) => {
                if (current && canFilter(list)) setCrops(list);
            })
            .catch(() => undefined); // the platform's own full list stays
        return () => {
            current = false;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [!!cells, dataSourceRequestHandler, JSON.stringify(source ?? null)]);

    // Changes the user made since the row was opened; the first values seen are the row's own.
    const seen = useRef<{ category: unknown; crop: unknown } | null>(null);
    const pending = useRef<{ category: boolean; crop: boolean }>({ category: false, crop: false });
    useEffect(() => {
        if (!cells) return;
        const before = seen.current;
        seen.current = { category, crop };
        if (before) {
            if (before.category !== category) pending.current.category = true;
            if (before.crop !== crop) pending.current.crop = true;
        }
        if (!crops || (!pending.current.category && !pending.current.crop)) return;
        const clearDetails = Object.fromEntries(Object.keys(cells.fill).map((cell) => [cell, null]));
        if (pending.current.category && !cropFits(crops, crop, category)) {
            pending.current = { category: false, crop: false };
            dispatch(setValues({ [widgetId]: null, ...clearDetails } as never));
            return;
        }
        if (pending.current.crop) dispatch(setValues(cropDetails(crops, crop, cells.fill, cells.fillIfDefined) as never));
        pending.current = { category: false, crop: false };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [category, crop, crops]);

    const options = useMemo(
        () => (cells && crops ? cropOptions(crops, category, crop) : null),
        // eslint-disable-next-line react-hooks/exhaustive-deps
        [!!cells, crops, category, crop],
    );
    // The platform select loads its options once (it reloads only when its id or data source type
    // changes), so a new category's crops are handed to it here, after its own load.
    const optionsKey = options ? JSON.stringify(options) : '';
    useEffect(() => {
        if (options) dispatch(setDataSource({ widgetId, data: options } as never));
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [optionsKey, widgetId]);

    return useMemo(() => {
        if (!options) return config;
        return { ...config, 'widget-data-source': { type: 'static', options } };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [config, optionsKey]);
}

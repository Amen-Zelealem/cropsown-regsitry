'use client';

/*
 * Crop by category and the crop's details (G2R-921). For a Crop column marked "oan-crop-filter" in a
 * table row dialog (Add crop planning, Add cultivation): the list offers only the crops of the row's
 * Crop category; a new category clears a crop that is not in it, with the details it filled; a new
 * crop fills its details from Master Data and clears those Master Data has no value for. A row opened
 * for editing keeps what it has until the user changes the category or the crop. Where Master Data
 * gives no crop a category, the platform's full list stays and no cell is touched. Before a category is
 * chosen, and while the crops are being read, the list is empty. See cropFilter.ts.
 * Used by the select override (CascadingSelectWidget); every select without the mark is unchanged.
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { setValues, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import { canFilter, cropCells, cropDetails, cropFits, cropList, cropOptions, fromPick, isCropBlocked, keepPicked, type CropValue } from './cropFilter';
import { pickedCells, rowPrefix } from './lookups';
import { useRow } from './RowFill';
import { useOptions } from './useOptions';
import { categoryOfCrop, everyOption } from './varietyFilter';

type Config = Record<string, any>;
type Handler = (service: string, endpoint: string, method: string, params: Record<string, unknown>) => Promise<unknown>;

// The names Master Data gives a crop: grey when they came from it.
const NAME_COLUMNS = ['local_name', 'scientific_name'];

const cropLists = new Map<string, Promise<CropValue[]>>();
// Also the varieties (useVarietyFilter.ts): the Master Data values of a source with their attributes.
export function loadCrops(request: Handler, source: Config): Promise<CropValue[]> {
    const params = { page_size: 300, ...(source.params ?? {}) };
    const key = JSON.stringify([source.service, source.endpoint, params]);
    let list = cropLists.get(key);
    if (!list) {
        list = request(source.service ?? 'attributes', source.endpoint ?? 'values', source.method ?? 'POST', params)
            .then((response) => {
                // The portal's handler answers null when a request fails; the next row asks again.
                if (response === null || response === undefined) throw new Error('no list');
                return cropList(response);
            });
        list.catch(() => cropLists.delete(key));
        cropLists.set(key, list);
    }
    return list;
}

export function useCropFilter(config: Config): { config: Config; blocked: boolean } {
    const dispatch = useDispatch();
    const filling = useRow(config);
    // With an earlier record the crop comes from it (EarlierCrop): it is not checked against the category.
    const earlier = !!filling?.parts.some((part) => part.yes);
    const { dataSourceRequestHandler } = useWidgetContext() as { dataSourceRequestHandler?: Handler };
    const cells = cropCells(config);
    const widgetId = String(config['widget-id'] ?? '');
    const category = useSelector((state: WidgetRootState) =>
        cells ? (state.widget.values as Record<string, unknown>)[cells.category] : undefined);
    const crop = useSelector((state: WidgetRootState) =>
        cells ? (state.widget.values as Record<string, unknown>)[widgetId] : undefined);
    const row = useRef<Record<string, unknown>>({});
    row.current = useSelector((state: WidgetRootState) =>
        cells ? (state.widget.values as Record<string, unknown>) : row.current);

    const [crops, setCrops] = useState<CropValue[] | null>(null);
    // The crops could not be read or have no categories: the platform's own full list stays.
    const [fullList, setFullList] = useState(false);
    const source = config['widget-data-source'];
    useEffect(() => {
        if (!cells || !dataSourceRequestHandler || !source) return;
        let current = true;
        loadCrops(dataSourceRequestHandler, source)
            .then((list) => {
                if (current && canFilter(list)) setCrops(list);
                else if (current) setFullList(true);
            })
            .catch(() => current && setFullList(true));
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
        // A picked plan's own crop and details stay (G2R-924).
        const picked = pickedCells.get(rowPrefix(config) ?? '');
        const planned = fromPick(picked, widgetId, cells.category, crop, category, pending.current.crop);
        if (!earlier && !planned && pending.current.category && !cropFits(crops, crop, category)) {
            pending.current = { category: false, crop: false };
            dispatch(setValues({ [widgetId]: null, ...clearDetails } as never));
            return;
        }
        if (pending.current.crop) {
            const details = cropDetails(crops, crop, cells.fill, cells.fillIfDefined);
            const kept = planned && picked ? keepPicked(details, picked, row.current) : details;
            dispatch(setValues((filling ? filling.keepFilled(kept) : kept) as never));
        }
        pending.current = { category: false, crop: false };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [category, crop, crops]);

    // What Master Data says of the crop is grey; so is the category of an earlier record that has none.
    const prefix = filling?.prefix ?? '';
    useEffect(() => {
        if (!cells || !crops || !filling) return;
        const named = NAME_COLUMNS.map((column) => `${prefix}${column}`).filter((cell) => cells.fill[cell]);
        const names: Record<string, unknown> = cropDetails(crops, crop, Object.fromEntries(named.map((cell) => [cell, cells.fill[cell]])));
        const own = earlier ? categoryOfCrop(crops, crop) : '';
        if (own) names[cells.category] = own;
        filling.setNames(names);
        if (own && !category) dispatch(setValues({ [cells.category]: own } as never));
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [category, crop, crops, earlier, prefix]);

    const options = useMemo(() => {
        if (!cells || fullList) return null;
        return earlier ? everyOption(crops ?? []) : cropOptions(crops ?? [], category, crop);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [!!cells, fullList, crops, category, crop, earlier]);
    // The platform select loads its options once (it reloads only when its id or data source type
    // changes), so a new category's crops are handed to it here, and again after its own load.
    useOptions(widgetId, options);

    const blocked = isCropBlocked(!!cells, fullList, earlier, category, crop);
    const effective = useMemo(
        () => (options ? { ...config, 'widget-data-source': { type: 'static', options } } : config),
        [config, options],
    );
    return { config: effective, blocked };
}

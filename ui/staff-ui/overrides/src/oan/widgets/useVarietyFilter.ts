'use client';

/*
 * Variety by crop. A Variety column marked "oan-variety-of" in a table row dialog lists only the
 * varieties of the row's crop (Master Data: the SEED_VARIETY value's attributes.crop) and is emptied
 * when the crop changes to one it is not of; a changed category empties the crop, and so the variety.
 * A row opened for editing keeps what it has. Where Master Data gives no variety a crop, the
 * platform's full list stays. See varietyFilter.ts.
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { setValues, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import type { CropValue } from './cropFilter';
import { rowPrefix, type Handler } from './lookups';
import { useRow } from './RowFill';
import { VARIETY_OF } from './rowRules';
import { useOptions } from './useOptions';
import { loadCrops } from './useCropFilter';
import { isVarietyBlocked, namesCrops, varietyFits, varietyOptions } from './varietyFilter';

type Config = Record<string, any>;

/** The values with their attributes: null while they are read, 'failed' when they could not be. */
function useValues(source: Config | null | undefined): CropValue[] | 'failed' | null {
    const { dataSourceRequestHandler } = useWidgetContext() as { dataSourceRequestHandler?: Handler };
    const [list, setList] = useState<CropValue[] | 'failed' | null>(null);
    useEffect(() => {
        if (!source || !dataSourceRequestHandler) return;
        let current = true;
        loadCrops(dataSourceRequestHandler, source)
            .then((values) => current && setList(values))
            .catch(() => current && setList('failed'));
        return () => {
            current = false;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [dataSourceRequestHandler, JSON.stringify(source ?? null)]);
    return list;
}

export function useVarietyFilter(config: Config): { config: Config; none: boolean; blocked: boolean } {
    const dispatch = useDispatch();
    const row = useRow(config);
    const prefix = config[VARIETY_OF] ? rowPrefix(config) : null;
    const widgetId = String(config['widget-id'] ?? '');
    const cropCell = prefix ? `${prefix}${config[VARIETY_OF]}` : null;
    const crop = useSelector((state: WidgetRootState) =>
        cropCell ? (state.widget.values as Record<string, unknown>)[cropCell] : undefined);
    const variety = useSelector((state: WidgetRootState) =>
        cropCell ? (state.widget.values as Record<string, unknown>)[widgetId] : undefined);
    const list = useValues(prefix ? config['widget-data-source'] : null);
    const varieties = Array.isArray(list) && namesCrops(list) ? list : null;

    // The first crop seen is the row's own; after that a variety of another crop goes.
    const seen = useRef<{ crop: unknown; variety: unknown } | null>(null);
    const changed = useRef(false);
    useEffect(() => {
        if (!cropCell) return;
        const before = seen.current;
        seen.current = { crop, variety };
        if (before && before.crop !== crop) changed.current = true;
        if (!changed.current || list === null) return;
        changed.current = false;
        const cameAlong = row?.isFilled(widgetId) || (!varieties && before?.variety !== variety);
        const fits = varieties ? varietyFits(varieties, variety, crop) : !variety;
        if (!cameAlong && !fits) dispatch(setValues({ [widgetId]: null } as never));
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [crop, variety, list]);

    const unavailable = list !== null && !varieties;
    const blocked = isVarietyBlocked(!!cropCell, unavailable, crop, variety);
    const options = useMemo(
        () => (!cropCell || unavailable ? null : varietyOptions(varieties ?? [], crop, variety)),
        [crop, cropCell, unavailable, varieties, variety],
    );
    useOptions(widgetId, options);
    const effective = useMemo(
        () => (options ? { ...config, 'widget-data-source': { type: 'static', options } } : config),
        [config, options],
    );
    return { config: effective, none: !!varieties && !!crop && !options?.length, blocked };
}

'use client';

import { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { setDataSource, type WidgetRootState } from '@openg2p/registry-widgets';
import type { Option } from './cropFilter';
import { sameOptions } from './varietyFilter';

/**
 * Gives a select its own list and keeps it. The platform loads the full list for the same field once
 * more by itself; whichever answer came last used to win, so the full list could stay.
 * null leaves the platform's list.
 */
export function useOptions(widgetId: string, options: Option[] | null): void {
    const dispatch = useDispatch();
    const current = useSelector((state: WidgetRootState) => state.widget.dataSources[widgetId]);
    useEffect(() => {
        if (options && !sameOptions(current, options)) dispatch(setDataSource({ widgetId, data: options } as never));
    }, [current, dispatch, options, widgetId]);
}

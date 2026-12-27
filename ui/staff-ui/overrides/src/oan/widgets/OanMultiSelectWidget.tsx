'use client';

/*
 * The platform multi-select, which closes its list after each tick and keeps the list under its field
 * when the field moves (multiSelectPopup.ts). In Add sowing and Add harvest a tick on Cluster / non
 * cluster status shows the rest of the row; the list used to stay open where the field had been.
 * Everything else, the value, the chips, search and Select all, is the platform widget's own.
 */
import { useEffect, useRef } from 'react';
import { useSelector } from 'react-redux';
import { MultiSelectWidget, type WidgetRootState } from '@openg2p/registry-widgets';
import { changed, closeList, listIsOpen, moved, placeListAgain } from './multiSelectPopup';

type Config = Record<string, any>;

export function OanMultiSelectWidget({ config }: { config: Config }) {
    const box = useRef<HTMLDivElement>(null);
    const widgetId = String(config['widget-id'] ?? '');
    const value = useSelector((state: WidgetRootState) => (state.widget.values as Record<string, unknown>)[widgetId]);

    // Close the list after a tick, a Select all or a Clear all.
    const last = useRef(value);
    useEffect(() => {
        if (changed(last.current, value)) closeList(box.current);
        last.current = value;
    }, [value]);

    // While the list is open, follow the field once a frame: a row that shows more fields makes the centred
    // dialog grow, and the field moves without any resize of the window.
    useEffect(() => {
        const field = box.current;
        if (!field) return;
        let frame = 0;
        let waited = 0; // frames before the list is drawn after the click that opens it
        let place: { top: number; left: number; width: number } | null = null;
        const follow = () => {
            if (!listIsOpen(document)) {
                place = null;
                frame = waited++ < 10 ? requestAnimationFrame(follow) : 0;
                return;
            }
            waited = 10; // drawn: stop as soon as it closes
            const rect = field.getBoundingClientRect();
            const now = { top: rect.top, left: rect.left, width: rect.width };
            if (moved(place, now)) placeListAgain(window);
            place = now;
            frame = requestAnimationFrame(follow);
        };
        const start = () => {
            waited = 0;
            if (!frame) frame = requestAnimationFrame(follow);
        };
        field.addEventListener('click', start);
        return () => {
            field.removeEventListener('click', start);
            cancelAnimationFrame(frame);
        };
    }, []);

    return (
        <div ref={box}>
            <MultiSelectWidget config={config as never} />
        </div>
    );
}

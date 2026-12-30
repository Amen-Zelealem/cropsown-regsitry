'use client';

import { useCallback, useEffect, useRef } from 'react';
import { setValues, shouldShowWidget, type SectionChanges } from '@openg2p/registry-widgets';
import { keepsId, rowsById, shownColumns, tableColumns, withOwnIds, withoutFormerFields } from './ownRows';

type Store = { getState(): { widget: { values: Record<string, any> } }; subscribe(listener: () => void): () => void; dispatch(action: any): unknown };
type Save = (changes: SectionChanges) => unknown;

// crypto.randomUUID is there on https only.
const newId = () =>
    crypto.randomUUID?.() ??
    '10000000-1000-4000-8000-100000000000'.replace(/[018]/g, (digit) =>
        (Number(digit) ^ (crypto.getRandomValues(new Uint8Array(1))[0] & (15 >> (Number(digit) / 4)))).toString(16));

/** The intake form's section save, with rows that keep their own id and fields (see ownRows.ts). */
export function useOwnRows(sections: any[], loaded: Record<string, any> | undefined, store: Store, save: Save): (changes: SectionChanges) => Promise<void> {
    const shown = useRef(new Map<string, Set<string>>()); // by row id: the columns shown so far

    useEffect(() => {
        const give = () => {
            const change = withOwnIds(store.getState().widget.values, newId);
            if (change) store.dispatch(setValues(change as never));
        };
        give();
        return store.subscribe(give);
    }, [store]);

    return useCallback(async (changes: SectionChanges) => {
        const columns = tableColumns(sections.find((section) => section?.['section-id'] === changes.section_id)?.panels);
        if (!columns.length || !Array.isArray(changes.records)) {
            await save(changes);
            return;
        }
        const stored = new Map(rowsById(loaded));
        const records = (changes.records as Record<string, any>[]).map((row) => {
            const id = String(row?.internal_record_id ?? '');
            if (!id) return row;
            const once = shown.current.get(id) ?? new Set(shownColumns(stored.get(id) ?? {}, columns, shouldShowWidget as never));
            shown.current.set(id, once);
            const sent = withoutFormerFields(row, once, columns, shouldShowWidget as never);
            for (const key of shownColumns(row, columns, shouldShowWidget as never)) once.add(key);
            return keepsId(sent);
        });
        await save({ ...changes, records } as SectionChanges);
    }, [loaded, save, sections]);
}

'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import type { SectionChanges } from '@openg2p/registry-widgets';
import { withCsrfHeaders } from '@/shared/utils/csrf';
import { landLocation, registerOf, rowsLeft, type Post } from './landLocation';

type Save = (changes: SectionChanges) => unknown;

const post: Post = (url, body, signal) =>
    fetch(url, {
        method: 'POST',
        credentials: 'include',
        headers: withCsrfHeaders('POST', { 'Content-Type': 'application/json' }),
        body: JSON.stringify(body),
        signal,
    });

/**
 * The section marked "oan-from-land" (see landLocation.ts): saved after each save of the rows it is filled
 * from, and left out of the steps of a form that is being filled in. Forms without the mark are unchanged.
 */
export function useLandPlace(sections: any[], loaded: Record<string, any> | undefined, editing: boolean, save: Save) {
    const target = useMemo(
        () => (editing ? sections.find((section) => Array.isArray(section?.['oan-from-land'])) : undefined), [editing, sections]);
    const steps = useMemo(() => (target ? sections.filter((section) => section !== target) : sections), [sections, target]);
    const rows = useRef<Record<string, any[]>>({}); // by section: its rows since its first save here
    const saved = useRef<Record<string, any> | undefined>(undefined); // the place since its first save here
    const queue = useRef<Promise<unknown>>(Promise.resolve()); // one row+place save at a time

    // The first save of a new form makes the draft, and only the save function of the next render knows it.
    // With the one from the click the place would start a second draft.
    const latest = useRef(save);
    const drawn = useRef<(() => void) | undefined>(undefined);
    const [turn, setTurn] = useState(0);
    useEffect(() => { latest.current = save; }, [save]);
    useEffect(() => {
        drawn.current?.();
        return () => drawn.current?.();
    }, [turn]);
    const nextRender = () => new Promise<void>((resolve) => { drawn.current = resolve; setTurn((last) => last + 1); });
    if (!target) return { save, steps };

    const sources: string[] = target['oan-from-land'];
    const rowsOf = (id: string): any[] => {
        const register = registerOf(sections.find((section) => section?.['section-id'] === id), 'dialog-table');
        return rows.current[id] ?? (register && loaded?.[register]?.records) ?? [];
    };
    const saveBoth = (changes: SectionChanges) => {
        const id = String(changes.section_id);
        if (!sources.includes(id)) return save(changes);
        const now = rowsLeft((changes.records ?? []) as any[]);
        const run = queue.current.then(async () => {
            const before = saved.current ?? loaded?.[registerOf(target, 'geo-hierarchy') ?? ''];
            // Asked while the rows are saved; it does not fail.
            const asked = landLocation(sources.flatMap((source) => (source === id ? now : rowsOf(source))), before, post);
            try {
                await latest.current(changes);
            } catch (error) {
                asked.catch(() => {});
                throw error;
            }
            rows.current[id] = now;
            const place = await asked;
            await nextRender();
            await latest.current({ section_id: target['section-id'], records: [place] } as unknown as SectionChanges);
            saved.current = place;
        });
        queue.current = run.catch(() => {});
        return run;
    };
    return { save: saveBoth, steps };
}

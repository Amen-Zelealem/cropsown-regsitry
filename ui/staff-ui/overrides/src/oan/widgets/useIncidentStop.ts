'use client';

import { useCallback } from 'react';
import { toast } from 'react-toastify';
import { MISSING, STALE } from './IncidentTable';
import { incidentStop } from './incidentRules';
import { useSay } from './RowFill';

type Store = { getState(): { widget: { values: Record<string, any> } } };

/** The intake form's Submit, except that it stops and names the lands whose incidents are missing or do not agree with Sowing. */
export function useIncidentStop(sections: unknown, saved: Record<string, any> | undefined, store: Store, submit: () => void): () => void {
    const say = useSay();
    return useCallback(() => {
        const { missing, stale } = incidentStop(sections, store.getState().widget.values, saved);
        if (missing.length) toast.warn(`${say(...MISSING)} ${missing.join(', ')}`);
        if (stale.length) toast.warn(`${say(...STALE)} ${stale.join(', ')}`);
        if (!missing.length && !stale.length) submit();
    }, [saved, say, sections, store, submit]);
}

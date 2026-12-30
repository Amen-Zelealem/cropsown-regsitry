'use client';

import { useCallback, useRef } from 'react';
import { dataSourceRequestHandler } from '@/shared/services';
import { post, useSay } from './RowFill';
import { farmerPairCheck, submitWithFarmerPair, topValue } from './farmRows';
import { toast } from 'react-toastify';
import { MISSING, STALE } from './IncidentTable';
import { incidentStop } from './incidentRules';

type Store = { getState(): { widget: { values: Record<string, any> } } };

/** The intake form's Submit, except that it stops and names the lands whose incidents are missing or do not agree with Sowing. */
export function useIncidentStop(sections: unknown, saved: Record<string, any> | undefined, store: Store, submit: () => void): () => void {
    const say = useSay();
    const gate = useRef(false);
    return useCallback(() => {
        const values = store.getState().widget.values;
        const farmerId = topValue(values, 'farmer_id');
        const fan = topValue(values, 'fayda_fan_id');
        const finish = () => {
            const { missing, stale } = incidentStop(sections, store.getState().widget.values, saved);
            if (missing.length) toast.warn(`${say(...MISSING)} ${missing.join(', ')}`);
            if (stale.length) toast.warn(`${say(...STALE)} ${stale.join(', ')}`);
            if (!missing.length && !stale.length) submit();
        };
        void submitWithFarmerPair(farmerId, fan, () => farmerPairCheck(dataSourceRequestHandler, post, farmerId, fan), finish, gate)
            .then((mismatch) => mismatch && toast.warn(say('oan_farmer_mismatch', 'The Farmer ID and the FAN belong to different farmers, so no lands are shown.')));
    }, [saved, say, sections, store, submit]);
}

'use client';

/*
 * Changing the farmer, crop year or season of an intake after rows were added: ask, then empty the
 * rows. They hold that farmer's lands and that season, so they do not fit another. "Keep" puts the
 * old value back, for the Farmer ID and FAN both. Used by the text and select overrides on these fields of the intake form only.
 */
import { useEffect, useRef, type ReactNode } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { setValues, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import ActionModal from '@/components/shared/ActionModal';
import { topValue, topWrite } from './farmRows';
import { CROP_SOWN_REGISTER } from './lookups';
import { useSay } from './RowFill';
import { emptyRows, whoAsks, type Pair } from './rowRules';

const FIELDS = ['farmer_id', 'fayda_fan_id', 'crop_year', 'production_season'].map((name) => `${CROP_SOWN_REGISTER}.${name}`);

// The look-up keeps these two a pair (OanTextWidget.tsx).
const BESIDE: Record<string, string> = { farmer_id: 'fayda_fan_id', fayda_fan_id: 'farmer_id' };

export function useRowsGuard(config: Record<string, any>): { asking: boolean; question: ReactNode } {
    const say = useSay();
    const dispatch = useDispatch();
    const { hostContext } = useWidgetContext() as { hostContext?: Record<string, unknown> };
    const path = String(config['widget-data-path'] ?? '');
    const name = path.slice(CROP_SOWN_REGISTER.length + 1);
    const guarded = FIELDS.includes(path) && !config['widget-readonly'] && !!hostContext && 'form_register_id' in hostContext;
    const values = useSelector((state: WidgetRootState) => (guarded ? (state.widget.values as Record<string, any>) : null));
    const beside = BESIDE[name];
    const own = values ? topValue(values, name) : undefined;
    const other = values && beside ? topValue(values, beside) : undefined;
    // The values the rows were made with.
    const kept = useRef<Pair>({ own: undefined });
    const asked = useRef<'own' | 'other' | null>(null);
    asked.current = values ? whoAsks(kept.current, { own, other }, values, name === 'farmer_id', asked.current) : null;
    const open = asked.current !== null;
    const asking = asked.current === 'own';
    useEffect(() => {
        if (!open) kept.current = { own, other };
    }, [open, other, own]);
    const keep = () => {
        if (!values) return;
        const back = topWrite(values, name, kept.current.own);
        dispatch(setValues((beside ? { ...back, ...topWrite({ ...values, ...back }, beside, kept.current.other) } : back) as never));
    };

    return {
        asking,
        question: asking && values && (
            <ActionModal
                isOpen
                type="warning"
                title={say('oan_rows_change_title', 'Empty the rows?')}
                subtitle={say(
                    'oan_rows_change_text',
                    'The rows belong to the farmer, crop year and season entered before; if you change this, all rows are emptied.',
                )}
                confirmText={say('oan_rows_change_yes', 'Change and empty')}
                cancelText={say('oan_rows_change_no', 'Keep as it was')}
                onConfirm={() => dispatch(setValues(emptyRows(values) as never))}
                onClose={keep}
            />
        ),
    };
}

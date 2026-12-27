'use client';

/* The platform date field, grey where the row's date came with an earlier record (RowFill.tsx). */
import { DateInputWidget } from '@openg2p/registry-widgets';
import { GreyField } from './RowFields';
import { useRow } from './RowFill';

export function OanDateWidget({ config }: { config: Record<string, any> }) {
    return useRow(config)?.isGrey(config) ? <GreyField config={config} /> : <DateInputWidget config={config as never} />;
}

import type { ComponentProps } from 'react';
import { ParentLookupWidget, getValueByPath, useWidgetContext } from '@openg2p/registry-widgets';
import { Link } from '@/i18n/navigation';
import { recordPath } from './recordLink';

/**
 * A record number that opens its record, in a read-only table column marked with
 * "oan-record-register" (the register in the record page's address) and "oan-record-rows"
 * (the table's data path). Every other column is the native parent lookup.
 */
export function RecordLinkWidget(props: ComponentProps<typeof ParentLookupWidget>) {
  const { schemaData } = useWidgetContext();
  const config = props.config as unknown as Record<string, string | undefined>;
  const register = config['oan-record-register'];
  if (!register) return <ParentLookupWidget {...props} />;

  const rows = getValueByPath(schemaData, config['oan-record-rows'] ?? '');
  const path = recordPath(register, rows, config['column-key'] ?? '', props.value);
  const text = String(props.value ?? '');
  if (!path) return <span>{text}</span>;
  return (
    <Link
      href={path}
      className="underline rounded-sm focus-visible:outline-2 focus-visible:outline-offset-2"
      style={{ color: 'var(--owt-color-primary-dark)' }}
    >
      {text}
    </Link>
  );
}

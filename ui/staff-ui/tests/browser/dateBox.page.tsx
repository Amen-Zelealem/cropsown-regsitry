// The page dateBox.mjs types in: the platform's intake form, row window and edit window around one date each.
import { useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { NextIntlClientProvider } from 'next-intl';
import { SectionRenderer, SectionsContainer, createWidgetStore } from '@openg2p/registry-widgets';
import { RegistryWidgetProvider } from '@/shared/widgets/RegistryWidgetProvider';

const query = new URLSearchParams(location.search);
const stored = query.get('stored') || null;
const place = query.get('place');
const ROOT = 'date-box';
const date = {
    widget: 'date', 'widget-type': 'input', 'widget-label': 'Date', 'widget-required': false,
    'widget-data-format': { calendar: 'gregory', dateFormat: 'DD/MM/YYYY', inputMethod: 'picker', dateConstraint: 'past-only' },
    'widget-data-options': { minDate: '1900-01-01', maxDate: 'today' },
};
const name = { widget: 'text', 'widget-type': 'input', 'widget-label': 'Name' };
const section = {
    'section-id': 'date_box', 'section-title': 'Dates', 'section-editable': true,
    panels: [{ panels: [{ widgets: place === 'row'
        ? [{ widget: 'dialog-table', 'widget-type': 'dialog-table', 'widget-id': 'rows', 'widget-label': 'Rows', 'widget-data-path': `${ROOT}.rows`,
            'widget-data-operations': { add: true, edit: true, remove: true },
            'widget-data-columns': [{ ...name, 'column-key': 'name', 'widget-data-path': 'name' }, { ...date, 'column-key': 'born', 'widget-data-path': 'born' }] }]
        : [{ ...name, 'widget-id': 'name', 'widget-data-path': `${ROOT}.name` }, { ...date, 'widget-id': 'born', 'widget-data-path': `${ROOT}.born` }] }] }],
};
const other = { ...section, 'section-id': 'other', 'section-title': 'Other', panels: [{ panels: [{ widgets: [{ ...name, 'widget-id': 'other', 'widget-data-path': `${ROOT}.other` }] }] }] };

function Page() {
    const store = useMemo(() => createWidgetStore(), []);
    const [data] = useState({ [ROOT]: place === 'row' ? { rows: [{ internal_record_id: '1', name: 'A', born: stored }] } : { name: 'A', born: stored } });
    const saves: unknown[] = ((window as any).saves ??= []);
    (window as any).store = store;
    const onSectionSave = async (change: unknown) => { saves.push(change); };
    return (
        <RegistryWidgetProvider store={store as never} schemaData={data as never} hostContext={{}}>
            {place === 'edit'
                ? <SectionRenderer section={section as never} mode="RegistryView" isDraft isAccessible sectionRegisterId={ROOT} schemaData={data as never} onSectionSave={onSectionSave as never} />
                : <SectionsContainer sections={[section, other] as never} mode="IntakeForm" isDraft onSectionSave={onSectionSave as never} />}
        </RegistryWidgetProvider>
    );
}

createRoot(document.getElementById('root')!).render(
    <NextIntlClientProvider locale="en" messages={{ validation_date_full: 'Enter the full date', common: { dateMustBeInPast: 'Date must be in the past' } }} onError={() => {}} getMessageFallback={({ key }) => key}>
        <div style={{ padding: 24 }}><Page /></div>
    </NextIntlClientProvider>,
);

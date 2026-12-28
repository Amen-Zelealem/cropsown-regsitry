import { widgetRegistry } from '@openg2p/registry-widgets';
import { GeoPointWidget } from './GeoPointWidget';
import { installCalendarPopupPlacement } from './calendarPopup';
import { EthiopianTwinWidget } from './EthiopianTwinWidget';

// Native defaults remain registered; add only the domain map widget.
widgetRegistry.register({ widget: 'oan-geo-point', component: GeoPointWidget as never });

// Intake form Previous/Next: an available button is highlighted, an unavailable one muted (G2R-919).
import { installSectionNavStyle } from './sectionNav';
installSectionNavStyle();


// Replaces the native select with a pass-through that adds row-level cascading
// (Region -> Zone -> Woreda -> Kebele) only to table columns marked
// "oan-parent-column"; every other select renders exactly as before.
import { CascadingSelectWidget } from './CascadingSelectWidget';
widgetRegistry.register({ widget: 'select', component: CascadingSelectWidget as never });

// Replaces the native number widget with a pass-through that adds a limit from another column
// of the same row, only to columns marked "oan-max-column"; every other number renders as before.
import { OanNumberWidget } from './OanNumberWidget';
widgetRegistry.register({ widget: 'number', component: OanNumberWidget as never });

// A read-only table cell asks the registry only for "parent-lookup" (both table widgets show
// every other custom widget as plain text), so the record number link takes that name: only
// columns marked "oan-record-register" change.
import { RecordLinkWidget } from './RecordLinkWidget';
widgetRegistry.register({ widget: 'parent-lookup', component: RecordLinkWidget as never });

// Date fields that turn grey with an earlier record, and the row table around the crop rows that
// fill themselves from the farmer's land and the earlier record, or around the infestation incidents, whose
// land comes from the Sowing rows; without the marks both render as before.
import { OanDateWidget } from './OanDateWidget';
widgetRegistry.register({ widget: 'date', component: OanDateWidget as never });
widgetRegistry.register({ widget: 'oan-ethiopian-twin', component: EthiopianTwinWidget as never });
import { OanTableWidget } from './IncidentTable';
widgetRegistry.register({ widget: 'dialog-table', component: OanTableWidget as never });

// The Ethiopian-calendar date popup is lifted out of clipping ancestors (the dialog
// body, table scrollers), so it opens fully visible; one fix covers every date entry.
installCalendarPopupPlacement();

// Replaces the native text widget with a pass-through that adds the farmer look-up (Farmer ID,
// FAN: G2R-922) and the pick of one of the farmer's plans (Cultivation Land ID: G2R-924) to the
// fields marked "oan-farmer-lookup" / "oan-plan-pick"; every other text field renders as before.
import { OanTextWidget } from './OanTextWidget';
widgetRegistry.register({ widget: 'text', component: OanTextWidget as never });

// Replaces the native multi-select with a pass-through that closes its list after a tick and keeps the
// list under its field when the row dialog grows (Cluster / non cluster status, Land preparation method).
import { OanMultiSelectWidget } from './OanMultiSelectWidget';
widgetRegistry.register({ widget: 'multi-select', component: OanMultiSelectWidget as never });

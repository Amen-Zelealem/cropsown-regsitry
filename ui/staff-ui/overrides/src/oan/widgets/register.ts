import { widgetRegistry } from '@openg2p/registry-widgets';
import { GeoPointWidget } from './GeoPointWidget';
import { installCalendarPopupPlacement } from './calendarPopup';

// Native defaults remain registered; add only the domain map widget.
widgetRegistry.register({ widget: 'oan-geo-point', component: GeoPointWidget as never });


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

// The Ethiopian-calendar date popup is lifted out of clipping ancestors (the dialog
// body, table scrollers), so it opens fully visible; one fix covers every date entry.
installCalendarPopupPlacement();

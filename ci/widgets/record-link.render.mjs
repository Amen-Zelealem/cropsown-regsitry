// The record number link drawn by the real widget library, in both of its table widgets.
// Run by hand with check-record-link.sh, which installs the version the staff UI pin asks for. It
// fails when that version no longer hands a read-only table column to the widget registry.
import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement as h } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { NextIntlClientProvider } from 'next-intl';
import {
  ParentLookupWidget, WidgetProvider, WidgetRenderer, createWidgetStore, setValue, widgetRegistry,
} from '@openg2p/registry-widgets';
import '../../ui/staff-ui/overrides/src/oan/widgets/register';

const rows = [
  { functional_record_id: 'R-1', internal_record_id: 'id-1' },
  { functional_record_id: 'R-2', internal_record_id: 'a/b?c' },
  { functional_record_id: 'R-3' },
  { functional_record_id: 'R-4', internal_record_id: 'id-4' },
  { functional_record_id: 'R-4', internal_record_id: 'id-5' },
];
const marked = {
  widget: 'parent-lookup', 'widget-type': 'input', 'column-key': 'functional_record_id',
  'widget-label': 'Record number', 'widget-readonly': true,
  'oan-record-register': 'sample', 'oan-record-rows': 'r.records',
};

function draw(widget, column, { locale = 'en', list = rows } = {}) {
  const store = createWidgetStore();
  store.dispatch(setValue({ widgetId: 't', value: list }));
  const config = {
    widget, 'widget-type': widget, 'widget-id': 't', 'widget-readonly': true, 'widget-data-path': 'r.records',
    'widget-data-operations': { add: false, edit: false, remove: false }, 'widget-data-columns': [column],
  };
  const html = renderToStaticMarkup(
    h(NextIntlClientProvider, { locale, messages: {} },
      h(WidgetProvider, { store, schemaData: { r: { records: list } } }, h(WidgetRenderer, { config }))),
  );
  return [...html.matchAll(/<td[^>]*>(.*?)<\/td>/g)].map(([, cell]) => cell);
}

for (const widget of ['dialog-table', 'table']) {
  test(`${widget}: a record number is a link in the chosen language`, () => {
    for (const locale of ['en', 'am']) {
      const [first] = draw(widget, marked, { locale });
      // An <a> with an address: reached and opened by keyboard, and openable in a new tab.
      assert.match(first, new RegExp(`<a [^>]*href="/${locale}/register/sample/id-1"[^>]*>R-1</a>`));
      assert.doesNotMatch(first, /tabindex="-1"/);
      assert.match(first, /focus-visible:outline/);
    }
  });

  test(`${widget}: the address follows the row's number, sorted or not, and is encoded`, () => {
    const cells = draw(widget, marked, { list: [...rows].reverse() });
    assert.match(cells.at(-1), /href="\/en\/register\/sample\/id-1"/);
    assert.match(cells.at(-2), /href="\/en\/register\/sample\/a%2Fb%3Fc"/);
  });

  test(`${widget}: no id or a number on two rows is plain text`, () => {
    for (const cell of draw(widget, marked).slice(2)) {
      assert.doesNotMatch(cell, /<a /);
      assert.match(cell, />R-[34]</);
    }
  });

  test(`${widget}: an unmarked parent lookup column is the native widget`, () => {
    const { 'oan-record-register': register, 'oan-record-rows': path, ...plain } = marked;
    const ours = draw(widget, plain);
    const registered = widgetRegistry.get('parent-lookup');
    widgetRegistry.register({ widget: 'parent-lookup', component: ParentLookupWidget });
    try {
      assert.deepEqual(ours, draw(widget, plain));
    } finally {
      widgetRegistry.register({ widget: 'parent-lookup', component: registered.component });
    }
    assert.equal(ours.length, rows.length);
  });
}

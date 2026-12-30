import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { OPEN_LIST, changed, closeList, moved, placeListAgain } from '../ui/staff-ui/overrides/src/oan/widgets/multiSelectPopup.ts';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const register = read('ui/staff-ui/overrides/src/oan/widgets/register.ts');
const sections = read('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_sections.sql');

// What upstream does: a capture listener for scroll on window that closes the list when the target is not
// inside it, and a resize listener that places the list again.
function page({ open = true } = {}) {
  const sent = [];
  const view = new EventTarget();
  const field = new EventTarget();
  view.document = { querySelector: (selector) => (open && selector === OPEN_LIST ? {} : null) };
  view.addEventListener('resize', () => sent.push('place again'));
  // A plain EventTarget has no window above it, so the field sends its scroll to the window as the DOM would.
  field.addEventListener('scroll', (event) => sent.push(`close (${event.type} from the field)`));
  return { sent, view, field };
}

test('a tick, Select all or Clear all closes the list', () => {
  const { sent, field } = page();
  closeList(field);
  assert.deepEqual(sent, ['close (scroll from the field)']);
});

test('only a real change of the value closes the list', () => {
  assert.equal(changed(undefined, ['INDEPENDENT']), true);
  assert.equal(changed(['INDEPENDENT'], ['INDEPENDENT', 'CLUSTERED']), true);
  assert.equal(changed(['INDEPENDENT'], null), true);
  assert.equal(changed(['INDEPENDENT'], ['INDEPENDENT']), false);
  assert.equal(changed(null, undefined), false);
  assert.equal(changed('INDEPENDENT', ['INDEPENDENT']), false);
});

test('the open list is placed again when its field moves, and nothing is sent while no list is open', () => {
  assert.equal(moved(null, { top: 100, left: 20, width: 200 }), false);
  assert.equal(moved({ top: 400, left: 20, width: 200 }, { top: 100, left: 20, width: 200 }), true);
  assert.equal(moved({ top: 100, left: 20, width: 200 }, { top: 100.4, left: 20, width: 200 }), false);
  const open = page();
  assert.equal(placeListAgain(open.view), true);
  assert.deepEqual(open.sent, ['place again']);
  const closed = page({ open: false });
  assert.equal(placeListAgain(closed.view), false);
  assert.deepEqual(closed.sent, []);
});

test('every multi-select gets the pass-through, among them Cluster / non cluster status and Land preparation method', () => {
  assert.match(register, /widgetRegistry\.register\(\{ widget: 'multi-select', component: OanMultiSelectWidget as never \}\);/);
  for (const key of ['cluster_status', 'land_prep_method']) {
    assert.match(sections, new RegExp(`"widget": "multi-select",\\s*(?:"[^"]+": [^\\n]+\\s*)*?"column-key": "${key}"`), key);
  }
});

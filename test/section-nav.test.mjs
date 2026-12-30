import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  SECTION_NAV_CSS,
  STYLE_ID,
  cssString,
  installSectionNavStyle,
  setPreviousLabel,
} from '../ui/staff-ui/overrides/src/oan/widgets/sectionNav.ts';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');

function fakeDocument() {
  const nodes = new Map();
  const props = {};
  return {
    nodes,
    props,
    getElementById: (id) => nodes.get(id) ?? null,
    createElement: () => ({ id: '', textContent: null }),
    head: { appendChild: (node) => nodes.set(node.id, node) },
    documentElement: { style: { setProperty: (name, value) => { props[name] = value; } } },
  };
}

test('available Previous and Next get a contrasting fill with a visible label and arrow (G2R-919)', () => {
  assert.match(SECTION_NAV_CSS, /\.intake-form-prev-btn:not\(:disabled\)[^{]*\.intake-form-save-btn:not\(:disabled\) \{\s*background: var\(--owt-color-primary-dark\) !important;[^}]*color: #ffffff !important;/);
  assert.match(SECTION_NAV_CSS, /img[^{]*\{\s*opacity: 1 !important;\s*filter: brightness\(0\) invert\(1\);/);
  assert.match(SECTION_NAV_CSS, /:focus-visible[^{]*\{\s*outline: 2px solid/);
});

test('an unavailable button is muted; the first section shows a Previous no one can use', () => {
  assert.match(SECTION_NAV_CSS, /:disabled \{\s*background: var\(--owt-color-bg-alt\) !important;[^}]*cursor: not-allowed !important;/);
  const standIn = SECTION_NAV_CSS.slice(SECTION_NAV_CSS.indexOf(':not(:has(> .intake-form-prev-btn))::before'));
  assert.match(standIn, /content: "\\2039\\00a0\\00a0" var\(--oan-previous-label, "Previous"\);/);
  assert.match(standIn, /pointer-events: none;/);
  assert.match(standIn, /color: var\(--owt-color-text-muted\);/);
});

// Classes, attributes and pseudo-classes of a selector; :not() counts as what it holds.
const classWeight = (selector) => (selector.replace(/:not\(([^)]*)\)/g, '$1').match(/\.[\w-]+|\[[^\]]*\]|:[\w-]+/g) ?? []).length;

test('an available Previous outranks the library rule that greys its label', () => {
  // @openg2p/registry-widgets renders this in the body with "!important": at equal weight it wins.
  const library = '.section-1.intake-form-accordion-item .intake-form-prev-btn';
  const [, selectors] = SECTION_NAV_CSS.match(/^\s*([^{]+?) \{\s*background: var\(--owt-color-primary-dark\)/);
  const available = selectors.split(', ');
  assert.equal(available.length, 2);
  for (const selector of available) assert.ok(classWeight(selector) > classWeight(library), selector);
});

test('the style sheet is added once', () => {
  const d = fakeDocument();
  assert.equal(installSectionNavStyle(d), true);
  assert.equal(installSectionNavStyle(d), false);
  assert.equal(d.nodes.get(STYLE_ID).textContent, SECTION_NAV_CSS);
  assert.equal(installSectionNavStyle(undefined), false);
});

test('the stand-in reads the translated Previous, safely quoted', () => {
  const d = fakeDocument();
  setPreviousLabel('ቀዳሚ', d);
  assert.equal(d.props['--oan-previous-label'], '"ቀዳሚ"');
  assert.equal(cssString('Say "back"\\\n'), '"Say \\"back\\"\\\\ "');
  setPreviousLabel('', d);
  assert.equal(d.props['--oan-previous-label'], '"ቀዳሚ"');
});

test('the style is installed with the widgets and the label comes with the provider\'s translator', () => {
  assert.match(read('ui/staff-ui/overrides/src/oan/widgets/register.ts'), /installSectionNavStyle\(\);/);
  const messages = read('ui/staff-ui/overrides/src/oan/validationMessages.ts');
  assert.match(messages, /setPreviousLabel\(lookup\('common\.previous'\) \?\? 'Previous'\);/);
  assert.match(read('ui/staff-ui/overrides/src/shared/widgets/RegistryWidgetProvider.tsx'), /nextIntlLookup\(translations\)/);
});

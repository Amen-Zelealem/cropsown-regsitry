import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { leaveIntakeFormToRegistry, registryPath } from '../ui/staff-ui/overrides/src/oan/intakeCancel.ts';

const root = new URL('../', import.meta.url);
const page = readFileSync(
  new URL('ui/staff-ui/overrides/src/app/[locale]/intake-form/[type]/new/[intakeFormId]/page.tsx', root),
  'utf8',
);
const forms = readFileSync(
  new URL('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_intake_form_definitions.sql', root),
  'utf8',
);
const registers = readFileSync(
  new URL('cropsown-extension/src/openg2p_registry_cropsown_extension/meta_data/register-metadata/g2p_register_definitions.sql', root),
  'utf8',
);

// A window whose reload() reloads whatever URL the document has at that moment, as a browser does.
function fakeWindow(start) {
  const visits = [];
  const win = {
    current: start,
    history: { pushState: (_s, _t, url) => { win.current = url; } },
    location: {
      assign: (url) => { visits.push(url); },
      reload: () => { visits.push(win.current); },
    },
  };
  return { win, visits };
}

test('the registry path keeps the locale and the register type', () => {
  assert.equal(registryPath('en', 'cropsown'), '/en/register/cropsown');
  assert.equal(registryPath('om', 'cropsown'), '/om/register/cropsown');
  assert.equal(registryPath('en', 'a b/c'), '/en/register/a%20b%2Fc');
});

test('Cancel lands on the registry, with or without the platform reload that follows it', () => {
  const { win, visits } = fakeWindow('/en/intake-form/cropsown/new/form-1?sid=s1');
  leaveIntakeFormToRegistry(win, 'en', 'cropsown');
  assert.deepEqual(visits, ['/en/register/cropsown']);
  // The platform's form calls window.location.reload() right after onCancel.
  win.location.reload();
  assert.deepEqual(visits, ['/en/register/cropsown', '/en/register/cropsown']);
  assert.ok(visits.every((url) => !url.includes('/intake-form/')));
});

test('the new intake page cancels to the registry, not to the form submissions list', () => {
  assert.match(page, /onCancel=\{\(\) => leaveIntakeFormToRegistry\(window, locale, registerType\)\}/);
  assert.doesNotMatch(page, /onCancel=\{\(\) => router\.push\(`\/intake-form\/\$\{registerType\}`\)\}/);
});

test('Planning, Cultivation, Sowing and Harvesting intake forms all belong to the Crop Sown Registry', () => {
  const cropSown = registers.match(/\('([0-9a-f-]{36})','CropSown',/);
  assert.ok(cropSown, 'CropSown register definition not found');
  // The keys carry the stage's place so New intake lists them in that order (G2R-917).
  for (const [place, stage] of ['Planning', 'Cultivation', 'Sowing', 'Harvesting'].entries()) {
    const row = forms.match(new RegExp(`\\('[0-9a-f-]{36}','([0-9a-f-]{36})','Crop ${place + 1} ${stage.toLowerCase()} intake'`));
    assert.ok(row, `${stage} intake form not found`);
    assert.equal(row[1], cropSown[1], `${stage} intake form is not on the Crop Sown register`);
  }
});

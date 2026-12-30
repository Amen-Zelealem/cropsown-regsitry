// Types dates with real key presses in a real browser, in the intake form, a row window and the edit window.
// Run it after every change to overrides/src/oan/widgets/dateEntry.ts:
//   APP=<staff UI with node_modules> PLAYWRIGHT=<folder of playwright-core> CHROME=<chrome> node tests/browser/dateBox.mjs [intake|row|edit]
// ONLY=<words of a case> runs some of them, ALL=1 lists the passed ones too.
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const app = path.resolve(process.env.APP);
const overrides = path.resolve(here, '../../overrides/src');
const load = (folder, name) => createRequire(path.join(folder, 'package.json'))(name);
const esbuild = load(app, 'esbuild');
const { chromium } = load(path.resolve(process.env.PLAYWRIGHT), path.resolve(process.env.PLAYWRIGHT));

const out = fs.mkdtempSync(path.join(os.tmpdir(), 'date-box-'));
await esbuild.build({
    entryPoints: [path.join(here, 'dateBox.page.tsx')], bundle: true, outfile: path.join(out, 'app.js'), jsx: 'automatic', logLevel: 'error',
    define: { 'process.env.NODE_ENV': '"development"', 'process.env': '{}' }, nodePaths: [path.join(app, 'node_modules')],
    loader: { '.png': 'dataurl', '.svg': 'dataurl' }, tsconfigRaw: { compilerOptions: { jsx: 'react-jsx' } },
    plugins: [{ name: 'app', setup(build) {
        const stubs = { config: 'const c = { config: {} }; export const useRuntimeConfig = () => c;', image: 'export default () => null;' };
        build.onResolve({ filter: /RuntimeConfigContext$/ }, () => ({ path: 'config', namespace: 'stub' }));
        build.onResolve({ filter: /^next\/image$/ }, () => ({ path: 'image', namespace: 'stub' }));
        build.onLoad({ filter: /.*/, namespace: 'stub' }, (file) => ({ contents: stubs[file.path] }));
        // Our files lie over the platform's, as in the image.
        build.onResolve({ filter: /^(@\/|\.)/ }, (file) => {
            const from = [overrides, path.join(app, 'src')].find((base) => file.resolveDir.startsWith(base));
            if (!from && !file.path.startsWith('@/')) return undefined;
            const name = file.path.startsWith('@/') ? file.path.slice(2) : path.relative(from, path.resolve(file.resolveDir, file.path));
            for (const base of [overrides, path.join(app, 'src')]) for (const end of ['', '.ts', '.tsx', '/index.ts', '/index.tsx']) {
                const found = path.join(base, name + end);
                if (fs.existsSync(found) && fs.statSync(found).isFile()) return { path: found };
            }
            return undefined;
        });
    } }],
});
const page404 = '<!doctype html><link rel="stylesheet" href="/app.css"><div id="root"></div><script src="/app.js"></script>';
const server = http.createServer((request, response) => {
    const file = path.join(out, path.basename(new URL(request.url, 'http://x').pathname) || 'none');
    response.setHeader('Content-Type', file.endsWith('.js') ? 'text/javascript' : file.endsWith('.css') ? 'text/css' : 'text/html');
    response.end(/\.(js|css)$/.test(file) ? (fs.existsSync(file) ? fs.readFileSync(file) : '') : page404);
}).listen(0, '127.0.0.1');
await new Promise((done) => server.once('listening', done));
const browser = await chromium.launch({ executablePath: process.env.CHROME, headless: true, args: ['--lang=en-GB'] });

let failed = 0, count = 0;
const FULL = 'Enter the full date';
const PLACES = ['intake', 'row', 'edit'];

async function run(place, stored, title, steps) {
    if (process.env.ONLY && !title.includes(process.env.ONLY)) return;
    const context = await browser.newContext({ locale: 'en-GB', viewport: { width: 1280, height: 900 } });
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    const problems = [];
    page.on('pageerror', (error) => problems.push(`page error ${String(error).slice(0, 120)}`));
    const box = page.locator(place === 'row' ? '.dialog-table-modal input[type="date"]' : place === 'edit' ? '.edit-controls-container >> xpath=ancestor::*[.//input[@type="date"]][1] >> input[type="date"]' : 'input[type="date"]').first();
    const saveButton = page.locator(place === 'row' ? '.dialog-table-modal .mt-6 button:last-child' : place === 'edit' ? '.edit-controls-buttons button:last-child' : '.intake-form-save-btn').first();
    const wait = () => page.waitForTimeout(60);
    const see = async (what, wanted, got) => { if (JSON.stringify(wanted) !== JSON.stringify(got)) problems.push(`${what}: ${JSON.stringify(got)}, not ${JSON.stringify(wanted)}`); };
    const saved = () => page.evaluate((where) => {
        if (where === 'row') return document.querySelector('.dialog-table-modal') ? undefined : (Object.values(window.store.getState().widget.values['date-box'].rows).at(-1).born ?? '');
        const last = window.saves.at(-1);
        if (!last) return undefined;
        const text = JSON.stringify(last);
        return /"born":(?:"([^"]*)"|null)/.exec(text)?.[1] ?? '';
    }, place);
    const act = {
        page, box,
        day: async () => { const size = await box.boundingBox(); await page.mouse.click(size.x + 16, size.y + size.height / 2); },
        type: (keys) => page.keyboard.type(keys, { delay: 12 }),
        over: async (keys) => { await act.day(); await act.type(keys); },
        press: async (...keys) => { for (const key of keys) await page.keyboard.press(key, { delay: 5 }); },
        empty: async () => { await act.day(); await act.press('Backspace', 'ArrowRight', 'Backspace', 'ArrowRight', 'Backspace'); },
        leave: async () => { await page.mouse.click(3, 3); await wait(); },
        // Where the button is when the mouse goes down, as a person clicks: nothing waits for it to be enabled.
        save: async () => { const size = await saveButton.boundingBox(); await page.mouse.click(size.x + size.width / 2, size.y + size.height / 2, { delay: 40 }); await wait(); await wait(); },
        value: async (wanted) => see('box', wanted, await box.inputValue()),
        message: async (wanted) => { const all = await page.locator('.owt-field-error').allTextContents(); await see('message', wanted, [...new Set(all)].join('|')); },
        sent: async (wanted) => see('sent', wanted, await saved()),
    };
    try {
        await page.goto(`http://127.0.0.1:${server.address().port}/?place=${place}&stored=${stored}`, { timeout: 30000 });
        if (place === 'edit') await page.getByRole('button', { name: /edit/i }).first().click();
        if (place === 'row') await page.getByRole('button', { name: /edit/i }).first().click();
        await box.waitFor();
        await steps(act);
    } catch (error) { problems.push(String(error).split('\n')[0]); }
    count++;
    if (problems.length) { failed++; console.log(`FAIL ${place}, ${stored || 'empty'}: ${title}\n     ${problems.join('\n     ')}`); } else if (process.env.ALL) console.log(`ok   ${place}, ${stored || 'empty'}: ${title}`);
    await context.close();
}

const jobs = [];
for (const place of process.argv[2] ? [process.argv[2]] : PLACES) for (const stored of ['1985-10-05', '']) {
    const add = (title, steps) => jobs.push(() => run(place, stored, title, steps));
    const HALF = '220119';
    add('a full date, then Save', async (a) => { await a.over('12031987'); await a.leave(); await a.value('1987-03-12'); await a.message(''); await a.save(); await a.sent('1987-03-12'); });
    add('a full date, Save straight from the box', async (a) => { await a.over('12031987'); await a.save(); await a.sent('1987-03-12'); });
    add('half a date: the message, nothing sent', async (a) => {
        await a.over(HALF); await a.leave(); await a.value(stored); await a.message(FULL); await a.save(); await a.sent(undefined); await a.message(FULL);
    });
    add('half a date, Save straight from the box', async (a) => { await a.over(HALF); await a.save(); await a.sent(undefined); await a.value(stored); await a.message(FULL); });
    for (const times of [1, 2]) {
        add(`the message ${times} time(s), then a whole new date at once`, async (a) => {
            for (let time = 0; time < times; time++) { await a.over(HALF); await a.leave(); await a.message(FULL); }
            await a.over('12031987'); await a.value('1987-03-12'); await a.leave(); await a.value('1987-03-12'); await a.message(''); await a.save(); await a.sent('1987-03-12');
        });
        add(`the message ${times} time(s), then a whole new date and Save straight from the box`, async (a) => {
            for (let time = 0; time < times; time++) { await a.over(HALF); await a.leave(); await a.message(FULL); }
            await a.over('22011990'); await a.save(); await a.sent('1990-01-22');
        });
    }
    add('the message after Save, then a whole new date', async (a) => { await a.over(HALF); await a.save(); await a.message(FULL); await a.over('12031987'); await a.leave(); await a.value('1987-03-12'); await a.message(''); await a.save(); await a.sent('1987-03-12'); });
    add('only the day deleted', async (a) => {
        if (!stored) { await a.over('12031987'); await a.leave(); }
        await a.day(); await a.press('Backspace'); await a.leave(); await a.value(stored || '1987-03-12'); await a.message(FULL);
    });
    add('all deleted, then left', async (a) => {
        if (!stored) await a.over('12031987');
        await a.empty(); await a.leave(); await a.value(''); await a.message('');
        if (stored) { await a.save(); await a.sent(''); }
    });
    add('all deleted, Save straight from the box', async (a) => {
        if (!stored) { await a.over('12031987'); await a.leave(); }
        await a.empty(); await a.save(); await a.message(''); if (stored) await a.sent('');
    });
    add('a date in the future', async (a) => { await a.over('12032090'); await a.leave(); await a.message('Date must be in the past'); await a.save(); await a.sent(undefined); });
    add('a future date, then a right one', async (a) => { await a.over('12032090'); await a.leave(); await a.over('12031987'); await a.leave(); await a.message(''); await a.save(); await a.sent('1987-03-12'); });
    // The platform drops the limits of a field in a row window.
    if (place !== 'row') add('a date that is too early', async (a) => { await a.over('12031700'); await a.leave(); await a.message('Date must be on or after 1900-01-01'); await a.save(); await a.sent(undefined); });
    add('cleared with the button in the calendar', async (a) => {
        if (!stored) { await a.over('12031987'); await a.leave(); }
        // The calendar opens on the grid of days; Clear is the next stop of the Tab key.
        await a.day(); await a.press('Alt+ArrowDown'); await a.page.waitForTimeout(700);
        await a.press('Tab', 'Enter'); await a.page.waitForTimeout(200);
        await a.leave(); await a.value(''); await a.message('');
        if (stored) { await a.save(); await a.sent(''); }
    });
}
await Promise.all(Array.from({ length: Number(process.env.JOBS ?? 6) }, async () => { for (let job; (job = jobs.shift());) await job(); }));
await browser.close();
server.close();
fs.rmSync(out, { recursive: true, force: true });
console.log(`${count} cases, ${failed} failed`);
process.exit(failed ? 1 : 0);

// Windows, Node + Playwright and Edge. No model request leaves the browser.
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('node:child_process');
const assert = require('node:assert/strict');
const path = require('node:path');

async function check() {
  const server = spawn('cmd.exe', ['/c', 'Start.cmd'], {
    cwd: path.resolve(__dirname, '..'),
    env: { ...process.env, SIGNAL_TEST: '1', SIGNAL_PORT: '0' },
    windowsHide: true, stdio: ['ignore', 'pipe', 'inherit'],
  });
  let browser;
  try {
    const url = await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(Error('No server URL')), 15000);
      server.stdout.on('data', data => {
        const match = String(data).match(/http:\/\/127\.0\.0\.1:\d+/);
        if (match) {
          clearTimeout(timer);
          resolve(match[0]);
        }
      });
    });
    browser = await chromium.launch({ channel: 'msedge' });
    const p = await browser.newPage();
    p.setDefaultTimeout(10000);
    const errors = [];
    p.on('pageerror', e => errors.push(e.message));
    await p.goto(url);
    const ready = () => p.waitForSelector('#metrics strong');
    const run = async action => {
      const [response] = await Promise.all([p.waitForResponse(url + '/run'), action()]);
      return response.json();
    };
    await ready();
    await run(() => p.selectOption('#basis', 'close'));
    await ready();
    async function changeWindow(days) {
      await p.click('#config');
      await p.selectOption('#rule', 'dual_sma');
      await p.fill('#window', days);
      return run(() => p.click('#settingsForm .solid'));
    }
    assert.match((await changeWindow('20')).error, /fast window/);
    await p.getByText(/fast window must/).waitFor();
    assert.equal((await changeWindow('100')).basis, 'close');
    await ready();
    await p.click('[data-page=stress]');
    // Hold an in-flight request while the user edits its input.
    async function pending(endpoint, button, input) {
      let finish;
      const gate = new Promise(resolve => { finish = resolve; });
      await p.route(url + endpoint, async route => {
        await gate;
        await route.fulfill({ status: 400, json: { error: 'obsolete reply' } });
      });
      await Promise.all([p.waitForRequest(url + endpoint), p.click(button)]);
      await p.fill(input, 'updated');
      const blocked = await p.isDisabled(button);
      finish();
      assert(blocked, 'Do not allow duplicate requests during ' + endpoint);
      await p.waitForSelector(button + ':enabled');
      assert(!(await p.innerText('body')).includes('obsolete reply'));
    }
    await p.click('#model');
    await p.selectOption('#engine', 'deepseek');
    await p.fill('#model_name', 'preflight');
    await pending('/check-model', '#probe', '#model_name');
    await p.click('#modelsForm .solid');
    await pending('/review', '#run', '#brief');
    await p.click('[data-page=overview]');
    const rows = ['Date,Close'];
    for (let i = 0; i < 1100; i++) {
      rows.push(new Date(Date.UTC(1990, 0, i + 1)).toISOString().slice(0, 10) + ',100');
    }
    await p.setInputFiles('#file', { name: 'early.csv', mimeType: 'text/csv', buffer: Buffer.from(rows.join('\n')) });
    await ready();
    assert.match(await p.innerText('#qualityAlert'), /outside|unavailable/i);
    assert.deepEqual(errors, []);
    console.log('UI regressions passed');
  } finally {
    if (browser) await browser.close();
    if (server.exitCode === null) execFileSync('taskkill', ['/pid', String(server.pid), '/t', '/f']);
  }
}
check().catch(error => { console.error(error); process.exitCode = 1; });

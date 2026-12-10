// Uso: node cdp.mjs <url> <cartella-png> [secondi=26] [fps=30] [fotogramma-iniziale=0]
// Cattura i fotogrammi di una pagina animata con window.__advance(ms) (tempo virtuale).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
const [,, url, outDir, seconds = '26', fps = '30', startFrame = '0'] = process.argv;
const port = 9333 + (+startFrame % 50);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--hide-scrollbars', '--allow-file-access-from-files', `--remote-debugging-port=${port}`, '--window-size=1080,1920', '--force-device-scale-factor=1', `--user-data-dir=${os.tmpdir()}/arrivato-cdp-${port}`, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let targets; for (let i = 0; i < 80; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (targets.some(t => t.type === 'page')) break; } catch {} await sleep(200); }
const page = targets.find(t => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const pend = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = expr => send('Runtime.evaluate', { expression: expr, awaitPromise: true });
await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url });
await sleep(3000);
await ev('document.fonts.ready.then(()=>1)');
const step = 1000 / +fps, sub = 2;
const N = Math.round(+seconds * +fps), S = +startFrame;
for (let i = 0; i < S; i++) for (let k = 0; k < sub; k++) await ev(`__advance(${step / sub})`);
const t0 = Date.now();
for (let i = S; i < S + N; i++) {
  for (let k = 0; k < sub; k++) await ev(`__advance(${step / sub})`);
  await ev('new Promise(r=>setTimeout(r,0))');
  const r = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: 1080, height: 1920, scale: 1 } });
  fs.writeFileSync(`${outDir}/f${String(i).padStart(4, '0')}.png`, Buffer.from(r.result.data, 'base64'));
}
ws.close(); chrome.kill(); console.log('frames', N, 'ms/frame', (Date.now() - t0) / N);

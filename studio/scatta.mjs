// Uso: node scatta.mjs <url> <uscita.png> <larghezza> <altezza>
// Apre la pagina in Chrome headless, aspetta font e immagini, salva un PNG.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
const [,, url, out, W, H] = process.argv;
const CHROME = process.env.ARRIVATO_CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const port = 9400 + Math.floor(Math.random() * 400);
const chrome = spawn(CHROME, ['--headless=new', '--hide-scrollbars', '--allow-file-access-from-files', `--remote-debugging-port=${port}`, `--window-size=${W},${H}`, '--force-device-scale-factor=1', `--user-data-dir=${os.tmpdir()}/arrivato-scatta-${port}`, 'about:blank'], { stdio: 'ignore' });
const guardia = setTimeout(() => { chrome.kill(); console.error('Chrome non ha risposto in 60 s'); process.exit(2); }, 60000);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let targets = [];
for (let i = 0; i < 80; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (targets.some(t => t.type === 'page')) break; } catch {} await sleep(200); }
const page = targets.find(t => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const attese = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && attese.has(m.id)) { attese.get(m.id)(m); attese.delete(m.id); } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; attese.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = expression => send('Runtime.evaluate', { expression, awaitPromise: true });
await send('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url });
await sleep(1500);
await ev('document.fonts.ready.then(() => 1)');
await ev('Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; })))');
await ev('new Promise(r => setTimeout(r, 300))');
const r = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: +W, height: +H, scale: 1 } });
fs.writeFileSync(out, Buffer.from(r.result.data, 'base64'));
clearTimeout(guardia); ws.close(); chrome.kill();

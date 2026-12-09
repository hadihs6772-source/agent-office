// Parça sipariş sistemi — yerel sunucu (bağımlılık yok; sadece Node.js ve Git)
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { execFile } = require('child_process');

const PORT = Number(process.env.PORT || 8080);
const DATA_DIR = path.resolve(process.env.DATA_DIR || path.join(__dirname, 'records'));
const PHOTO_DIR = path.join(DATA_DIR, 'photos');
const DB_FILE = path.join(DATA_DIR, 'items.json');
const PUBLIC_DIR = path.join(__dirname, 'public');
const GIT_SYNC = process.env.GIT_SYNC !== '0';
const SYNC_DELAY_MS = Number(process.env.SYNC_DELAY_MS || 15000);
const MAX_BODY = 40 * 1024 * 1024;
const STATUSES = ['needed', 'ordered', 'received'];

fs.mkdirSync(PHOTO_DIR, { recursive: true });

// ---------- veri ----------
function load() {
  try { return JSON.parse(fs.readFileSync(DB_FILE, 'utf8')); }
  catch (e) { if (e.code === 'ENOENT') return []; throw e; }
}
let items = load();
function save() {
  const tmp = DB_FILE + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(items, null, 2) + '\n');
  fs.renameSync(tmp, DB_FILE);
}

const str = (v, max = 300) => (typeof v === 'string' ? v.trim().slice(0, max) : '');
const now = () => new Date().toISOString();

// ---------- GitHub eşitleme ----------
const sync = { state: GIT_SYNC ? 'idle' : 'disabled', lastOk: null, lastError: null, pending: false };
let syncTimer = null, syncing = false;

function git(args) {
  return new Promise((resolve, reject) => {
    execFile('git', args, { cwd: DATA_DIR, windowsHide: true, timeout: 120000 }, (err, stdout, stderr) => {
      if (err) { err.message = (stderr || stdout || err.message).toString().trim(); reject(err); }
      else resolve(stdout.toString());
    });
  });
}

function scheduleSync(message) {
  if (!GIT_SYNC) return;
  sync.pending = true;
  sync.message = message;
  clearTimeout(syncTimer);
  syncTimer = setTimeout(runSync, SYNC_DELAY_MS);
}

async function runSync() {
  if (syncing) { syncTimer = setTimeout(runSync, 5000); return; }
  syncing = true; sync.state = 'syncing'; sync.pending = false;
  try {
    await git(['add', '-A', '--', '.']);
    const changed = (await git(['status', '--porcelain', '--', '.'])).trim();
    if (changed) await git(['commit', '-m', 'Parçalar: ' + (sync.message || 'güncelleme'), '--', '.']);
    try { await git(['push']); }
    catch (e) {
      // başka biri önce push etmiş olabilir: önce çek, sonra tekrar gönder
      await git(['pull', '--rebase', '--autostash']);
      await git(['push']);
    }
    sync.state = 'ok'; sync.lastOk = now(); sync.lastError = null;
  } catch (e) {
    sync.state = 'error'; sync.lastError = e.message.slice(0, 500);
    console.error('[git]', e.message);
    syncTimer = setTimeout(runSync, 5 * 60 * 1000); // 5 dakika sonra tekrar dene
  } finally { syncing = false; }
}

// ---------- fotoğraf ----------
function savePhoto(dataUrl, id, n) {
  const m = /^data:image\/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)$/.exec(dataUrl || '');
  if (!m) return null;
  const ext = m[1] === 'jpeg' ? 'jpg' : m[1];
  const name = `${id}-${n}.${ext}`;
  fs.writeFileSync(path.join(PHOTO_DIR, name), Buffer.from(m[2], 'base64'));
  return name;
}

// ---------- HTTP ----------
function send(res, code, body, type = 'application/json; charset=utf-8') {
  const data = typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body);
  res.writeHead(code, { 'Content-Type': type, 'Cache-Control': 'no-store' });
  res.end(data);
}

function readJson(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on('data', c => {
      size += c.length;
      if (size > MAX_BODY) { reject(Object.assign(new Error('Fotoğraflar çok büyük'), { code: 413 })); req.destroy(); }
      else chunks.push(c);
    });
    req.on('end', () => {
      try { resolve(JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}')); }
      catch { reject(Object.assign(new Error('Geçersiz istek'), { code: 400 })); }
    });
    req.on('error', reject);
  });
}

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.json': 'application/json' };

function serveFile(res, base, rel) {
  const file = path.resolve(base, '.' + path.sep + rel);
  if (!file.startsWith(base + path.sep)) return send(res, 404, 'not found', 'text/plain');
  fs.readFile(file, (err, buf) => {
    if (err) return send(res, 404, 'not found', 'text/plain');
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream',
      'Cache-Control': base === PHOTO_DIR ? 'public, max-age=31536000, immutable' : 'no-cache' });
    res.end(buf);
  });
}

async function handle(req, res) {
  const url = new URL(req.url, 'http://x');
  const p = decodeURIComponent(url.pathname);

  if (p === '/api/items' && req.method === 'GET') return send(res, 200, items);
  if (p === '/api/status' && req.method === 'GET') return send(res, 200, sync);

  if (p === '/api/items' && req.method === 'POST') {
    const b = await readJson(req);
    const part = str(b.part, 200);
    const photos = Array.isArray(b.photos) ? b.photos.slice(0, 6) : [];
    if (!part && !photos.length) return send(res, 400, { error: 'Parça adı veya fotoğraf gerekli' });
    const id = Date.now().toString(36) + crypto.randomBytes(3).toString('hex');
    const item = {
      id, part, car: str(b.car, 120), plate: str(b.plate, 40), qty: Math.max(1, Math.min(999, parseInt(b.qty, 10) || 1)),
      note: str(b.note, 1000), by: str(b.by, 60), photos: photos.map((d, i) => savePhoto(d, id, i + 1)).filter(Boolean),
      status: 'needed', createdAt: now(), updatedAt: now(), orderedAt: null, receivedAt: null,
    };
    items.unshift(item); save();
    scheduleSync(`Kayıt "${item.part || 'parça'}"${item.by ? ' (' + item.by + ')' : ''}`);
    return send(res, 201, item);
  }

  const m = /^\/api\/items\/([a-z0-9]+)$/.exec(p);
  if (m) {
    const item = items.find(i => i.id === m[1]);
    if (!item) return send(res, 404, { error: 'Bulunamadı' });
    if (req.method === 'PATCH') {
      const b = await readJson(req);
      for (const k of ['part', 'car', 'plate', 'note', 'supplier']) if (k in b) item[k] = str(b[k], k === 'note' ? 1000 : 200);
      if ('qty' in b) item.qty = Math.max(1, Math.min(999, parseInt(b.qty, 10) || 1));
      if (STATUSES.includes(b.status) && b.status !== item.status) {
        item.status = b.status;
        if (b.status === 'ordered') item.orderedAt = now();
        if (b.status === 'received') item.receivedAt = now();
        if (b.status === 'needed') { item.orderedAt = null; item.receivedAt = null; }
      }
      item.updatedAt = now(); save();
      scheduleSync(`"${item.part || 'parça'}" → ${item.status}`);
      return send(res, 200, item);
    }
    if (req.method === 'DELETE') {
      items = items.filter(i => i !== item); save();
      for (const f of item.photos) fs.rm(path.join(PHOTO_DIR, f), { force: true }, () => {});
      scheduleSync(`Silindi "${item.part || 'parça'}"`);
      return send(res, 200, { ok: true });
    }
  }

  if (p === '/api/sync' && req.method === 'POST') { clearTimeout(syncTimer); runSync(); return send(res, 202, { ok: true }); }

  if (req.method === 'GET' && p.startsWith('/photos/')) return serveFile(res, PHOTO_DIR, p.slice(8));
  if (req.method === 'GET') return serveFile(res, PUBLIC_DIR, p === '/' ? 'index.html' : p.slice(1));
  send(res, 404, { error: 'not found' });
}

const server = http.createServer((req, res) => {
  handle(req, res).catch(e => { console.error(e); send(res, e.code >= 400 && e.code < 600 ? e.code : 500, { error: e.message }); });
});

server.listen(PORT, '0.0.0.0', () => {
  console.log('\n  Parça sipariş sistemi çalışıyor.\n  Bu bilgisayarda:  http://localhost:' + PORT);
  for (const list of Object.values(os.networkInterfaces()))
    for (const a of list || []) if (a.family === 'IPv4' && !a.internal) console.log('  Telefonlarda (Wi-Fi): http://' + a.address + ':' + PORT);
  console.log('\n  Veri klasörü: ' + DATA_DIR + (GIT_SYNC ? '  (GitHub\'a otomatik gönderim açık)' : '  (GitHub\'a gönderim kapalı)') + '\n');
});

// kapanmadan önce kalan değişiklikleri gönder
for (const sig of ['SIGINT', 'SIGTERM']) process.on(sig, async () => {
  if (sync.pending && !syncing) { clearTimeout(syncTimer); console.log('Son değişiklikler gönderiliyor…'); await runSync(); }
  process.exit(0);
});

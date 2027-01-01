// 工程资料编制引擎宿主半片：/api/engineering-workbench/docs/*（与 zy-doc/host.js 同源注册方式）
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve, isAbsolute } from 'node:path';
import { fileURLToPath } from 'node:url';
import { isAllowed } from '../lib/routes.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, '..');
const PY = 'C:\\Users\\dengw\\AppData\\Local\\Programs\\Python\\Python311\\python.exe';
const ENGINE = resolve(__dirname, 'docpack_engine.py');
const OPS = new Set([
  'packs', 'pack', 'form', 'coverage', 'newProject', 'loadProject', 'saveProject',
  'switchRegion', 'replaceProjectFields', 'addPart', 'buildRules', 'buildForms', 'updateCell',
  'ledger', 'exportExcel', 'renderHtml', 'archiveCheck', 'archiveVolume',
  'rulesOutline', 'archiveTree', 'receiveTree', 'trackingTree', 'templateTree', 'catalogLevels',
  'exportPdf', 'exportDocx', 'ledgerFull', 'wbsAdd', 'wbsTree', 'segmentAdd',
  'processForms', 'cellOptions', 'formulaEval', 'crossRef', 'timelineCheck',
  'docDirectory', 'catalogSet',
  'jiangsuTree', 'specialChars', 'screenTips', 'helpManual',
  'specialCharFull', 'zhuluStructure', 'zhuluDistrict', 'receiveTreeFull', 'zySettings'
]);

function json(res, status, body) {
  res.setHeader('content-type', 'application/json; charset=utf-8');
  res.setHeader('cache-control', 'no-store');
  res.statusCode = status;
  res.end(JSON.stringify(body));
}

async function readJson(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 16_000_000) throw Object.assign(new Error('内容太大'), { status: 413 });
    chunks.push(chunk);
  }
  const raw = Buffer.concat(chunks);
  if (!raw.length) return {};
  try { return JSON.parse(raw.toString('utf8')); }
  catch { throw Object.assign(new Error('请求体不是合法 JSON'), { status: 400 }); }
}

function callEngine(op, args) {
  if (!existsSync(PY)) throw new Error('未找到 DSH Python：' + PY);
  const r = spawnSync(PY, [ENGINE], {
    input: JSON.stringify({ op, args: args || {} }),
    encoding: 'utf-8',
    timeout: 60000,
    maxBuffer: 64 * 1024 * 1024,
    env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
  });
  if (r.error) throw r.error;
  const out = (r.stdout || '').trim().split('\n').pop();
  if (!out) throw new Error('引擎无输出：' + (r.stderr || '').slice(-400));
  let j;
  try { j = JSON.parse(out); } catch { throw new Error('引擎返回非 JSON：' + out.slice(0, 300)); }
  if (!j.ok) throw new Error(j.error || '引擎执行失败');
  return j.data;
}

async function route(req, res) {
  const url = new URL(req.url || '/', 'http://local');
  const path = url.pathname.replace(/^\/api\/engineering-workbench\/docs\/?/, '');
  const method = req.method || 'GET';
  if (method === 'GET' && path === 'health') {
    return json(res, 200, { ok: true, data: { python: existsSync(PY), engine: existsSync(ENGINE), version: 'docpack-v1' } });
  }
  if (method === 'GET' && path === 'packs') {
    return json(res, 200, { ok: true, data: callEngine('packs') });
  }
  if (method === 'GET' && path === 'coverage') {
    return json(res, 200, { ok: true, data: callEngine('coverage') });
  }
  if (method === 'POST' && path === 'op') {
    const body = await readJson(req);
    const op = String(body.op || '');
    if (!OPS.has(op)) return json(res, 400, { ok: false, error: '不支持的操作：' + op });
    return json(res, 200, { ok: true, data: callEngine(op, body.args) });
  }
  if (method === 'POST' && path === 'write') {
    const body = await readJson(req);
    const rel = String(body.path || '');
    if (!rel || rel.includes('..') || isAbsolute(rel)) return json(res, 400, { ok: false, error: '非法路径' });
    const dest = resolve(ROOT, rel);
    if (!dest.startsWith(resolve(ROOT))) return json(res, 400, { ok: false, error: '越界路径' });
    if (existsSync(dest) && !body.overwrite) return json(res, 409, { ok: false, error: '文件已存在，请确认覆盖', path: rel });
    mkdirSync(dirname(dest), { recursive: true });
    const buf = body.base64 ? Buffer.from(body.base64, 'base64') : Buffer.from(String(body.content || ''), 'utf8');
    writeFileSync(dest, buf);
    return json(res, 200, { ok: true, path: rel, bytes: buf.length, overwritten: !!body.overwrite });
  }
  return json(res, 404, { ok: false, error: '未知接口' });
}

export function registerDocPackRoutes(ctx) {
  ctx.effect(() => ctx.webServer.register({
    kind: 'prefix',
    path: '/api/engineering-workbench/docs',
    handler: async (req, res) => {
      try {
        if (!isAllowed(ctx, req)) { json(res, 403, { ok: false, error: 'forbidden: docs' }); return; }
        await route(req, res);
      } catch (err) {
        if (res.headersSent) { res.end(); return; }
        json(res, err.status || 500, { ok: false, error: err.message });
      }
    },
  }), 'engineering-workbench: docpack routes');
}

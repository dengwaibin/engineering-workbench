// 工程管理工作台 · 夜间巡检编排
//
// 把「人工翻技能目录、手动跑校验、手写报告」这条重复流程做成一条可触发的流水线。
// 每个步骤都有输入/输出/验证，任一步失败即短路并在报告里点名。
//
// 用法：
//   node nightly-patrol.cjs                 跑全部步骤，写 nightly-reports/<日期>.md
//   node nightly-patrol.cjs --quick         跳过路由回归，只做目录一致性
//   node nightly-patrol.cjs --dry-run       只打印将执行的步骤，不写报告
//
// 触发方式：由定时任务（schedule_create）每晚调用，或人工手动跑。
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');

const HERE = __dirname;
const NODE = process.execPath;
const QUICK = process.argv.includes('--quick');
const DRY = process.argv.includes('--dry-run');

const STEPS = [
  {
    id: 'catalog-sync',
    title: '技能目录一致性',
    run: () => runCjs('sync-catalog.cjs'),
    verify: (out) => out.status === 0,
    hint: '磁盘 skills 与面板 SKILLS 不一致时退出码为 1'
  },
  {
    id: 'catalog-validate',
    title: '技能↔角色交叉引用',
    run: () => runCjs('validate-catalog.cjs', [path.join(HERE, 'client.js')]),
    verify: (out) => out.status === 0 && /OK: all cross-references resolve/.test(out.stdout),
    hint: '解析 SKILLS/ROLES/TEMPLATES 并校验 roleIds/skillIds 全部可解析'
  },
  {
    id: 'scope-guard',
    title: '作用域守卫',
    skip: QUICK,
    run: () => runCjs('lint-scope.cjs'),
    verify: (out) => out.status === 0 && /^OK: 无顶层重名/m.test(out.stdout),
    hint: '在真实工厂作用域里求值并调用 route()，拦截重名覆盖导致的面板渲染崩溃'
  },
  {
    id: 'routing-regression',
    title: '路由算法回归',
    skip: QUICK,
    run: () => runCjs('test-routing.cjs'),
    verify: (out) => out.status === 0 && /^OK$/m.test(out.stdout),
    hint: '跑 12 条样例指令，断言项目隔离与专精度'
  },
  {
    id: 'seed-paths',
    title: '预置项目路径可达性',
    run: () => {
      const src = fs.readFileSync(path.join(HERE, 'client.js'), 'utf8');
      const start = src.indexOf('const STORAGE_KEY_SEED');
      const chunk = src.slice(start, start + 1400);
      const re = /path: '([^']*)'/g;
      const missing = [];
      let m;
      while ((m = re.exec(chunk))) {
        const p = m[1].replace(/\\\\/g, '\\');
        if (!fs.existsSync(p)) missing.push(m[1]);
      }
      return { status: missing.length ? 1 : 0, stdout: missing.length ? 'MISSING: ' + missing.join(', ') : 'all seed paths exist', stderr: '' };
    },
    verify: (out) => out.status === 0,
    hint: '预置项目目录必须真实存在，防止多余空格等笔误'
  }
];

/**
 * 失败明细：优先用步骤自己打印的 stdout（那才是可读的漂移/错误报告），
 * 只有 stdout 为空时才退回 stderr，并去掉 Node 的 "Command failed: <cmd>" 噪声。
 */
function detailOf(out) {
  const stdout = String(out.stdout || '').trim();
  if (stdout) return stdout;
  return String(out.stderr || '').replace(/^Command failed:.*$/m, '').trim();
}

function runCjs(file, args) {
  try {
    const stdout = execFileSync(NODE, [path.join(HERE, file), ...(args || [])], {
      encoding: 'utf8',
      maxBuffer: 32 * 1024 * 1024,
      stdio: ['ignore', 'pipe', 'pipe']
    });
    return { status: 0, stdout, stderr: '' };
  } catch (e) {
    return {
      status: e.status == null ? 1 : e.status,
      stdout: (e.stdout || ''),
      stderr: (e.stderr || '') + (e.message || '')
    };
  }
}

function today() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
}

function countSkills() {
  const src = fs.readFileSync(path.join(HERE, 'client.js'), 'utf8');
  const skills = (src.match(/id: 'engineering-[a-z-]+'/g) || []).length;
  return skills;
}

/** 扫描磁盘 engineering-* 技能数，规则与 sync-catalog.cjs 一致。 */
function diskCount() {
  const root = path.join(os.homedir(), '.dsh', 'skills');
  try {
    return fs.readdirSync(root, { withFileTypes: true })
      .filter((e) => e.isDirectory() && /^engineering-/.test(e.name) && fs.existsSync(path.join(root, e.name, 'SKILL.md')))
      .length;
  } catch (e) {
    return null;
  }
}

function main() {
  const results = [];
  console.log('=== 工程管理工作台 · 夜间巡检 ===');
  console.log('日期: ' + today() + (QUICK ? '  (quick)' : ''));
  console.log('');

  for (const step of STEPS) {
    if (step.skip) {
      results.push({ ...step, skipped: true });
      console.log('· ' + step.title + ' —— 跳过（--quick）');
      continue;
    }
    if (DRY) {
      console.log('· ' + step.title + ' —— 将执行: ' + step.hint);
      continue;
    }
    const started = Date.now();
    let out;
    try {
      out = step.run();
    } catch (e) {
      out = { status: 1, stdout: '', stderr: String(e && e.message) };
    }
    const ok = step.verify(out);
    const ms = Date.now() - started;
    results.push({ ...step, out, ok, ms });
    console.log((ok ? '✓' : '✗') + ' ' + step.title + ' (' + ms + 'ms)');
    if (!ok) {
      const tail = detailOf(out).split(/\r?\n/).slice(-6).join('\n');
      console.log('    ' + tail.replace(/\r?\n/g, '\n    '));
    }
  }

  const failed = results.filter((r) => !r.skipped && r.ok === false);

  if (DRY) {
    console.log('\n--dry-run：未写报告。');
    process.exit(0);
  }

  // ---- 写报告 ----
  const lines = [];
  lines.push('# 工程管理工作台 · 夜间巡检报告');
  lines.push('');
  lines.push('- 日期：' + today());
  lines.push('- 执行方式：定时任务自动执行（node nightly-patrol.cjs）');
  lines.push('- 模式：' + (QUICK ? 'quick（跳过路由回归）' : 'full'));
  lines.push('- 结果：' + (failed.length ? failed.length + ' 步失败' : '全部通过'));
  lines.push('');
  lines.push('## 一、流水线步骤');
  lines.push('');
  lines.push('| 步骤 | 结果 | 耗时 | 说明 |');
  lines.push('|---|---|---|---|');
  for (const r of results) {
    lines.push('| ' + r.title + ' | ' + (r.skipped ? '跳过' : r.ok ? '通过' : '失败') + ' | ' + (r.skipped ? '-' : (r.ms || 0) + 'ms') + ' | ' + r.hint + ' |');
  }
  lines.push('');
  const disk = diskCount();
  const panel = countSkills();
  lines.push('## 二、目录规模');
  lines.push('');
  lines.push('- 磁盘 engineering-* 技能：' + (disk == null ? '未知（技能根目录不可读）' : disk));
  lines.push('- 面板 SKILLS 登记数：' + panel);
  if (disk != null && disk !== panel) {
    lines.push('- **漂移**：磁盘与面板数量不一致，明细见「技能目录一致性」步骤');
  }
  lines.push('');
  if (failed.length) {
    lines.push('## 三、失败明细');
    lines.push('');
    for (const f of failed) {
      lines.push('### ' + f.title);
      lines.push('');
      lines.push('```');
      lines.push(detailOf(f.out).split(/\r?\n/).slice(-20).join('\n'));
      lines.push('```');
      lines.push('');
    }
  } else {
    lines.push('## 三、结论');
    lines.push('');
    lines.push('技能目录、交叉引用与路由回归均通过，无需人工介入。');
    lines.push('');
  }

  const outDir = path.join(HERE, 'nightly-reports');
  fs.mkdirSync(outDir, { recursive: true });
  const report = path.join(outDir, today() + '.md');
  fs.writeFileSync(report, lines.join('\n'), 'utf8');
  console.log('');
  console.log('报告已写入: ' + report);
  process.exit(failed.length ? 1 : 0);
}

main();

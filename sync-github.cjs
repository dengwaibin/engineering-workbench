#!/usr/bin/env node
/**
 * 一键同步本地插件到 GitHub（保持实时更新）
 *
 * 三种用法：
 *   node sync-github.cjs                 → add -A + 有改动则 commit + push
 *   node sync-github.cjs "提交信息"       → 同上，指定提交信息
 *   node sync-github.cjs --push-only      → 只 push（供 git post-commit hook 调用，避免递归）
 *
 * token 从本机固定路径读取（不会写进 .git/config，也不会上传——本脚本不含 token 值）。
 * 无 node 的 shell 用：
 *   ELECTRON_RUN_AS_NODE=1 "/d/Deepseek/DeepSeek Harness.exe" sync-github.cjs
 */
const { execFileSync } = require('child_process');
const fs = require('fs');

const CWD = __dirname;
const TOKEN_FILE = 'C:/Users/dengw/.dsh/deepseek-web/workspace/_oss_refs/_gh_token.json';
const REMOTE = 'https://github.com/dengwaibin/engineering-workbench.git';
const PUSH_ONLY = process.argv.includes('--push-only');
const userMsg = process.argv.slice(2).filter(a => a !== '--push-only')[0];
const msg = userMsg || ('chore: sync ' + new Date().toISOString().slice(0, 16).replace('T', ' '));

function git(args, withToken) {
  const base = ['-c', 'http.version=HTTP/1.1'];
  if (withToken) {
    try {
      const j = JSON.parse(fs.readFileSync(TOKEN_FILE, 'utf8'));
      const basic = Buffer.from(j.login + ':' + j.token).toString('base64');
      base.push('-c', 'http.extraHeader=Authorization: Basic ' + basic);
      base.push('-c', 'credential.helper=');
    } catch (e) { /* 没 token 就走默认凭据 */ }
  }
  return execFileSync('git', [...base, ...args], { cwd: CWD, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 60000 });
}
function tryGit(args, withToken) {
  try { return { ok: true, out: git(args, withToken) }; }
  catch (e) { return { ok: false, out: ((e.stderr || '') + (e.stdout || '') + String(e)).trim() }; }
}
function pushWithRetry() {
  for (let i = 1; i <= 4; i++) {
    const r = tryGit(['push', '-u', 'origin', 'HEAD:refs/heads/main'], true);
    if (r.ok) { console.log('[sync] 推送成功（第 ' + i + ' 次尝试）→ ' + REMOTE); return true; }
    console.log('[sync] push 第 ' + i + ' 次失败: ' + r.out.slice(0, 160));
  }
  return false;
}

(async () => {
  // 确保 remote 存在
  const remote = tryGit(['remote', 'get-url', 'origin']);
  if (!remote.ok || !remote.out.trim()) {
    tryGit(['remote', 'add', 'origin', REMOTE]);
    tryGit(['remote', 'set-url', 'origin', REMOTE]);
  }

  if (PUSH_ONLY) {
    const ok = pushWithRetry();
    if (!ok) process.exitCode = 1;
    return;
  }

  git(['add', '-A']);
  const diff = git(['status', '--porcelain']).trim();
  if (!diff) {
    console.log('[sync] 无本地改动，跳过提交。');
    const st = tryGit(['status', '-sb']);
    console.log(st.out.split('\n')[0]);
    // 无改动也尝试推一次，保证远端不落后
    pushWithRetry();
    return;
  }
  console.log('[sync] 检测到 ' + diff.split('\n').length + ' 个文件变动，提交中…');
  const commit = tryGit(['commit', '-m', msg]);
  console.log(commit.ok ? '[sync] 提交完成: ' + commit.out.trim().split('\n')[0] : '[sync] 提交跳过/失败: ' + commit.out.slice(0, 160));
  if (!pushWithRetry()) process.exitCode = 1;
})();

#!/usr/bin/env node
/**
 * 一键同步本地插件到 GitHub（保持实时更新）
 * 用法：node sync-github.cjs [可选的提交信息]
 * 逻辑：git add -A → 有改动则 commit + push；无改动则跳过。
 * 依赖：git 已配好 remote origin，且本机有登录凭据（credential helper / token）。
 * Windows 上若 shell 无 node，用：
 *   ELECTRON_RUN_AS_NODE=1 "/d/Deepseek/DeepSeek Harness.exe" sync-github.cjs
 */
const { execFileSync } = require('child_process');
const path = require('path');

const CWD = __dirname;
const msg = process.argv[2] || ('chore: sync ' + new Date().toISOString().slice(0, 16).replace('T', ' '));

function git(args) {
  return execFileSync('git', args, { cwd: CWD, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
}
function tryGit(args) {
  try { return { ok: true, out: git(args) }; }
  catch (e) { return { ok: false, out: (e.stderr || e.stdout || String(e)).trim() }; }
}

(async () => {
  // 0. 确保 remote 存在
  const remote = tryGit(['remote', 'get-url', 'origin']);
  if (!remote.ok || !remote.out.trim()) {
    const repo = 'https://github.com/dengwaibin/engineering-workbench.git';
    console.log('[sync] 未配置 origin，自动添加：' + repo);
    tryGit(['remote', 'add', 'origin', repo]);
  }
  // 1. 暂存
  git(['add', '-A']);
  // 2. 是否有改动
  const diff = git(['status', '--porcelain']).trim();
  if (!diff) {
    console.log('[sync] 无本地改动，跳过提交。');
    const st = tryGit(['status', '-sb']);
    console.log(st.out.split('\n')[0]);
    return;
  }
  console.log('[sync] 检测到 ' + diff.split('\n').length + ' 个文件变动，提交中…');
  // 3. 提交
  const commit = tryGit(['commit', '-m', msg]);
  console.log(commit.ok ? '[sync] 提交完成。' : '[sync] 提交跳过/失败：' + commit.out);
  // 4. 推送
  const push = tryGit(['push', '-u', 'origin', 'HEAD']);
  if (push.ok) {
    console.log('[sync] 推送成功 → ' + remote.out.trim());
  } else {
    console.error('[sync] 推送失败：' + push.out);
    console.error('[sync] 提示：本机 DNS 对 github.com 偶发污染，可重试或配置凭据。');
    process.exitCode = 1;
  }
})();

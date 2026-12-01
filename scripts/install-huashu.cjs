/**
 * 花叔技能库批量安装脚本（开发期用）。
 *
 * 用法：
 *   node scripts/install-huashu.cjs                # 装全部（除 DEFAULT_SKIP）
 *   node scripts/install-huashu.cjs huashu-research munger-skill   # 只装指定
 *   node scripts/install-huashu.cjs --dry
 */
const path = require('node:path')

const args = process.argv.slice(2)
const dry = args.includes('--dry')
const only = args.filter((a) => !a.startsWith('--'))

const manifestPath = path.join(__dirname, '..', 'catalog', 'huashu-skills.json')

;(async () => {
  const { installHuashuSkills } = await import('../lib/huashu-installer.js')
  const t0 = Date.now()
  const res = await installHuashuSkills({
    manifestPath,
    dryRun: dry,
    targetRoot: 'C:/Users/dengw/.dsh/skills',
    only: only.length ? only : undefined,
  })
  console.log(JSON.stringify({ ...res, installed: undefined, picked: undefined }, null, 2))
  if (res.installed) {
    for (const r of res.installed) {
      const tag =
        r.status === 'installed' ? 'OK  ' :
        r.status === 'exists' ? 'EXIST' :
        r.status === 'skipped' ? 'SKIP' : 'FAIL'
      console.log(`${tag} ${r.name}${r.error ? ' :: ' + r.error.slice(0, 160) : ''}`)
    }
  }
  console.log(`done in ${Math.round((Date.now() - t0) / 1000)}s`)
})().catch((e) => {
  console.error('INSTALL_ERROR', e && e.message ? e.message : e)
  process.exit(1)
})

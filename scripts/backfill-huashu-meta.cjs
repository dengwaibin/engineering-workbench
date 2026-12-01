#!/usr/bin/env node
/**
 * 回填已装花叔技能的 .huashu-skill-meta.json：
 * 补上 layer（flagship / persona / bundled）与 category。
 *
 * 为什么需要：安装器早期版本没写这两个字段，而技能目录名来自仓库名
 * （munger-skill、naval-skill…），单看目录名分不出是旗舰还是人物视角，
 * 会全部掉进 "other" 层。回填后 lib/skills.js 按 meta.layer 归层。
 *
 * 用法：node scripts/backfill-huashu-meta.cjs [--dry]
 */
const { readFileSync, writeFileSync, existsSync, readdirSync } = require('node:fs')
const { join, dirname } = require('node:path')

const ROOT = join(__dirname, '..')
const MANIFEST = join(ROOT, 'catalog', 'huashu-skills.json')
const SKILLS_ROOT = process.env.DSH_SKILLS_DIR
  || join(process.env.HOME || process.env.USERPROFILE || '', '.dsh', 'skills')
const dry = process.argv.includes('--dry')

function main() {
  if (!existsSync(MANIFEST)) {
    console.error('找不到花叔目录文件：' + MANIFEST)
    process.exit(1)
  }
  const manifest = JSON.parse(readFileSync(MANIFEST, 'utf8'))
  const byName = new Map()
  for (const s of manifest.skills || []) byName.set(s.name, s)

  let updated = 0
  let missing = 0
  let noop = 0
  const skipped = []

  let dirs = []
  try {
    dirs = readdirSync(SKILLS_ROOT)
  } catch (err) {
    console.error('技能目录读不到：' + SKILLS_ROOT + ' — ' + err.message)
    process.exit(1)
  }

  for (const dir of dirs) {
    const metaPath = join(SKILLS_ROOT, dir, '.huashu-skill-meta.json')
    if (!existsSync(metaPath)) continue
    let j
    try {
      j = JSON.parse(readFileSync(metaPath, 'utf8'))
    } catch {
      skipped.push(dir + '（meta 解析失败）')
      continue
    }
    const entry = byName.get(j.name || dir)
    if (!entry) {
      skipped.push(dir + '（目录里没有这一条）')
      continue
    }
    const layer = j.layer || entry.layer || ''
    const category = j.category || entry.category || ''
    if (j.layer === layer && j.category === category) {
      noop++
      continue
    }
    const next = { ...j, layer, category }
    if (!dry) {
      writeFileSync(metaPath, JSON.stringify(next, null, 2) + '\n', 'utf8')
    }
    updated++
    console.log((dry ? 'DRY  ' : 'UPD  ') + dir + ' → layer=' + layer + ' category=' + category)
  }

  console.log('')
  console.log('技能根目录：' + SKILLS_ROOT)
  console.log('回填 ' + updated + ' 条，无需改动 ' + noop + ' 条，跳过 ' + skipped.length + ' 条')
  if (skipped.length) console.log('跳过明细：\n  ' + skipped.join('\n  '))
}

main()

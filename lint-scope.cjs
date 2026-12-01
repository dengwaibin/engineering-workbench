// 作用域守卫：在「真实工厂作用域」里加载 client.js 并调用 route()。
//
// 背景：路由块曾在同作用域声明了第二个 `normalize`（字符串归一化），与 Utilities
// 里原有的状态归一化 `normalize` 冲突。函数声明提升 + 后声明覆盖，使路由里所有
// normalize() 都调到状态版本，返回对象，.indexOf 抛 TypeError，面板整块空白。
//
// 为什么前面的测试没抓住：
//   - node --check 只查语法，重名是合法语法。
//   - test-routing.cjs 把路由块单独求值，作用域里没有其他函数，冲突不可见。
//
// 所以这里把「整个工厂体」在 Node 里求值（带 React/require 桩），拿到真实作用域里
// 的 route()，直接调用它。一旦再出现重名覆盖，route() 就会真实抛错。
// 另外做一条低噪静态检查：顶层（4 空格缩进）函数声明重名。
//
// 用法：node lint-scope.cjs   （有问题则退出码 1）
'use strict';

const fs = require('fs');
const path = require('path');

const FILE = path.join(__dirname, 'client.js');
const src = fs.readFileSync(FILE, 'utf8');

/* ------------------------------------------------------------------ */
/* 取出工厂体                                                          */
/* ------------------------------------------------------------------ */

const factoryOpen = src.indexOf('factory(require) {');
if (factoryOpen < 0) throw new Error('factory body not found');
let depth = 0;
let factoryEnd = -1;
for (let i = factoryOpen + 'factory(require) {'.length - 1; i < src.length; i++) {
  const ch = src[i];
  if (ch === '{') depth++;
  else if (ch === '}') { depth--; if (depth === 0) { factoryEnd = i; break; } }
}
if (factoryEnd < 0) throw new Error('factory body unbalanced');
// body 形如 `factory(require) { ... }`，取花括号内部才是真正的函数体。
const body = src.slice(factoryOpen, factoryEnd + 1).slice('factory(require) {'.length, -1);

/* ------------------------------------------------------------------ */
/* 低噪静态检查：顶层函数声明重名                                      */
/* ------------------------------------------------------------------ */

const problems = [];
const topLevel = new Map();
for (const line of body.split('\n')) {
  const m = /^ {4}function\s+([A-Za-z_$][\w$]*)\s*\(/.exec(line);
  if (!m) continue;
  if (!topLevel.has(m[1])) topLevel.set(m[1], 0);
  topLevel.set(m[1], topLevel.get(m[1]) + 1);
}
for (const [name, count] of topLevel) {
  if (count > 1) {
    problems.push('顶层函数声明重复: ' + name + ' 出现 ' + count + ' 次（同作用域后声明覆盖前者）');
  }
}

/* ------------------------------------------------------------------ */
/* 真实作用域求值                                                      */
/* ------------------------------------------------------------------ */

// 去掉工厂体末尾的 `return { inject, apply }`，换成只暴露纯函数的捕获返回。
const lastReturn = body.lastIndexOf('\n    return {');
if (lastReturn < 0) throw new Error('factory return not found');
const head = body.slice(0, lastReturn);
const capture = '\n    return { route, matchKeywords, keywordWeight, normText, normalize, projectBoost, tieRank };';

const reactStub = {
  createElement: () => null,
  useState: () => [null, () => {}],
  useEffect: () => undefined,
  useMemo: (fn) => fn(),
  useRef: (v) => ({ current: v }),
  useCallback: (fn) => fn
};

let api;
try {
  const runner = new Function('require', 'window', head + capture);
  api = runner((id) => (id === 'react' ? reactStub : {}), {});
} catch (e) {
  problems.push('工厂体求值失败: ' + e.message);
  api = null;
}

/* ------------------------------------------------------------------ */
/* 在真实作用域里调用 route()                                           */
/* ------------------------------------------------------------------ */

const SAMPLES = [
  ['做 BIM 碰撞检查', null],
  ['编制二期车库的施工组织设计', null],
  ['把业主需求拆成技术规格与任务票', null],
  ['查施工管理手册关于工期考核的条款', null],
  ['做 BIM 碰撞检查', { name: '安全文明工地项目', phase: '安全文明施工', note: '' }]
];

if (api) {
  if (typeof api.route !== 'function') {
    problems.push('真实作用域里取不到 route()');
  } else {
    for (const [text, project] of SAMPLES) {
      try {
        const rec = api.route(text, project);
        if (!rec || !Array.isArray(rec.skills) || !rec.skills.length) {
          problems.push('route() 返回异常: ' + text);
        }
        if (typeof rec.confidence !== 'number') {
          problems.push('route() 缺少置信度: ' + text);
        }
      } catch (e) {
        problems.push(
          'route(' + JSON.stringify(text) + ') 在真实作用域抛错: ' + e.message +
          ' —— 通常是重名覆盖导致调用到了错误的实现'
        );
      }
    }
  }
}

/* ------------------------------------------------------------------ */
/* 报告                                                                */
/* ------------------------------------------------------------------ */

console.log('作用域守卫: ' + FILE);
console.log('顶层函数声明数: ' + topLevel.size);
console.log('真实作用域 route() 样例: ' + SAMPLES.length);
console.log('');

if (problems.length) {
  console.log('发现 ' + problems.length + ' 个问题:');
  for (const p of problems) console.log('  ✗ ' + p);
  process.exit(1);
}
console.log('OK: 无顶层重名；route() 在真实作用域下正常工作。');

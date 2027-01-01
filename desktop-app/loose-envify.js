// loose-envify 浏览器端等价实现：React CJS 只用到 process.env.NODE_ENV 静态替换
module.exports = function(env) { return function(expr) { return '("production")'; }; };
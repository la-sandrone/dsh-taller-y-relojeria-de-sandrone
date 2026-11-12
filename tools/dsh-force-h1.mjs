// tools/dsh-force-h1.mjs —— 把 Node 内置 fetch 钉在「HTTP/1.1 + IPv4」
//   （DSH 的传输层缓解补丁；名字沿用旧名，改文件名要动 NODE_OPTIONS 注入与
//     dsh_instance_env.py 的 _OWN_PRELOADS 多处，不值得）。
//
// 三条钉子为什么在同一个 preload：它们都在给运营商链路兜底，且都作用于
//   undici 的全局 dispatcher —— 分成多个 preload 只会互相覆盖。
//   ① allowH2:false —— H2 会话复用会把一次 TLS 抖动放大成整条连接报废。
//   ② connect.family=4 —— 中移动的 IPv6 路径到 Cloudflare 是建连黑洞
//      （实测出现 UND_ERR_CONNECT_TIMEOUT）。见下方构造处的实测数据。
//   ③ 出口路由（2026-11-04 加）—— 按 host 决定走 IPv4 还是走代理，
//      配置在 启动器配置和日志/当前配置.toml 的 [provider_egress] 表。
//      空表 / 缺表 / 解析失败 ⇒ 全部直连，行为与只有 ①② 时等价。
//      ⚠️ 绝不能用标准 HTTP(S)_PROXY 变量实现同一件事：上游
//      @deepseek-ai/dsh-http-proxy 一装上就会 setGlobalDispatcher 覆盖这里
//      （install.ts:213），而它的 Agent 没有 allowH2:false ⇒ ①②③ 一起丢。
//      只要不启用标准代理变量，它的 policy 是 none，不碰 dispatcher（install.ts:181）。
//
// 为什么需要：undici v8 起 allowH2 默认 true（官方 v7→v8 迁移文档确认）。
//   H2 session 一旦因一次 TLS 抖动被销毁，undici 会【继续复用它】→ 之后每一发
//   都是毫秒级秒失败 → 只能重启。2026-09-25 的 A/B 对照证据见 tools/H1-AB-RESULTS.md。
//
// 依据（undici@8 lib/global.js 实读）：
//   setGlobalDispatcher(a) 写两个符号：
//     sym2 = a                                  ← Node 26 内置 fetch 读这个
//     sym1 = new Dispatcher1Wrapper(a)          ← 这个 wrapper 才强制 allowH2=false，但被绕过
//   所以必须显式改 sym2（换成 allowH2:false 的 Agent）。
//
// ★ 臂开关走【文件】不走环境变量：DSH 会清洗子进程环境（实测连 DEEPSEEK_API_KEY
//   都不给子进程），环境变量开关既不可靠、也无法从外部核对。
//   开关文件: <repo>/tools/h1-mode，内容 'on' | 'off'；缺省（缺文件/内容非法）= on。
//   无论哪一臂都写一条 event=force-h1 日志 —— "本进程属于哪个臂"永远是显式记录。
//
// ★ undici 解析【动态】：以前硬编码 `原始代码研究/v0.1.5-rc.2/...`，**换版本即静默失效**。
//   现在先读 DSH_VERSION 拼路径，再枚举 原始代码研究/* 兜底；并记录 resolvedFrom。
//   升级后核对：applied 必须为 true（见 tools/DSH-升级铁律.md 的铁律 2 ②）。
//
// 铁律：绝不写 stdout（bingcn 等 node MCP 用 stdio 传 JSON-RPC）。
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { existsSync, readFileSync, readdirSync, appendFileSync } from 'node:fs'

// 根目录：环境优先（启动器注入 DSH_HARNESS_DIR）→ 否则由本文件位置推导（tools/ 的上一级）
const REPO = (process.env.DSH_HARNESS_DIR ?? fileURLToPath(new URL('..', import.meta.url))).replace(/\/$/, '')
// 日志与臂开关都支持环境覆盖 —— 实现【每实例一份】。
// 起因（2026-09-26 实证）：两个实例同写一个取证文件，且 h1-mode 是全局文件开关，
// 一旦拉起第二个实例，HTTP/1.1 这个"臂"会对两个实例同时生效，实验设计就废了。
// 同上：回落只在没走启动器时生效 ⇒ 草稿区
const LOG = process.env.DSH_TRACE_LOG ?? `${REPO}/.dsh-scratch/fetch-trace.log`
const MODE_FILE = process.env.DSH_H1_MODE_FILE ?? `${REPO}/tools/h1-mode`
const CHECKOUT_ROOT = `${REPO}/原始代码研究`

function log(obj) {
  try {
    appendFileSync(LOG, JSON.stringify({ ts: new Date().toISOString(), pid: process.pid, ...obj }) + '\n')
  } catch {
    /* 取证失败绝不拖垮宿主 */
  }
}

// ── 当前生效版本：环境优先，配置文件的版本仅作回落 ─────────────────
// 与 bin/dsh 同一规则。旧版无条件读【全局选择器文件】DSH_VERSION → 第二个实例
// （DSH_VERSION 在 env 里）会去解析【第一个实例】的检出，把 undici 补丁打到错误的树上。
// 2026-10-08：那个全局文件随启动器移植退役，回落改读
// `启动器配置和日志/当前配置.toml` —— 元数据的唯一真相源。
function activeVersion() {
  const fromEnv = process.env.DSH_VERSION
  if (fromEnv && fromEnv.trim()) return fromEnv.trim()
  try {
    const toml = readFileSync(`${REPO}/启动器配置和日志/当前配置.toml`, 'utf8')
    const m = toml.match(/^\s*version\s*=\s*"([^"]+)"/m)
    return m ? m[1] : null
  } catch {
    return null
  }
}

// ── 候选 base（按优先级；去重）────────────────────────────────────
function candidateBases() {
  const out = []
  const ver = activeVersion()
  const P = (v) => [
    `${CHECKOUT_ROOT}/${v}/packages/util/http-proxy/package.json`,
    `${CHECKOUT_ROOT}/${v}/packages/web/web-fetch-http/package.json`,
  ]
  if (ver) out.push(...P(ver))
  try {
    for (const d of readdirSync(CHECKOUT_ROOT)) out.push(...P(d)) // 版本目录改名/升级后兜底
  } catch {
    /* 枚举失败就只靠 ver */
  }
  out.push(`${REPO}/node_modules/undici/package.json`)
  return [...new Set(out)]
}

function loadUndici() {
  for (const base of candidateBases()) {
    if (!existsSync(base)) continue
    try {
      const mod = createRequire(base)('undici')
      if (mod && typeof mod.Agent === 'function' && typeof mod.setGlobalDispatcher === 'function') {
        return { mod, from: base }
      }
    } catch {
      /* 试下一个 base */
    }
  }
  return undefined
}

function readMode() {
  try {
    const v = readFileSync(MODE_FILE, 'utf8').trim().toLowerCase()
    if (v === 'on' || v === 'off') return { mode: v, modeSource: 'file' }
  } catch {
    /* 缺省 */
  }
  return { mode: 'on', modeSource: 'default' }
}

// ── 出口路由：按 host 决定走 IPv4 还是走代理（③）─────────────────
// 配置源：启动器配置和日志/当前配置.toml 的 [provider_egress] 表，形如
//   [provider_egress]
//   "opencode.ai" = { mode = "ipv4" }
//   "opencode.ai" = { mode = "proxy", url = "http://127.0.0.1:8999" }
// 为什么读文件而不读环境变量：DSH 会净化子进程环境（tools/dsh_instance_env.py），
//   env 到不了 MCP 子进程；文件路径固定，谁都能读 —— 与 h1-mode 同一理由。
// 失败策略：表缺失 / 全注释 / 解析失败 ⇒ 空表（等价于「全部直连 + IPv4」）；
//   非法条目逐条记日志，不静默吞掉。
const KNOWN_FIELDS = new Set(['egress', 'url', 'ipv4'])

function readEgressRoutes(configFile = `${REPO}/启动器配置和日志/当前配置.toml`) {
  const out = new Map()
  let text
  try {
    text = readFileSync(configFile, 'utf8')
  } catch {
    return out
  }
  const section = text.match(/^\[provider_egress\][^\n]*\n([\s\S]*?)(?=^\[|(?![\s\S]))/m)
  if (!section) return out
  const line = /^[ \t]*"?([A-Za-z0-9._-]+)"?[ \t]*=[ \t]*\{([^}]*)\}/gm
  let m
  while ((m = line.exec(section[1])) !== null) {
    const host = m[1].toLowerCase()
    const body = m[2]
    // 字段表：egress 必填；url 仅 egress="proxy" 必填；ipv4 默认 true。
    // 解析内联表里的每个 key = value；未识别的字段必须告警 —— 这样以后加字段时
    // 旧代码会报 egress-route-unknown-field，而不是静默失效。
    const fields = new Map()
    for (const pair of body.split(',')) {
      const kv = pair.match(/^[ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*(.+?)[ \t]*$/)
      if (kv === null) continue
      fields.set(kv[1], kv[2].replace(/^"(.*)"$/, '$1'))
    }
    for (const key of fields.keys()) {
      if (!KNOWN_FIELDS.has(key)) log({ event: 'egress-route-unknown-field', host, field: key })
    }
    const egress = fields.get('egress')
    const url = fields.get('url')
    const ipv4Raw = fields.get('ipv4')
    if (ipv4Raw !== undefined && ipv4Raw !== 'true' && ipv4Raw !== 'false') {
      log({ event: 'egress-route-rejected', host, reason: 'ipv4 must be true|false' })
      continue
    }
    const ipv4 = ipv4Raw === undefined ? true : ipv4Raw === 'true'
    // TOML 正式禁止重复键（tomllib 会 Cannot overwrite a value，启动器直接起不来）。
    // preload 这一层仍按「后者覆盖」处理以与 Node 语义一致，但必须留痕，不静默。
    const put = (value) => {
      if (out.has(host)) log({ event: 'egress-route-duplicate', host })
      out.set(host, value)
    }
    if (egress === 'direct') {
      put({ egress, ipv4 })
    } else if (egress === 'proxy' && url !== undefined && /^https?:\/\//.test(url)) {
      put({ egress, url, ipv4 })
    } else {
      log({ event: 'egress-route-rejected', host, reason: 'egress must be direct|proxy; proxy needs an http(s) url', egress: egress ?? null })
    }
  }
  return out
}

/** 代理 URL 脱敏：只留 scheme//host:port，抹掉可能存在的 user:pass。 */
function redactProxyUrl(raw) {
  try {
    const u = new URL(raw)
    return `${u.protocol}//${u.host}`
  } catch {
    return '(invalid)'
  }
}

const argv = process.argv.slice(0, 3)
const { mode, modeSource } = readMode()

// 给 tracer 读的臂标记（同进程内通过 globalThis 传递，跨模块可靠）
globalThis.__DSH_H1__ = { mode, modeSource, forced: false }

if (mode === 'off') {
  log({ event: 'force-h1', applied: false, reason: 'mode=off', mode, modeSource, argv })
} else {
  const found = loadUndici()
  if (!found) {
    globalThis.__DSH_H1__ = { mode, modeSource, forced: false, reason: 'undici-unresolved' }
    log({
      event: 'force-h1', applied: false, reason: 'undici-unresolved',
      mode, modeSource, argv, dshVersion: activeVersion(), tried: candidateBases().length,
    })
    console.error('[dsh-force-h1] 找不到可用的 undici —— H1 未生效！见 tools/DSH-升级铁律.md')
  } else {
    // IPv4 钉死（2026-11-04）：与 allowH2 同属「传输层策略」——两者都是给
    //   运营商链路兜底，分成两个 preload 只会互相覆盖，故在这一处一起钉。
    //   依据：中移动的 IPv6 路径到 Cloudflare 是**建连黑洞**，不是「慢一点」。
    //   opencode.ai 连发 4 次的实测（undici 8.11.2，2026-11-04）：
    //     默认（allowH2 缺省 true，autoSelectFamily 缺省 true）
    //       8394ms → UND_ERR_CONNECT_TIMEOUT@10490ms → 3736ms → 1435ms
    //     allowH2:false（本补丁原样）
    //       4382ms → 2877ms → 284ms → 277ms
    //     allowH2:false + connect.family=4（现在这行）
    //       879ms → 1062ms → 887ms → 296ms   ← 冷启动就稳，无超时
    //   connect.family=4 让 dns.lookup 只取 A 记录，autoSelectFamily 无事可做，
    //   所以它是「不解析 AAAA」而非「解析了但不用」——这是与
    //   --dns-result-order=ipv4first 的本质区别（后者只改排序，
    //   Happy Eyeballs 照样会去试 IPv6）。
    // ── ③ 出口路由（2026-11-04）──────────────────────────────────
    // 空表 ⇒ 走 connect.family=4 分支，与改动前行为等价。
    // 非空 ⇒ 换成 factory：undici 对每个 origin 首次建连时调一次；
    //   命中表且 mode=proxy 的用 ProxyAgent（隧道），其余用 Pool（直连+IPv4）。
    //   Agent 级 allowH2:false 随 opts 传给 factory（agent.js:91），
    //   所以 ProxyAgent 拿到 allowH2:false ⇒ HTTP1 connector（proxy-agent.js:253）。
    const routes = readEgressRoutes()
    const agentOptions = routes.size === 0
      ? { allowH2: false, connect: { family: 4 } }
      : {
          allowH2: false,
          factory(origin, passed) {
            const u = new URL(origin)
            const route = routes.get(u.host.toLowerCase()) ?? routes.get(u.hostname.toLowerCase())
            if (route !== undefined && route.egress === 'proxy') {
              return new found.mod.ProxyAgent({
                ...passed,
                uri: route.url,
                allowH2: false,
                // ipv4 在这里只作用于「连代理那一段」（proxyTls）；
                // 隧道内到端点的 DNS 由代理侧解析，客户端管不到。
                ...(route.ipv4 ? { proxyTls: { family: 4 } } : {}),
              })
            }
            // 未列出的 host 默认直连 + IPv4；显式 ipv4=false 则不约束连接族。
            const family = route === undefined || route.ipv4 ? 4 : undefined
            return new found.mod.Pool(origin, {
              ...passed,
              ...(family === undefined ? {} : { connect: { ...(passed.connect ?? {}), family } }),
            })
          },
        }
    const agent = new found.mod.Agent(agentOptions)
    found.mod.setGlobalDispatcher(agent)
    const egress = [...routes.entries()].map(([host, r]) => ({
      host, egress: r.egress, ipv4: r.ipv4, ...(r.url ? { proxy: redactProxyUrl(r.url) } : {}),
    }))
    globalThis.__DSH_H1__ = {
      mode, modeSource, forced: true, resolvedFrom: found.from, ipv4Only: true, egress,
    }
    log({
      event: 'force-h1', applied: true, mode, modeSource, argv,
      dshVersion: activeVersion(), resolvedFrom: found.from, ipv4Only: true, egress,
    })
    const egressNote = egress.length === 0
      ? ''
      : '；出口路由 ' + egress.map((e) => e.host + '→' + (e.egress === 'proxy' ? e.proxy : 'direct') + (e.ipv4 ? '' : '(ipv6-allowed)')).join(', ')
    console.error(`[dsh-force-h1] 已强制 HTTP/1.1 + IPv4-only pid=${process.pid}` + egressNote)
  }
}

// 仅供测试直接调用解析器（preload 通过 --import 加载，导出不产生副作用）。
export { readEgressRoutes, redactProxyUrl }

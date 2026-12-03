# 移动端适配基线（2026-12-02）

这份文档记录「移动端视为达标」的判定标准、实测方法与已覆盖的设备形态。
改动了移动端相关代码之后，按第 4 节重跑一遍即可。

## 1. 判定标准（硬指标）

| 指标 | 阈值 | 说明 |
|---|---|---|
| 页面级横向溢出 | `0` | `scrollWidth > innerWidth` 即为溢出 |
| 表格横向滚动距离 | `≤ 24px` | 390px 屏上无宽表格需要横向拖动 |
| 正文最小字号 | `≥ 12px` | 可见叶子文本节点，任一小于 12px 即不合格 |
| 触控目标高度 | `≥ 40px` | 按钮 / chip / 链接 / 开关 / 复选框 |
| 弹窗正文可滚动 | `scrollHeight > clientHeight` 时能滚 | 底部按钮不能被裁掉 |
| 弹窗宽度 | `≤ 视口宽度` | 320px 极小屏也不能超出 |

## 2. 视为「移动设备」的视口

移动端**不是**单纯的 `max-width: 760px`。横屏手机（844×390）宽度超过该断点，
但仍然是移动设备。统一判定查询（`frontend/src/utils/responsive.js`）：

```js
MOBILE_QUERY = '(max-width: 760px), (max-width: 900px) and (any-pointer: coarse)'
```

- `max-width: 760px` —— 竖屏窄屏
- `max-width: 900px and (any-pointer: coarse)` —— 横屏触屏手机
- 用 `any-pointer` 而不是 `pointer`：设备同时有触摸屏与外接鼠标时，
  `any-pointer: coarse` 仍为 true；`pointer: coarse` 会变成 `fine`。

### 已实测通过的视口

| 视口 | 形态 | 结果 |
|---|---|---|
| 390×844 | 竖屏主目标 | 27/27 |
| 320×568 | 竖屏极小屏 | 27/27 |
| 414×896 | 竖屏大屏 | 27/27 |
| 844×390 | 横屏（iPhone 12/13 横置） | 27/27 |
| 812×375 | 横屏（iPhone X 横置） | 27/27 |
| 896×414 | 横屏（iPhone XR 横置） | 27/27 |

桌面 1366×900 与 800×600 小窗口不命中上述任何条件，保持表格形态。

## 3. 样式分层（`App.vue` / `MainLayout.vue` / `ScheduleView.vue`）

```
@media (max-width: 760px)
    竖屏布局：单列、卡片列表、全宽弹窗、弹窗内部滚动、底部 tab
    ↓ 同一组「可读性 / 触控」规则在这里也有一份
@media (min-width: 761px) and (max-width: 900px) and (any-pointer: coarse)
    横屏触屏：保留桌面侧栏（横向空间够用），只抬字号 / 触控 / 弹窗滚动
```

两点容易踩的坑：

1. **竖屏规则不能只依赖 pointer 探测**。`any-pointer: coarse` 在无触摸模拟的
   会话里是 `false`（真实桌面缩窗口、早期 CDP 脚本）。如果竖屏的可读性只写在
   900px 触屏块里，这些会话会全体回退到 11px 字号 / 24px 按钮。
   实测回退过 17 个页面，所以竖屏那份必须留在 `760px` 块内。
2. **横屏块只给 761~900px**，不要再放宽。再宽就不是手机横屏，
   2000px 的触屏一体机不该被压成手机布局。

### 为什么横屏仍保留侧栏

844px 宽度下侧栏 224px + 主区约 600px，表格与卡片都放得下；
改成上下堆叠会白白吃掉 390px 里本就不多的高度。但月份网格每格只剩约 85px，
排班页因此把完整班次 chip 换成 compact 的 `shift-count` 按钮（≥40px）。

### 为什么用 `!important` 抬字号

各视图的样式是 `scoped` 的，编译后带 `[data-v-xxx]` 属性选择器，
特异性高于全局类选择器。若不加 `!important`，`App.vue` 里的统一兜底会被
视图内的 `font-size: 8~11px` 压回去（实测 `.shift-chip small` 8px 就是这样漏掉的）。

## 4. 如何重跑

```bash
# 1) 静态规则核查（构建期即可跑，CI 已接入）
npm --prefix frontend run check:mobile

# 2) 真实浏览器视口回归（需要演示库 + headless Chromium）
#    启动后端（用临时库，不要动 production 的 backend/data/tomato.db）：
cd backend && TOMATO_DB_PATH="$(mktemp -d)/demo_exp.db" python -m uvicorn app.main:app \
  --host 127.0.0.1 --port 8011 &
#    启动 headless Chromium（Playwright 自带二进制即可；用户目录用临时目录即可）：
chromium --headless=new --remote-debugging-port=9223 \
  --user-data-dir="$(mktemp -d)" about:blank &
#    跑全量视口：
npm --prefix frontend run check:mobile:viewports
#    只跑某个视口：
node frontend/scripts/mobile-viewports.mjs --only 844x390

# 3) 桌面回归（不能因为移动端改造把桌面压成移动形态）
#    可用任意一个桌面浏览器回归脚本，按实际路径运行
node your-desktop-regression.mjs
```

```bash
# 4) 英文界面（中文测不出长文案溢出，必须单独跑）
npm --prefix frontend run check:mobile:locale

# 5) 弹窗审计（逐页点开页面内入口；只读，不点任何会改数据的按钮）
npm --prefix frontend run check:mobile:dialogs
node frontend/scripts/dialog-audit.mjs --only 844x390
```

`check:mobile:viewports` 退出码：`0` 全部达标、`1` 有不达标、`2` 环境未就绪。

## 5. 英文界面是独立的回归面

中文 2~4 个字能塞进一格的位置，英文常要 6~10 个词。第一轮 6 个视口全绿之后，
英文界面仍然立刻暴露出 3 个真实缺陷（中文界面测不出来）：

| 位置 | 缺陷 | 修法 |
|---|---|---|
| `/income` | 开关标签 `Credit/Settled` 高 32px | `App.vue` 加 `.el-switch { min-height: 40px }` |
| `/harvest`、`/reports` | `.bar-label` / `.grade-name` 固定 42/44px，`Premium` 需 54/56px，溢出容器 | 改 `min-width` + `max-width: 40%` + 内容自适应 |
| `/environment` 设备管理 | 抽屉关闭按钮 20×20 | `.el-drawer__close-btn` / `.el-dialog__headerbtn` 补到 44×44 |
| `/pesticides` | 英文界面残留 **4129 个汉字**（85 条农药正文全是中文） | 见第 7 节 |

跑英文回归：

```bash
npm --prefix frontend run check:mobile:locale            # 3 视口 × 26 页
node frontend/scripts/mobile-locale.mjs --locale en --only 320x568
```

`320×568` 是最危险的组合（极小屏 + 英文长词），优先看它。

## 6. 已知的四个「假证据」陷阱

1. **空数据假达标**。只测页面默认视图时，如果种子数据缺失，表格根本不渲染，
   `tables=0` 会被误读成「已经卡片化了」。2026-12-02 就因此在 `/purchase`
   漏掉了 6 个表格、344px 横向滚动。重跑前先确认演示库有数据。
2. **没开触摸模拟**。`Emulation.setDeviceMetricsOverride` 只改尺寸，不会让
   `any-pointer: coarse` 变成 true。必须额外调用
   `Emulation.setTouchEmulationEnabled`，否则横屏测出来的是「桌面小窗口」，
   11px 小字是预期行为而非缺陷。
3. **并行跑两个回归脚本**。它们都通过 CDP 操作**同一个** Chromium 标签页，
   一个在切视口、另一个正在测量，结果就是互相踩踏。实测并行时出现 26 处
   「不达标」，逐个单独重跑后全部通过——这种假失败比漏测更浪费时间，
   因为会去修根本不存在的布局问题。三个脚本现在各自持有
   `/tmp` 下（系统临时目录）的 `.mobile-cdp.lock` 独占锁，第二个进程会直接退出并说明原因；
   确实需要并行时用 `--port` 指向另一个 Chromium 实例。
4. **导航没落地就测量**。`Page.navigate` 发出后，旧页面仍然 `readyState=complete`，
   正文也可能恰好含目标词。只等这两个条件会把上一页的 DOM 当新页测 ——
   实测 `/audit` 报 `cards=10`，其实是 `/members` 的卡片。
   回归脚本的 `go()` 必须同时校验 `location.pathname` 已切到目标。

## 7. 文案的 i18n 映射层（后端中文为源）

后端返回的是中文业务数据（病害、农药、菜价品名），前端 i18n 只翻界面文案。
两者之间的桥是「稳定 ASCII slug + 前端映射表」，未命中时降级显示中文原文
（绝不出现裸 key 或空白）：

| 模块 | 映射文件 | key 方案 | 条数 |
|---|---|---|---|
| 病虫害详情 | `i18n/locales/{zh,en}/pestdetail.js` | 手工 ASCII slug（`greyMould`） | 50 |
| 农药百科 | `i18n/locales/en/pesticideT{1,2,3}.js` + `pesticideSlug.js` | slug 取 `en` 字段（`pyrimethanil`） | 85 |
| 菜价品名 | `i18n/locales/{zh,en}/priceItem.js` | 中文名 → 英文品名 | 31 |

农药的 5 个长字段（moa / brands / background / usage / rotate）分 3 个分片文件，
每片约 28 条，避免单文件过长。`pesticideDetail.js` 提供 `detailOf(p, locale)`
与 `toxOf(text, locale)` 两个出口；毒性有 **9 种**实际变体（含「低毒（对鱼/蜂高毒）」
这类括注），原先只翻前缀会让英文界面丢掉括号里的安全信息。

## 8. 当前覆盖范围

- 17 个视图接入 `MobileCard`，共 33 处 `m-card-list` 卡片分支
- 页面内弹窗（设备管理 / 收款 / 版本历史 / 批量录入观测 / 采购入库 / 领用明细 /
  采购史 / 病虫害知识卡片 / 开销表单）全部实测 0 表格、0 横向滚动
- `frontend/scripts/check-mobile.mjs` 守源码写法，CI 已接入
- `frontend/scripts/mobile-viewports.mjs` 守真实布局，需人工/发布前执行
- `frontend/scripts/mobile-locale.mjs` 守英文长文案，需人工/发布前执行
- `frontend/scripts/dialog-audit.mjs` 逐个点开页面内弹窗做审计
- `frontend/src/utils/__tests__/responsive.test.js` 守 `isMobile` 的判定与响应性
- `frontend/src/i18n/__tests__/pesticideDetail.test.js` 守 85 条农药英译的完整性

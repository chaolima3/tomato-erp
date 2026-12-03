<h1 align="center">🍅 番茄拱棚种植管理系统</h1>

<p align="center">
  面向 <b>1 亩塑料拱棚番茄</b> 的单体 ERP：一茬一账，把农事、环境、植保、水肥、采收、库存、试验、用工和钱，全部记在同一个库里。
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-WAL-003B57?logo=sqlite&logoColor=white">
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-42B883?logo=vue.js&logoColor=white">
  <img alt="Vite" src="https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green">
</p>

<p align="center">
  <a href="#-快速开始"><b>快速开始</b></a> ·
  <a href="#-界面预览"><b>界面预览</b></a> ·
  <a href="#-功能地图"><b>功能地图</b></a> ·
  <a href="docs/device-ingest.md"><b>传感器接入</b></a> ·
  <a href="#九api-概览"><b>API</b></a>
</p>

![种植概览](docs/screenshots/dashboard.webp)

> **克隆即用，自带演示数据**：首次启动会自动装载内置演示库，浏览器打开就能看到下面这些真实可点的页面。

---

## ✨ 亮点

- **一茬一账**：每茬的收支、农事、环境、植保、采收、库存、试验全部按茬期归集；账面 / 完全成本 / 现金三种盈亏口径随行给出。
- **不只是记账**：积温生长预测（GDD）、50 种病虫害按棚内温湿度预警、85 种农药百科与换算器、73 种肥料原料 + 32 套权威配方的自制肥求解器、TOMGRO / TOMSIM 双模型实验室、孟德尔遗传的育种推演 —— 农艺知识直接嵌在账本里。
- **单文件数据库**：SQLite + WAL，无 ORM、无中间件，备份就是拷一个目录；一台小服务器 / 一台旧电脑就能跑。
- **移动优先**：28 个页面全部有移动端布局，成员用手机就能记农事、拍病虫照片。
- **认真做过安全**：Cookie 会话 + CSRF 双提交、角色与农场隔离、路径穿越收口、原子库存扣减、站点级审计，并有 104 个后端用例 + 89 个前端用例守护。

---

## 🚀 快速开始

```bash
git clone https://github.com/chaolima3/tomato-erp.git && cd tomato-erp
./start.sh          # Linux / macOS：装依赖 → 建前端 → 127.0.0.1:8000
       # 或
start.bat           # Windows：同上
```

打开 <http://127.0.0.1:8000>，用演示账号登录：

| 角色 | 用户名 | 密码 |
|---|---|---|
| 站点管理员（owner） | `demo` | `demo1234` |
| 农场成员（editor） | `demo_worker` | `demo1234` |

> 演示库只写本地 `backend/data/`，不影响仓库里的模板。正式使用请删掉
> `backend/data/tomato.db` 后重启，再用 `create_admin.py` 建真实管理员。

**Docker 部署**（推荐生产）：

```bash
cp .env.example .env        # TOMATO_JWT_SECRET 必填：openssl rand -hex 32
docker compose up -d --build
```

> 默认只绑 `127.0.0.1`；局域网访问需 `--lan`。Docker 以 uid 10001 运行，
> 首次部署记得 `sudo chown -R 10001:10001 ./data`。完整部署（Caddy 自动 HTTPS /
> systemd / 备份）见 [`deploy/DEPLOY.md`](deploy/DEPLOY.md)。

---

## 🖼️ 界面预览

| 种植概览 | 开销记录 |
|---|---|
| ![](docs/screenshots/dashboard.webp) | ![](docs/screenshots/expenses.webp) |

| 棚内环境 | 病虫害预警 |
|---|---|
| ![](docs/screenshots/environment.webp) | ![](docs/screenshots/pests.webp) |

| 自制肥配方 | 育种工作台 |
|---|---|
| ![](docs/screenshots/fertilizer.webp) | ![](docs/screenshots/breeding.webp) |

| 统计报表 | 农药换算 |
|---|---|
| ![](docs/screenshots/reports.webp) | ![](docs/screenshots/spraycalc.webp) |

---

## 🧱 技术栈

| 层 | 选型 |
|---|---|
| 后端 | **FastAPI** + **SQLite（WAL）**，纯 Python，无 ORM、无重量级依赖 |
| 前端 | **Vue 3** + **Vite 7** + **Element Plus** + **Pinia**，后端直接托管 `frontend/dist` |
| 部署 | Docker 多阶段构建（推荐）或裸机 Caddy + systemd |
| 规模 | **28 个页面 / 43 张表 / 27 个通用 CRUD 资源**，`PRAGMA user_version = 4` |

---

## 📋 功能地图

> 完整细粒度说明见下方 [「二、功能地图」](#二功能地图)；这里先给你一张速览。

| 生产 | 经营 |
|---|---|
| 种植概览 · 我的今天 · 这一茬 · 农事任务 | 记账（开销/收入/赊账/回款） |
| 人员排班 · 棚内环境 · 交接日报 | 库存（采购/领用/移动加权均价） |
| 病虫害预警 + 巡查 + 用药 + 安全间隔 | 购买清单 · 统计报表 · 产销预测 |
| 农药百科 · 农药换算 · 水肥管理 · 自制肥配方 | 菜价行情 · 数据导出/备份 · 操作审计 |
| 育种工作台 · 模型实验室 · 田间试验 · 地块/畦 | |

---

## 🔌 传感器接入

任何能联网、能发 HTTP POST 的开发板都能接入：一条带 `X-Device-Token` 请求头的
`POST /api/device/ingest` 即可，另可选 MQTT。五种板卡的可复制示例、字段表、
错误码见 [`docs/device-ingest.md`](docs/device-ingest.md)。

---

## 🧪 测试与检查

```bash
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q          # 104 个后端用例（隔离临时库，不碰生产库）
npm --prefix frontend run test             # 89 个前端用例
npm run lint && npm run build              # ruff + eslint + vite build
```

CI（`.github/workflows/ci.yml`）在每次 push / PR 自动跑后端 ruff+pytest 与前端 lint+build。

---

## 📄 License

本项目采用 [MIT License](LICENSE)。

---

<h2 id="-详细文档">📚 详细文档</h2>

以下为原项目技术文档，按主题分节。

## 一、角色与权限

```
users.role        admin（站点管理员，唯一） | worker（成员）
farm_members.role owner（农场主） | editor（可记录） | viewer（只读）
```

| | 管理员 / 农场主 | 编辑（editor） | 只读（viewer） |
|---|---|---|---|
| 可见页面 | 全部 | 日常记录类页面 | 同编辑，全部只读 |
| 财务 / 报表 / 预测 / 采购 / 地块 / 试验 / 审计 / 成员管理 | ✅ | ❌ 403 | ❌ 403 |
| 日常记录（农事/环境/病虫/水肥/采收/领用/交接） | ✅ | ✅ | ❌ |
| 删除日常记录 | 全部 | 仅自己录入的 | ❌ |
| 任务 | 全部 | 只能改自己/未指派任务的状态，不能改标题/日期/负责人，只能删自己建的 | 只读 |

- **站点管理员唯一**：库中没有 admin 时启动会把最早注册的用户提升为 admin；有 admin 后只能由 admin 创建成员账号。
- **admin 在任何农场都按 owner 处理**，即使成员表里被设成 editor；但 farm_id 必须真实存在——格式或存在性不对一律 404（farm_id 会参与文件路径拼接，全链路不可穿越）。
- **已结束（closed）茬期只读**：不能新增记录，但历史积压的任务仍可完成/跳过。
- **密码与令牌**：改密码/重置密码递增 `token_version`，旧 access/refresh/media token 立即失效；密码超过 72 字节按 UTF-8 安全截断。
- **登录限速**：同 IP + 用户名，10 分钟 5 次失败后 429（进程内，故固定单 worker）。

---

## 二、功能地图

### 生产
- **种植概览**：本茬支出/收入/盈亏、本月收支、成本构成、6 个月趋势、气象预警、今日农事、产销预测、库存预警、安全间隔提醒
- **我的今天**：今日待办、未记录项提醒、我今天的记录；成员登录后的默认首页
- **这一茬**：茬期切换、品种管理、茬期结算、农事记录、积温生长预测
- **农事任务**：16 项标准计划模板（可增删改/复制/恢复默认）、`plan_key` 幂等生成、负责人与穗次、批量完成/改期/跳过、完成时同步写农事记录与领用；**完成人/完成时间/跳过人与时间只由服务端写入**（跳过需填原因），派工/排班只允许本农场可写成员，同日同人班次重叠拦截
- **人员排班**：月历排班、班次与上下班时间（HH:MM 强校验）、点人名看当天任务与交接
- **棚内环境**：每天早/中/晚温湿度，同农场+茬+日期+时段唯一；优先供积温和病虫预警
- **病虫害**：**50 种**（12 类）按未来 7 天棚内温湿度评估（高湿病害用当日**最高**湿度 `hmax` 与叶面湿润判据，日均湿度只作展示）；**点风险卡片弹出详细资料**（背景影响/危害症状/病原/发生条件/传播途径 + **特效药与机理说明**，数据源含 NC State/UC IPM/CABI/FRAC-IRAC 手册口径）；巡查（含照片）→ 用药 → 自动算安全间隔期；作废标记；采收前拦截
- **农药换算**：独立工具页，标签四种标注互通——稀释倍数 ↔ 商品量/亩 ↔ 有效成分 g/亩（÷含量%）↔ 药液 ppm（ppm≈10000×含量%÷倍数）；按每桶水量（15/16/20/30/200L 快选）与每亩用水折算**每桶取药量**、每亩桶数、反推倍数、全田总量；纯前端计算，所有角色可用
- **农药百科**：**85 种**市售常见农药按防治对象分 8 类（真菌/卵菌/细菌/病毒/杀虫/杀螨/线虫软体/植物生长调节剂），卡片点击弹出**详细档案**（英文通用名/常见商品剂型/毒性/**FRAC-IRAC 作用机理**/来历背景/主治对象/使用要点/抗性与轮换提示）；**三处联动**——病虫害详情弹窗的特效药名一键跳百科、百科「去换算」带含量预填跳换算器、主治对象关联病虫害预警页
- **模型实验室**：**TOMGRO**（Jones et al. 1991/1999 简化五状态版，dN/dt=Nm·f(T)）与 **TOMSIM**（Heuvelink 1995/1999，Pgc−Rm→×0.71→库强分配）双模型 Playground——40 个参数（逐条标注文献出处）自由调节，SVG 逐日曲线（图例点选），含穗/果队列与积温成熟；**理想恒定气候潜力口径**（明确标注改编项与局限），独立科学探索工具，不与农场台账联动
- **育种工作台**：**16 个定性性状（17 个位点）+ 11 个定量性状**的种质材料库（按 AA/Aa/aa 逐位点录基因型，支持 MAS CSV 批量导入），杂交推演支持 **F1~F6 自交**与 **BC1~BC3 回交**（指定轮回亲本），给出逐性状分离比、**目标组合概率**、**四种株数口径**（目标表型 95% / 稳定系 1 株 95% / 留 k 株 / 折算田间播种量）、数量性状中亲值与互补性评分，以及按代际生成的培育路线。**概率口径分开给**：定性目标按孟德尔逐位点推演（支持相型 + 重组率连锁校正）；数量性状**不猜后代分布**，必须由用户填「F2 达标比例」。已保存组合带快照指纹，亲本改动后标「需重算」并可一键重算；选择记录按「世代-家系-单株」三级留档，稳定系可一键推进到品比试验
- **水肥管理**：浇水/施肥/基肥/追肥/水肥一体/叶面肥、EC/pH（0~14）、水量单位、土壤墒情、稀释计算器、本茬 N/P₂O₅/K₂O 汇总
- **自制肥配方**：**73 种**原料（**点开带原料档案**：CAS 号、来历背景、适合的使用场景）+ **32 套**权威配方（山崎/园试/Hoagland/UF-IFAS/Yara）、**文献目标与配方实际分离（gap 一目了然）**、土培/水培编辑器、A/B 桶分配、EC 估算、kg/亩换算、贪心反算、版本快照与**带门禁的审批**（养分容差、**目标>0 但实际=0 的缺养分/空配方**、土培上限、铵态氮、沉淀警告不达标不能发布）
- **采收记录**：按品种/等级记录，现结/赊账/未售三种结算；现结与赊账自动生成收入；安全间隔未到拦截（农场主可强制提交并留痕）
- **交接 / 日报**：自动汇总当日任务/环境/采收/农事/用药，交接事项可关联任务
- **地块 / 畦**：棚内分区、面积/行数/株数、当前品种、轮作记录
- **田间试验**：完全随机/随机区组/对比；处理组与小区、区组内 Fisher-Yates（seed 落库可复现）、**17 个指标**观测（单位换算+范围校验）、Welch t 检验、均值/标准差/CV、亩产/亩成本/亩收益、CSV、软删除回收站

### 经营
- **记账**：开销（10 类科目 / 现金·非现金·赊购 / 票据照片）、收入（等级/客户/渠道/分次回款/应收账龄）
- **库存**：采购入库（供应商/批次/保质期/价格历史）、领用扣减（消耗成本按**移动加权均价**由服务端计算）、大小单位换算、N/P₂O₅/K₂O、低库存与临期提醒
- **购买清单**：多套模板、按缺口生成清单、一键入库（可记应付）、自动生成采购开销
- **统计报表**：科目占比、按月收支、各茬对比、采收等级、品种产出、亩均分析、CSV
- **产销预测**：历史单产或目标单产、8 周产量/销售额曲线、历史均价、当日菜价参考
- **菜价行情**：北京发改委每日菜价（31 品类）、当日涨跌概览、30 天走势；内存 + SQLite 双层缓存，失败回退旧数据并标 stale
- **数据导出/备份**：全部业务 CSV（ZIP）、数据库+照片完整备份（仅站点管理员）、清空数据需输入农场名确认
- **操作审计**：只记录已通过农场校验的写操作（含 403 越权尝试），密码类字段脱敏，**不自动清理**

### 关键业务口径
- **三种盈亏**：账面 = 收入 − 总开销；完全成本 = 收入 − (总开销 − 剩余价值)；**现金口径 = 实收 − 已付现支出**（赊账未收回不计入，接口另返回 `income_received` / `receivable_outstanding`，并附 `bridge` 利润桥接行，茬期详情页可直接看到三口径如何互推）
- **消耗制口径（钱）**：**采购 = 存货资产，领用 = 消耗成本**。采购自动开销仍进账面/现金口径，但 `source='purchase'` 的开销从消耗制成本中剔除；`cost_consumption = 非采购开销 + 领用消耗`（领用金额由服务端按库存**移动加权均价**计算，`avg_cost` 入库时加权更新、`price` 只表示最后进价）；`remain_value` **超过本茬总开销直接 400**，结束茬期时未填写则按库存估值预填（封顶在总开销内）
- **亩均口径**：亩产/亩成本/亩利润优先按本茬 `planted_area`（实际种植面积，茬期设置里填）折算，未填回退农场面积，接口返回 `area_basis` 标明来源
- **预测透明**：`/yield/forecast` 返回 `samples/sample_count/confidence/price_basis`，无历史样本时明确标注「参考值，非本棚预测」，均价口径（历史成交/当日市场价/参考价）随行标注
- **自制肥目标分离与审批门禁**：内置预设的 `targets` 取**文献原值**（`lit_targets`，UF/IFAS 原文按元素计已折算并标注），配方实际与文献的差距以 `lit_gap_pct` 随配方返回；**approve 强制校验**——养分实际浓度须落在容差区间、土培 >4 kg/亩/次 拒绝、铵态氮 >20% 拒绝、沉淀/高氯/高钠/EC 偏高/基施进滴灌等警告命中即拒绝；批准锁定 `approved_version`，编辑回 draft 自动清空
- **自动记账**：采购入库、用药记录自动进账；领用只扣库存不重复计成本；采收按结算方式生成/删除关联收入；分次回款自动重算 `received_amount` 与 `paid`
- **安全间隔期**：`safe_until` **只由服务端**按用药日期 + 间隔（0~365 天）重算，客户端传值被忽略；采收日 ∈ [用药日, safe_until) 即拦截（**safe_until 当天即可采收**，前端显示与拦截同口径）
- **GDD 积温**：基温 10℃、上限 30℃；起算日优先 `sowing_date`，缺失回退定植日并返回 `start_source='plant'`；7 阶段；**棚内日均温取当日 ≥2 个时段实测的 (最高+最低)/2，单时段记录只展示不计入积温**（防止正午单点虚高 10℃·d/日）；校准需 ≥2 条记录、取系数中位数并钳制 0.80~1.25；未来 16 天预报计入 `forecast_gdd` 并**参与阶段推演**——未达阶段给出预计日期（`predicted`），已达成阶段以实测记录为准
- **配方计量口径**：**P、K、Ca、Mg 一律按氧化物 P₂O₅ / K₂O / CaO / MgO 计**，N、S 及微量元素按元素计；文献原文为元素值时，文案标注「原文按元素计」

---

## 三、数据校验与安全边界

写入路径统一「**先校验、再业务**」：所有标量按 SQLite 声明类型收口，业务逻辑里不再出现裸 `int()` / `float()` / 字符串拼接。

| 层 | 规则 |
|---|---|
| 类型 | 按表结构校验：`TEXT` 只收字符串、`INTEGER` 只收整数/布尔、`REAL` 只收有限数字；list/dict 一律 400 |
| 数值 | 必须有限（拒绝 `Infinity` / `NaN`）且 `|v| ≤ 1e9`；多数业务数值非负 |
| 日期 | 统一 `YYYY-MM-DD`；环境/农事/采收/巡查/用药/水肥**不允许未来日期**（计划类字段不受限） |
| 枚举 | 科目、等级、时段、任务类型、任务状态、**茬期状态**、试验状态白名单 |
| 引用 | `variety_id` / `inventory_id` / 地块 `plot_id` / 排班 `user_id` / 交接 `task_ids` 写入前校验归属当前农场 |
| 业务 | 浇水必须有水量；pH 0~14；排班时间 `HH:MM` 且下班晚于上班；电话只允许数字/空格/括号/加减号；整数列拒绝 1.5 |
| 文本/列表 | 单字段 ≤ 50 万字符，列表 ≤ 500 项 |
| 请求体 | JSON ≤ 1MB，媒体 ≤ 100MB；chunked 无 `Content-Length` 直接 411 |
| 媒体 | 按**文件头**嗅探 JPEG/PNG/GIF/BMP/WebP/MP4/WebM/MOV，内容与 `type` 不符即 400；文件名服务端生成；访问仅接受 12 小时 media token（access token 不进 URL），`farm_id` 按 uuid 格式收口 |
| 农场设置 | 面积 > 0、经纬度与棚温差在合理区间，`Infinity` 直接 422（不会污染 `/auth/me` 与登录） |
| 菜价 | 品类 code 仅允许 `[A-Za-z0-9_-]{1,32}`（会拼进上游 URL），且必须在品类菜单白名单内（菜单暂不可用时回退缓存上限兜底） |

其它加固：

- JWT HS256；access 30 分钟 / refresh 7 天 / media 12 小时；`token_version` 吊销
- **access / refresh 令牌走 HttpOnly + SameSite=Strict Cookie**（2026-11-29）：不再放在
  localStorage，也不再出现在登录响应体里——XSS 能读 localStorage 也能读响应体，
  令牌放在 JS 够得着的地方就等于没做 HttpOnly。media token 仍需拼进 `<img src>`，
  留在 JS 侧，但它只授权读取图片视频、12 小时过期
- **CSRF 双提交令牌**：Cookie 鉴权的写操作必须带 `X-CSRF-Token`（值取自非 HttpOnly 的
  `tomato_csrf` Cookie），跨站脚本读不到别的源的 Cookie，伪造不出这个头；
  `Authorization: Bearer` 鉴权（设备/脚本/API 客户端）不校验 CSRF——跨站无法设置自定义头
- 弱 `TOMATO_JWT_SECRET`（<32 位或占位值）**拒绝启动**；未配置时自动生成 `data/secret.key`
- **密钥与数据库文件权限 0600**（2026-11-29）：以前只对*新建*的 `secret.key` 生效，
  存量文件一直是 0644，同机账号可直接读走 JWT 签名密钥伪造任意用户令牌
- 响应安全头：CSP、`X-Frame-Options: DENY`、`nosniff`、`Referrer-Policy: no-referrer`
- `FORWARDED_ALLOW_IPS` 只信任反代来源，防止伪造 IP 绕过限流
- farm_id 全链路按 uuid 格式 + 农场存在性双重校验：清空 / 删农场 / 媒体等文件系统汇聚点不可穿越（admin 也不例外）
- 库存扣减为**原子条件 UPDATE**；回款 / 领用 / 首账号注册在写锁事务内完成 check-then-act——并发不丢更新、不超付、不产生第二个 admin
- **站点级审计**（2026-11-29）：管理员建号 / 重置成员密码 / 删除账号这类不归属农场的
  敏感操作以前**一条痕迹都不留**（审计中间件依赖 farm_id，而管理端点不走农场上下文）。
  现在记为 `scope='site'`，在「操作日志 → 站点级操作」里可查；**失败的尝试同样留痕**
  （只记成功等于给反复试探的人擦掉痕迹）
- 审计作用域判定：中间件只写 `scope='farm'`（farm_id 已通过校验），站点级记录由管理端点
  自己显式写。CSRF 失败 / 未登录 / 农场校验失败这三种情况 farm_id 同样为空，
  若按「farm_id 为空 → 站点级」来判，农场内的越权请求会被错记成站点级操作
- 登录限速的失败计数器有条目上限（4096）+ 定期清扫，轮换用户名撑不大内存
- JWT 密钥文件按 0600 落盘；备份目录 700；systemd 服务带 `NoNewPrivileges` / `ProtectSystem=full` / `PrivateTmp`
- 菜价内存缓存 / 每 code 锁 / 节流时间戳封顶淘汰，随机 code 无法撑爆内存或放大上游请求
- 弱网防护：前端 401 刷新单飞（并发 401 共用一次刷新），网络失败不误清会话、不误判登出

---

## 四、目录结构

```
backend/
  app/
    main.py               入口：中间件、认证、农场/成员、茬期核算、导出/备份/清空、试验统计、SPA 托管
    config.py             路径、JWT 密钥、TTL、CORS、静态目录
    db.py                 建表/索引/迁移/列类型元数据/唯一管理员兜底（43 表）
    security.py           bcrypt + JWT 签发/校验
    deps.py               JWT → 农场上下文 → owner/editor/viewer 判定
    crud.py               元数据驱动的 27 资源 CRUD、类型/引用校验、联动记账、权限
    agro.py               GDD 积温（50 病虫害、7 阶段、稳健校准）
    pest_details.py       50 种病虫害详情（背景/症状/病原/条件/传播/特效药）
    pesticide_encyclopedia.py  85 种农药档案（FRAC-IRAC 机理、来历、用法、轮换；2026-11 第三轮校对）
    weather.py            Open-Meteo 7 天气象灾害预警
    forecast.py           产销预测
    price.py              北京发改委菜价（双层缓存 + 限流保护）
    fertilizer.py         自制肥：原料库/配方/求解/预览/版本/审批
    fertilizer_material_profiles.py  73 种原料档案（CAS、来历、适用场景）
    crop_models.py        TOMGRO / TOMSIM / AquaCrop 模型实验室
    breeding.py           育种工作台：种质材料、杂交推演、培育路线
    breeding_traits.py    16 个定性性状位点 + 11 个定量性状定义
    experiment_metrics.py 17 个试验指标字典与单位换算
    tasks.py              16 项标准种植计划模板与幂等生成
    media.py              上传/访问/删除（文件头校验 + token + 农场校验）
    device.py             传感器接入：设备令牌、读数入库、自动补环境（人工优先；并发上报自动合并，读数不丢）
    device_mqtt.py        可选 MQTT 订阅（需 paho-mqtt + TOMATO_MQTT_BROKER）
    audit.py              审计写入与查询（农场级 + 站点级两种作用域）
    logging_setup.py      滚动文件日志
  data/                   tomato.db + secret.key + uploads/（gitignored）
  tests/                  pytest 用例：认证/CSRF、授权矩阵、安全边界（52 个）
  create_admin.py         本地创建管理员
  secure_admin.py         接管管理员 / 禁用 demo / 清理测试账号 / 审计脱敏
  cleanup_demo.py         清理测试农场与账号（默认 dry-run）
  seed_demo.py            空农场播种演示数据（需显式农场 ID）
frontend/
  src/views/              28 个页面
  src/layouts/MainLayout.vue
  src/stores/             auth / batch / ui
  src/api/                axios 客户端（刷新单飞 + CSRF 头）与媒体上传
  src/utils/              charts / constants / escape / fmt / image / media / responsive / temp
  eslint.config.js        ESLint 10 flat config（vue3-essential）
  scripts/                fix-bin-permissions（postinstall 修复 .bin 权限）
                          check-components（核查 element-plus 按需引入没漏组件）
                          check-bundle（逐个 chunk 导入自检）
                          css-stub-loader（Node 侧短路 .css 导入）
  dist/                   构建产物（gitignored，但运行时需要）
deploy/                   Caddyfile / Caddyfile.docker / tomato.service / backup.sh
                          / archive_audit_logs.sh / DEPLOY.md
docs/                     设备接入与移动端基线文档
demo/                     演示库模板（tomato.db，仅合成数据）；首次启动自动装载
Dockerfile                多阶段：node:20 构建 → python:3.12-slim 运行
docker-compose.yml        应用 + ./data 卷，127.0.0.1:8000
docker-compose.caddy.yml  Caddy 自动 HTTPS（覆盖端口发布）
start.bat / start.sh      一键启动（默认 127.0.0.1，--lan 才暴露局域网）
pyproject.toml            ruff + pytest 配置
package.json              仓库级脚本入口：lint / lint:frontend / lint:backend / build
.github/workflows/ci.yml  CI：前端 lint+构建 / 后端 ruff+pytest
.editorconfig             编码、换行、缩进基线
```

> 目录已做精简：一次性验证脚本、界面走查截图与手工冒烟脚本已删除。

---

## 五、快速开始

> 演示账号与一键启动见顶部 [🚀 快速开始](#-快速开始)。本节补充开发与部署细节。

```bash
start.bat                     # Windows：装依赖 / 构建前端 / 127.0.0.1:8000
start.bat --lan               # Windows：监听 0.0.0.0（先跑 add_firewall_rule.bat）
chmod +x start.sh && ./start.sh    # Linux / macOS；--rebuild 强制重建前端；--lan 同上
```

> 默认只绑 `127.0.0.1`；局域网访问需显式 `--lan`，防火墙规则只对「专用网络 + 本网段」放行。

### 开发模式
```bash
cd backend && pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

cd frontend && npm install && npm run dev    # :5173，/api 代理到 :8000
```

### Docker（推荐）
```bash
cp .env.example .env        # TOMATO_JWT_SECRET 必填（openssl rand -hex 32）；用 Caddy 时再填 DOMAIN
docker compose up -d --build
docker compose exec -it tomato python create_admin.py admin
docker compose -f docker-compose.yml -f docker-compose.caddy.yml up -d   # + HTTPS
```
> 容器以 uid 10001 运行，首次部署需 `sudo chown -R 10001:10001 ./data`。
> 裸机 Caddy + systemd 步骤见 `deploy/DEPLOY.md`。

### 首次初始化
1. 生产环境：删掉演示库（`backend/data/tomato.db`），再 `python create_admin.py admin`
   （交互输入密码，默认不开放注册）
2. 本地体验：直接用 `demo / demo1234` 登录内置演示数据；也可 `TOMATO_BOOTSTRAP_OPEN=1`
   注册首个账号，自动成为管理员
3. 登录后：「＋创建农场」→「⚙️ 设置」完善面积与定位 →「成员账号」页建成员

---

## 六、代码规范与检查

版本控制与检查工具都已就位，**任何提交前都应先跑一遍**。

```bash
npm run lint            # 一次跑前端 + 后端
npm run lint:backend    # ruff check backend
npm run lint:frontend   # eslint src（在 frontend/ 下执行）
npm run build           # vite build
```

| 工具 | 配置文件 | 覆盖范围 | 规则口径 |
|---|---|---|---|
| **ruff** | `pyproject.toml` | `backend/` 全部 `.py` | 只开确定性规则：`F`（未定义/未使用）、`E4/E7/E9`（导入位置、语句错误、语法）、`W6`、`I`（导入排序）。`E501` 行宽暂关 |
| **ESLint 10** | `frontend/eslint.config.js` | `frontend/src/` | `js.configs.recommended` + `eslint-plugin-vue` 的 `flat/essential` |
| **EditorConfig** | `.editorconfig` | 全仓 | UTF-8 / LF / 2 空格（Python 4 空格）/ 去行尾空格 |
| **Git 换行** | `.gitattributes` | 全仓 | `* text=auto eol=lf`；`*.bat`、`*.cmd`、`*.ps1` 保持 CRLF |

### 刻意没开的规则（存量问题，可分批上收）

| 规则 | 现有命中 | 说明 |
|---|---|---|
| `UP031` printf 格式化 | 225 | 全部改 f-string，适合单独一个 PR |
| `B904` except 内 raise 缺 `from` | 56 | 影响异常链可读性，不影响正确性 |
| `RUF005` 列表拼接 | 43 | `[*a, *b]` 更短，纯风格 |
| `UP009` UTF-8 声明冗余 | 33 | `--fix` 可自动改 |
| `SIM*` 可简化分支 | 11 | 部分规则会降低可读性 |

改这些规则前先把对应数量清零，避免 CI 一开就红、然后被 `--no-verify` 绕过。

### CI

`.github/workflows/ci.yml` 已就位（2026-11-29 审计新增），两个 job：

| Job | 内容 |
|---|---|
| `backend` | `ruff check backend` + `pytest backend/tests`（104 个用例） |
| `frontend` | `npm ci` + `eslint src` + `vite build` + `check:components` + `check:bundle` |

本地没有远端时它不会自动跑，但 `npm run lint && python -m pytest backend/tests`
可以完整复现 CI 的检查项。推到 GitHub 后每次 push/PR 自动执行。

---

## 七、测试

测试已从「需要真实服务 + 真实凭据的手工冒烟脚本」改成 **pytest 用例**：

```bash
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q
```

| 文件 | 覆盖 |
|---|---|
| `backend/tests/conftest.py` | 夹具：临时库（`TOMATO_DB_PATH` 指向临时文件，**绝不碰生产库**）、三个角色账号、CSRF 头构造 |
| `backend/tests/test_auth.py` | Cookie 登录、HttpOnly/SameSite 属性、CSRF 双提交、刷新、登出、改密吊销、Bearer 兼容 |
| `backend/tests/test_authz.py` | 角色读写边界、财务数据 403、字段级脱敏、农场隔离、成员管理 |
| `backend/tests/test_security.py` | 媒体路径穿越、伪造扩展名上传、请求体上限、安全响应头、站点级审计 |

前端另有两个构建期自检脚本（防「按需引入漏组件」这类静默故障）：

```bash
npm --prefix frontend run check:components   # 26 个 el-* 标签是否都解析到了
npm --prefix frontend run check:bundle        # 28 个视图 chunk 能否独立加载
```

一条命令跑完全部检查：

```bash
bash start.sh      # 首次会自动创建 backend/.venv 并安装依赖
npm run check      # lint(前端+后端) → build → 组件核查 → chunk 自检 → pytest
```

> 测试库是隔离的临时文件（`conftest.py` 把 `TOMATO_DB_PATH` 指到临时目录），
> 随便跑都不会碰你的 `backend/data/tomato.db`。

---

## 八、环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `TOMATO_JWT_SECRET` | 自动生成 `data/secret.key` | JWT 密钥；<32 位或占位值拒绝启动 |
| `TOMATO_BOOTSTRAP_OPEN` | `0` | 全新库允许匿名注册首个管理员（仅本地体验） |
| `TOMATO_DEBUG` | `0` | 开启 `/docs`、`/openapi.json` |
| `TOMATO_CORS_ORIGINS` | 空 | 同源部署留空（不注册 CORS）；分域部署时逗号分隔多来源 |
| `TOMATO_COOKIE_SECURE` | `auto` | Cookie 的 Secure 属性：`auto`（HTTPS 时自动开）/ `1` 强制开 / `0` 强制关。**裸机纯 HTTP 访问必须设 0**，否则浏览器不回传 Cookie，表现为「登录成功但立刻掉线」 |
| `TOMATO_STATIC_DIR` | `../frontend/dist` | 前端构建产物目录 |
| `TOMATO_DB_PATH` | `backend/data/tomato.db` | 数据库路径（测试用临时库时覆盖） |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1,::1`（镜像内 `172.30.0.0/24`） | 信任的反代 IP 段，决定限流/审计真实 IP |
| `TOMATO_PORT` | `8000` | `start.sh` 监听端口 |
| `DOMAIN` | 无 | Caddy 叠加部署时的域名 |
| `NODE_IMAGE` / `PYTHON_IMAGE` / `CADDY_IMAGE` | 见 `.env.example` | 基础镜像版本；生产建议锁到 digest |
| `TOMATO_MQTT_BROKER` | 空 | 传感器 MQTT broker 地址；留空则关闭 MQTT 接入（走 HTTP） |
| `TOMATO_MQTT_PORT` | `1883`（TLS 时 `8883`） | broker 端口 |
| `TOMATO_MQTT_USER` / `TOMATO_MQTT_PASS` | 空 | broker 认证（可选） |
| `TOMATO_MQTT_TLS` | `0` | 置 `1` 启用 TLS |
| `TOMATO_MQTT_TOPIC` | `tomato/+/env` | 订阅主题（`+` 为设备名占位） |
| `TOMATO_MQTT_TOKEN` | 空 | 全局兜底设备令牌（多设备共用会被识别成同一台；建议设备报文自带 `token`） |
| `TOMATO_MQTT_STRICT_TOPIC` | `0` | 置 `1` 时校验主题里的设备名与令牌是否匹配（老固件主题写死会影响，默认关） |
| `TOMATO_DEVICE_RETAIN_DAYS` | `90` | 传感器原始读数保留天数；聚合后的棚内环境记录不受影响 |
| `TZ` | 镜像/service 固定 `Asia/Shanghai` | 日期类统计依赖 |

---

## 九、API 概览

统一前缀 `/api`；除认证、农场管理与菜价外，业务接口都要求登录态与 `X-Farm-Id: <farm_id>`。

> **认证方式（2026-11-29 起）**：浏览器用 HttpOnly Cookie（前端不必也不能手动带
> `Authorization` 头）；设备/脚本/API 客户端仍可用 `Authorization: Bearer <access>`
> （从服务端用共享密钥自签，或在登录后从 Cookie 里取）。Cookie 鉴权的写操作必须
> 带 `X-CSRF-Token` 头。

**认证 / 农场**
`POST /auth/register|login|refresh|logout`、`GET /auth/me`、`PUT /auth/password`；
`GET|POST /farms`、`PUT|DELETE /farms/{id}`、`GET|POST /farms/{id}/members`、`PUT|DELETE /farms/{id}/members/{uid}`；
`GET /admin/accounts`、`PUT|DELETE /admin/accounts/{uid}`、`GET /admin/audit_logs`（站点级审计）。

**通用 CRUD（27 资源）**
`GET|POST /{name}`、`GET|PUT|DELETE /{name}/{id}`：
expenses、incomes、logs、inventory、contacts、batches、varieties、usages、purchase_templates、
experiments、experiment_treatments、experiment_plots、experiment_obs、stage_records、tasks、
environment、pest_scouting、pest_treatments、harvests、income_payments、fertigations、plots、
plot_rotations、task_templates、inventory_purchases、handovers、schedules。
列表支持 `?batch=`、`?limit=&offset=`（上限 5000）、`include_deleted=1`（仅 experiments）。

**专用接口**
- `GET /batches/summary`（三种盈亏 + 实收/未收）、`GET /health`
- `GET /gdd?batch=&variety=`、`GET /pests/names`、`GET /pests?batch=`、`GET /weather/alerts`
- `GET /yield/forecast?batch=&variety=`、`POST /tasks/generate`
- `GET /price/overview`、`GET /price/menu`、`GET /price/{code}`
- `GET /media`、`POST /media/upload`、`DELETE /media/{id}`、`GET /media/{farm}/{file}?t=<token>`
- 传感器：`POST /device/ingest`（设备令牌，非用户 JWT）、`GET|POST /devices`、
  `PUT|DELETE /devices/{id}`、`POST /devices/{id}/rotate`、`GET /device_readings?hours=24`
- `GET /audit_logs?limit=`（owner）
- `GET /experiment_metrics`、`GET /experiments/{id}/summary`、`POST /experiments/{id}/randomize`、`POST /experiments/{id}/restore`
- 自制肥：`GET /fertilizer_stages`、`GET /fertilizer_presets`、`GET|POST /fertilizer_materials`、
  `PUT|DELETE /fertilizer_materials/{id}`、`POST /fertilizer_preview`、`POST /fertilizer_solve`、
  `GET|POST /fertilizer_recipes`、`GET|PUT|DELETE /fertilizer_recipes/{id}`、
  `GET /fertilizer_recipes/{id}/versions`、`POST /fertilizer_recipes/{id}/approve|unapprove`
- 育种：`GET /breeding/traits`（性状库）、`GET|POST /breeding/lines`、
  `PUT|DELETE /breeding/lines/{id}`、`POST /breeding/lines/import`（MAS CSV 批量录入）、
  `POST /breeding/predict`（传 `p1_id`/`p2_id` 或内联 `p1`/`p2`）、
  `GET|POST /breeding/crosses`、`PUT|DELETE /breeding/crosses/{id}`、
  `POST /breeding/crosses/{id}/rerun`（按当前亲本重算）、
  `POST /breeding/crosses/{id}/to-experiment`（转品比试验）、
  `GET|POST /breeding/selections`、`PUT|DELETE /breeding/selections/{id}`、
  `GET /breeding/pedigree/{line_id}`、`GET|POST /breeding/goals`、`DELETE /breeding/goals/{id}`

- `GET /pesticides`（农药百科）、`GET /model_playground/meta`、`POST /model_playground/run`
- `GET /export/all`（CSV ZIP）、`GET /backup`（DB + uploads，仅站点管理员）、`POST /clear`
- SPA 兜底：未匹配的非 `/api` 路径回退 `index.html`；未匹配的 `/api` 返回 404 JSON

---

## 十、数据库与迁移

- SQLite（WAL），41 张表，全部按 `farm_id` 隔离；无 ORM/Alembic。
- `db.init_db()` 每次启动执行 `CREATE TABLE IF NOT EXISTS` + `_add_cols()` 幂等补列；
  **一次性数据修复只在 `PRAGMA user_version` 落后时执行**，当前 `user_version = 4`。
- v1：环境/小区/观测去重 + 唯一索引，合并同名农资。
- v2：清理历史 `Infinity`、内置配方 id 加农场前缀、配方版本去重 + 唯一索引。
- v3：修复历史上会 500 或让业务判断失真的脏值 —— `farms.area` 非正值/Infinity → 1、
  采购模板 `qty` 文本/Infinity → REAL、空品种收入 → 「未指定」、试验状态 `ongoing` → 「进行中」、
  非法茬期状态 → `closed`。
- 软删除：`experiments.deleted_at`、`fertilizer_materials.deleted_at`。
- 升级前建议整目录备份 `backend/data/`（库 + `secret.key` + `uploads/`）。

---

## 十一、传感器接入（任何能联网的开发板）

上报协议与板卡无关：就是一条带 `X-Device-Token` 请求头的 HTTP POST。ESP32 只是其中一个
实现；ESP8266 / Arduino / 树莓派 / 任何有 shell 的 Linux / OpenWrt 都能用同一套协议接入。
**五种板卡的可复制示例、完整字段表、错误码、MQTT ACL 提醒**见
[`docs/device-ingest.md`](docs/device-ingest.md)。

本项目不自带固件；任何能联网、能发 HTTP POST 的开发板都可以接入。这里有可直接跑的
MicroPython / C / Node.js 示例，上传到板子即可。

### 数据怎么走

```
SHT31/BH1750 → ESP32-S3 ──MQTT──→ broker（Mosquitto）──→ 后端订阅 ─┐
                        └─HTTP POST /api/device/ingest ─────────────┴→ device_readings
                                                                      └→ environment（早/中/晚，人工优先）
```

- **两条通道共用一套入库逻辑**：MQTT 由 `TOMATO_MQTT_BROKER` 开启（标准镜像已含 `paho-mqtt`），
  没配 broker 时设备直接 HTTP 上报。
- **设备不用用户账号**：每台设备一个随机令牌，库里只存 sha256；`棚内环境 → 设备管理` 里创建/轮换，
  明文只显示一次。
- **设备类型**：建设备时可选 `env` / `esp32` / `esp8266` / `raspberrypi` / `arduino` / `other`
  （存 `devices.kind`，仅用于展示，默认 `env`）。
- **可选设备归属校验**：报文带 `device_key`（或 MQTT 主题名，需开 `TOMATO_MQTT_STRICT_TOPIC=1`）时，
  服务端核对该标识与令牌绑定的设备是否一致，不符直接拒绝；不带则保持「只认令牌」的旧行为。
- **原始读数与人工记录分开**：`device_readings` 存完整时序（默认 24 小时曲线），
  `environment` 仍按早/中/晚三格聚合。
- **人工优先**：某个时段你手动录过温湿度，传感器就不会覆盖它；只有在没有人工记录时才自动补。
- **时间以服务端为准**：ESP32 断网后时钟会漂，设备上报的 `ts` 只写进 `extra` 供排查。

### 设备上报格式

```http
POST /api/device/ingest
X-Device-Token: <设备令牌>
Content-Type: application/json

{"temp": 24.8, "humidity": 63.5, "lux": 12000, "rssi": -63}
```

- 至少要有 `temp/humidity/lux/soil_moisture` 之一；都没有则视为**心跳**，只更新在线状态。
- 合理范围：温度 −40~80℃、湿度 0~100%、光照 0~200000 lx、电量 0~100%；越界直接 400。
- 令牌**只走 `X-Device-Token` 头**（不接受 `?token=` 或 body 字段，避免进 URL/日志）。
- `extra` 仅用于排查信息，上限 2048 字节。
- 原始读数保留 **90 天**（`TOMATO_DEVICE_RETAIN_DAYS` 可调），启动时与每 200 条自动清理。
- MQTT 报文同结构，另可带 `"token"`（多设备时**必须**带自己的令牌）与可选 `"device_key"`。

### 10 秒验证通路

```bash
./scripts/test-device-ingest.sh http://<服务器IP>:8000 <DEVICE_TOKEN>
```

打印 HTTP 状态与响应体并给出结论（200 成功 / 401 令牌错 / 403 归属不符 / 400 字段问题），
退出码 0 表示通路正常。

### 上手步骤

1. `棚内环境 → 设备管理 → 添加设备`，复制令牌。
2. 按 [`docs/device-ingest.md`](docs/device-ingest.md) 里的示例改板子的 WiFi、服务器地址与设备令牌；
   有 broker 再把 `USE_MQTT` 打开并填 `MQTT_HOST`。
3. 先 run 一次看日志，确认能打印出上报内容。
4. 确认无误后设为开机自启（各板卡写法见该文档）。

> 板子需要能访问到这台机器：先确认同一 WiFi/网段，Windows 上防火墙要放行端口。
> 详见 [`docs/device-ingest.md`](docs/device-ingest.md)。

---

## 十二、已知限制

1. **单进程假设**：登录限速、菜价/GDD/病虫害缓存均为进程内字典；systemd 与 Docker 均按 1 worker 运行。
2. **SQLite 单写者**：WAL 模式适合单机小团队；并发写入高需换库。备份靠 `.backup` 或 `/api/backup`。
3. **无迁移框架**：手写 `_add_cols` + `user_version`，跨版本升级需谨慎。
4. **自制肥求解是贪心**（Ca→P→Mg→K→N→微肥），不是最低成本线性规划；S 不参与达标；EC 为粗估。
5. **试验统计只有 Welch t 检验**：两组比较，未做 ANOVA/多重比较校正。
6. **外部依赖**：Open-Meteo（GDD/气象）与北京市发改委菜价；均有缓存与失败回退，断网时不可用。
7. **演示库**：`demo/tomato.db` 是 1 个示范农场 / 2 个演示账号（`demo`、`demo_worker`）/ 1 茬期的合成数据，仅用于体验，不要当生产库。
8. **批处理脚本保持 GBK + `chcp 936`**（实测 UTF-8 + `chcp 65001` 在部分 cmd 环境会偶发截断中文输出）。
9. **Docker / systemd 未在真实 Linux 环境验证**（开发机为 Windows）。

---

## 十三、跨平台说明

- 后端与前端代码不含平台相关逻辑（无 `winreg` / `msvcrt` / `fcntl` / `os.startfile` / `subprocess`），Windows / Linux / macOS 通用。
- 时区：Docker 镜像与 `deploy/tomato.service` 固定 `TZ=Asia/Shanghai`（日期类统计依赖本地日期）；裸机另需 `timedatectl set-timezone Asia/Shanghai`。
- 换行符由 `.gitattributes` 统一：`.bat` 强制 CRLF，`.sh` / `deploy/*` 强制 LF（避免 Windows checkout 后 Linux 上 `bad interpreter`）。已入库的文本文件在一次 EOL 规范化后全部转为 LF。
- 版本控制：本地 `git` 仓库（`main` 分支）。

---

## 十四、更新记录

### 2026-11-29 · 第四轮审计修复落地 + 目录精简

独立审计（活体启动服务做越权/限速/路径穿越验证）发现 2 个 P1、2 个 P2、8 个 P3，
已全部修复。

| 级别 | 问题 | 修复 |
|---|---|---|
| **P1** | 管理员建号 / 重置密码 / 删号**完全没有审计留痕**（审计中间件依赖 farm_id，管理端点不走农场上下文） | 新增 `scope` 列与站点级审计（`scope='site'`），`GET /api/admin/audit_logs` + 「操作日志 → 站点级操作」页签 |
| **P1** | 项目**没有任何版本控制**（无 `.git`），26k 行代码只有磁盘一份拷贝 | `git init` + 首次全量提交 + CI |
| **P2** | `secret.key` / `tomato.db` 权限 0644，同机账号可读走 JWT 签名密钥 | 存量文件也补 `chmod 0600`（`config.harden_file`），失败只告警不阻断启动 |
| **P2** | 登录限速的失败计数器无上限增长（轮换用户名 → 条目永不回收） | LRU 封顶 4096 条 + 定期清扫过期条目 |
| **P3** | JWT 存 localStorage，XSS 可直接读走 | access/refresh 改 HttpOnly + SameSite=Strict Cookie；新增 CSRF 双提交令牌；登录响应体不再下发令牌 |
| **P3** | element-plus 整包打进 940KB chunk | 改按需引入，最大 chunk 104KB；CSS 主包 366KB → 13KB |
| **P3** | 审计日志只增不减且无归档手段 | 新增 `deploy/archive_audit_logs.sh`（手动归档，删除需 `--prune-days --yes` 二次确认） |
| **P3** | 依赖全用 `>=`，镜像用浮动 tag | `requirements.txt` 锁直接依赖；`requirements.lock` 锁传递依赖与哈希；镜像改为构建参数，生产可锁 digest |
| **P3** | `npm run lint` 因 `.bin` 权限位报 Permission denied | 修复权限 + `postinstall` 自愈脚本 |
| **P3** | 无自动化测试与 CI | 52 个 pytest 用例 + `.github/workflows/ci.yml`（后端 ruff+pytest / 前端 lint+build） |

**目录精简**：删除一次性验证脚本、界面走查截图与手工冒烟脚本（已被 pytest 取代）。

**数据库迁移**：`PRAGMA user_version` 3 → 4（`audit_logs` 新增 `scope` 列，默认 `'farm'`）。

### 2026-11-28 · 第三轮审计修复落地

全库审计（后端安全 / 业务逻辑与并发 / 前端 / 部署与 ESP32，关键发现均经实测验证）后修复以下问题，30 项定向并发与功能测试全部通过：

| 类别 | 修复内容 |
|---|---|
| P1 破坏性原语 | `X-Farm-Id` / 路径 farm_id 全链路按 uuid 格式 + 农场存在性校验；`/api/clear`、删农场、媒体目录不再可被 `..` 穿越（曾可删光整个 data 目录） |
| P1 库存一致性 | 领用扣减改原子条件 UPDATE：并发不丢更新、不超扣、删单回退不凭空造库存 |
| P1 凭据 | 密码与密钥不再硬编码，全部走环境变量 / 运行时生成 |
| P2 并发 | avg_cost 移动加权按写库时现算；分次回款 create+PUT 均拦截超付（PUT 原先完全无校验）；设备并发上报不再 500/丢读数；注册竞态不再产生双 admin |
| P2 算法 | GDD 阶段预测恢复未来日期（16 天预报参与推演）；棚内高湿病害用当日最高湿度判定（`hmax` 缺键修复） |
| P2 门禁 | 自制肥审批拦截「目标>0 但实际=0」的缺养分/空配方 |
| P2 资源 | 菜价 code 白名单 + 内存缓存/锁/节流封顶 |
| P2 前端 | 弱网冷启动不再误清 7 天 refresh token；切农场不再丢新农场响应；三 token 纵深缺口已在文档标注 |
| P3 | serve_media 仅收 media token、secret.key 0600、备份目录 700、systemd 加固、审计注释口径纠正 |

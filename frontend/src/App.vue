<script setup>
import { computed } from 'vue'
/* 审计 2026-11-29 P3-4：element-plus 改为按需引入后，语言包不再由
   app.use(ElementPlus, { locale }) 注入，改由 el-config-provider 兜住，
   否则日期选择器、分页、确认框里的中文会退回英文。
   需求 2026-12-01：语言包跟随 i18n 当前语言（中/英切换联动）。 */
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import enLocale from 'element-plus/es/locale/lang/en'
import { i18n } from './i18n'

const elLocale = computed(() => (i18n.global.locale.value === 'en' ? enLocale : zhCn))
</script>

<template>
  <el-config-provider :locale="elLocale">
    <router-view />
  </el-config-provider>
</template>

<style>
/* ================= 设计变量 ================= */
:root{
  --bg:#e2ece0; --card:#fbfefb; --line:#dbe4d6; --text:#1f2937; --muted:#6b7280;
  --primary:#16a34a; --primary-dark:#15803d; --primary-soft:#e7f6ec;
  --red:#dc2626; --red-soft:#fee2e2; --green:#16a34a; --green-soft:#dcfce7;
  --amber:#d97706; --amber-soft:#fef3c7; --blue:#2563eb;
  --shadow:0 1px 3px rgba(16,24,40,.08), 0 1px 2px rgba(16,24,40,.04);
  --radius:12px;

  /* Element Plus 主题配色 */
  --el-color-primary:#16a34a;
  --el-color-primary-dark-2:#15803d;
  --el-color-primary-light-3:#54b97b;
  --el-color-primary-light-5:#84cda1;
  --el-color-primary-light-7:#b4e0c7;
  --el-color-primary-light-8:#cdecd9;
  --el-color-primary-light-9:#e7f6ec;
  --el-border-radius-base:8px;
  --el-border-color:#dbe4d6;
  --el-border-color-light:#dbe4d6;
  --el-border-color-lighter:#e3ecdf;
  --el-fill-color-light:#fafbfa;
  --el-text-color-primary:#1f2937;
  --el-text-color-regular:#374151;
  --el-text-color-secondary:#6b7280;
  --el-font-family:"PingFang SC","Microsoft YaHei","Segoe UI",system-ui,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body,#app{height:100%}
body{
  font-family:var(--el-font-family);
  background:var(--bg);color:var(--text);font-size:14px;line-height:1.6;
}

/* ================= 通用组件样式 ================= */
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:18px;margin-bottom:16px}
.card h3{font-size:15px;font-weight:600;margin-bottom:12px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px}
.card h3 .hint{font-size:12px;color:var(--muted);font-weight:400}
.stat-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin-bottom:16px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:16px}
.stat .label{color:var(--muted);font-size:12px;margin-bottom:6px}
.stat .value{font-size:24px;font-weight:700;letter-spacing:-.5px}
.stat .foot{font-size:12px;color:var(--muted);margin-top:4px}
.stat .value.red{color:var(--red)}.stat .value.green{color:var(--green)}.stat .value.blue{color:var(--blue)}
.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.grid-2>*{min-width:0}
@media(max-width:900px){.grid-2{grid-template-columns:1fr}}
.table-wrap{overflow-x:auto}
.money{font-variant-numeric:tabular-nums;font-weight:500}
.money.out{color:var(--red)}.money.in{color:var(--green)}
.tag{display:inline-block;padding:2px 9px;border-radius:20px;font-size:12px;background:var(--bg);color:var(--muted)}
.badge{display:inline-block;font-size:11px;padding:2px 8px;border-radius:20px;font-weight:500}
.badge.warn{background:var(--red-soft);color:var(--red)}
.badge.ok{background:var(--green-soft);color:var(--green)}
.empty{padding:36px;text-align:center;color:var(--muted);font-size:13px}
.empty .big{font-size:30px;margin-bottom:8px}
.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.form-grid .full{grid-column:1/-1}
.field label{display:block;font-size:12px;color:var(--muted);margin-bottom:5px}
.legend{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:10px}
.legend .item{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--muted)}
.legend .sw{width:10px;height:10px;border-radius:3px}
.bars{display:flex;align-items:flex-end;gap:14px;height:200px;padding-top:20px}
.bar-group{flex:1;display:flex;flex-direction:column;align-items:center;gap:4px;height:100%;justify-content:flex-end}
.bar-pair{display:flex;align-items:flex-end;gap:4px;height:100%;width:100%;justify-content:center}
.bar{width:20px;border-radius:4px 4px 0 0;transition:height .4s}
.bar.out{background:var(--red)}.bar.in{background:var(--green)}
.bar-label{font-size:11px;color:var(--muted)}
.db-badge{display:inline-flex;align-items:center;gap:6px;font-size:12px;color:var(--muted);background:var(--bg);border:1px solid var(--line);border-radius:20px;padding:4px 12px}
.db-badge .dot{width:8px;height:8px;border-radius:50%;background:var(--green)}
.donut-flex{display:flex;align-items:center;gap:20px;flex-wrap:wrap}
.batch-box{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border:1px solid var(--line);border-radius:10px;background:#fff}
.batch-label{font-size:12px;color:var(--muted)}
.cat-chip{display:inline-block;padding:5px 13px;border-radius:20px;border:1px solid var(--line);background:#fff;color:var(--text);font-size:12px;cursor:pointer;margin:0 6px 8px 0;font-family:inherit;transition:all .15s}
.cat-chip:hover{border-color:var(--primary);color:var(--primary-dark)}
.cat-chip.on{background:var(--primary);color:#fff;border-color:var(--primary)}

/* ================= Element Plus 细节 ================= */
.el-table{--el-table-border-color:var(--line);--el-table-header-bg-color:#fafbfa;--el-table-header-text-color:var(--muted);--el-table-row-hover-bg-color:#fafbfa;--el-table-bg-color:var(--card);--el-table-tr-bg-color:var(--card);font-size:13px}
.el-table th.el-table__cell{font-weight:600;font-size:12px}
.el-dialog{border-radius:14px}
.el-dialog__title{font-size:16px;font-weight:700}
.el-button{font-weight:500}

/* ================= 移动端适配（≤760px） ================= */
@media (max-width: 760px) {
  .stat-grid { grid-template-columns: 1fr 1fr; gap: 10px; }
  .stat { padding: 12px; }
  .stat .value { font-size: 20px; }
  .card { padding: 14px; }
  .form-grid { grid-template-columns: 1fr; }
  .el-dialog { width: calc(100vw - 20px) !important; max-width: calc(100vw - 20px) !important; margin: 10px auto !important; }
  /* 长表单/长正文弹窗在手机上必须有内部滚动，否则底部按钮点不到。
     实测病虫害详情正文 880px > 844px 视口，原先完全无法滚动。 */
  .el-dialog__body {
    max-height: calc(100vh - 168px);
    overflow-y: auto;
    -webkit-overflow-scrolling: touch;
  }
  .el-dialog__footer { padding-top: 6px; }
  .el-message-box { width: calc(100vw - 40px) !important; max-width: calc(100vw - 40px) !important; }
  .media-grid { grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); }
  .gdd-stage { min-width: 96px; }
  .io-flex { gap: 16px; }
  .el-select { max-width: 100%; }
  .bars { gap: 8px; height: 170px; }
  .bar-group { min-width: 0; }
  .bar { width: 12px; }
  .donut-flex { gap: 12px; }

  /* ===== 移动端可读性与触控（2026-12-02） =====
     实测基线：11px 正文 54~216 处/页、el-button--small 高 24px。
     11px 在 390px 宽屏上连续阅读很吃力；24px 按钮低于 44px 触控下限。 */

  /* 注释类小字（图例、刻度、徽标、副标签）：各视图里散落 9~11px，
     逐个改样式分散且容易漏。这里集中抬到 12.5px。
     只列实测偏小的「附加说明」类名，不动正文与标题。 */
  .bar-label, .day-label, .day-val, .month-label, .mv,
  .legend-dot, .chip-delta, .delta,
  .cal-date, .week-row, .today-badge,
  .tags-text, .pest-pathogen, .pest-range, .pest-desc, .tox-chip, .mp-chip,
  .env-temp-tag, .band-label, .alert-tag, .recent-tag,
  .media-meta, .hc-meta, .s-note, .qhint, .tl-count, .tt-cat, .unit,
  .pest-more, .chip-legend, .week-label, .share-line,
  /* 第二轮扫描补入：这些类在桌面是 8~11.5px 的信息密度写法，
     手机上统一抬到 12.5px（由 scripts/check-mobile.mjs 交叉核查）。 */
  .gs-name, .media-note, .sum-foot, .stale-badge, .locus-chip, .tc-progress,
  .locus-sym, .locus-note, .mp-src, .op-desc-src, .preset-amounts,
  .soil-summary, .target-item, .nutrient-cell, .tank-total, .dry-line,
  .op-big, .op-warnings, .week-val, .peak-tag, .peak-tag-inline, .task-chip,
  .cover-change, .cover-badge, .pill, .security-note, .setup-note,
  .person-pill, .shift-chip, .more-shifts, .add-shift, .shift-count,
  .person-summary, .person-mini, .task-photo-meta {
    font-size: 12.5px !important;
  }

  .badge, .tag, .hint, .foot, .hint-text { font-size: 12.5px !important; }
  /* 上面那份类名清单只覆盖容器本身。视图内常见「.op-big small」「.stat .foot small」
     这类结构：外层类名已被抬到 12.5px，内层 small 仍是 11px —— 实测
     /fertilizer 操作卡就是 1 个 11px。small 在正文里一律抬到 12.5px。 */
  small { font-size: 12.5px !important; }
  /* 日历上/下月切换按钮实测 32px，补到 40px。
     注意：scoped style 里的 .el-button 命中不到子组件根元素，
     这里用后代选择器 + !important 兜住。 */
  .month-nav .el-button { min-height: 40px !important; }
  /* 分类/模型筛选 chip：实测 29px 高，触屏很难点中，且 tag 样式偏小 */
  .cat-chip {
    min-height: 40px;
    padding: 0 14px !important;
    display: inline-flex;
    align-items: center;
    font-size: 13px !important;
  }
  .el-button {
    min-height: 40px;
    padding-left: 14px;
    padding-right: 14px;
  }
  /* small 按钮在触屏上一律放大到 40px，但保留图标按钮的窄宽度 */
  .el-button--small { min-height: 40px; }
  .el-button.is-circle,
  .el-button--small.is-circle,
  .el-button [class*="el-icon"] { min-height: 0; }
  /* 数字输入的 +/- 按钮实测 15px 高（Element 默认 24px 的一半），几乎点不中 */
  .el-input-number__decrease,
  .el-input-number__increase {
    min-width: 40px;
    min-height: 40px;
  }
  .el-input-number { min-height: 40px; }
  /* 复选框的点击区（label/方块）实测 32px，补到 40px */
  .el-checkbox { min-height: 40px; display: inline-flex; align-items: center; }
  .el-checkbox__input { transform: scale(1.15); }
  /* 开关（如收入「已结清/赊账」、环境设备「自动补数/启用」）实测 32px，
     低于 40px 触控下限。min-height 会盖过 Element 写死的 height:32px。 */
  .el-switch { min-height: 40px; display: inline-flex; align-items: center; }
  /* 抽屉（设备管理等）的关闭按钮实测 20×20，几乎点不中；补到 44×44 */
  .el-drawer__close-btn,
  .el-dialog__headerbtn {
    min-width: 44px;
    min-height: 44px;
  }
  /* 正文里的行内链接（如「病虫害预警」）实测只有 19px 高，触屏点不中。
     只对正文里的行内链接给 32px 的呼吸空间，不把整段文字撑成按钮。 */
  .card a, .hint-text a, p a {
    display: inline-flex;
    align-items: center;
    min-height: 40px;
  }
  /* 电话链接在 dl 单元格里只有 32px，给到 40px 便于点按 */
  a[href^="tel:"] { min-height: 40px !important; }

  /* 移动端卡片列表容器（与 MobileCard 配合） */
  .m-card-list { display: flex; flex-direction: column; gap: 10px; }

  /* 横向滚动表格：给出可滚动提示，避免用户以为右侧没内容 */
  .table-wrap { position: relative; -webkit-overflow-scrolling: touch; }
  .table-wrap.scrollable::after {
    content: '';
    position: absolute;
    top: 0; right: 0; bottom: 0;
    width: 18px;
    pointer-events: none;
    background: linear-gradient(to right, transparent, rgba(0, 0, 0, .06));
  }
}

/* ================= 移动端可读性与触控（竖屏 ≤760px ∪ 横屏触屏 ≤900px） =================
   2026-12-02 第二轮：横屏手机（844×390）宽度超过 760px 断点，
   会退回桌面布局；此时正文仍有 11px 徽标（「当前风险 低」）。既定标准是
   正文不小于 12px，横屏手机同样是移动设备，因此把「可读性 / 触控」这组规则
   单独抽出来再覆盖一次，作用域限定在 761~900px：
     · 761px 起：≤760 的竖屏块已完整提供同一组规则，不重复
     · 900px 止：再宽的窗口就不是「手机横屏」了
     · any-pointer: coarse：只认触屏，800~900px 的小窗口电脑（鼠标设备
       any-pointer 为 fine）不会命中，桌面密度不受影响

   2026-12-02 修订：竖屏那组规则原本想「由 900px 块统一兜住」，但那会让
   ≤760 的可读性完全依赖 pointer 探测。无触摸模拟的会话（真实桌面缩窗口、
   早期 CDP 脚本）any-pointer 为 fine，整块失效，竖屏 17 页实测回退到
   11px 字号 / 24px 按钮。所以竖屏规则留在 760 块，900 块只补 761~900。 */
@media (min-width: 761px) and (max-width: 900px) and (any-pointer: coarse) {
  /* ===== 移动端可读性与触控（2026-12-02） =====
     实测基线：11px 正文 54~216 处/页、el-button--small 高 24px。
     11px 在 390px 宽屏上连续阅读很吃力；24px 按钮低于 44px 触控下限。 */

  /* 注释类小字（图例、刻度、徽标、副标签）：各视图里散落 9~11px，
     逐个改样式分散且容易漏。这里集中抬到 12.5px。
     只列实测偏小的「附加说明」类名，不动正文与标题。 */
  .bar-label, .day-label, .day-val, .month-label, .mv,
  .legend-dot, .chip-delta, .delta,
  .cal-date, .week-row, .today-badge,
  .tags-text, .pest-pathogen, .pest-range, .pest-desc, .tox-chip, .mp-chip,
  .env-temp-tag, .band-label, .alert-tag, .recent-tag,
  .media-meta, .hc-meta, .s-note, .qhint, .tl-count, .tt-cat, .unit,
  .pest-more, .chip-legend, .week-label, .share-line,
  /* 第二轮扫描补入：这些类在桌面是 8~11.5px 的信息密度写法，
     手机上统一抬到 12.5px（由 scripts/check-mobile.mjs 交叉核查）。 */
  .gs-name, .media-note, .sum-foot, .stale-badge, .locus-chip, .tc-progress,
  .locus-sym, .locus-note, .mp-src, .op-desc-src, .preset-amounts,
  .soil-summary, .target-item, .nutrient-cell, .tank-total, .dry-line,
  .op-big, .op-warnings, .week-val, .peak-tag, .peak-tag-inline, .task-chip,
  .cover-change, .cover-badge, .pill, .security-note, .setup-note,
  .person-pill, .shift-chip, .more-shifts, .add-shift, .shift-count,
  .person-summary, .person-mini, .task-photo-meta {
    font-size: 12.5px !important;
  }

  .badge, .tag, .hint, .foot, .hint-text { font-size: 12.5px !important; }
  small { font-size: 12.5px !important; }
  /* 日历上/下月切换按钮实测 32px，补到 40px。
     注意：scoped style 里的 .el-button 命中不到子组件根元素，
     这里用后代选择器 + !important 兜住。 */
  .month-nav .el-button { min-height: 40px !important; }
  /* 分类/模型筛选 chip：实测 29px 高，触屏很难点中，且 tag 样式偏小 */
  .cat-chip {
    min-height: 40px;
    padding: 0 14px !important;
    display: inline-flex;
    align-items: center;
    font-size: 13px !important;
  }
  .el-button {
    min-height: 40px;
    padding-left: 14px;
    padding-right: 14px;
  }
  /* small 按钮在触屏上一律放大到 40px，但保留图标按钮的窄宽度 */
  .el-button--small { min-height: 40px; }
  .el-button.is-circle,
  .el-button--small.is-circle,
  .el-button [class*="el-icon"] { min-height: 0; }
  /* 数字输入的 +/- 按钮实测 15px 高（Element 默认 24px 的一半），几乎点不中 */
  .el-input-number__decrease,
  .el-input-number__increase {
    min-width: 40px;
    min-height: 40px;
  }
  .el-input-number { min-height: 40px; }
  /* 复选框的点击区（label/方块）实测 32px，补到 40px */
  .el-checkbox { min-height: 40px; display: inline-flex; align-items: center; }
  .el-checkbox__input { transform: scale(1.15); }
  /* 开关实测 32px；抽屉关闭按钮实测 20×20（与竖屏块同因同治） */
  .el-switch { min-height: 40px; display: inline-flex; align-items: center; }
  .el-drawer__close-btn,
  .el-dialog__headerbtn {
    min-width: 44px;
    min-height: 44px;
  }
  /* 正文里的行内链接（如「病虫害预警」）实测只有 19px 高，触屏点不中。
     只对正文里的行内链接给 32px 的呼吸空间，不把整段文字撑成按钮。 */
  .card a, .hint-text a, p a {
    display: inline-flex;
    align-items: center;
    min-height: 40px;
  }
  /* 电话链接在 dl 单元格里只有 32px，给到 40px 便于点按 */
  a[href^="tel:"] { min-height: 40px !important; }
}
</style>

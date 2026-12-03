<script setup>
/**
 * MobileCard — 移动端记录卡片容器（替代横向滚动表格）。
 *
 * 设计目标（2026-12-02 移动端整改）：
 *  - 手机上一行一条记录，纵向阅读，不需要横向拖动 600~900px；
 *  - 标题行放最关键的 1~2 个字段，其余键值对折行堆叠；
 *  - 操作按钮固定底部，触摸目标 >= 40px。
 *
 * 用法见 frontend/src/views/ExpensesView.vue 的移动端分支：
 * 默认插槽放 <dl> 键值对，badges / actions 命名插槽放徽标和按钮。
 */
defineProps({
  title: { type: [String, Number], default: '' },
  subtitle: { type: String, default: '' },
})
</script>

<template>
  <div class="m-card">
    <div class="m-card__head">
      <div class="m-card__title">
        <b>{{ title }}</b>
        <span v-if="subtitle" class="m-card__sub">{{ subtitle }}</span>
      </div>
      <div v-if="$slots.badges" class="m-card__badges">
        <slot name="badges" />
      </div>
    </div>
    <div v-if="$slots.default" class="m-card__body">
      <slot />
    </div>
    <div v-if="$slots.footer || $slots.actions" class="m-card__foot">
      <slot name="footer" />
      <div v-if="$slots.actions" class="m-card__actions">
        <slot name="actions" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.m-card {
  border: 1px solid var(--line);
  border-radius: 12px;
  background: #fff;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.m-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}
.m-card__title {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.m-card__title b {
  font-size: 15px;
  font-weight: 650;
  line-height: 1.35;
  word-break: break-word;
}
.m-card__sub {
  font-size: 12.5px;
  color: var(--muted);
  word-break: break-word;
}
.m-card__badges {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex-shrink: 0;
}
.m-card__body { font-size: 13.5px; }
.m-card__body :deep(dl) {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px 12px;
  margin: 0;
}
.m-card__body :deep(dl > div) { min-width: 0; }
.m-card__body :deep(dt) {
  font-size: 12.5px;
  color: var(--muted);
  margin-bottom: 1px;
}
.m-card__body :deep(dd) {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.45;
  word-break: break-word;
}
.m-card__body :deep(.m-card__wide) { grid-column: 1 / -1; }
.m-card__foot {
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-top: 1px solid var(--line);
  padding-top: 9px;
}
.m-card__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
/* 操作按钮触摸目标 >= 40px（Element 默认 small 只有 24px） */
.m-card__actions :deep(.el-button) {
  min-height: 40px;
  padding-left: 16px;
  padding-right: 16px;
  flex: 1 1 auto;
}
</style>

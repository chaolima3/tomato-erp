import { onMounted, onUnmounted, ref } from 'vue'

/**
 * 「移动设备」判定：竖屏窄屏 或 横屏触屏。
 *
 * 为什么不是单纯的 max-width:760px：
 * 手机横屏（如 844×390）宽度超过 760px，会退回桌面布局，但屏幕上依然是
 * 横向拖 100~750px 的宽表格 —— 2026-12-02 实测 844×390 下 14 个页面出现
 * 104~754px 横向滚动。横屏手机同样是移动设备，必须走卡片分支。
 *
 * 为什么加 (any-pointer: coarse)：
 * 只放宽宽度会误伤 800~900px 的桌面小窗口。触屏设备 any-pointer 为 coarse，
 * 鼠标设备为 fine，用这个条件可以精确区分「小屏电脑」和「横屏手机」。
 * any-pointer 而非 pointer：设备同时有触摸屏和外接鼠标时，
 * any-pointer:coarse 仍为 true（pointer:coarse 会变成 fine）。
 */
export const MOBILE_QUERY = '(max-width: 760px), (max-width: 900px) and (any-pointer: coarse)'

export function useIsMobile(query = MOBILE_QUERY) {
  const mq = window.matchMedia(query)
  const isMobile = ref(mq.matches)
  const handler = e => { isMobile.value = e.matches }
  onMounted(() => mq.addEventListener('change', handler))
  onUnmounted(() => mq.removeEventListener('change', handler))
  return isMobile
}

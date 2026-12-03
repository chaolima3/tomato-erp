import { defineConfig } from 'vitest/config'

// 固定测试时区为东八区：fmt.js 的 today() 必须按本地时区算日期，
// 而 CI 机器默认 UTC。若不在启动前固定，跨时区断言（凌晨/深夜）会随
// 运行机器漂移，变成“在本地过、在 CI 红”的 flaky 测试。
process.env.TZ = 'Asia/Shanghai'

// 独立的测试配置：不加载 vite.config.js 里的 unplugin-vue-components，
// 避免单元测试触发 element-plus 组件解析/按需引入链路（测试只跑纯函数）。
// 用 jsdom 是因为 i18n 单例在模块加载期就读 localStorage/document。
export default defineConfig({
  test: {
    environment: 'jsdom',
    include: ['src/**/__tests__/**/*.test.js'],
    // 每个用例前后清理 mock/spy，避免跨文件残留状态造成“顺序相关”的假通过
    clearMocks: true,
    restoreMocks: true
  }
})

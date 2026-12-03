import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus/es/components/message/index'
import { useAuthStore } from './stores/auth'
import { i18n } from './i18n'

const t = i18n.global.t

const routes = [
  { path: '/login', component: () => import('./views/LoginView.vue'), meta: { public: true, title: 'nav.login' } },
  {
    path: '/',
    component: () => import('./layouts/MainLayout.vue'),
    children: [
      { path: '', redirect: '/dashboard' },
      { path: 'dashboard', component: () => import('./views/DashboardView.vue'), meta: { title: 'nav.dashboard', sub: 'navSub.dashboard', badge: 'app.badge', adminOnly: true } },
      { path: 'myday', component: () => import('./views/MyDayView.vue'), meta: { title: 'nav.myday', sub: 'navSub.myday' } },
      { path: 'handover', component: () => import('./views/HandoverView.vue'), meta: { title: 'nav.handover', sub: 'navSub.handover' } },
      { path: 'members', component: () => import('./views/MembersView.vue'), meta: { title: 'nav.members', sub: 'navSub.members', adminOnly: true } },
      { path: 'batchdetail', component: () => import('./views/BatchDetailView.vue'), meta: { title: 'nav.batchdetail', sub: 'navSub.batchdetail' } },
      { path: 'tasks', component: () => import('./views/TasksView.vue'), meta: { title: 'nav.tasks', sub: 'navSub.tasks' } },
      { path: 'schedule', component: () => import('./views/ScheduleView.vue'), meta: { title: 'nav.schedule', sub: 'navSub.schedule' } },
      { path: 'environment', component: () => import('./views/EnvironmentView.vue'), meta: { title: 'nav.environment', sub: 'navSub.environment' } },
      { path: 'pests', component: () => import('./views/PestsView.vue'), meta: { title: 'nav.pests', sub: 'navSub.pests' } },
      { path: 'spraycalc', component: () => import('./views/SprayCalcView.vue'), meta: { title: 'nav.spraycalc', sub: 'navSub.spraycalc' } },
      { path: 'pesticides', component: () => import('./views/PesticidesView.vue'), meta: { title: 'nav.pesticides', sub: 'navSub.pesticides' } },
      { path: 'playground', component: () => import('./views/PlaygroundView.vue'), meta: { title: 'nav.playground', sub: 'navSub.playground' } },
      { path: 'breeding', component: () => import('./views/BreedingView.vue'), meta: { title: 'nav.breeding', sub: 'navSub.breeding' } },
      { path: 'fertigation', component: () => import('./views/FertigationView.vue'), meta: { title: 'nav.fertigation', sub: 'navSub.fertigation' } },
      { path: 'fertilizer', component: () => import('./views/FertilizerView.vue'), meta: { title: 'nav.fertilizer', sub: 'navSub.fertilizer' } },
      { path: 'harvest', component: () => import('./views/HarvestView.vue'), meta: { title: 'nav.harvest', sub: 'navSub.harvest' } },
      { path: 'plots', component: () => import('./views/PlotsView.vue'), meta: { title: 'nav.plots', sub: 'navSub.plots', adminOnly: true } },
      { path: 'forecast', component: () => import('./views/ForecastView.vue'), meta: { title: 'nav.forecast', sub: 'navSub.forecast', adminOnly: true } },
      { path: 'audit', component: () => import('./views/AuditView.vue'), meta: { title: 'nav.audit', sub: 'navSub.audit', adminOnly: true } },
      { path: 'expenses', component: () => import('./views/ExpensesView.vue'), meta: { title: 'nav.expenses', sub: 'navSub.expenses', adminOnly: true } },
      { path: 'income', component: () => import('./views/IncomeView.vue'), meta: { title: 'nav.income', sub: 'navSub.income', adminOnly: true } },
      { path: 'inventory', component: () => import('./views/InventoryView.vue'), meta: { title: 'nav.inventory', sub: 'navSub.inventory' } },
      { path: 'purchase', component: () => import('./views/PurchaseView.vue'), meta: { title: 'nav.purchase', sub: 'navSub.purchase', adminOnly: true } },
      { path: 'experiments', component: () => import('./views/ExperimentsView.vue'), meta: { title: 'nav.experiments', sub: 'navSub.experiments', adminOnly: true } },
      { path: 'contacts', component: () => import('./views/ContactsView.vue'), meta: { title: 'nav.contacts', sub: 'navSub.contacts' } },
      { path: 'reports', component: () => import('./views/ReportsView.vue'), meta: { title: 'nav.reports', sub: 'navSub.reports', adminOnly: true } },
      { path: 'price', component: () => import('./views/PriceView.vue'), meta: { title: 'nav.price', sub: 'navSub.price' } }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async to => {
  const auth = useAuthStore()
  if (to.meta.public) {
    // 审计3 P2-2：fetchMe 网络失败后 token 还在但 user 为空——此时必须允许停在
    // /login，否则这里弹回业务页、那边又送回 /login 会无限重定向白屏
    if (auth.user) return auth.isAdmin ? '/dashboard' : '/myday'
    return true
  }
  // 审计 2026-11-29 P3-6：access token 搬进 HttpOnly Cookie 后，前端内存里
  // 没有"令牌"可判断登录态，唯一的权威依据是 /auth/me 能不能取到用户。
  // 刷新页面后必须先问一次服务端，而不是靠 localStorage 里的字符串判断。
  if (!auth.user) {
    try {
      await auth.fetchMe()
    } catch (err) {
      // 审计3 P2-2：只有 401/403（拦截器刷新失败后带状态码冒泡）才是登录态失效，
      // 需要清会话；网络类失败不能清——弱网下冷启动会把会话清掉，
      // 用户被迫重登并丢掉未提交表单，与 client.js 的防误踢设计矛盾。
      if (err?.response?.status === 401 || err?.response?.status === 403) {
        await auth.logout()
        return '/login'
      }
      ElMessage.error(t('routerMsg.connFailed'))
      return '/login'
    }
  }
  // 管理员/财务/结构页面：成员只能去“我的今天”
  if (to.meta.adminOnly && !auth.isAdmin) {
    if (to.path !== '/dashboard') ElMessage.warning(t('routerMsg.adminOnly'))
    return '/myday'
  }
  return true
})

export default router

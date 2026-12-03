import dash from './zh/dash'
import myday from './zh/myday'
import handover from './zh/handover'
import tasks from './zh/tasks'
import sched from './zh/sched'
import env from './zh/env'
import harvest from './zh/harvest'
import fert from './zh/fert'
import inv from './zh/inv'
import exp from './zh/exp'
import inc from './zh/inc'
import purch from './zh/purch'
import contacts from './zh/contacts'
import pg from './zh/pg'
import pests2 from './zh/pests2'
import members from './zh/members'
import fmx from './zh/fmx'
import breed from './zh/breed'
import bd from './zh/bd'
import experiments from './zh/experiments'
import reports from './zh/reports'
import price from './zh/price'
import enumDict from './zh/enum'
import farm from './zh/farm'

export default {
  dash, myday, handover, tasks, sched, env, harvest, fert, inv, exp, inc, purch, contacts, pg, pests2, members,
  fmx, breed, bd, experiments, reports, price, farm,
  enum: enumDict,
  app: { badge: 'SQLite 数据库', name: '番茄拱棚种植', langZh: '中文' },
  appMsg: {
    sessionInvalid: '登录状态已失效，请重新登录',
    sessionExpired: '登录已过期，请重新登录',
    networkUnstable: '网络连接不稳定，请稍后重试',
    timeout: '请求超时，请检查棚里信号后重试',
    networkFailed: '网络连接失败，请检查信号后重试',
    serverError: '服务器开小差了，请稍后再试',
    forbidden: '没有权限执行此操作',
    videoTooLarge: '视频超过 100MB，请先压缩或分段后重试'
  },
  common: {
    save: '保存', cancel: '取消', delete: '删除', edit: '编辑',
    close: '关闭', confirm: '确认', language: '语言', create: '创建', note: '说明'
  },
  nav: {
    login: '登录', dashboard: '种植概览', myday: '我的今天', handover: '交接 / 日报',
    members: '成员账号', batchdetail: '茬期详情', tasks: '农事任务', schedule: '人员排班',
    environment: '棚内环境', pests: '病虫害预警', spraycalc: '农药换算', pesticides: '农药百科',
    playground: '模型实验室', breeding: '育种工作台', fertigation: '水肥管理', fertilizer: '自制肥配方',
    harvest: '采收记录', plots: '地块/畦管理', forecast: '产销预测', audit: '操作日志',
    expenses: '开销记录', income: '收入记录', inventory: '库存管理', purchase: '购买清单',
    experiments: '田间试验', contacts: '联系人', reports: '统计报表', price: '菜价行情',
    short: { batchdetail: '这一茬' }
  },
  navSub: {
    dashboard: '一亩拱棚番茄种植的收支与生产管理',
    myday: '今天要干的活、还没记的、我今天的记录',
    handover: '换班交代、今日完成情况与明日注意',
    members: '创建与管理成员账号，分配农场权限',
    batchdetail: '当前茬期的品种、生长预测与农事记录',
    tasks: '今日待办、逾期提醒与标准种植计划',
    schedule: '日历看今天谁上班，点人名联动任务与交接',
    environment: '每日温湿度手工记录，积温与病虫害优先使用实测数据',
    pests: '棚内数据风险评估、巡查记录、用药与安全间隔期',
    spraycalc: '倍数 / 每亩用量 / 有效成分 / ppm 互通换算，按桶取药',
    pesticides: '市售常见农药的作用机理、来历背景、主治对象与使用要点',
    playground: 'TOMGRO / TOMSIM 番茄生长模型参数化探索（独立科学工具）',
    breeding: '记录品种性状、设计杂交、推演后代分离与培育路线',
    fertigation: '浇水施肥记录、配药计算与养分汇总',
    fertilizer: '土培按 kg/亩配方，水培示例仅参考',
    harvest: '按品种与等级记录产量，统计商品率与亩产',
    plots: '棚内分区、株数、面积与轮作记录',
    forecast: '综合历史单产与已采收量，预测未来每周产量与销售额',
    audit: '谁在什么时间改了哪些数据',
    expenses: '地租、农资、人工、水电等各项支出',
    income: '番茄销售与产量',
    inventory: '农资出入库与余量',
    purchase: '每茬固定农资的采购模板与缺货清单',
    experiments: '对照试验计划与处理组安排',
    contacts: '小工、农资店、安全员等联系方式',
    reports: '成本、盈亏与投入产出分析',
    price: '北京市发改委每日发布的蔬菜批发/零售价'
  },
  mobile: {
    title: '全部功能',
    overview: '概览', today: '今天', tasks: '任务', environment: '环境',
    pests: '病虫', harvest: '采收', more: '更多'
  },
  topbar: {
    createFarm: '＋ 创建农场', noFarm: '尚未分配农场，请联系管理员',
    settings: '农场设置', batchEnded: '（已结束）',
    batchTip: '点击进入茬期详情，可切换/开新茬/结束茬',
    changePassword: '修改密码', logout: '退出登录', account: '账号'
  },
  routerMsg: {
    connFailed: '连接服务失败，请检查网络后重试',
    adminOnly: '该页面仅管理员可用'
  },
  login: {
    brand: '番茄拱棚', brandSub: '种植管理系统',
    heroTitle1: '把一亩棚的事', heroTitle2: '记清楚、算明白。',
    heroSub: '从定植到采收，记账、任务、环境、病虫害和产销预测都在一个地方。',
    feature1: '收支、赊账与茬期核算',
    feature2: '今日农事与标准种植计划',
    feature3: '棚内温湿度、积温与放风提醒',
    feature4: '病虫害巡查、用药与安全间隔期',
    feature5: '采收销售、产销预测与统计报表',
    pill1: '1 亩拱棚', pill2: '手机 / 电脑', pill3: '数据留在自己农场',
    welcome: '欢迎回来', welcomeSub: '登录后继续管理你的番茄棚',
    username: '用户名', password: '密码', remember: '记住用户名',
    loginBtn: '登 录', loggingIn: '登录中…',
    fillBoth: '请输入用户名和密码', loginFailed: '登录失败',
    foot: '成员账号由管理员创建，忘记密码请联系管理员重置',
    security: '登录限速保护 · 数据保存在你的农场',
    setup: '首次部署？在服务器 backend 目录运行 create_admin.py 创建管理员。',
    demoTitle: '演示数据：',
    demoHint: '账号 demo / demo1234（管理员），demo_worker / demo1234（成员）。正式使用请删库后用 create_admin.py 建真实账号。'
  }
}
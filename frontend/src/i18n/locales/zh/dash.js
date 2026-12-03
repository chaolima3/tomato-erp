export default {
  scope: {
    tag: '统计范围：{name}（不是全场本月）',
    hint: '其他茬请到「这一茬」切换查看；全场年度数据见「统计报表」。'
  },
  cur_batch: '当前茬',
  area: {
    by_planted: '按实际种植面积 {n} 亩',
    by_farm: '按农场面积 {n} 亩'
  },

  stats: {
    batch_expense: '本茬支出',
    batch_expense_foot: '本茬已记录 {n} 笔',
    batch_income: '本茬收入',
    batch_income_foot: '本茬销售 {n} 笔',
    book_profit: '本茬账面盈亏',
    book_formula: '账面 = 收入 − 支出',
    cash_foot: '现金口径 {v}（实收−已付现）',
    month_expense: '本月支出',
    month_expense_foot: '本茬内、本月 {n} 笔',
    month_income: '本月收入',
    month_income_foot: '本茬内、本月 {n} 笔'
  },

  safety: {
    title: '安全间隔期',
    hint: '用药后未到可采收日期',
    harvest_on: '可采收 {date}',
    days_left: '还有 {n} 天'
  },
  unmarked: '未标注',

  weather: {
    title: '气象灾害预警',
    hint: '未来 7 天'
  },

  donut: {
    title: '成本构成',
    hint: '全部开销按科目',
    empty: '暂无开销数据',
    center: '总开销'
  },

  trend: {
    title: '月度收支趋势',
    hint: '最近 6 个月',
    empty: '暂无收支数据，先记几笔看看吧',
    out: '支出',
    in: '收入',
    month: '{m}月'
  },

  tasks: {
    title: '今日农事',
    hint: '逾期与今天待办',
    empty: '今天没有待办，可在「农事任务」页生成标准计划',
    overdue_date: '逾期 {date}',
    today: '今天',
    all: '全部任务 →'
  },

  forecast: {
    title: '产销预测',
    hint: '按历史单产与已采收量推算',
    no_sample: '参考值（无历史样本）',
    low_sample: '样本仅 1 茬',
    empty: '暂无预测数据',
    expected_total: '预计总产',
    harvested: '已采收',
    remaining: '待采收',
    avg_price: '预计均价',
    price_market: '（当日市场价）',
    price_default: '（参考价）',
    yuan_per_kg: '元/kg',
    weekly_plan: '查看每周计划 →'
  },

  stock: {
    title: '库存预警',
    hint: '低于最低库存的农资',
    ok: '所有农资库存充足',
    left: '余 {n} {unit}',
    min: '最低 {n} {unit}',
    expiring_title: '临期/过期农资（30 天内）',
    expiry: '到期 {date}'
  },

  msg: {
    task_done: '已完成：{name}'
  }
}
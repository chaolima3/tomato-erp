export default {
  title: '菜价行情',
  hint: '数据来源：北京市发改委 · 每日更新',
  header: {
    unit: '· 单位：{unit}',
    unitFallback: '元/500克',
    updatedTo: '· 数据更新至 {date}',
    cached: '· 缓存',
    cachedDate: '（{date}）'
  },
  cacheHint1: '同一天内重复查看使用缓存，不会重复抓取上游；「刷新行情」60 秒内只读缓存。',
  cacheHint2: '北京批发价单位是「元/500克」，≈ 2 倍就是「元/kg」；这是北京市场价，不是本地地头价。',
  staleWarn: '上游暂时不可用，当前展示 {date} 的缓存数据。',
  loadFailedTip: '行情加载失败，请检查网络后点「刷新行情」',
  legend: { prefix: '按最新批发价环比：', up: '涨价 {n}', down: '降价 {n}', flat: '持平 / 无数据' },
  loading: '加载中…',
  footUnit: '元/500克',
  footKg: ' · ≈ {amount} 元/kg',
  trendTitle: '近 30 天批发价走势（元/500克）',
  noTrend: '暂无走势数据',
  card: { wholesale: '批发价', market: '农贸零售价', supermarket: '超市零售价' },
  action: { refresh: '🔄 刷新行情' },
  msg: {
    loadFailed: '行情获取失败',
    tooFrequent: '刷新过于频繁，60 秒内直接使用缓存数据',
    justRefreshed: '刚刚刷新过，暂时使用缓存数据',
    stale: '上游暂时不可用，展示最近一次缓存（{date}）',
    refreshed: '行情已刷新'
  },
  tip: { noChange: '按最新批发价环比', change: '批发价 {price}，较上一期 {change}{pct}' }
}
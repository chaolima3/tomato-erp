export default {
  title: 'Market Prices',
  hint: 'Source: Beijing Municipal DRC · updated daily',
  header: {
    unit: '· unit: {unit}',
    unitFallback: 'yuan/500g',
    updatedTo: '· data as of {date}',
    cached: '· cached',
    cachedDate: ' ({date})'
  },
  cacheHint1: 'Repeated views on the same day are served from cache and do not re-fetch upstream; "Refresh" reads cache only within 60 seconds.',
  cacheHint2: 'Beijing wholesale prices are in "yuan/500g"; ×2 ≈ "yuan/kg". This is the Beijing market price, not the local farm-gate price.',
  staleWarn: 'Upstream temporarily unavailable; showing cached data from {date}.',
  loadFailedTip: 'Failed to load prices. Check the network and tap "Refresh"',
  legend: { prefix: 'Change vs latest wholesale price:', up: 'Up {n}', down: 'Down {n}', flat: 'Flat / no data' },
  loading: 'Loading…',
  footUnit: 'yuan/500g',
  footKg: ' · ≈ {amount} yuan/kg',
  trendTitle: 'Wholesale price, last 30 days (yuan/500g)',
  noTrend: 'No trend data',
  card: { wholesale: 'Wholesale price', market: 'Market retail price', supermarket: 'Supermarket retail price' },
  action: { refresh: '🔄 Refresh' },
  msg: {
    loadFailed: 'Failed to fetch prices',
    tooFrequent: 'Refreshing too often; cached data is used within 60 seconds',
    justRefreshed: 'Just refreshed; using cached data for now',
    stale: 'Upstream temporarily unavailable; showing the latest cache ({date})',
    refreshed: 'Prices refreshed'
  },
  tip: { noChange: 'Change vs latest wholesale price', change: 'Wholesale {price}, vs previous period {change}{pct}' }
}
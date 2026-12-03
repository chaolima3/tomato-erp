export default {
  empty: 'No forecast yet, please select a batch first',
  action: { refresh: '🔄 Re-forecast' },
  bar: {
    variety: 'Variety',
    allVarieties: 'All varieties',
    targetYield: 'Target yield (kg/mu)',
    saveRecalc: 'Save & recalc'
  },
  badge: {
    reference: 'Reference value (no historical samples)',
    lowSample: 'Only 1 batch of samples, low confidence',
    override: 'By target yield of this batch',
    history: 'Average of {count} historical batches'
  },
  price: {
    history: 'Historical avg transaction price of this greenhouse',
    market: "Today's market wholesale price",
    reference: 'Reference price (no sales, no market data)'
  },
  marketPrice: 'Beijing wholesale {p500} yuan/500g ≈ {perKg} yuan/kg ({date})',
  warnNoSample: "⚠ No historical yield samples yet: the total yield figure is only a conversion of the industry reference value, not a forecast for your greenhouse. Enter a target yield to get a usable plan.",
  samples: {
    label: 'Historical samples ({count} batches): ',
    sep: '; ',
    unnamed: 'Unnamed batch',
    closed: ' (ended)',
    yieldUnit: 'kg/mu'
  },
  stat: {
    totalYield: 'Expected total yield',
    harvested: 'Harvested',
    yieldFoot: 'Target/reference yield {yield} kg/mu',
    remaining: 'To harvest',
    revenueFoot: 'Expected revenue {revenue}',
    avgPrice: 'Expected avg price',
    priceUnit: 'yuan/kg',
    priceFoot: 'Price basis: {basis} · First harvest {date}'
  },
  plan: {
    title: 'Yield & sales plan for the next 8 weeks',
    hint: 'Area {area} mu · remaining {remaining} kg',
    overAlert: 'Over-produced by {kg} kg (harvested more than the expected total). Please check the target yield or harvest records.',
    emptyOver: 'Over-produced, no remaining forecast',
    emptyEnded: 'This batch has ended or has no yield left to harvest',
    weekTitle: '{label}: {kg} kg · {revenue}',
    peakTag: 'peak',
    peakWeek: 'Peak week',
    totalPre: '8-week total yield',
    revenuePre: 'Total sales',
    legend: 'Numbers on top of bars are weekly expected yields; dark bars are peak weeks',
    table: {
      week: 'Week',
      yield: 'Expected yield (kg)',
      share: 'Yield share',
      revenue: 'Expected sales',
      advice: 'Sales advice'
    },
    advice: {
      peak: 'Peak season: concentrate market supply, lock in wholesale/supermarket channels early, harvest in batches',
      busy: 'Busy season: keep channels moving steadily, avoid concentrated backlog that pressures prices',
      steady: 'Steady season: ship as usual, may stagger supply to fill the peak'
    }
  },
  summary: { total: '8-week total' },
  note: {
    targetYield: 'Based on the target yield set for this batch, {yield} kg/mu',
    history: 'Based on the average yield of {count} historical batches ({batches})',
    noHistory: 'No historical yield yet: {yield} kg/mu is only an industry reference, not a forecast for this greenhouse; please set a target yield below',
    priceHistory: "avg price from this greenhouse's historical transactions",
    priceMarket: "no transaction records for avg price, using today's market wholesale price",
    priceReference: 'avg price is a reference value (no transactions and no market data)',
    varietyShare: 'variety "{variety}" split by current yield share {share}%'
  },
  basis: {
    title: 'Forecast basis',
    formula: 'Expected total yield = yield base × area × variety share. Yield base priority: target yield of this batch > average of historical batches > industry reference (clearly labeled).',
    calc: 'Price basis: {basis}. Remaining yield is spread over the 8-week curve. Actuals are affected by weather, pests and market prices; calibrate weekly with actual harvests.'
  },
  msg: { yieldSaved: 'Target yield saved, forecast updated' }
}
export default {
  scope: { current: 'Current batch', all: 'All data', allChip: 'All data (year / cross-batch)' },
  scopeHint: '{scope} · per-mu values based on {area}',
  area: { batch: 'batch planted area {area} mu', farm: 'farm area {area} mu' },
  status: { active: 'Active', closed: 'Closed' },
  chart: { wan: 'w' },
  action: { exportCsv: '⬇ Export CSV' },
  stat: {
    expense: 'Total expense', income: 'Total income', bookProfit: 'Book net profit', ioRatio: 'Input-output ratio',
    perMu: 'Per mu {amount}', footBook: 'Income − total cost (residual value not deducted)', footIo: 'Income ÷ expense'
  },
  dual: {
    cash: 'Received − paid (cash basis)',
    book: 'Book profit/loss',
    fullCost: 'Full-cost net profit',
    hint: 'Book = income − total cost; full cost = income − (total cost − residual value); cash = received − cash paid (uncollected credit not counted, ¥{amount} outstanding)'
  },
  cat: { title: 'Expense by category', colCategory: 'Category', colCount: 'Records', colAmount: 'Amount', colRatio: 'Share' },
  month: {
    title: 'Monthly income & expense', chartHint: 'Bars show the latest 12 months',
    monthSuffix: '{m}',
    barTitleOut: '{m} expense {amount}', barTitleIn: '{m} income {amount}',
    summaryPrefix: '{n} months in total · total expense', summaryMid: '· total income', summarySuffix: '· bar-top abbreviations: k=thousand, w=10 thousand',
    colMonth: 'Month', colOut: 'Expense', colIn: 'Income', colBalance: 'Balance'
  },
  empty: 'No data',
  batch: {
    title: 'Batch comparison', hint: 'Input and output of every batch',
    colName: 'Batch', currentBadge: 'Current', colStatus: 'Status', colExpense: 'Total cost',
    colActualCost: 'Actual cost', colRemain: 'Residual value', colBookProfit: 'Book P/L',
    colCashProfit: 'Received−paid', colCostPerMu: 'Cost per mu', colYield: 'Yield (kg)',
    colGoodRate: 'Pack-out rate', colIncome: 'Income', colNetProfit: 'Net profit (full cost)', colDates: 'Date range'
  },
  harvest: {
    title: '🧺 Harvest & pack-out rate', hint: 'This batch by grade',
    totalLabel: 'Total harvested', yieldLabel: 'Yield per mu', unitPerMu: 'kg/mu', goodRateLabel: 'Pack-out rate', cullLabel: 'Culls',
    gradeTitle: 'Grade breakdown', dailyTitle: 'Daily harvest (last 14 harvest days)', empty: 'No harvest data'
  },
  io: {
    title: 'Input-output analysis', cumYield: 'Total yield', revenuePerMu: 'Revenue per mu', costPerMu: 'Cost per mu',
    profitPerMu: 'Profit per mu', avgPrice: 'Average price', unitSold: 'yuan/kg (sold only)'
  },
  variety: {
    unlabeled: 'Unlabeled variety',
    title: 'Output by variety', hint: 'This batch: yield and sales by variety',
    colVariety: 'Variety', colKg: 'Yield (kg)', colAmount: 'Sales', colAvgPrice: 'Avg price (yuan/kg)', colShare: 'Share of income', empty: 'No income data'
  },
  csv: {
    type: 'Type', date: 'Date', catVariety: 'Category/Variety', itemChannel: 'Item/Channel',
    weight: 'Weight kg', price: 'Unit price', amount: 'Amount', note: 'Note',
    expense: 'Expense', income: 'Income', filename: 'Tomato greenhouse income & expense_'
  }
}
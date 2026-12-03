export default {
  scope: {
    tag: 'Scope: {name} (not farm-wide this month)',
    hint: 'Switch batches under "Current batch"; farm-wide yearly data is in Reports.'
  },
  cur_batch: 'Current batch',
  area: {
    by_planted: 'By planted area: {n} mu',
    by_farm: 'By farm area: {n} mu'
  },

  stats: {
    batch_expense: 'Batch expense',
    batch_expense_foot: '{n} entries recorded this batch',
    batch_income: 'Batch income',
    batch_income_foot: '{n} sales recorded this batch',
    book_profit: 'Batch book profit / loss',
    book_formula: 'Book = Income − Expense',
    cash_foot: 'Cash basis {v} (received − paid out)',
    month_expense: 'Expense this month',
    month_expense_foot: '{n} entries this month (current batch)',
    month_income: 'Income this month',
    month_income_foot: '{n} entries this month (current batch)'
  },

  safety: {
    title: 'Pre-harvest interval',
    hint: 'Not yet safe to harvest after spraying',
    harvest_on: 'Safe to harvest from {date}',
    days_left: '{n} days to go'
  },
  unmarked: 'Not specified',

  weather: {
    title: 'Severe weather alerts',
    hint: 'Next 7 days'
  },

  donut: {
    title: 'Cost breakdown',
    hint: 'All expenses by category',
    empty: 'No expense data yet',
    center: 'Total cost'
  },

  trend: {
    title: 'Monthly income & expense trend',
    hint: 'Last 6 months',
    empty: 'No income & expense data yet. Add a few records to see the trend.',
    out: 'Expense',
    in: 'Income',
    month: '{m}'
  },

  tasks: {
    title: "Today's farm tasks",
    hint: 'Overdue & due today',
    empty: 'No tasks due today. Generate a standard plan on the Tasks page.',
    overdue_date: 'Overdue {date}',
    today: 'Today',
    all: 'All tasks →'
  },

  forecast: {
    title: 'Yield & sales forecast',
    hint: 'Estimated from past yield and harvested volume',
    no_sample: 'Reference only (no historical data)',
    low_sample: 'Only 1 batch of data',
    empty: 'No forecast data yet',
    expected_total: 'Est. total yield',
    harvested: 'Harvested',
    remaining: 'Remaining',
    avg_price: 'Est. avg. price',
    price_market: "(today's market price)",
    price_default: '(reference price)',
    yuan_per_kg: 'CNY/kg',
    weekly_plan: 'View weekly plan →'
  },

  stock: {
    title: 'Stock alerts',
    hint: 'Supplies below minimum stock',
    ok: 'All supplies sufficiently stocked',
    left: '{n} {unit} left',
    min: 'Min {n} {unit}',
    expiring_title: 'Expiring / expired supplies (within 30 days)',
    expiry: 'Expires {date}'
  },

  msg: {
    task_done: 'Completed: {name}'
  }
}
export default {
  msg: {
    area_basis_planted: 'Based on actual planted area {n} mu',
    area_basis_farm: 'Based on farm area {n} mu',
    batch_required: 'Please create a batch first',
    date_weight_required: 'Please enter date and harvest weight',
    safety_owner: 'Treatments in this batch are still within the pre-harvest interval. Please confirm and resubmit, or check "Force submit"',
    safety_worker: 'Treatments in this batch are still within the pre-harvest interval. Farm owner approval is required before harvesting',
    saved_with_income: 'Saved; sales income generated',
    saved_unsold: 'Saved (unsold / no unit price, yield recorded only)',
    save_failed: 'Save failed',
    delete_confirm: 'Delete the harvest record of {date}?',
    delete_title: 'Delete confirmation',
    deleted: 'Deleted'
  },
  action: {
    new: '＋ Record harvest',
    edit: 'Edit',
    delete: 'Delete'
  },
  safety: {
    title: '⛔ Pre-harvest interval alert',
    hint: 'Some treatments in this batch have not yet reached their harvest-safe date',
    unlabeled: 'Not labeled',
    treated_on: 'Treated {date} · harvestable'
  },
  common: {
    owner: 'Farm owner'
  },
  stat: {
    total: { label: 'Total harvest', foot: 'Yield {yield} kg/mu ({basis})' },
    good_rate: { label: 'Pack-out rate', foot: 'Premium + standard / total harvest' },
    premium: { label: 'Premium fruit', foot: 'Share {pct}%' },
    culls: { label: 'Culls', foot: 'Can be handled separately' }
  },
  grade: {
    title: 'Grade breakdown'
  },
  daily: {
    title: 'Daily harvest curve',
    hint: 'Last 14 recorded days',
    empty: 'No harvest data yet',
    bar_title: '{date}: {kg} kg',
    summary_days: 'Total harvested over {n} days',
    summary_peak: 'Peak',
    peak_date: ' ({date})',
    summary_peak_day: 'Dark bar marks the peak day'
  },
  table: {
    title: 'Harvest details',
    hint: 'Recorded by variety and grade, for pack-out rate and yield analysis',
    no_variety: 'Unspecified variety',
    no_price: 'No unit price',
    forced_badge: '⚠ Forced',
    forced_title: 'Force-submitted by {by}',
    date: 'Date',
    variety: 'Variety',
    grade: 'Grade',
    weight: 'Weight (kg)',
    unit_price: 'Unit price (¥/kg)',
    channel: 'Destination / channel',
    settle: 'Settlement',
    customer: 'Customer',
    sales: 'Sales',
    income_generated: 'Generated',
    income_pending: 'Not generated',
    note: 'Note',
    actions: 'Actions'
  },
  empty: {
    hint: 'No harvest records yet. Tap "Record harvest" in the top-right to start'
  },
  dialog: {
    create_title: 'Record harvest',
    edit_title: 'Edit harvest record',
    cancel: 'Cancel',
    save: 'Save'
  },
  form: {
    date: 'Date',
    variety: 'Variety',
    variety_ph: 'No variety split',
    grade: 'Grade',
    weight: 'Weight (kg)',
    price: 'Unit price (¥/kg, optional)',
    settle: 'Settlement',
    settle_cash: 'Cash on delivery (income auto-recorded)',
    settle_credit: 'Credit (receivable)',
    settle_unsold: 'Unsold (yield only)',
    customer: 'Customer',
    customer_ph: 'e.g. Mr. Wang / supermarket',
    channel: 'Destination / channel',
    channel_ph: 'e.g. wholesale market / direct sales',
    hint_owner: 'Cash/credit auto-creates an income record (weight × unit price); unsold can be filled in later.',
    hint_worker: 'Workers record yield and grade only; the farm owner fills in price and settlement to avoid double entry.',
    safety_inline: '⚠️ Some treatments in this batch are still within the pre-harvest interval:',
    safety_ok_on: '(harvestable on {date})',
    force_confirm: 'I have checked the pesticide label and confirm force submission',
    force_worker_hint: 'Workers cannot force-submit; please ask the farm owner to confirm.',
    note: 'Note (optional)'
  }
}
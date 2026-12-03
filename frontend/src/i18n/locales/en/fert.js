export default {
  msg: {
    batch_required: 'Please create a batch first',
    date_required: 'Please select a date',
    saved: 'Saved',
    delete_confirm: 'Delete the fertigation record of {date}?',
    delete_title: 'Delete confirmation',
    deleted: 'Deleted'
  },
  action: {
    new: '＋ Record fertigation',
    edit: 'Edit',
    delete: 'Delete'
  },
  note: {
    soil: '🌱 Soil-grown tomatoes: focus on watering, base/top dressing, fertigation and foliar feed. EC / pH are optional—record them with a portable meter if available; otherwise log actual water, fertilizer and soil moisture.',
    recipes: '🧪 Homemade fertilizer recipes'
  },
  stat: {
    water: { label: 'Total water', foot: 'Summed separately by unit, never combined' },
    fert: { label: 'Total fertilizer', foot: 'Solid fertilizer estimated in kg' },
    counts: { label: 'Watering / fertilizing', unit: 'times', foot: 'Records in this batch' },
    last: { label: 'Last record', fallback: 'Fertigation', moisture: 'Soil moisture: {value}', none: 'No records yet' }
  },
  ec: {
    head: '🧪 Advanced fertigation data (optional for soil growing): avg EC',
    mid: '· avg pH',
    counts: '· EC {ec} readings / pH {ph} readings',
    stage_head: 'Estimated stage for this batch:',
    stage_planted: '(transplanted {date})',
    range: '· reference range {min}–{max} mS/cm',
    risk_high: '⚠ {value} exceeds the "{stage}" upper limit {max}: {reason}',
    risk_low: '⚠ {value} is below the "{stage}" lower limit {min}: {reason}',
    risk_ok: '✓ Within the "{stage}" reference range',
    guide_title: 'EC reference ranges and risk notes by stage',
    below_min: 'Below lower limit: ',
    above_max: 'Above upper limit: '
  },
  common: {
    unknown: 'Unknown'
  },
  calc: {
    title: '🧪 Dilution calculator',
    hint: 'For foliar feed / water-soluble fertilizer / pesticides',
    dilution: 'Dilution ratio',
    water: 'Water (L)',
    amount: 'Pesticide / fertilizer amount',
    hint_text: 'Example: 1000x dilution with 15L water → 15ml spray solution. Dissolve in a little water first, then top up; observe the pre-harvest interval after spraying.'
  },
  npk: {
    title: '🌱 Nutrient summary for this batch',
    hint: 'Estimated from usage quantity × nutrient content in inventory',
    n: 'N (nitrogen)',
    p: 'P₂O₅ (phosphorus)',
    k: 'K₂O (potassium)',
    hint_text: 'Includes {count} fertilizers with labeled nutrient content. Edit fertilizers in Inventory to fill in their N/P/K percentages.'
  },
  table: {
    title: 'Fertigation records',
    hint: 'Watering, base/top dressing, fertigation and foliar feed',
    hide_ec: 'Hide EC/pH',
    show_ec: 'Show EC/pH',
    date: 'Date',
    kind: 'Type',
    method: 'Method',
    water: 'Water',
    fert: 'Fertilizer',
    fert_type: 'Fertilizer type',
    formula: 'Fertilizer / formula',
    moisture: 'Soil moisture',
    note: 'Note',
    actions: 'Actions'
  },
  empty: {
    hint: 'No fertigation records yet. Tap "Record fertigation" in the top-right to start'
  },
  dialog: {
    create_title: 'Record fertigation',
    edit_title: 'Edit fertigation record',
    cancel: 'Cancel',
    save: 'Save'
  },
  form: {
    date: 'Date',
    kind: 'Type',
    method: 'Method',
    moisture: 'Soil moisture',
    water: 'Water',
    fert_type: 'Fertilizer type',
    fert_amount: 'Fertilizer amount (kg)',
    formula: 'Fertilizer name / formula',
    formula_ph: 'e.g. compound fertilizer 15-15-15, 2kg/mu / well-rotted organic fertilizer / high-K water-soluble fertilizer',
    note: 'Note (optional)',
    note_ph: 'e.g. light watering after top dressing / less on cloudy days / foliar spray',
    record_ec: 'Record EC / pH (optional; fill if you have a portable meter)',
    ec_hint: 'EC/pH testing is not required for soil growing; leave blank if you do not have a meter—it will not affect fertigation records or the N/P/K summary.',
    ec_label: 'EC (mS/cm)',
    ph_label: 'pH',
    worker_hint: 'For soil growing, just log actual watering, fertilizer and soil moisture; the farm owner fills in EC/pH as needed.'
  }
}
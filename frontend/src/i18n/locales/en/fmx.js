export default {
  hero: {
    hint1: 'Soil-first: fill in area and water per mu, and the system tells you <b>kg/mu/application</b> directly; anything over 4 kg/mu triggers a confirmation. Hydroponic examples are for reference only and cannot be applied as-is.',
    hint2: 'Ingredient amounts are in stock solution mg/L (=g per 1000L); a dilution factor N means 1 part stock made up to N parts final solution. Keep calcium and phosphorus/sulfur in separate A/B tanks.',
    new_soil: '＋ New soil recipe',
    new_hydro: '＋ Hydro ref',
    load_example: 'Load soil example'
  },
  readonly: {
    banner: '👀 You are a read-only member: you can view published recipes and the material library and work from the "operation card"; editing recipes requires a farm admin.'
  },
  tab: {
    recipes: 'Recipe library',
    materials: 'Materials ({n})'
  },
  search: {
    recipe: 'Search recipe / stage / soil or hydroponic',
    material: 'Search material / recipe / category'
  },
  count: {
    recipes: '{n} recipes in total · entries with the "Proven recipe" badge are published classic formulas (read-only); click "Load in editor" to adjust and save',
    materials: 'Showing {shown} types, {builtin} built-in; basal materials cannot go into drip lines and are hidden from recipe selection by default.'
  },
  oxide: {
    note: 'Site-wide, P, K, Ca and Mg are counted uniformly as oxides <b>P₂O₅ / K₂O / CaO / MgO</b> (matching fertilizer labels N-P₂O₅-K₂O); if the source gives elemental values, the recipe note will state "elemental basis". EC is a rough estimate from soluble salts, typically 10~20% below measured values.'
  },
  mode: {
    all: 'All',
    soil: 'Soil recipes',
    hydro: 'Hydro recipes'
  },
  note: {
    hydro: 'All entries below are hydroponic/substrate nutrient solutions expressed as final-solution mg/L. To use them in soil, click "Copy", switch the mode to "Soil fertigation/drip" in the editor, fill in area and water per mu, and the system converts to kg/mu.',
    soil: 'Below are soil fertigation/drip recipes with results in kg per mu per application; a warning appears above 4 kg/mu/application. Hydroponic solutions are not included here.'
  },
  empty: {
    no_recipes: 'No recipes yet. ',
    owner_hint: 'Create a soil recipe first, or load the example and adjust it.',
    reader_hint: 'Recipes will appear here once a farm admin publishes them.',
    new_soil: 'New soil recipe',
    load_example: 'Load soil example (1 mu, 6 m³)'
  },
  tag: {
    soil: 'Soil',
    hydro: 'Hydro ref',
    hydro_pure: 'Hydroponic',
    approved: 'Published',
    draft: 'Draft',
    preset: 'Proven recipe',
    builtin: 'Built-in',
    basal: 'Basal',
    tank: 'Tank {t}'
  },
  card: {
    per_mu: 'Per mu per application',
    mu_area: '{n} mu × {w} m³/mu',
    final_ec: 'Final solution EC',
    total_input: 'Total input',
    grade: 'Blend grade',
    dilution: 'Diluted ×{n}',
    more_detail: 'View trial background & use cases →',
    more_warnings: '; {n} more',
    op_card: 'Operation card',
    load_editor: 'Load in editor',
    edit: 'Edit',
    copy: 'Copy',
    publish: 'Publish',
    unpublish: 'Unpublish',
    history: 'History',
    delete_short: 'Del'
  },
  mat: {
    name: 'Material',
    profile_title: 'Click to view material profile: CAS / background / use cases',
    formula: 'Formula / grade',
    category: 'Category',
    applicable: 'Use',
    n_forms: 'N forms NO₃/NH₄/amide',
    micro_pct: 'Micronutrients %',
    solubility: 'Solubility',
    action: 'Actions',
    show_basal: 'Show basal materials',
    custom: '＋ Custom material'
  },
  edit: {
    title: 'Edit recipe',
    back: '← Back',
    tip: 'Click "Save recipe" at the bottom-right when done; leaving directly will discard unsaved content'
  },
  new: {
    title: 'New recipe'
  },
  hydro_banner: '🧪 Hydroponic reference mode: these are nutrient solution concentrations for reference, <b>not directly usable as soil fertigation</b>. For soil, switch to "Soil" and fill in area / water per mu.',
  form: {
    name: 'Recipe name',
    name_ph: 'e.g. High-K fertigation for fruit swelling',
    stage: 'Growth stage',
    mode: 'Mode',
    mode_soil: 'Soil fertigation/drip',
    apply: 'Application method',
    water_l: 'Mixing/final water (L)',
    dilution: 'Dilution factor (1=direct)',
    area: 'Application area (mu)',
    water_per_mu: 'Water per mu (m³)',
    plants: 'Plants per mu (optional)',
    freq_days: 'Interval (days)',
    tolerance: 'Target tolerance (%)',
    note: 'Note',
    note_ph: 'e.g. drip at fruiting stage, split into two applications'
  },
  summary: {
    per_mu: 'Per mu per application',
    tank: 'Whole tank',
    per_plant: 'Per plant',
    per_plant_small: 'at {n} plants/mu',
    ec_est: 'EC estimate',
    soluble: 'Soluble salts {v} g/L',
    final_ec: 'Final EC estimate'
  },
  target: {
    head: 'Target levels (final applied solution mg/L)',
    hint: 'Water Ca/Mg is deducted from targets; S has no target and only shows the actual value',
    use_stage: 'Use stage reference',
    micro_collapse: 'Collapse micronutrients',
    micro_expand: 'Expand micronutrients (advanced)',
    range: 'Range {min}~{max}',
    s_note: 'Actual S {v} mg/L, brought in by potassium/magnesium sulfate etc.; not used for target compliance.'
  },
  context: {
    head: 'Water / soil baseline (optional, advanced)',
    collapse: 'Collapse',
    expand: 'Expand',
    water_ca: 'Water CaO (mg/L)',
    water_mg: 'Water MgO (mg/L)',
    water_hco3: 'Water HCO₃⁻ (mg/L)',
    water_ec: 'Water EC (mS/cm)',
    soil_p: 'Soil avail. P (mg/kg, ref.)',
    soil_k: 'Soil avail. K (mg/kg, ref.)',
    soil_ec: 'Soil EC (mS/cm, ref.)',
    hint: 'After filling in water Ca/Mg, targets automatically deduct the water portion to avoid double-adding Ca/Mg; soil P/K/EC serves as a reminder reference only and is not auto-deducted.'
  },
  editor: {
    head: 'Ingredient amounts (stock solution mg/L)',
    hint: 'Only drip-compatible materials are shown by default; amounts recalculate automatically when adjusted',
    select_ph: 'Select material (searchable)',
    material_opt: '{name} ({n}-{p}-{k})',
    add: 'Add material',
    solve: 'Solve from targets',
    amount: 'Amount mg/L',
    empty: 'No materials added yet; use "Solve from targets" to start a recipe quickly.'
  },
  result: {
    head: 'Result (final applied solution)',
    grade: 'Blend grade {v}',
    total: 'Total input {v} g/L',
    soluble: 'Soluble salts {v} g/L',
    stock: 'Stock {v} g/L',
    target_range: 'Target {min}~{max}',
    s_only: 'S sulfur (display only)',
    from_mats: 'from materials',
    amide_n: 'Amide N',
    nh4_pct: 'NH₄ share',
    tank_a: 'Tank A (mainly calcium/nitrates)',
    tank_b: 'Tank B (mainly P/S/micronutrients)',
    none: 'None',
    tank_total: 'Total {v} g',
    dry_head: 'Blend grade (like a compound fertilizer label)',
    dry_tail: '(by total material weight; relevant for dry premixing)'
  },
  common: {
    cancel: 'Cancel',
    close: 'Close'
  },
  footer: {
    save: 'Save recipe'
  },
  matdlg: {
    title_edit: 'Edit material',
    title_new: 'New custom material',
    name: 'Material name',
    name_ph: 'e.g. Calcium nitrate / a brand of water-soluble fertilizer',
    formula: 'Formula / grade',
    formula_ph: 'e.g. Ca(NO₃)₂·4H₂O / 15-15-15',
    category_ph: 'e.g. N fertilizer / compound / micronutrients',
    state: 'State',
    solid: 'Solid',
    liquid: 'Liquid',
    use_method: 'Use methods',
    high: 'High',
    mid: 'Medium',
    low: 'Low',
    purity: 'Purity / active content (%)',
    source: 'Basis / source',
    source_ph: 'Label / national standard / test report',
    nutrient_hint: 'Nutrient contents are mass percentages; total N is the combined figure, split below into nitrate/ammonium/amide. Fill 0 for items not present.',
    no3_n: 'Nitrate N (%)',
    nh4_n: 'Ammonium N (%)',
    amide_n: 'Amide N (%)',
    save: 'Save material'
  },
  detail: {
    title: 'Recipe detail',
    source_label: 'Source: '
  },
  opcard: {
    title: 'Recipe operation card',
    bg_title: 'Recipe background & use cases',
    source: 'Source: {v}',
    big_soil_small: '{n} mu × {w} m³/mu · {t} kg in total',
    big_hydro_small: 'Whole tank {t} kg / {l} L',
    step1: '1. Dissolve the materials separately in tanks A and B; do not mix calcium with phosphorus/sulfur first.',
    step2_dilute: '2. After A/B are dissolved separately, top up the stock with water to {d} L, then dilute to {f} L.',
    step2_direct: '2. After A/B are dissolved separately, add water to {f} L.',
    step3: '3. Apply: {m}; {freq}.',
    freq_days: 'about once every {n} days',
    freq_as_needed: 'apply as needed',
    step4: '4. Mix fresh and use immediately; trial on a small area first and scale up only after 24 h without phytotoxicity/salt damage.',
    export_csv: '⬇ Export CSV',
    print: 'Print / screenshot'
  },
  history: {
    title: 'Recipe version history',
    version: 'Version',
    by: 'Modified by',
    time: 'Time',
    status: 'Status',
    per_mu: 'kg per mu',
    empty: 'No version history yet'
  },
  profile: {
    title: '{name} · Material profile',
    solubility_v: 'Solubility {v}',
    builtin_ref: 'Built-in reference',
    cas: 'CAS no.',
    cas_custom: '— (custom material; check the package)',
    nutrient_pct: 'Nutrients %',
    background: 'Origin & background',
    scenes: 'Suitable use scenarios',
    empty_hint: 'Custom materials have no profile yet; you can note the CAS number and scope from the package in the remark field.',
    empty: 'No materials match the current filters.',
  },
  cat: {
    all: 'All',
    nitrogen: 'N fertilizer',
    phosphorus: 'P fertilizer',
    potassium: 'K fertilizer',
    calcium: 'Ca fertilizer',
    magnesium: 'Mg fertilizer',
    compound: 'Compound/water-soluble',
    micro: 'Micronutrients',
    organic: 'Organic',
    other: 'Other'
  },
  tagopt: {
    fertigation: 'Drip/fertigation',
    basal: 'Basal',
    foliar: 'Foliar',
    drip: 'Drip'
  },
  csv: {
    filename: 'Recipe_{name}.csv',
    recipe: 'Recipe',
    stage: 'Stage',
    mode: 'Mode',
    status: 'Status',
    version: 'Version',
    area: 'Area (mu)',
    water_per_mu: 'Water per mu (m³)',
    per_mu: 'Per mu per application (kg)',
    tank: 'Whole tank (kg)',
    ec_est: 'EC est.',
    grade: 'Blend grade',
    material: 'Material',
    amount: 'Amount (mg/L)',
    ab_tank: 'A/B tank',
    result: 'Final concentration',
    actual: 'Actual (mg/L)',
    target: 'Target (mg/L)',
    min: 'Min',
    max: 'Max',
    grade_pct: 'Blend grade (%)',
    tank_a: 'Tank A',
    tank_b: 'Tank B',
    warnings: 'Warnings'
  },
  msg: {
    stage_applied: 'Stage reference targets applied',
    preview_failed: 'Preview calculation failed',
    select_material: 'Please select a material',
    amount_required: 'Please enter an amount',
    basal_confirm: 'This is a basal material (e.g. lime/gypsum/superphosphate/ordinary compound fertilizer) and cannot go into drip lines. Add it anyway?',
    basal_title: 'Basal material notice',
    solve_partial: 'Solved from targets; some elements could not fully match, check the residual hints',
    solve_done: 'Ingredient amounts solved from targets',
    solve_failed: 'Solve failed',
    preset_loaded: 'Proven recipe loaded; adjust it to your water quality and stage, then save it as a farm recipe',
    example_name: 'Soil fertigation example (1 mu × 6 m³, solved from targets)',
    example_note: 'Example solved from targets; the system flags it as over 4 kg/mu/application. Adjust to your soil, variety and water volume.',
    example_loaded: 'Soil example loaded; watch the over-limit hint and adjust to your actual soil',
    name_required: 'Please enter a recipe name',
    items_required: 'Add at least one material',
    over_limit_msg: 'Currently {v} kg/mu/application, above the soil guideline limit of 4 kg/mu. Save anyway?',
    over_limit_title: 'Amount over limit',
    over_limit_confirm: 'Save anyway',
    over_limit_cancel: 'Back to adjust',
    saved: 'Recipe saved; visible to workers once published',
    save_failed: 'Save failed',
    copied: 'Recipe copied',
    published: 'Published; workers can see it now',
    unpublished: 'Unpublished; hidden from workers',
    preset_no_delete: 'Built-in proven recipes cannot be deleted; use "Copy" to create your own version',
    delete_recipe_confirm: 'Delete recipe "{name}"? Its version history will be deleted as well.',
    delete_recipe_title: 'Delete recipe',
    deleted: 'Deleted',
    my_adjust_suffix: ' (my adjustments)',
    copy_suffix: ' (copy)',
    export_csv: 'Recipe CSV exported',
    material_name_required: 'Please enter a material name',
    material_saved: 'Material saved',
    delete_material_confirm: 'Delete custom material "{name}"? Saved recipes keep the snapshot from when they were saved.',
    delete_material_title: 'Delete material'
  }
}
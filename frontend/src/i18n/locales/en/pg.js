export default {
  subtitle: 'TOMGRO / TOMSIM / AquaCrop tomato growth models · explore potential yields under an ideal constant climate',
  model: {
    tomgro: 'TOMGRO (simplified 5-state)',
    tomsim: 'TOMSIM (sink-strength allocation)',
    aquacrop: 'AquaCrop (FAO water productivity)'
  },
  scenarioLabel: 'Scenarios:',
  scenario: {
    base: 'Baseline',
    winter: 'Winter low light',
    co2: 'CO2 enrichment',
    summer: 'Summer heat'
  },
  action: {
    resetDefaults: 'Reset defaults',
    run: '▶ Run simulation',
    dailyChart: '📈 Daily curves',
    exportCsv: '⬇ Export CSV',
    close: 'Close'
  },
  title: {
    params: '⚙️ Parameters',
    summary: '📊 Simulation summary',
    refs: '📚 Model sources & simplification notes'
  },
  group: {
    env: 'Environmental drivers',
    model: 'Model parameters'
  },
  summaryHint: 'Potential yields under a constant ideal climate, generally higher than actual production',
  summary: {
    nodes: 'Total nodes',
    lai: 'LAI',
    dm_total: 'Total dry matter g/m²',
    fruit_dm: 'On-plant fruit dry matter g/m²',
    ripe_dm: 'Ripe/harvested fruit dry matter g/m²',
    hi_onplant: 'Harvest index HI (on-plant / total dry matter)',
    hi_harvested: 'Harvest index HI (harvested / total dry matter)',
    fruit_fresh_gm2: 'Fresh fruit g/m²',
    fruit_fresh_tha: 'Fresh fruit yield t/ha',
    trusses: 'Trusses on plant',
    fruit_dm_on_plant: 'On-plant fruit dry matter g/m²',
    yield_tha: 'Fresh fruit yield t/ha',
    cc_final: 'Final canopy cover CC (%)',
    yield_dm: 'Dry matter yield g/m²'
  },
  series: {
    LAI: 'Leaf area index',
    N: 'Node number',
    Wleaf: 'Leaf dry weight',
    Wstem: 'Stem dry weight',
    Wfruit: 'On-plant fruit dry weight',
    WfruitRipe: 'Ripe fruit dry weight',
    DMtotal: 'Total dry matter',
    trusses: 'Trusses on plant',
    growingFruits: 'Growing fruits',
    DMleaf: 'Leaf dry matter',
    DMstem: 'Stem dry matter',
    DMfruit: 'On-plant fruit dry matter',
    DMripe: 'Harvested fruit dry matter',
    fruitFraction: 'Fruit sink share',
    CC: 'Canopy cover CC (%)',
    Tr: 'Transpiration Tr (mm/d)',
    Ks_sto: 'Stomatal stress coefficient Ks',
    Dr: 'Root-zone water depletion (mm)',
    Biomass: 'Cumulative biomass (g/m²)',
    HI: 'Harvest index HI (%)',
    Yield: 'Dry matter yield (g/m²)'
  },
  chart: {
    dirty: '⚠ Parameters changed — curves still show results from the previous run. Please run again.',
    axisRight: 'Counts / index ⟂',
    day: 'Day {n}',
    hoverLine: '{label}: {v}',
    empty: 'Run a simulation first to see curves'
  },
  msg: {
    runFailed: 'Simulation failed',
    runFirst: 'Run a simulation first, then view daily curves'
  },
  refs: {
    lead1: 'This page is an ',
    tool: 'independent scientific exploration tool',
    lead2: ': values are ',
    potential: 'potential yields',
    tail: ' under a constant ideal climate (no pests, stress or seasonal variation). They are generally higher than actual production, are not linked to farm records and do not substitute real yield forecasts. Parts where published literature provides no full parameter table (e.g. leaf-level photosynthesis details) are adapted from related-literature anchors and annotated item by item. Series marked with ⟂ in the chart use the right axis (counts/index); the others use the left axis (g/m²).'
  },
  // The backend /model_playground/meta returns Chinese parameter names and
  // descriptions (the backend is the data source and is not translated). The
  // frontend maps them by parameter key. Unknown keys fall back to the backend
  // text, so no bare key or blank label is ever shown.
  param: {
    temp_mean: 'Mean daily temperature',
    radiation: 'Daily total radiation',
    co2: 'CO2 concentration',
    density: 'Planting density',
    days: 'Simulation days',
    nm: 'Max node appearance rate Nm',
    tb: 'Base temperature for development Tb',
    topt: 'Lower optimum development temperature',
    tmax_dev: 'Upper limit development temperature',
    n_total: 'Total nodes (pruned)',
    n_ff: 'Nodes to first truss NFF',
    sla0: 'Initial specific leaf area SLA',
    sla_min: 'Late-stage specific leaf area SLA',
    amax_leaf: 'Max leaf assimilation rate',
    eff: 'Initial light-use efficiency slope',
    k_ext: 'Extinction coefficient k',
    maint_leaf: 'Leaf maintenance respiration coefficient',
    maint_stem: 'Stem maintenance respiration coefficient',
    maint_root: 'Root maintenance respiration coefficient',
    maint_fruit: 'Fruit maintenance respiration coefficient',
    lai_cap: 'LAI senescence trigger threshold',
    tt_ripe: 'Fruit ripening thermal time',
    lai_max: 'Max leaf area index',
    cf: 'Assimilate-to-dry-matter conversion efficiency',
    veg_sink: 'Vegetative sink strength (constant)',
    truss_interval_20: 'Truss interval at 20℃',
    fruits_per_truss: 'Fruits per truss',
    pgr_fruit_20: 'Potential fruit growth rate at 20℃',
    tt_fruit: 'Fruit growth thermal time',
    dmc: 'Fruit dry-matter content',
    et0: 'Reference evapotranspiration ET₀',
    irrigation: 'Irrigation supply',
    soil_taw: 'Root-zone available water TAW',
    tbase: 'Base temperature Tbase',
    tupper: 'Upper temperature Tupper',
    cc0: 'Initial canopy cover CC₀',
    ccx: 'Max canopy cover CCx',
    cgc: 'Canopy growth coefficient CGC',
    cdc: 'Canopy decline coefficient CDC',
    wp_star: 'Normalized water productivity WP*',
    hi0: 'Reference harvest index HI₀',
    days_to_flowering: 'Days to flowering',
    days_to_senescence: 'Days to start of senescence',
    days_to_maturity: 'Days to maturity',
    kcb_max: 'Max basal crop coefficient Kcb',
    p_exp: 'Canopy expansion stress threshold p',
    p_sto: 'Stomatal closure stress threshold p',
    p_sen: 'Senescence stress threshold p'
  },
  paramDesc: {
    temp_mean: 'Constant-temperature assumption (simplified: daily temperature held fixed)',
    radiation: 'Typical measured range in greenhouses: 5~25',
    co2: 'CO2 enrichment boosts photosynthesis with a saturating response',
    density: 'Affects the LAI→dry-matter conversion',
    days: 'Number of days simulated under a constant climate',
    nm: 'Jones 1999 dN/dt=Nm·f(T); De Koning 1994: about 0.2 leaves/day at 12℃, about 0.5 at optimum',
    tb: '',
    topt: 'Full-speed development over topt~topt+4℃, then declining with temperature',
    tmax_dev: '',
    n_total: 'Pruned indeterminate-growth basis',
    n_ff: 'Jones 1999: NFF=22 nodes (first truss flowering)',
    sla0: 'Tomato seedling SLA about 300~350 cm²/g, declining over the season (adapted)',
    sla_min: '',
    amax_leaf: '≈34 kg CO2/ha/h (SUCROS-family tomato basis, same order as Heuvelink 1999)',
    eff: 'SUCROS-family ε=0.45~0.5',
    k_ext: 'Tomato canopy (Heuvelink 1999 basis)',
    maint_leaf: 'SUCROS family (Spitters et al. 1989)',
    maint_stem: '',
    maint_root: '',
    maint_fruit: '',
    lai_cap: 'Above the threshold, old leaves senesce faster each day (asymptotically converging near the threshold); part of the dry matter is reallocated to fruit (adapted)',
    tt_ripe: 'Ripens in about 55~60 days at 20℃ → 1100~1200℃·d (De Koning 1994 order)',
    lai_max: 'In TOMSIM, LAI results from leaf dry weight × SLA and the pruning strategy; a cap value is used here (adapted)',
    cf: 'Heuvelink 1999: net assimilation ×0.71 converted to dry matter',
    veg_sink: 'TOMSIM 1.0 uses a constant vegetative sink strength (Bertin & Heuvelink 1993)',
    truss_interval_20: 'Tomato produces about one truss every 9 days at 20℃, scaled proportionally with temperature (De Koning 1994 basis)',
    fruits_per_truss: '',
    pgr_fruit_20: 'Round-tomato order (De Koning 1994)',
    tt_fruit: 'Harvest in about 55~60 days at 20℃ → 1100~1200℃·d',
    dmc: 'Tomato fruit dry matter is about 5~6%',
    et0: 'Typical greenhouse 3~6 mm/d',
    irrigation: '0 = fully rainfed (simulates water stress)',
    soil_taw: 'Total available soil water',
    tbase: 'FAO default tomato Tbase≈10℃',
    tupper: '',
    cc0: 'Canopy cover fraction at emergence (0.5%)',
    ccx: 'Typical tomato 0.79~0.90 (Cheng 2026 / IJABE calibration)',
    cgc: 'Typical tomato 0.07~0.15/day (AquaCrop-OSPy calibration)',
    cdc: 'Tomato calibration 9.2%/day (Yersaw 2024)',
    wp_star: 'FAO default tomato 15 g/m² (C3 range 13~18, Yersaw 2024 calibration)',
    hi0: 'FAO default tomato HI0 ≈ 50%',
    days_to_flowering: '',
    days_to_senescence: '',
    days_to_maturity: '',
    kcb_max: 'FAO tomato Kcb mid ≈ 1.0~1.15',
    p_exp: 'Canopy expansion is limited once soil depletion exceeds p (AquaCrop tomato p_exp≈0.14)',
    p_sto: 'AquaCrop tomato p_sto≈0.50',
    p_sen: 'AquaCrop tomato p_sen≈0.55'
  },
  // Model structure notes (backend `notes` are Chinese), mapped by model key.
  // Unknown models fall back to the backend text.
  modelNotes: {
    tomgro: 'Structure follows the reduced Jones et al. 1999 model (dN/dt=Nm·f(T), 5 state variables); the original photosynthesis is leaf-level C3, here replaced by a SUCROS-style canopy negative-exponential light response (adapted and annotated); allocation coefficients shift linearly with development stage DS, anchored to a harvest index of ~0.7.',
    tomsim: 'Structure follows Heuvelink 1995/1999: Pgc (canopy assimilation) − Rm (Q10=2 maintenance respiration) → ×0.71 → sink-strength allocation (constant vegetative sink, fruit sink = Σ fruit number × potential fruit growth rate f(T)); roots ignored (original basis); LAI/pruning are adapted items.',
    aquacrop: 'Structure follows Steduto/Raes 2009: B = WP* × Σ(Tr/ET₀) (the core normalized water productivity equation); two-stage canopy development (exponential → compensating) + CDC decline; Ks stress-coefficient system (expansion/stomatal/senescence); root-zone water balance simplified to a single layer, Kcb constant over the season, HI linear buildup (adapted and annotated). irrig=0 simulates full rainfed yield loss. In AquaCrop, temperature drives GDD development rate; this implementation uses a calendar-day mode, so temperature does not directly affect photosynthesis (adapted basis — adjust ET₀/irrigation to explore water stress).'
  },
  ref: {
    tomgro: {
      1: 'Jones, J.W., Kenig, A., Vallejos, C.E. (1999). Reduced state-variable tomato growth model. Trans. ASAE 42(1):255-265. (dN/dt = Nm·f(T), 5 state variables)',
      2: 'De Koning, A.N.M. (1994). Leaf appearance rate rises linearly with temperature (about 0.2 leaves/day at 12℃), cited via Boote et al. 2012.'
    },
    tomsim: {
      1: 'Heuvelink, E. (1999). Evaluation of a dynamic simulation model for tomato crop growth and development, TOMSIM. Annals of Botany 83:417-425. (×0.71 conversion efficiency after Pgc−Rm)',
      2: 'Heuvelink, E. (1996). Dry matter partitioning in tomato: validation of a dynamic simulation model. Annals of Botany 77:71-80. (sink-strength partitioning hypothesis)',
      3: 'Bertin, C., Heuvelink, E. (1993). Dry-matter production in a tomato crop: comparison of two simulation models. J. Hortic. Sci. (TOMSIM constant vegetative sink; both models share the same Rm/conversion-efficiency basis)',
      4: 'Spitters, C.J.T. et al. (1989). SUCROS-family parameters (maintenance respiration coefficients, Q10=2, extinction coefficient).'
    },
    aquacrop: {
      2: 'FAO AquaCrop Reference Manual v7.3, Chapter 3 (CC/CGC/CDC/WP*/HI0/Ks equations and parameters)',
      3: 'Yersaw et al. (2024). Performance Evaluation of AquaCrop Model of Tomato under Stage-Wise Deficit Irrigation. (tomato calibration WP*=15 g/m², CDC=9.2%/day)'
    }
  }
}
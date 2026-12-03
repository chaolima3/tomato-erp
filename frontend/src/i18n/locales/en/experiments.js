export default {
  msg: {
    fillExpName: 'Please enter the experiment name',
    fillTrtName: 'Please enter the treatment name',
    fillPlotCode: 'Please enter the plot code',
    pickPlot: 'Please select a plot',
    fillDateValue: 'Please fill in the date and value',
    partialPhotoFail: 'Some photos failed to upload',
    saved: 'Saved',
    saveFail: 'Failed to save',
    confirmRecycle: 'Move experiment "{name}" to the recycle bin? A full CSV backup is exported first; treatments, plots, observations and photos are kept and can be restored.',
    recycleTitle: 'Move to recycle bin',
    recycled: 'Moved to recycle bin, full backup exported',
    restored: 'Experiment restored',
    confirmHardDelete: 'Permanently delete experiment "{name}"? Treatments, plots, observations and photos will be deleted forever.',
    hardDeleteTitle: 'Delete permanently',
    hardDeleteBtn: 'Delete forever',
    hardDeleted: 'Permanently deleted',
    confirmDeleteTrt: 'Delete treatment "{name}"? Its plots and observation records will be deleted too.',
    deleteTitle: 'Confirm deletion',
    deleted: 'Deleted',
    addTrtFirst: 'Add a treatment first',
    fillPrefixCount: 'Please fill in the code prefix and count',
    plotsGenerated: 'Plots generated',
    confirmDeletePlot: 'Delete plot "{code}"? Its observation records will be deleted too.',
    lockedWarn: 'Experiment completed and locked; set it back to "ongoing" first',
    generatedByReps: 'Generated {n} plots by replication (block = replication index)',
    plotsComplete: 'Plots are already complete, nothing to generate',
    lockedNoShuffle: 'Experiment completed; cannot reshuffle',
    hasObsWarn: 'Observations exist; reshuffling would misalign old observations with plot order. Export and clear observations first',
    needTwoPlots: 'At least 2 plots are required',
    confirmRandomize: 'Randomize within blocks (each treatment gets one plot per block); the seed is saved and results are reproducible.',
    randomizeTitle: 'Randomize',
    randomized: 'Randomized (seed {seed}, reproducible)',
    confirmClone: 'Clone the design of "{name}"? A new experiment with treatments and plots is created; observations are not copied.',
    cloneTitle: 'Clone design',
    cloned: 'Experiment design cloned',
    genPlotsFirst: 'Generate plots first',
    fillDateMetric: 'Please fill in the date and metric',
    fillAtLeastOne: 'Fill in a value for at least one plot',
    batchObsSaved: '{n} plots recorded',
    batchObsSkipped: ', {n} duplicates skipped',
    obsExported: 'Observation CSV exported',
    fullExported: 'Full experiment CSV exported',
    confirmDeleteObs: 'Delete this observation record? (linked photos are deleted too)',
    improveDown: 'Down {v}%',
    improveUp: 'Up {v}%'
  },
  action: {
    new: '＋ New experiment', addTrt: '＋ Treatment', genAllPlots: 'Generate all plots', randomize: 'Randomize',
    clone: 'Clone design', edit: 'Edit', delete: 'Del', recycle: 'Move to recycle bin',
    collapse: 'Collapse', expand: 'Expand', viewResult: 'View results', generate: 'Generate'
  },
  empty: '🧪 No experiment plans yet. Tap "New experiment" at the top right to design a controlled experiment',
  line: {
    purpose: 'Purpose: {text}',
    hypothesis: 'Hypothesis: {text}',
    seed: 'Randomization archived: seed {seed}',
    locked: '🔒 Completed: treatments, plots and observations are locked; tap "Edit" to change the conclusion or reopen.',
    conclusion: 'Conclusion: {text}'
  },
  tag: { control: 'Control', experiment: 'Treatment' },
  trt: {
    reps: '{n} reps',
    descPrefix: 'Method: {text}',
    extraCost: 'Extra input {amount}/plot',
    plotsPrefix: 'Plots: {codes}',
    empty: 'No treatments yet. Tap "＋ Treatment" to add control and treatment groups'
  },
  sec: {
    plotsTitle: '📌 Plots ({n})', genBtn: 'Batch generate', addBtn: 'Add manually',
    obsTitle: '📝 Observations ({n})', obsAddBtn: '＋ Record', batchBtn: 'Batch entry',
    obsExportBtn: 'Export obs CSV', fullExportBtn: 'Export full CSV',
    obsMore: 'Showing the latest 8 of {n} records', cmpTitle: '📊 Result comparison',
    obsMediaTitle: 'Observation photos'
  },
  table: {
    code: 'Code', treatment: 'Treatment', block: 'Block', plants: 'Plants', location: 'Location', area: 'Area (㎡)',
    actions: 'Actions', date: 'Date', plot: 'Plot', metric: 'Metric', value: 'Value', photos: 'Photos', note: 'Note'
  },
  agg: { latest: 'Latest', sum: 'Sum', avg: 'Average', auto: 'Auto by metric' },
  cmp: {
    modePh: 'Aggregation', rangeSep: 'to', startPh: 'Start date', endPh: 'End date', pricePh: 'Unit price (yuan/kg)',
    priceHint: 'The unit price is used to estimate per-mu revenue / net return',
    noData: 'No observation data yet. Record a few plots with "＋ Record" first',
    unitWarnPrefix: '⚠️ Inconsistent metric units: ',
    unitWarnItem: '{metric} ({units}) ',
    unitWarnSuffix: '. Unify units before comparing.',
    multiControlWarn: '⚠️ Multiple control groups detected; only the first control group is used as the baseline.',
    currentMetric: 'Metric: {metric} ({unit})',
    noUnit: 'no unit',
    dataRange: '· data range {from} ~ {to}',
    plotsPrefix: 'Plots: {values}',
    sampleInfo: '· sample {n}/{total} plots',
    onePlotWarn: 'Only 1 plot has data; error cannot be estimated. At least 3 replications are recommended.',
    extraCostPerMu: 'Extra input {amount}/mu ({perPlot} yuan/plot, prorated over {area}㎡)',
    yieldCost: 'Yield {yield} kg/mu · per-mu cost {cost}',
    revenueNet: '· revenue {revenue} · net return {net}',
    vsControl: '· vs CK net gain {diff}/mu',
    modeNote: 'Aggregation: {mode}; auto mode follows the metric dictionary (yield summed, fruit weight / disease index latest). Percentages relative to the control are labeled.',
    sigYes: 'Significant',
    sigNo: 'Not significant',
    baseline: 'Baseline'
  },
  recycle: {
    title: '🗑️ Recycle bin ({n})',
    deletedAt: ' · deleted {date}',
    restoreBtn: 'Restore',
    hardDeleteBtn: 'Delete forever'
  },
  dialog: {
    expEdit: 'Edit experiment', expNew: 'New experiment',
    trtEdit: 'Edit treatment', trtNew: 'Add treatment',
    plotEdit: 'Edit plot', plotNew: 'Add plot',
    obsEdit: 'Edit observation', obsNew: 'Record observation'
  },
  dlg: {
    exp: {
      nameLabel: 'Experiment name', namePh: 'e.g. Effect of fertilizer rate on tomato yield',
      purposeLabel: 'Purpose', purposePh: 'e.g. Find the best fertilizer rate',
      hypothesisLabel: 'Hypothesis (optional)', hypothesisPh: 'e.g. Extra potassium raises fruit weight and pack-out',
      batchLabel: 'Linked batch (optional)', noBatch: 'None',
      designLabel: 'Design', statusLabel: 'Status',
      startLabel: 'Start date', endLabel: 'End date',
      conclusionLabel: 'Conclusion / advice (optional)', conclusionPh: 'Fill in after the experiment: which treatment was best, worth adopting?',
      noteLabel: 'Note (optional)'
    },
    trt: {
      nameLabel: 'Treatment name', namePh: 'e.g. Control / T1: low fertilizer',
      typeLabel: 'Type', descLabel: 'Method', descPh: 'e.g. No fertilizer / 50g compound fertilizer per plant',
      repsLabel: 'Replications', costLabel: 'Extra input (yuan/plot, optional)', noteLabel: 'Note (optional)'
    },
    plot: {
      treatmentLabel: 'Treatment', codeLabel: 'Plot code', codePh: 'e.g. CK-1',
      locationLabel: 'Location (optional)', locationPh: 'e.g. east side of bed 3',
      blockLabel: 'Block (for randomized blocks)', plantsLabel: 'Plants (optional)',
      areaLabel: 'Area (㎡, optional)', noteLabel: 'Note (optional)'
    },
    obs: {
      dateLabel: 'Date', plotLabel: 'Plot', plotOption: '{code} ({trt})',
      metricLabel: 'Metric', unitLabel: 'Unit', valueLabel: 'Value', noteLabel: 'Note (optional)',
      addPhotoBtn: '📷 Add photos', pickedPhotos: '{n} selected'
    }
  },
  batchDlg: {
    title: 'Batch observation entry',
    dateLabel: 'Date', metricLabel: 'Metric', unitLabel: 'Unit', noteLabel: 'Note (optional)',
    hint: 'Only plots with a value are saved; empty means not measured this time. Attach photos later via "＋ Record".',
    noPlots: 'This experiment has no plots yet'
  },
  genDlg: {
    title: 'Batch-generate plots',
    treatmentLabel: 'Treatment', prefixLabel: 'Code prefix', prefixPh: 'e.g. CK / T1', countLabel: 'Count',
    hint: 'Will generate {prefix}-1 ~ {prefix}-{count} (existing codes are skipped); you can fill in location details afterwards.'
  },
  file: {
    obsPrefix: 'Trial_', obsSuffix: '_observations.csv',
    fullPrefix: 'Trial_', fullSuffix: '_full.csv'
  },
  csv: {
    experiment: 'Experiment', purpose: 'Purpose', hypothesis: 'Hypothesis', design: 'Design', status: 'Status',
    start: 'Start', end: 'End', conclusion: 'Conclusion', note: 'Note',
    treatment: 'Treatment', isControl: 'Control?', reps: 'Replicates', inputCost: 'Extra cost (yuan/plot)',
    method: 'Method', yes: 'Yes', no: 'No',
    plot: 'Plot', block: 'Block', plants: 'Plants', area: 'Area (m²)', location: 'Location',
    date: 'Date', metric: 'Metric', value: 'Value', unit: 'Unit'
  },
  actions: { cancel: 'Cancel', save: 'Save' }
}
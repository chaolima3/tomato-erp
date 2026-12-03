export default {
  title: 'Spray Calculator',
  titleHint: 'Dilution / per-mu / active ingredient / ppm · dose per tank',
  mode: {
    times: { label: 'By dilution ratio', hint: 'Label says "dilute 1000×"' },
    per_mu: { label: 'By product / mu', hint: 'Label says "30 g product / mu"' },
    per_mu_ai: { label: 'By active ingredient / mu', hint: 'Label says "3 g a.i. / mu"' },
    ppm: { label: 'By spray ppm', hint: 'Label says "100 ppm active concentration"' }
  },
  field: {
    conc: 'Active ingredient content',
    concRequired: ' (required in this mode)',
    concOptional: ' (optional, used to show ppm)',
    times: 'Dilution ratio (e.g. 1000×)',
    perMu: 'Product (g or mL / mu)',
    perMuAi: 'Active ingredient (g / mu)',
    ppm: 'Target active concentration (ppm = mg/L)',
    tankL: 'Water per tank (L)',
    waterPerMu: 'Water per mu (L/mu)',
    mu: 'Area (mu)'
  },
  stat: {
    perTank: 'Product per tank ({tankL}L water)',
    gramUnit: 'g (read as mL for liquids)',
    perTankFoot: 'Double dilution: half-fill the tank with water, dissolve the product, then top up',
    ppm: 'Active concentration of the spray',
    ppmFoot: 'Fill in the active ingredient content first',
    tanksPerMu: 'Tanks per mu',
    tankUnit: 'tanks',
    perMuFoot: 'Product per mu {grams} g',
    backTimes: 'Back-calculated dilution ratio',
    timesUnit: '×',
    backTimesFoot: 'Based on {water} L/mu water'
  },
  total: {
    waterLabel: 'Field total {mu} mu: water',
    waterTail: ' ({tanks} tanks)',
    gramsLabel: 'Total product',
    gramMlUnit: 'g (≈mL for liquids)'
  },
  tips: {
    line1: 'Basis: 1 L water ≈ 1000 g; ppm = mg/L active ingredient; ratio = 1 part product : N parts water (common volume/weight convention).',
    line2: 'Dilution ratio ↔ ppm: ppm ≈ 10000 × content% ÷ ratio (e.g. 10% product at 1000× = 100 ppm).',
    line3: 'a.i. g/mu → product = a.i. ÷ content% (3 g/mu a.i. at 10% content = 30 g product).',
    warnPre: 'After spraying, log the use under',
    pestsLink: 'Pest Alerts',
    warnPost: '— the system locks harvestable days by spray date + pre-harvest interval; harvest blocking follows it.'
  }
}
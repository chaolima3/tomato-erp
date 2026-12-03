export default {
  hint: {
    noToday: 'No greenhouse temp/humidity recorded today. Growing degree days (GDD) and pest alerts prioritize measured greenhouse data — recording makes predictions more accurate.'
  },
  action: {
    recordNow: 'Record Now',
    new: '＋ Record Environment',
    deviceManage: 'Device Management',
    addDevice: 'Add Device',
    copy: 'Copy',
    close: 'Close',
    rotateToken: 'Rotate Token',
    deleteShort: 'Delete',
    edit: 'Edit',
    cancel: 'Cancel',
    save: 'Save'
  },
  sensor: {
    title: '📡 Sensors',
    onlineStat: '{on}/{total} online · auto-fills morning/midday/evening records (manual first)',
    notConnected: 'Not connected',
    empty: 'No sensors connected yet. Once an ESP32 + SHT31 reports temp/humidity via MQTT or HTTP, live readings appear here and auto-fill the "morning/midday/evening" records of the current batch; manually recorded slots are never overwritten.',
    readings: '{n} readings total',
    chartHint: 'Last 24 hours (green = temp, blue = humidity)',
    chartNotEnough: 'Not enough readings in the last 24 hours to draw a curve'
  },
  device: { notReported: 'Not reported yet', lastSeen: 'Last seen {time}' },
  kind: {
    env: 'Generic sensor',
    esp32: 'ESP32',
    esp8266: 'ESP8266',
    raspberrypi: 'Raspberry Pi / Linux',
    arduino: 'Arduino',
    other: 'Other'
  },
  dlg: {
    devices: 'Sensor Devices',
    tokenIntro1: 'Each device has one token. In the firmware, set',
    tokenIntro2: 'and the server address to report; the token is shown only once on creation/rotation, and only a hash is stored.',
    tokenWarning: 'Copy it and write it into the firmware now — it will not be shown again',
    noDevices: 'No devices yet',
    edit: 'Edit Environment Record',
    create: 'Record Environment'
  },
  form: {
    deviceNamePh: 'Device name, e.g. Greenhouse 1 - Temp/Humidity',
    temp: 'Temperature (℃)',
    humidity: 'Humidity (%)',
    note: 'Notes (optional)',
    notePh: 'e.g. After midday ventilation / Overcast'
  },
  col: {
    name: 'Name', status: 'Status', lastValues: 'Last Values', autoFill: 'Auto-fill Env',
    enabled: 'Enabled', op: 'Actions', date: 'Date', slot: 'Slot', kind: 'Device Type', deviceKey: 'Device Key',
    temp: 'Temp (℃)', tempVerdict: 'Temp Verdict', humidity: 'Humidity (%)', note: 'Notes'
  },
  status: { online: 'Online', offline: 'Offline' },
  tempVerdict: {
    fatalHigh: { label: 'Heat stress', advice: 'Pollen is largely inviable with heavy flower and fruit drop; fruit sunscald is likely. Ventilate, shade and mist to cool immediately, and avoid pruning at midday.' },
    highWarn: { label: 'Heat alert', advice: 'Pollen viability is dropping sharply and pollen tube growth is hampered. Increase ventilation and shade before it climbs any further.' },
    highInfo: { label: 'Running hot', advice: 'Pollen viability is starting to decline. Keep vents open and hold daytime temperature around 25℃ during flowering.' },
    okHigh: { label: 'Warm, still fine', advice: 'Within the assimilation-friendly range (20~30℃); just keep daytime temperature from climbing further.' },
    optimal: { label: 'Optimal', advice: 'Ideal band for assimilation and pollination. Keep things as they are.' },
    okNight: { label: 'Suitable', advice: 'Fine for night temperature; if seen in daytime it is on the cool side, so keep warmth up to support fruit set.' },
    lowWarn: { label: 'Cold alert', advice: 'Pollination and fruit set are at risk as pollen viability drops noticeably. Insulate now; keep night temperature above 15℃ during flowering.' },
    lowLimit: { label: 'Cold-limited', advice: 'Pollen cannot develop properly; fruit set may fall below one-third of normal. Heating or delayed flowering management is required.' },
    lowStress: { label: 'Cold stress', advice: 'Growth has nearly stalled and root uptake is blocked. Protect against the cold and avoid prolonged low night temperatures.' },
    freezeRisk: { label: 'Freeze risk', advice: 'Plants stop growing; -1~-2℃ can be lethal. Apply heating measures immediately.' }
  },
  band: {
    freeze: { label: 'Freeze' },
    lowStress: { label: 'Cold stress' },
    pollenNone: { label: 'No pollen development' },
    pollenLow: { label: 'Pollination at risk' },
    okNight: { label: 'Suitable (night)' },
    optimal: { label: 'Optimal' },
    okHigh: { label: 'Warm, still fine' },
    pollenDrop: { label: 'Pollen decline' },
    highWarn: { label: 'Heat alert' },
    pollenDead: { label: 'Pollen inviable' }
  },
  alert: {
    ok: '✅ Temperature normal today',
    info: 'ℹ️ Temperature above/below range today',
    warn: '⚠️ Temperature warning today',
    danger: '⛔ Temperature danger today',
    peak: 'Today\'s peak {temp}℃ · {n} records'
  },
  bands: {
    title: '🌡️ Tomato Optimal Temperature Ranges',
    subtitle: 'Assimilation optimum 20~30℃ · Day 20~25℃ / Night 15~18℃',
    note1: 'Pollen is most sensitive to temperature:',
    hot30: 'above 30℃',
    note2: ' vitality starts to decline, ',
    note3: ' significantly reduced, ',
    note4: ' basically inactive; ',
    cold15: 'below 15℃',
    note5: ' pollination is affected, ',
    note6: ' pollen cannot develop normally (fruit set below 1/3 of normal), ',
    note7: ' nearly stops. Optimal soil temp 20~23℃, roots stop growing at ≤12℃; growth affected at 33℃ and stops at 40℃.',
    recentVerdict: 'Overall verdict of recent records:'
  },
  stat: {
    days: 'Days recorded',
    todayN: '{n} today',
    avgTemp: 'Avg temp',
    avgHum: 'Avg humidity',
    purpose: 'Data use',
    purposeValue: 'Growth forecast / Pest alert',
    inGreenhouse: 'Measured in greenhouse',
    inGreenhouseFirst: 'Greenhouse measurements first'
  },
  unit: { day: 'd' },
  trend: {
    title: 'Temp/Humidity Trend',
    subtitle: '14-day daily averages · green = temp, blue = humidity',
    needDays: 'Record at least 2 days to see the trend'
  },
  log: {
    title: 'Environment Records',
    subtitle: 'Recommended: record morning/midday/evening daily',
    empty: 'No environment records yet. Click "Record Environment" in the top-right to start'
  },
  msg: {
    deviceNameRequired: 'Please enter the device name',
    deviceCreated: 'Device created. Write the token into the firmware (shown only this once)',
    createFailed: 'Creation failed',
    updateFailed: 'Update failed',
    rotateTitle: 'Rotate Token',
    rotateConfirm: 'Rotate the token for "{name}"? The old token becomes invalid immediately and the firmware must be re-flashed.',
    tokenRotated: 'New token generated (shown only this once)',
    rotateFailed: 'Rotation failed',
    deviceDeleteTitle: 'Delete Device',
    deviceDeleteConfirm: 'Delete "{name}"? Its historical readings will be deleted as well.',
    deleted: 'Deleted',
    copied: 'Copied',
    copyFailed: 'Copy failed. Please select manually',
    needBatch: 'Please create a batch first',
    dateRequired: 'Please select a date',
    tempOrHumRequired: 'Enter at least temperature or humidity',
    saved: 'Saved',
    saveFailed: 'Save failed. Check your network and retry',
    deleteTitle: 'Delete confirmation',
    deleteConfirm: 'Delete the environment record for {date} {slot}?'
  }
}
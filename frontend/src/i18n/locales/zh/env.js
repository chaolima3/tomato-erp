export default {
  hint: {
    noToday: '今天还没记录棚内温湿度。积温和病虫害预警会优先使用棚内实测数据，记录后预测更准。'
  },
  action: {
    recordNow: '现在记录',
    new: '＋ 录入环境',
    deviceManage: '设备管理',
    addDevice: '添加设备',
    copy: '复制',
    close: '关闭',
    rotateToken: '换令牌',
    deleteShort: '删',
    edit: '编辑',
    cancel: '取消',
    save: '保存'
  },
  sensor: {
    title: '📡 传感器',
    onlineStat: '{on}/{total} 台在线 · 自动补早/中/晚记录（人工优先）',
    notConnected: '未接入',
    empty: '还没有接入传感器。用 ESP32 + SHT31 通过 MQTT 或 HTTP 上报温湿度后，这里会显示实时读数，并自动补进当前茬的「早/中/晚」环境记录；你手动录过的时段不会被覆盖。',
    readings: '累计 {n} 条',
    chartHint: '最近 24 小时（绿=温度，蓝=湿度）',
    chartNotEnough: '最近 24 小时读数不足以画曲线'
  },
  device: { notReported: '尚未上报', lastSeen: '最后上报 {time}' },
  kind: {
    env: '通用环境传感器',
    esp32: 'ESP32',
    esp8266: 'ESP8266',
    raspberrypi: '树莓派 / Linux',
    arduino: 'Arduino',
    other: '其他'
  },
  dlg: {
    devices: '传感器设备',
    tokenIntro1: '每台设备一个令牌。固件里填',
    tokenIntro2: '与服务器地址即可上报；令牌只在创建/轮换时显示一次，库里只存哈希。',
    tokenWarning: '请立即复制并写入固件，离开后不再显示',
    noDevices: '还没有设备',
    edit: '编辑环境记录',
    create: '录入环境'
  },
  form: {
    deviceNamePh: '设备名称，如 1号棚-温湿度',
    temp: '温度（℃）',
    humidity: '湿度（%）',
    note: '备注（可选）',
    notePh: '如：中午放风后 / 阴天'
  },
  col: {
    name: '名称', status: '状态', lastValues: '最后数值', autoFill: '自动补环境',
    enabled: '启用', op: '操作', date: '日期', slot: '时段', kind: '设备类型', deviceKey: '设备标识',
    temp: '温度(℃)', tempVerdict: '温度判定', humidity: '湿度(%)', note: '备注'
  },
  status: { online: '在线', offline: '离线' },
  tempVerdict: {
    fatalHigh: { label: '高温胁迫', advice: '花粉基本失活、大量落花落果，果实易日灼。立即放风、遮阳、喷雾降温，午间避免整枝。' },
    highWarn: { label: '高温警戒', advice: '花粉活力显著下降、花粉管伸长受阻。加强通风，温度再升就要遮阳。' },
    highInfo: { label: '偏高', advice: '花粉活力开始下降。保持放风，开花期白天尽量控在 25℃ 左右。' },
    okHigh: { label: '适宜偏高', advice: '仍在同化作用适宜范围内（20~30℃），注意别让白天继续升高。' },
    optimal: { label: '最适', advice: '同化作用与授粉受精最适区间，保持现状。' },
    okNight: { label: '适宜', advice: '适合夜间温度；若出现在白天则偏低，可适当保温促进坐果。' },
    lowWarn: { label: '低温警戒', advice: '授粉受精受影响、花粉活力明显下降。加强保温，花期夜温尽量不低于 15℃。' },
    lowLimit: { label: '低温受限', advice: '花粉不能正常发育、坐果率不足正常的 1/3。必须加温或推迟开花期管理。' },
    lowStress: { label: '低温胁迫', advice: '生长基本停滞，根系吸收受阻。注意防寒，避免夜间低温持续。' },
    freezeRisk: { label: '冻害风险', advice: '植株停止生长，-1~-2℃ 可冻死。立即采取加温措施。' }
  },
  band: {
    freeze: { label: '冻害' },
    lowStress: { label: '低温胁迫' },
    pollenNone: { label: '花粉不发育' },
    pollenLow: { label: '授粉受影响' },
    okNight: { label: '适宜(夜间)' },
    optimal: { label: '最适' },
    okHigh: { label: '适宜偏高' },
    pollenDrop: { label: '花粉活力下降' },
    highWarn: { label: '高温警戒' },
    pollenDead: { label: '花粉失活' }
  },
  alert: {
    ok: '✅ 今日温度正常',
    info: 'ℹ️ 今日温度偏高/偏低',
    warn: '⚠️ 今日温度警戒',
    danger: '⛔ 今日温度危险',
    peak: '今日最高 {temp}℃ · {n} 条记录'
  },
  bands: {
    title: '🌡️ 番茄温度适宜区间',
    subtitle: '同化最适 20~30℃ · 白天 20~25℃ / 夜间 15~18℃',
    note1: '花粉对温度最敏感：',
    hot30: '高于 30℃',
    note2: ' 活力开始下降、',
    note3: ' 显著降低、',
    note4: ' 基本失活；',
    cold15: '低于 15℃',
    note5: ' 授粉受影响、',
    note6: ' 花粉不能正常发育（坐果率不足正常的 1/3）、',
    note7: ' 几乎停止。地温 20~23℃ 最适，≤12℃ 根系停止生长；33℃ 生长受影响，40℃ 停止生长。',
    recentVerdict: '最近记录综合判定：'
  },
  stat: {
    days: '记录天数',
    todayN: '今天 {n} 条',
    avgTemp: '平均温度',
    avgHum: '平均湿度',
    purpose: '数据用途',
    purposeValue: '生长预测 / 病虫预警',
    inGreenhouse: '棚内实测',
    inGreenhouseFirst: '棚内实测优先'
  },
  unit: { day: '天' },
  trend: {
    title: '温湿度趋势',
    subtitle: '最近 14 天日均 · 绿=温度 蓝=湿度',
    needDays: '至少记录 2 天可显示趋势'
  },
  log: {
    title: '环境记录',
    subtitle: '建议每天早/中/晚各记一次',
    empty: '还没有环境记录，点右上角「录入环境」开始'
  },
  msg: {
    deviceNameRequired: '请填写设备名称',
    deviceCreated: '设备已创建，请把令牌写入固件（只显示这一次）',
    createFailed: '创建失败',
    updateFailed: '更新失败',
    rotateTitle: '轮换令牌',
    rotateConfirm: '轮换「{name}」的令牌？旧令牌会立刻失效，需要重新烧录固件。',
    tokenRotated: '已生成新令牌（只显示这一次）',
    rotateFailed: '轮换失败',
    deviceDeleteTitle: '删除设备',
    deviceDeleteConfirm: '删除「{name}」？该设备的历史读数会一并删除。',
    deleted: '已删除',
    copied: '已复制',
    copyFailed: '复制失败，请手动选中',
    needBatch: '请先创建茬期',
    dateRequired: '请选择日期',
    tempOrHumRequired: '温度和湿度至少填一项',
    saved: '已保存',
    saveFailed: '保存失败，请检查网络后重试',
    deleteTitle: '删除确认',
    deleteConfirm: '确定删除 {date} {slot} 的环境记录？'
  }
}
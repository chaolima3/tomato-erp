export default {
  today: {
    title: '📅 人员排班 · 今天 {date}',
    hint: '日历上点人名，直接看当天任务、写交接；排班只由农场主维护。',
    onDuty: '今日上班 {n} 人',
    empty: '今天还没排班{edit}',
    emptyEdit: '，点右上角安排'
  },
  action: {
    backToday: '回到今天',
    addToday: '＋ 今日排班',
    handoverToday: '今日交接/日报 →',
    cancel: '取消',
    save: '保存排班',
    viewTasks: '查看今日任务',
    assign: '＋ 派任务',
    handover: '写交接/日报',
    editShift: '编辑这个班次',
    deleteShift: '删除班次'
  },
  label: {
    shiftFallback: '班次',
    today: '今天',
    nextShift: '下一班',
    todayTasks: '今日任务',
    dayHandovers: '当天交接'
  },
  cal: {
    hint: '点班次看人；点空白日期{mode}',
    hintEdit: '排班',
    hintView: '查看',
    more: '+{n} 人',
    nPeople: '{n} 人'
  },
  week: { mon: '一', tue: '二', wed: '三', thu: '四', fri: '五', sat: '六', sun: '日' },
  monthLabel: '{y}年{m}月',
  common: { person: '人员', member: '成员' },
  unit: { items: '{n} 项', records: '{n} 条' },
  dlg: {
    edit: '编辑排班',
    create: '新增排班',
    day: '当日排班 · {date}',
    noShifts: '当天没有排班',
    noTasks: '今天没有指派给 TA 的任务',
    noHandovers: '当天没有和 TA 相关的交接'
  },
  form: {
    date: '日期',
    person: '人员',
    personPh: '输入人员名称（不必是系统账号）',
    personHint: '输入的名称与系统账号同名时会自动关联该账号',
    startTime: '上班时间',
    endTime: '下班时间',
    role: '班次',
    time: '时间',
    note: '备注',
    notePh: '如：上午打药，下午整枝'
  },
  status: { done: '已完成', skipped: '已跳过', pending: '待办' },
  msg: {
    loadFailed: '加载失败',
    nameRequired: '请填写日期和人员名称',
    saved: '排班已保存',
    saveFailed: '保存失败',
    deleteTitle: '删除排班',
    deleteConfirm: '删除 {name} {date} 的排班？',
    deleted: '已删除'
  }
}
export default {
  report: {
    title: '今日日报 · {date}',
    hint: '换班前看一眼：干了什么、还剩什么、明天注意什么。'
  },
  refresh: '刷新',

  stats: {
    done: '已完成任务',
    pending: '还没干完',
    env: '环境记录',
    harvest_kg: '今日采收 kg',
    treat: '今日用药',
    logs: '农事记录'
  },

  workers: {
    label: '今日上班：',
    empty: '未排班',
    to_schedule: '人员排班 →'
  },

  pending: {
    label: '还没干完：',
    item: '{title}（{date}）',
    to_tasks: '去任务页 →'
  },

  logs: {
    title: '今天的记录',
    empty: '今天还没有农事记录。'
  },

  form: {
    title: '写交接',
    hint: '交给下一班的人',
    date: '日期',
    to: '交给谁',
    to_ph: '可不选',
    task_label: '关联任务（可选）',
    task_ph: '把交接事项和任务关联起来',
    todo_label: '交接事项（必填）',
    todo_ph: '例如：3 号畦放风时间延长到 10 点；明早补打一次药；棚门锁已换',
    note_label: '备注（可不填）',
    note_ph: '工具位置、剩余农资、异常情况',
    submit: '保存交接'
  },

  member_role: '{name}（{role}）',
  task_item: '{title}（{date} · {person}）',
  no_date: '未定日期',
  unassigned: '未指派',
  count: '{n} 条',

  list: {
    title: '交接记录',
    empty: '还没有交接记录。'
  },
  next_shift: '下一班',
  delete: '删除',
  related_tasks: '关联任务：',
  view_task: '查看任务',

  member: '成员',
  role: {
    owner: '农场主',
    editor: '成员',
    viewer: '只读'
  },

  msg: {
    load_failed: '加载失败',
    todo_required: '请写清楚交接事项',
    saved: '交接已记录',
    save_failed: '保存失败',
    delete_confirm: '删除这条交接记录？',
    confirm_title: '确认',
    deleted: '已删除',
    delete_failed: '删除失败'
  }
}
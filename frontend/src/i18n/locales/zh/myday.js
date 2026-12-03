export default {
  hello: '{greeting}，{name}',
  greeting: {
    dawn: '天还没亮',
    morning: '早上好',
    noon: '中午好',
    afternoon: '下午好',
    evening: '晚上好'
  },
  fallback_user: '师傅',
  fallback_farm: '我的农场',
  fallback_batch: '当前这一茬',
  to_handover: '交接 / 日报',

  stats: {
    today: '今天要干',
    env_missing: '环境没记',
    safety: '安全间隔',
    my_records: '我今天记的'
  },

  tasks: {
    title: '今天要干的活',
    empty: '今天没有到期任务。去棚里转转，发现问题随时拍照记录。'
  },
  count_items: '{n} 项',
  type_farm: '农事',
  assignee_name: '负责人：{name}',
  unassigned: '未分配',
  overdue_date: '逾期 {date}',
  complete_btn: '完成并记录',
  later_title: '接下来几天',

  env: {
    title: '今天还没记',
    missing_slots: '{n} 个时段',
    all_done: '都记好了',
    not_recorded: '未记',
    hint: '棚内温湿度每天早 / 中 / 晚各记一次，积温和病虫害预警才准。',
    go_env: '去记环境',
    go_pests: '去巡棚拍照'
  },

  safety: {
    title: '安全间隔期',
    hint: '采果前注意',
    harvest_on: '可采 {date}'
  },
  unmarked: '未标注',

  records: {
    title: '我今天的记录',
    empty: '还没有记录。完成的活会自动记一条。'
  },
  count_records: '{n} 条',
  tag_env: '环境',
  tag_harvest: '采收',

  form: {
    note_label: '随手记（可不填）',
    note_ph: '例如：打杈 2 畦，发现 3 株黄叶',
    photo_label: '拍照（可不拍，最多 3 张）',
    selected: '已选 {n} 张',
    log_checkbox: '同时记为农事记录',
    submit: '完成，记上'
  },
  cancel: '取消',

  member: '成员',
  msg: {
    load_failed: '加载失败，请下拉重试',
    done_saved: '活干完了，已经记上',
    photos_failed: '{n} 张照片没传上，稍后可在「我的今天」补传',
    save_failed: '保存失败，请重试'
  }
}
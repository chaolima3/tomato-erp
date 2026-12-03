export default {
  hello: '{greeting}, {name}',
  greeting: {
    dawn: 'Up before dawn',
    morning: 'Good morning',
    noon: 'Good day',
    afternoon: 'Good afternoon',
    evening: 'Good evening'
  },
  fallback_user: 'Friend',
  fallback_farm: 'My farm',
  fallback_batch: 'Current batch',
  to_handover: 'Handover / Daily report',

  stats: {
    today: 'To do today',
    env_missing: 'Env. not logged',
    safety: 'Pre-harvest interval',
    my_records: 'Logged by me today'
  },

  tasks: {
    title: "Today's tasks",
    empty: 'No tasks due today. Walk the greenhouse and photograph any issues.'
  },
  count_items: '{n} items',
  type_farm: 'Farm task',
  assignee_name: 'Assignee: {name}',
  unassigned: 'Unassigned',
  overdue_date: 'Overdue {date}',
  complete_btn: 'Complete & log',
  later_title: 'Coming up',

  env: {
    title: 'Not logged today',
    missing_slots: '{n} slots missing',
    all_done: 'All logged',
    not_recorded: 'Not logged',
    hint: 'Log greenhouse temp & humidity each morning / midday / evening for accurate GDD and pest alerts.',
    go_env: 'Log environment',
    go_pests: 'Inspect & photograph'
  },

  safety: {
    title: 'Pre-harvest interval',
    hint: 'Check before picking',
    harvest_on: 'Safe from {date}'
  },
  unmarked: 'Not specified',

  records: {
    title: 'My records today',
    empty: 'No records yet. Completed tasks are logged automatically.'
  },
  count_records: '{n} entries',
  tag_env: 'Environment',
  tag_harvest: 'Harvest',

  form: {
    note_label: 'Quick note (optional)',
    note_ph: 'e.g. Pruned 2 beds, found 3 yellowing plants',
    photo_label: 'Photos (optional, up to 3)',
    selected: '{n} selected',
    log_checkbox: 'Also log as a farm record',
    submit: 'Done & log it'
  },
  cancel: 'Cancel',

  member: 'Member',
  msg: {
    load_failed: 'Load failed. Please retry.',
    done_saved: 'Task done and logged',
    photos_failed: '{n} photo(s) failed to upload. Retry later in "My Day".',
    save_failed: 'Save failed. Please retry.'
  }
}
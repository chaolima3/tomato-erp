export default {
  report: {
    title: 'Daily report · {date}',
    hint: "Quick look before the shift change: what's done, what's left, what to watch tomorrow."
  },
  refresh: 'Refresh',

  stats: {
    done: 'Tasks done',
    pending: 'Still pending',
    env: 'Env. records',
    harvest_kg: 'Harvested today (kg)',
    treat: 'Treatments today',
    logs: 'Farm logs'
  },

  workers: {
    label: 'On duty today:',
    empty: 'No schedule',
    to_schedule: 'Staff schedule →'
  },

  pending: {
    label: 'Still pending:',
    item: '{title} ({date})',
    to_tasks: 'Go to tasks →'
  },

  logs: {
    title: "Today's records",
    empty: 'No farm records yet today.'
  },

  form: {
    title: 'Write handover',
    hint: 'For the next shift',
    date: 'Date',
    to: 'Hand over to',
    to_ph: 'Optional',
    task_label: 'Related tasks (optional)',
    task_ph: 'Link handover items to tasks',
    todo_label: 'Handover items (required)',
    todo_ph: 'e.g. Ventilation on bed 3 extended to 10:00; extra spray tomorrow morning; door lock changed',
    note_label: 'Notes (optional)',
    note_ph: 'Tool locations, leftover supplies, issues',
    submit: 'Save handover'
  },

  member_role: '{name} ({role})',
  task_item: '{title} ({date} · {person})',
  no_date: 'No date',
  unassigned: 'Unassigned',
  count: '{n} entries',

  list: {
    title: 'Handover records',
    empty: 'No handover records yet.'
  },
  next_shift: 'Next shift',
  delete: 'Delete',
  related_tasks: 'Related tasks:',
  view_task: 'View task',

  member: 'Member',
  role: {
    owner: 'Owner',
    editor: 'Editor',
    viewer: 'Viewer'
  },

  msg: {
    load_failed: 'Load failed',
    todo_required: 'Please describe the handover items',
    saved: 'Handover saved',
    save_failed: 'Save failed',
    delete_confirm: 'Delete this handover record?',
    confirm_title: 'Confirm',
    deleted: 'Deleted',
    delete_failed: 'Delete failed'
  }
}
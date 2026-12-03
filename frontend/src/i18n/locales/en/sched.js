export default {
  today: {
    title: '📅 Scheduling · Today {date}',
    hint: 'Click a name on the calendar to view their tasks for the day or write a handover; only the farm owner maintains shifts.',
    onDuty: '{n} on duty today',
    empty: 'No shifts scheduled today{edit}',
    emptyEdit: ', click top-right to arrange'
  },
  action: {
    backToday: 'Back to Today',
    addToday: '＋ Today\'s Shift',
    handoverToday: 'Today\'s Handover/Report →',
    cancel: 'Cancel',
    save: 'Save Shift',
    viewTasks: 'View Today\'s Tasks',
    assign: '＋ Assign Task',
    handover: 'Handover/Report',
    editShift: 'Edit This Shift',
    deleteShift: 'Delete Shift'
  },
  label: {
    shiftFallback: 'Shift',
    today: 'Today',
    nextShift: 'Next shift',
    todayTasks: 'Today\'s Tasks',
    dayHandovers: 'Handovers for the Day'
  },
  cal: {
    hint: 'Click a shift to see who; click an empty date to {mode}',
    hintEdit: 'schedule',
    hintView: 'view',
    more: '+{n} more',
    nPeople: '{n} people'
  },
  week: { mon: 'Mon', tue: 'Tue', wed: 'Wed', thu: 'Thu', fri: 'Fri', sat: 'Sat', sun: 'Sun' },
  monthLabel: '{y}/{m}',
  common: { person: 'Person', member: 'Member' },
  unit: { items: '{n} item(s)', records: '{n} record(s)' },
  dlg: {
    edit: 'Edit Shift',
    create: 'New Shift',
    day: 'Shifts for {date}',
    noShifts: 'No shifts that day',
    noTasks: 'No tasks assigned to them today',
    noHandovers: 'No handovers involving them that day'
  },
  form: {
    date: 'Date',
    person: 'Person',
    personPh: 'Enter a person\'s name (doesn\'t have to be a system account)',
    personHint: 'Names matching a system account are linked automatically',
    startTime: 'Start Time',
    endTime: 'End Time',
    role: 'Shift',
    time: 'Time',
    note: 'Notes',
    notePh: 'e.g. Spraying in the morning, pruning in the afternoon'
  },
  status: { done: 'Completed', skipped: 'Skipped', pending: 'To-do' },
  msg: {
    loadFailed: 'Load failed',
    nameRequired: 'Please enter the date and person\'s name',
    saved: 'Shift saved',
    saveFailed: 'Save failed',
    deleteTitle: 'Delete Shift',
    deleteConfirm: 'Delete {name}\'s shift on {date}?',
    deleted: 'Deleted'
  }
}
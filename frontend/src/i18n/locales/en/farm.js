/* Farm settings / members / password / create farm — previously hard-coded Chinese
   in MainLayout.vue, so English users saw Chinese on these screens. */
export default {
  msg: {
    usernameRequired: 'Please enter the username',
    addFailed: 'Failed to add',
    updateFailed: 'Failed to update',
    passwordFailed: 'Failed to change password',
    clearFailed: 'Failed to clear',
    exportFailed: 'Export failed',
    backupFailed: 'Backup failed',
    locateUnsupported: 'This browser does not support location',
    memberAdded: 'Member added',
    roleUpdated: 'Role updated',
    removeConfirm: 'Remove "{name}" from this farm? Their recorded data will be kept.',
    removeTitle: 'Remove Member',
    memberRemoved: 'Removed',
    passwordMismatch: 'The two new passwords do not match',
    passwordBothRequired: 'Please enter your current and new password',
    passwordTooShort: 'New password must be at least 8 characters',
    farmNameRequired: 'Please enter the farm name',
    passwordChanged: 'Password changed. Please sign in again with the new password',
    farmCreated: 'Farm created',
    saved: 'Saved',
    farmNameMismatch: 'Farm name does not match',
    cleared: 'Business data cleared; audit logs kept',
    exported: 'All data exported',
    backupDone: 'Database backup downloaded',
    located: 'Location acquired; adjust manually if needed before saving',
    locateInsecure: ' (browser location needs HTTPS; enter manually over plain HTTP on a LAN)'
  },
  role: {
    owner: 'Farm Owner',
    editor: 'Member (can record)',
    viewer: 'Read-only'
  },
  createFarm: {
    title: 'Create Farm',
    nameLabel: 'Farm name',
    namePlaceholder: 'e.g. My greenhouse'
  },
  settings: {
    title: 'Farm Settings',
    nameLabel: 'Farm / greenhouse name',
    areaLabel: 'Planting area (mu)',
    deltaLabel: 'Greenhouse warming (℃)',
    latLabel: 'Latitude (for GDD forecast)',
    lonLabel: 'Longitude (for GDD forecast)',
    locateBtn: '📍 Get Current Location',
    locateAccuracy: 'Accuracy about ±{n} m; fine-tune above if needed',
    locateHint: 'GPS is most accurate on phones; computers use network location. If the greenhouse is offset from the located point, just edit the numbers. Note: browser location requires HTTPS (except localhost).',
    coordHint: 'Latitude/longitude are used to fetch local temperature for GDD forecast; greenhouse warming is how much warmer the tunnel is than outside — typically 2~5℃ for plastic tunnels.',
    membersTitle: 'Farm Members',
    roleEditor: 'Member (can record)',
    roleViewer: 'Read-only',
    removeBtn: 'Remove',
    memberNamePlaceholder: 'Username (must be registered)',
    addBtn: 'Add',
    memberHint: 'Only the farm owner can manage members. Invitees must register first; editors can record, read-only members can only view.',
    exportTitle: 'Export & Backup',
    exportBtn: '⬇ Export all data (CSV)',
    backupBtn: '🗄️ Download database backup',
    backupHint: 'The backup contains the database and all photos; site administrators only.',
    dangerTitle: 'Danger Zone',
    clearBtn: '🗑️ Clear business data of this farm'
  },
  password: {
    title: 'Change Password',
    oldLabel: 'Current password',
    newLabel: 'New password (at least 8 characters)',
    confirmLabel: 'Confirm new password'
  },
  clear: {
    title: 'Clear Data',
    body: '⚠️ This will erase all business data of this farm (batches, plots, templates and audit logs are kept). This cannot be undone.\nType the farm name "{name}" to confirm:',
    confirmBtn: 'Confirm Clear'
  }
}

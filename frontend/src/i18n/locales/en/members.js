export default {
  title: 'Member accounts',
  hint: 'Members can only use recording and query features after signing in, suited for mobile',
  action: {
    create: '＋ New member account',
    resetPwd: 'Reset password',
    del: 'Del'
  },
  role: {
    owner: 'Farm owner',
    editor: 'Member (can record)',
    viewer: 'Read-only',
    admin: 'Admin'
  },
  table: {
    username: 'Username',
    farmRole: 'Farm / Role',
    createdAt: 'Created',
    ops: 'Actions'
  },
  state: {
    noFarm: 'No farm assigned',
    allAccess: 'All features',
    empty: 'No member accounts yet'
  },
  note1: 'Members can record expenses, field work and inventory usage (editor) or view only by default; deletion and structural operations (batches, varieties, experiments, templates, settings) are admin-only.',
  note2: 'Farm assignment and role changes can be edited in "⚙️ Settings → Farm Members".',
  createDialog: {
    title: 'New member account',
    usernameLabel: 'Username (at least 2 characters)',
    passwordLabel: 'Initial password (at least 8 characters)',
    farmLabel: 'Assign farm',
    roleLabel: 'Farm role',
    optEditor: 'Member (can record)',
    optViewer: 'Read-only (view only)'
  },
  resetDialog: {
    title: 'Reset password: {name}',
    passwordLabel: 'New password (at least 8 characters)',
    confirm: 'Confirm reset'
  },
  common: {
    cancel: 'Cancel',
    create: 'Create'
  },
  msg: {
    usernameRequired: 'Please fill in the username',
    passwordMin: 'Initial password must be at least 8 characters',
    created: 'Member account created',
    createFailed: 'Creation failed',
    newPasswordMin: 'New password must be at least 8 characters',
    resetDone: 'Password reset',
    deleteTitle: 'Delete account',
    deleteConfirm: 'Delete member account "{name}"? The account will no longer be able to sign in; its records stay in the farm.',
    ownerCannotDelete: 'This account is a farm owner; deleting it would leave the farm unmanaged. Change the owner in farm members first',
    deleted: 'Deleted'
  }
}
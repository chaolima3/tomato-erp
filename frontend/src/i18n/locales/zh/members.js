export default {
  title: '成员账号',
  hint: '成员登录后仅能使用记录与查询功能，适合手机端使用',
  action: {
    create: '＋ 新建成员账号',
    resetPwd: '重置密码',
    del: '删'
  },
  role: {
    owner: '农场主',
    editor: '成员（可记录）',
    viewer: '只读',
    admin: '管理员'
  },
  table: {
    username: '用户名',
    farmRole: '所属农场 / 角色',
    createdAt: '创建时间',
    ops: '操作'
  },
  state: {
    noFarm: '未分配农场',
    allAccess: '全部功能',
    empty: '还没有成员账号'
  },
  note1: '成员默认可记账、记农事、领用库存（编辑）或只读；删除与结构类操作（开茬、品种、试验、模板、设置）仅管理员可执行。',
  note2: '农场分配与角色调整可在「⚙️ 设置 → 农场成员」中修改。',
  createDialog: {
    title: '新建成员账号',
    usernameLabel: '用户名（至少 2 个字符）',
    passwordLabel: '初始密码（至少 8 位）',
    farmLabel: '分配农场',
    roleLabel: '农场角色',
    optEditor: '成员（可记录）',
    optViewer: '只读（仅查看）'
  },
  resetDialog: {
    title: '重置密码：{name}',
    passwordLabel: '新密码（至少 8 位）',
    confirm: '确认重置'
  },
  common: {
    cancel: '取消',
    create: '创建'
  },
  msg: {
    usernameRequired: '请填写用户名',
    passwordMin: '初始密码至少 8 位',
    created: '成员账号已创建',
    createFailed: '创建失败',
    newPasswordMin: '新密码至少 8 位',
    resetDone: '密码已重置',
    deleteTitle: '删除账号',
    deleteConfirm: '确定删除成员账号「{name}」？该账号将无法登录，其录入的数据仍保留在农场中。',
    ownerCannotDelete: '该账号是农场主，删除后农场将没有人能管理；请先在农场成员里变更所有者',
    deleted: '已删除'
  }
}
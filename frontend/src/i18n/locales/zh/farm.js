/* 农场设置 / 成员 / 改密 / 建农场 —— 这些界面以前整屏硬编码中文，
   英文用户切到 en 后仍看到中文（审计 D_i18n.md 的 67 处硬编码集中在此）。 */
export default {
  msg: {
    usernameRequired: '请填写对方用户名',
    addFailed: '添加失败',
    updateFailed: '更新失败',
    passwordFailed: '修改密码失败',
    clearFailed: '清空失败',
    exportFailed: '导出失败',
    backupFailed: '备份失败',
    locateUnsupported: '当前浏览器不支持定位',
    memberAdded: '已添加成员',
    roleUpdated: '角色已更新',
    removeConfirm: '确定将「{name}」移出农场？其记录的数据会保留。',
    removeTitle: '移除成员',
    memberRemoved: '已移除',
    passwordMismatch: '两次输入的新密码不一致',
    passwordBothRequired: '请填写旧密码和新密码',
    passwordTooShort: '新密码至少 8 位',
    farmNameRequired: '请填写农场名称',
    passwordChanged: '密码已修改，请用新密码重新登录',
    farmCreated: '农场已创建',
    saved: '已保存',
    farmNameMismatch: '农场名称不一致',
    cleared: '已清空业务数据，操作日志已保留',
    exported: '已导出全部数据',
    backupDone: '已下载数据库备份',
    located: '已获取当前位置，可手动微调后保存',
    locateInsecure: '（浏览器要求 HTTPS 才能定位，局域网 HTTP 下请手动填写）'
  },
  role: {
    owner: '农场主',
    editor: '成员（可记录）',
    viewer: '只读'
  },
  createFarm: {
    title: '创建农场',
    nameLabel: '农场名称',
    namePlaceholder: '如：家里的拱棚'
  },
  settings: {
    title: '农场设置',
    nameLabel: '农场/拱棚名称',
    areaLabel: '种植面积（亩）',
    deltaLabel: '棚内增温（℃）',
    latLabel: '纬度（积温预测用）',
    lonLabel: '经度（积温预测用）',
    locateBtn: '📍 获取当前位置',
    locateAccuracy: '定位精度约 ±{n} 米，可在上方手动微调',
    locateHint: '手机用 GPS 定位最准；电脑走网络定位。拱棚位置若与定位点有偏差，可直接改数字。注意：浏览器定位要求 HTTPS（本机调试除外）。',
    coordHint: '经纬度用于积温预测获取当地气温；棚内增温是拱棚内比外界高出的温度，塑料拱棚一般 2~5℃',
    membersTitle: '农场成员',
    roleEditor: '成员（可记录）',
    roleViewer: '只读',
    removeBtn: '移除',
    memberNamePlaceholder: '对方用户名（需已注册）',
    addBtn: '添加',
    memberHint: '仅农场主可管理成员。被邀请人需先注册账号；编辑可记账，只读仅可查看。',
    exportTitle: '数据导出与备份',
    exportBtn: '⬇ 导出全部数据（CSV）',
    backupBtn: '🗄️ 下载数据库备份',
    backupHint: '备份包含数据库与全部照片，仅站点管理员可下载。',
    dangerTitle: '危险操作',
    clearBtn: '🗑️ 清空当前农场业务数据'
  },
  password: {
    title: '修改密码',
    oldLabel: '旧密码',
    newLabel: '新密码（至少 8 位）',
    confirmLabel: '确认新密码'
  },
  clear: {
    title: '清空数据',
    body: '⚠️ 将清空当前农场全部业务数据（不删除茬期、地块、模板和操作日志），此操作不可恢复。\n请输入农场名称「{name}」确认：',
    confirmBtn: '确认清空'
  }
}

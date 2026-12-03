export default {
  msg: {
    fillTemplateName: '请填写模板名称',
    templateSwitched: '已切换到新模板「{name}」，可开始添加模板项',
    templateEmpty: '当前模板是空的，无需删除',
    deleteTitle: '删除确认',
    confirmDeleteTemplate: '确定删除模板「{name}」及其 {count} 个模板项？',
    templateDeleted: '已删除模板',
    fillItemName: '请填写农资名称',
    saved: '已保存',
    confirmDeleteItem: '确定删除模板项「{name}」？',
    deleted: '已删除',
    noLowStock: '没有低库存农资',
    addedToList: '已把 {count} 项加入采购清单',
    addedItem: '已加入采购清单：{name}',
    nothingToBuy: '当前没有需要购买的项',
    fillPrices: '请为每一项填写大于 0 的采购单价，否则成本会失真',
    stockedIn: '已按采购价入库，并自动记入开销',
    stockInFail: '入库失败',
    configureFirst: '请先配置模板并生成清单',
    copied: '清单已复制到剪贴板',
    copyFail: '复制失败，请手动记录'
  },
  action: { addItem: '＋ 添加模板项' },
  copy: {
    item: '【{category}】{name}：需 {need}{unit}，库存 {stock}{unit}',
    needBuy: '，需买 {gap}{unit}',
    enough: '，已够',
    header: '本茬购买清单（{batch} · 模板「{template}」）',
    currentBatch: '当前茬'
  },
  template: {
    title: '采购模板',
    hint: '每茬固定需要的农资与用量，支持多套模板',
    label: '模板：',
    new: '＋ 新建模板',
    deleteCurrent: '删当前模板',
    empty: '当前模板还没有项，点「添加模板项」录入每茬固定需要的农资（如羊粪、豆粕、复合肥…）'
  },
  table: {
    item: '农资',
    category: '分类',
    perBatchQty: '每茬用量',
    note: '备注',
    actions: '操作',
    currentStock: '当前库存',
    minStock: '最低库存',
    suggestedRestock: '建议补货',
    needBuy: '需购买',
    status: '状态',
    amount: '金额'
  },
  btn: { edit: '编辑', delete: '删', cancel: '取消', save: '保存' },
  lowstock: {
    title: '⚠️ 库存预警补充',
    hint: '低于最低库存，建议补货到 2 倍最低库存',
    addAll: '全部加入采购清单',
    empty: '✅ 库存充足，无需补充',
    addOne: '加入清单'
  },
  list: {
    title: '本茬购买清单',
    hint: '对比当前库存，自动算出缺什么',
    regenerate: '🔄 重新生成',
    stockIn: '✅ 按采购价入库缺货项',
    copy: '📋 复制清单',
    empty: '请先在上方配置采购模板',
    summary: '模板「{template}」共 {total} 项，需购买 {need} 项',
    budgetLabel: '· 预计采购金额',
    missingPrice: '· {count} 项缺少单价，入库前需填写',
    itemsCount: '{count} 项'
  },
  tag: { enough: '已够', needBuy: '需购买' },
  stockin: {
    title: '按采购价入库',
    hint: '入库会自动增加库存，并生成一笔采购开销；单价必须大于 0。',
    qtyToStockIn: '需入库',
    unitPrice: '单价（元/单位）',
    confirm: '确认入库并记账'
  },
  itemDialog: { editTitle: '编辑模板项', createTitle: '添加模板项' },
  field: {
    name: '农资名称',
    namePlaceholder: '如：羊粪',
    category: '分类',
    qty: '每茬用量',
    qtyPlaceholder: '如：500',
    unit: '单位',
    unitPlaceholder: '如：kg / 方 / 袋',
    note: '备注（可选）'
  },
  tplDialog: {
    title: '新建模板',
    name: '模板名称',
    namePlaceholder: '如：春茬模板 / 秋茬模板',
    create: '创建'
  }
}
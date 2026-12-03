export default {
  msg: {
    photo_saved: '照片已保存',
    cover_updated: '封面已更新',
    image_required: '请选择图片文件',
    upload_failed: '上传失败：{name}',
    delete_photo_confirm: '确定删除该照片？',
    delete_title: '删除确认',
    deleted: '已删除',
    convert: '换算：{base} {unit} = {sub} {subUnit}',
    name_required: '请填写名称',
    saved: '已保存',
    added: '已新增',
    in_qty_required: '请输入入库数量',
    in_success: '入库成功，库存已增加并自动记一笔开销',
    qty_required: '请输入数量',
    out_over_stock: '领用数量超过库存',
    out_success: '领用成功，已扣库存（成本按采购入库计）',
    delete_confirm: '确定删除农资「{name}」？采购历史也会删除。',
    delete_purchase_confirm: '确定删除 {date} 的入库记录？库存会相应回退。',
    deleted_rolled_back: '已删除，库存已回退'
  },
  action: {
    new: '＋ 新增农资',
    use: '领用',
    in: '入库',
    edit: '编辑',
    history: '采购史',
    delete: '删'
  },
  dialog: {
    create: '新增农资',
    edit: '编辑农资',
    in: '入库（采购单）',
    out: '领用农资',
    with_name: '{title}：{name}',
    cancel: '取消',
    save: '保存'
  },
  stat: {
    value: { label: '库存价值', foot: '按当前库存 × 单价' },
    kinds: { label: '农资种类', foot: '同名唯一' },
    low: { label: '库存预警', foot: '低于最低库存' },
    expiring: { label: '临期/过期', foot: '30 天内到期' }
  },
  warn: {
    title: '⚠️ 保质期提醒',
    expires_on: '到期 {date}',
    batch: '· 批次 {no}'
  },
  cat: {
    all: '全部 ({n})'
  },
  empty: {
    hint: '还没有农资，点右上角「新增农资」录入化肥农药等',
    category: '该分类下暂无农资'
  },
  cover: {
    upload: '上传封面',
    none: '暂无图片',
    change: '更换'
  },
  card: {
    low: '库存不足',
    min_stock: '最低库存 {min} {unit}',
    price_value: '单价 ¥{price}/{unit} · 价值 ¥{value}',
    avg_title: '移动加权平均价：领用消耗成本按这个价计，不会被某一次低价入库整体带低',
    avg_cost: '加权均价 ¥{cost}/{unit}',
    expiry: '保质期至 {date}',
    npk: '养分 N{n} P{p} K{k}%'
  },
  form: {
    name: '名称',
    name_ph: '如：复合肥',
    category: '分类',
    unit: '单位',
    unit_ph: '如：kg / 瓶 / 袋',
    price: '单价（元/单位）',
    stock: '库存',
    min: '最低库存（低于预警）',
    supplier: '供应商',
    supplier_ph: '如：镇上农资店',
    batch_no: '批次号',
    expiry: '保质期至',
    sub_unit: '领用小单位',
    sub_unit_ph: '如：ml / g',
    sub_per_unit: '1 库存单位 = 多少小单位',
    n: 'N 氮（%）',
    p: 'P₂O₅ 磷（%）',
    k: 'K₂O 钾（%）',
    note: '备注（可选）'
  },
  form_in: {
    cur_stock: '当前库存',
    date: '入库日期',
    qty: '入库数量（{unit}）',
    price: '单价（元/{unit}）',
    amount: '金额（自动）',
    credit: '赊购（先欠着，之后在「开销记录 → 应付账款」结清）',
    hint: '单价必须大于 0。入库会自动增加库存、更新最近采购价、保留采购历史，并自动记一笔开销。'
  },
  form_out: {
    stock: '库存 {stock} {unit}',
    sub_ratio: '（1 {unit} = {per} {sub}）',
    unit_mode: '领用单位',
    by_base: '按 {unit}',
    by_sub: '按 {unit}',
    date: '领用日期',
    qty: '领用数量（{unit}）',
    price: '单价（元/{unit}）',
    amount: '领用金额（自动 = 折算库存单位 × 单价）',
    hint: '领用会扣减库存；成本按采购入库计，不会重复记账。'
  },
  photo: {
    title: '库存照片：{name}',
    empty: '还没有照片，上传一张实物图方便对照',
    add: '📷 添加照片',
    cover_hint: '最新上传的图片会作为卡片封面'
  },
  history: {
    title: '采购历史：{name}',
    empty: '还没有采购记录'
  },
  table: {
    date: '日期',
    qty: '数量',
    price: '单价',
    amount: '金额',
    supplier: '供应商',
    batch: '批次',
    expiry: '到期',
    actions: '操作'
  }
}
export default {
  msg: {
    photo_saved: 'Photo saved',
    cover_updated: 'Cover updated',
    image_required: 'Please select an image file',
    upload_failed: 'Upload failed: {name}',
    delete_photo_confirm: 'Delete this photo?',
    delete_title: 'Delete confirmation',
    deleted: 'Deleted',
    convert: 'Conversion: {base} {unit} = {sub} {subUnit}',
    name_required: 'Please enter a name',
    saved: 'Saved',
    added: 'Added',
    in_qty_required: 'Please enter the stock-in quantity',
    in_success: 'Stocked in successfully: inventory increased and an expense recorded automatically',
    qty_required: 'Please enter a quantity',
    out_over_stock: 'Usage exceeds current stock',
    out_success: 'Used successfully: stock deducted (cost based on purchase price)',
    delete_confirm: 'Delete supply item "{name}"? Purchase history will also be deleted.',
    delete_purchase_confirm: 'Delete the purchase record of {date}? Stock will be rolled back.',
    deleted_rolled_back: 'Deleted; stock rolled back'
  },
  action: {
    new: '＋ New supply item',
    use: 'Use',
    in: 'Stock in',
    edit: 'Edit',
    history: 'Purchases',
    delete: 'Delete'
  },
  dialog: {
    create: 'New supply item',
    edit: 'Edit supply item',
    in: 'Stock in (purchase)',
    out: 'Use supplies',
    with_name: '{title}: {name}',
    cancel: 'Cancel',
    save: 'Save'
  },
  stat: {
    value: { label: 'Inventory value', foot: 'Current stock × unit price' },
    kinds: { label: 'Supply types', foot: 'Unique by name' },
    low: { label: 'Low-stock alerts', foot: 'Below minimum stock' },
    expiring: { label: 'Expiring soon / expired', foot: 'Expiring within 30 days' }
  },
  warn: {
    title: '⚠️ Shelf-life alert',
    expires_on: 'Expires {date}',
    batch: '· Batch {no}'
  },
  cat: {
    all: 'All ({n})'
  },
  empty: {
    hint: 'No supplies yet. Tap "New supply item" in the top-right to add fertilizer, pesticide, etc.',
    category: 'No supplies in this category'
  },
  cover: {
    upload: 'Upload cover',
    none: 'No image',
    change: 'Change'
  },
  card: {
    low: 'Low stock',
    min_stock: 'Min stock {min} {unit}',
    price_value: 'Unit price ¥{price}/{unit} · value ¥{value}',
    avg_title: 'Moving weighted average cost: usage cost is based on this price and is not dragged down by any single low-price purchase',
    avg_cost: 'Weighted avg cost ¥{cost}/{unit}',
    expiry: 'Shelf life until {date}',
    npk: 'Nutrients N{n} P{p} K{k}%'
  },
  form: {
    name: 'Name',
    name_ph: 'e.g. compound fertilizer',
    category: 'Category',
    unit: 'Unit',
    unit_ph: 'e.g. kg / bottle / bag',
    price: 'Unit price (¥/unit)',
    stock: 'Stock',
    min: 'Min stock (alert below)',
    supplier: 'Supplier',
    supplier_ph: 'e.g. town supply store',
    batch_no: 'Batch no.',
    expiry: 'Shelf life until',
    sub_unit: 'Usage sub-unit',
    sub_unit_ph: 'e.g. ml / g',
    sub_per_unit: 'Sub-units per stock unit',
    n: 'N nitrogen (%)',
    p: 'P₂O₅ phosphorus (%)',
    k: 'K₂O potassium (%)',
    note: 'Note (optional)'
  },
  form_in: {
    cur_stock: 'Current stock',
    date: 'Stock-in date',
    qty: 'Stock-in quantity ({unit})',
    price: 'Unit price (¥/{unit})',
    amount: 'Amount (auto)',
    credit: 'On credit (pay later via Expense records → Payables)',
    hint: 'Unit price must be > 0. Stocking in automatically increases inventory, updates the latest purchase price, keeps purchase history, and records an expense.'
  },
  form_out: {
    stock: 'Stock {stock} {unit}',
    sub_ratio: '(1 {unit} = {per} {sub})',
    unit_mode: 'Usage unit',
    by_base: 'By {unit}',
    by_sub: 'By {unit}',
    date: 'Usage date',
    qty: 'Usage quantity ({unit})',
    price: 'Unit price (¥/{unit})',
    amount: 'Usage amount (auto = converted stock unit × unit price)',
    hint: 'Usage deducts stock; cost is based on purchase price with no double entry.'
  },
  photo: {
    title: 'Inventory photos: {name}',
    empty: 'No photos yet. Upload a photo of the item for reference',
    add: '📷 Add photo',
    cover_hint: 'The latest uploaded image becomes the card cover'
  },
  history: {
    title: 'Purchase history: {name}',
    empty: 'No purchase records yet'
  },
  table: {
    date: 'Date',
    qty: 'Qty',
    price: 'Unit price',
    amount: 'Amount',
    supplier: 'Supplier',
    batch: 'Batch',
    expiry: 'Expiry',
    actions: 'Actions'
  }
}
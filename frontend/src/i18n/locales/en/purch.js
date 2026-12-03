export default {
  msg: {
    fillTemplateName: 'Please enter the template name',
    templateSwitched: 'Switched to new template "{name}". You can start adding template items',
    templateEmpty: 'Current template is empty, nothing to delete',
    deleteTitle: 'Confirm Deletion',
    confirmDeleteTemplate: 'Delete template "{name}" and its {count} template items?',
    templateDeleted: 'Template deleted',
    fillItemName: 'Please enter the supply name',
    saved: 'Saved',
    confirmDeleteItem: 'Delete template item "{name}"?',
    deleted: 'Deleted',
    noLowStock: 'No low-stock supplies',
    addedToList: 'Added {count} item(s) to the purchase list',
    addedItem: 'Added to purchase list: {name}',
    nothingToBuy: 'Nothing needs purchasing',
    fillPrices: 'Please enter a unit price > 0 for every item, otherwise costs will be distorted',
    stockedIn: 'Stocked in at purchase price and automatically recorded as an expense',
    stockInFail: 'Failed to stock in',
    configureFirst: 'Configure the template and generate the list first',
    copied: 'List copied to clipboard',
    copyFail: 'Copy failed, please record it manually'
  },
  action: { addItem: '+ Add Template Item' },
  copy: {
    item: '[{category}] {name}: need {need}{unit}, stock {stock}{unit}',
    needBuy: ', buy {gap}{unit} more',
    enough: ', sufficient',
    header: 'Purchase list for this batch ({batch} · template "{template}")',
    currentBatch: 'current batch'
  },
  template: {
    title: 'Purchase Templates',
    hint: 'Fixed supplies and usage per batch, multiple templates supported',
    label: 'Template:',
    new: '+ New Template',
    deleteCurrent: 'Delete Current Template',
    empty: 'No items in this template yet. Tap "Add Template Item" to record supplies needed each batch (e.g. sheep manure, soybean meal, compound fertilizer…)'
  },
  table: {
    item: 'Supply',
    category: 'Category',
    perBatchQty: 'Usage per Batch',
    note: 'Note',
    actions: 'Actions',
    currentStock: 'Current Stock',
    minStock: 'Min Stock',
    suggestedRestock: 'Suggested Restock',
    needBuy: 'To Buy',
    status: 'Status',
    amount: 'Amount'
  },
  btn: { edit: 'Edit', delete: 'Delete', cancel: 'Cancel', save: 'Save' },
  lowstock: {
    title: '⚠️ Low-Stock Restock',
    hint: 'Below minimum stock; recommended to restock to 2× the minimum',
    addAll: 'Add All to Purchase List',
    empty: '✅ Stock sufficient, no restock needed',
    addOne: 'Add to List'
  },
  list: {
    title: 'Purchase List for This Batch',
    hint: 'Compares current stock and calculates shortages automatically',
    regenerate: '🔄 Regenerate',
    stockIn: '✅ Stock In Shortages at Purchase Price',
    copy: '📋 Copy List',
    empty: 'Configure a purchase template above first',
    summary: 'Template "{template}": {total} items, {need} to purchase',
    budgetLabel: '· Estimated purchase amount',
    missingPrice: '· {count} item(s) missing unit price, required before stocking in',
    itemsCount: '{count} items'
  },
  tag: { enough: 'Sufficient', needBuy: 'To Buy' },
  stockin: {
    title: 'Stock In at Purchase Price',
    hint: 'Stocking in automatically increases inventory and creates a purchase expense; unit price must be > 0.',
    qtyToStockIn: 'To Stock In',
    unitPrice: 'Unit Price (CNY/unit)',
    confirm: 'Confirm Stock-In & Record'
  },
  itemDialog: { editTitle: 'Edit Template Item', createTitle: 'Add Template Item' },
  field: {
    name: 'Supply Name',
    namePlaceholder: 'e.g. sheep manure',
    category: 'Category',
    qty: 'Usage per Batch',
    qtyPlaceholder: 'e.g. 500',
    unit: 'Unit',
    unitPlaceholder: 'e.g. kg / m³ / bag',
    note: 'Note (optional)'
  },
  tplDialog: {
    title: 'New Template',
    name: 'Template Name',
    namePlaceholder: 'e.g. spring template / autumn template',
    create: 'Create'
  }
}
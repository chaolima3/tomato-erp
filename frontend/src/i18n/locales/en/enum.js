// Stage-3 (2026-12-01) display-layer enum dictionary: stored values map to
// English labels; keys mirror the stored values exactly (sub-domain lookup
// via enumLabel(domain, value) with graceful fallback to the raw value).
export default {
  grade: { '精品': 'Premium', '统货': 'Standard', '次果': 'Culls' },
  settle: { '现结': 'Cash', '赊账': 'Credit', '未售': 'Unsold' },
  expCat: {
    '地租': 'Land rent', '棚膜/骨架': 'Film & frame', '种苗': 'Seedlings', '化肥': 'Fertilizer',
    '农药': 'Pesticides', '灌溉': 'Irrigation', '人工': 'Labour', '水电': 'Utilities',
    '工具耗材': 'Tools & supplies', '其他': 'Other'
  },
  logType: {
    '定植': 'Transplanting', '浇水': 'Watering', '施肥': 'Fertilizing', '打药': 'Spraying',
    '整枝': 'Pruning', '蘸花': 'Flower dipping', '疏果': 'Fruit thinning',
    '放风': 'Ventilation', '采收': 'Harvest', '其他': 'Other'
  },
  envSlot: { '早': 'Morning', '中': 'Midday', '晚': 'Evening' },
  fertKind: {
    '浇水': 'Watering', '施肥': 'Fertilizing', '基肥': 'Base dressing',
    '追肥': 'Top dressing', '水肥一体': 'Fertigation', '叶面肥': 'Foliar feed'
  },
  fertMethod: { '滴灌': 'Drip', '沟灌': 'Furrow', '漫灌': 'Flood', '喷施': 'Spraying', '撒施': 'Broadcasting' },
  fertType: {
    '复合肥': 'Compound', '水溶肥': 'Water-soluble', '有机肥': 'Organic',
    '生物菌肥': 'Bio-fertilizer', '叶面肥': 'Foliar feed', '其他': 'Other'
  },
  soilMoisture: { '干': 'Dry', '适中': 'Moderate', '湿': 'Wet' },
  invCat: {
    '肥料': 'Fertilizer', '农药': 'Pesticides', '农膜': 'Film',
    '种子/种苗': 'Seed / seedling', '工具': 'Tools', '其他': 'Other'
  },
  purchaseTemplate: { '__默认__': 'Default template' },
  severity: { '轻': 'Mild', '中': 'Moderate', '重': 'Severe' },
  sprayMethod: { '喷雾': 'Spraying', '烟熏': 'Fumigation', '灌根': 'Drenching', '撒施': 'Broadcasting', '待确认': 'TBD' },
  conType: {
    '小工零工': 'Casual labour', '农资店老板': 'Supply store owner',
    '安全管理人员': 'Safety officer', '其他': 'Other'
  },
  shiftRole: { '早班': 'Morning shift', '白班': 'Day shift', '晚班': 'Evening shift', '全天': 'All day', '临时': 'Temporary' },
  batchStatus: { active: 'In progress', closed: 'Ended' },
  ecStage: { '苗期': 'Seedling', '开花期': 'Flowering', '坐果期': 'Fruit set', '膨果期': 'Fruit swelling', '采收期': 'Harvest', '通用': 'General' },
  fertApply: { '滴灌': 'Drip', '冲施': 'Surface fertigation', '叶面': 'Foliar', '基施': 'Basal' },
  solubility: { '高': 'High', '中': 'Medium', '低': 'Low' },
  matState: { '固体': 'Solid', '液体': 'Liquid' },
  matCat: {
    '氮肥': 'N fertilizer', '磷肥': 'P fertilizer', '钾肥': 'K fertilizer', '钙肥': 'Ca fertilizer', '镁肥': 'Mg fertilizer',
    '复合/水溶': 'Compound/water-soluble', '微量元素': 'Micronutrients', '有机': 'Organic', '其他': 'Other'
  },
  crossStatus: {
    '设计中': 'In design', '已配组': 'Crossed', 'F1 种植': 'F1 grown',
    'F2 选择': 'F2 selection', '已淘汰': 'Discarded', '已定名': 'Named'
  },
  risk: { '高': 'High', '中': 'Moderate', '低': 'Low' },
  pcat: {
    '杀菌剂·真菌/广谱': 'Fungicides · fungal / broad-spectrum', '杀菌剂·卵菌': 'Fungicides · oomycetes',
    '杀细菌剂': 'Bactericides', '病毒病防控': 'Virus disease control',
    '杀虫剂': 'Insecticides', '杀螨剂': 'Acaricides',
    '杀线虫与软体动物': 'Nematicides & molluscicides', '植物生长调节剂': 'Plant growth regulators'
  },
  ptarget: {
    '灰霉病': 'Gray mold', '菌核病': 'Sclerotinia rot', '灰叶斑病': 'Gray leaf spot', '白粉病': 'Powdery mildew',
    '早疫病': 'Early blight', '黑斑病': 'Black spot', '叶霉病': 'Leaf mold', '斑枯病': 'Septoria leaf spot',
    '炭疽病': 'Anthracnose', '茎基腐病': 'Basal stem rot', '疫霉根腐病': 'Phytophthora root rot', '镰孢根腐病': 'Fusarium root rot',
    '白绢病': 'Southern blight', '立枯病': 'Rhizoctonia damping-off', '枯萎病': 'Fusarium wilt', '晚疫病': 'Late blight',
    '绵疫病': 'Buckeye rot', '猝倒病': 'Damping-off', '溃疡病': 'Bacterial canker', '疮痂病': 'Bacterial spot',
    '细菌性斑点病': 'Bacterial speck', '细菌性髓部坏死': 'Bacterial pith necrosis', '软腐病': 'Soft rot', '青枯病': 'Bacterial wilt',
    '黄化曲叶病毒病': 'Yellow leaf curl virus', '花叶病毒病': 'Mosaic virus', '斑萎病毒病': 'Spotted wilt virus', '褐色皱果病毒病': 'Brown rugose fruit virus',
    '蚜虫': 'Aphids', '白粉虱': 'Greenhouse whitefly', '烟粉虱': 'Sweetpotato whitefly', '蓟马': 'Thrips',
    '茶黄螨': 'Broad mite', '番茄潜叶蛾': 'Tomato leafminer', '棉铃虫': 'Cotton bollworm', '斜纹夜蛾': 'Tobacco cutworm',
    '甜菜夜蛾': 'Beet armyworm', '美洲斑潜蝇': 'Vegetable leafminer', '红蜘蛛(二斑叶螨)': 'Two-spotted spider mite', '番茄刺皮瘿螨': 'Tomato russet mite',
    '小地老虎': 'Black cutworm', '根结线虫': 'Root-knot nematode', '蛞蝓/蜗牛': 'Slugs & snails',
    '番茄幼苗徒长控制': 'Seedling leggy-growth control', '番茄坐果促进': 'Fruit set promotion', '番茄低温落花': 'Cold-stress flower drop', '番茄落果': 'Fruit drop',
    '番茄扦插生根': 'Cutting rooting', '番茄促根': 'Rooting promotion', '番茄落花落果': 'Flower & fruit drop', '番茄转色催熟': 'Ripening & color advance'
  }
}
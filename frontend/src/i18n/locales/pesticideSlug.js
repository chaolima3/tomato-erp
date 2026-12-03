// 中文农药名 → 稳定 ASCII slug。
// 由 script 从 backend/app/agro.py 的 PESTICIDES 派生（slug 取英文字段 en）。
// 中文不进 i18n key 路径，避免括号/标点破坏查找；后端新增药未命中时整块回退中文原文。
export default {
  "嘧霉胺": "pyrimethanil",   // pyrimethanil
  "咯菌腈": "fludioxonil",   // fludioxonil
  "嘧菌环胺": "cyprodinil",   // cyprodinil
  "啶酰菌胺": "boscalid",   // boscalid
  "腐霉利": "procymidone",   // procymidone
  "异菌脲": "iprodione",   // iprodione
  "苯醚甲环唑": "difenoconazole",   // difenoconazole
  "腈菌唑": "myclobutanil",   // myclobutanil
  "嘧菌酯": "azoxystrobin",   // azoxystrobin
  "吡唑醚菌酯": "pyraclostrobin",   // pyraclostrobin
  "氟唑菌酰胺": "fluxapyroxad",   // fluxapyroxad
  "氟吡菌酰胺": "fluopyram",   // fluopyram
  "噻呋酰胺": "thifluzamide",   // thifluzamide
  "咪鲜胺": "prochloraz",   // prochloraz
  "乙嘧酚磺酸酯": "bupirimate",   // bupirimate
  "硫磺": "sulfur",   // sulfur
  "百菌清": "chlorothalonil",   // chlorothalonil
  "代森锰锌": "mancozeb",   // mancozeb
  "甲基硫菌灵": "thiophanate_methyl",   // thiophanate-methyl
  "恶霉灵": "hymexazol",   // hymexazol
  "氟噻唑吡乙酮": "oxathiapiprolin",   // oxathiapiprolin
  "双炔酰菌胺": "mandipropamid",   // mandipropamid
  "烯酰吗啉": "dimethomorph",   // dimethomorph
  "氟吡菌胺": "fluopicolide",   // fluopicolide
  "霜脲氰": "cymoxanil",   // cymoxanil
  "霜霉威盐酸盐": "propamocarb_hydrochloride",   // propamocarb-hydrochloride
  "氢氧化铜": "copper_hydroxide",   // copper hydroxide
  "王铜": "copper_oxychloride",   // copper oxychloride
  "噻唑锌": "zinc_thiazole",   // zinc thiazole
  "中生菌素": "zhongshengmycin",   // zhongshengmycin
  "春雷霉素": "kasugamycin",   // kasugamycin
  "氨基寡糖素": "oligosaccharin",   // oligosaccharin
  "宁南霉素": "ningnanmycin",   // ningnanmycin
  "吡虫啉": "imidacloprid",   // imidacloprid
  "噻虫嗪": "thiamethoxam",   // thiamethoxam
  "呋虫胺": "dinotefuran",   // dinotefuran
  "螺虫乙酯": "spirotetramat",   // spirotetramat
  "吡丙醚": "pyriproxyfen",   // pyriproxyfen
  "噻嗪酮": "buprofezin",   // buprofezin
  "双丙环虫酯": "afidopyropen",   // afidopyropen
  "氟啶虫酰胺": "flonicamid",   // flonicamid
  "溴氰虫酰胺": "cyantraniliprole",   // cyantraniliprole
  "氯虫苯甲酰胺": "chlorantraniliprole",   // chlorantraniliprole
  "甲氨基阿维菌素苯甲酸盐（甲维盐）": "emamectin_benzoate",   // emamectin benzoate
  "多杀霉素": "spinosad",   // spinosad
  "乙基多杀菌素": "spinetoram",   // spinetoram
  "茚虫威": "indoxacarb",   // indoxacarb
  "虫螨腈": "chlorfenapyr",   // chlorfenapyr
  "灭蝇胺": "cyromazine",   // cyromazine
  "高效氯氟氰菊酯": "lambda_cyhalothrin",   // lambda-cyhalothrin
  "苏云金杆菌": "bacillus_thuringiensis_bt",   // Bacillus thuringiensis (Bt)
  "联苯肼酯": "bifenazate",   // bifenazate
  "乙螨唑": "etoxazole",   // etoxazole
  "螺螨酯": "spirodiclofen",   // spirodiclofen
  "螺甲螨酯": "spiromesifen",   // spiromesifen
  "噻唑膦": "fosthiazate",   // fosthiazate
  "淡紫拟青霉": "paecilomyces_lilacinus",   // Paecilomyces lilacinus
  "四聚乙醛": "metaldehyde",   // metaldehyde
  "戊唑醇": "tebuconazole",   // tebuconazole
  "氟硅唑": "flusilazole",   // flusilazole
  "丙环唑": "propiconazole",   // propiconazole
  "多抗霉素": "polyoxin_b",   // polyoxin B
  "枯草芽孢杆菌": "bacillus_subtilis",   // Bacillus subtilis
  "哈茨木霉菌": "trichoderma_harzianum",   // Trichoderma harzianum
  "多粘类芽孢杆菌": "paenibacillus_polymyxa",   // Paenibacillus polymyxa
  "乙蒜素": "ethylicin",   // ethylicin
  "甲基立枯磷": "tolclofos_methyl",   // tolclofos-methyl
  "啶虫脒": "acetamiprid",   // acetamiprid
  "噻虫胺": "clothianidin",   // clothianidin
  "阿维菌素": "abamectin",   // abamectin
  "氟铃脲": "hexaflumuron",   // hexaflumuron
  "苦参碱": "matrine",   // matrine
  "印楝素": "azadirachtin",   // azadirachtin
  "白僵菌": "beauveria_bassiana",   // Beauveria bassiana
  "绿僵菌": "metarhizium_anisopliae",   // Metarhizium anisopliae
  "核型多角体病毒": "nucleopolyhedrovirus_npv",   // Nucleopolyhedrovirus (NPV)
  "联苯菊酯": "bifenthrin",   // bifenthrin
  "哒螨灵": "pyridaben",   // pyridaben
  "炔螨特": "propargite",   // propargite
  "唑螨酯": "fenpyroximate",   // fenpyroximate
  "矮壮素": "chlormequat_chloride",   // chlormequat chloride
  "赤霉酸（GA3）": "gibberellic_acid_ga3",   // gibberellic acid (GA3)
  "防落素（对氯苯氧乙酸）": "4_cpa",   // 4-CPA
  "萘乙酸": "1_naphthylacetic_acid_naa",   // 1-naphthylacetic acid (NAA)
  "乙烯利": "ethephon",   // ethephon
}

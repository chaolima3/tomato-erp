// English translation of the 50 pest/disease profiles in backend/app/pest_details.py.
// Key scheme mirrors zh/pestdetail.js (pestdetail.<slug>.*); the Chinese name is a value,
// never part of the key path, so punctuation and long sentences cannot break lookups.
// Original terminology: Latin binomials, FRAC/IRAC group numbers and dose/range figures are preserved verbatim.
export default {
  greyMould: {
    name: "Grey mould",
    category: "Fungal disease",
    pathogen: "Botrytis cinerea (genus Botrytis)",
    sections: [
      { title: "Background & impact", body: "The most important disease of greenhouse tomatoes, widespread in winter and spring greenhouses with low temperature and poor light. Once it spreads during flowering and fruiting, fruit rot commonly reaches 20–40%, and it is the main cause of rotten flowers and fruit after flower dipping and of stem breakage." },
      { title: "Symptoms & damage", body: "Rot begins on spent petals, which turn brown and spread to the pedicel and young fruit; water-soaked grey-brown lesions appear on the fruit surface and progress to soft rot. Leaves develop V-shaped brown lesions with grey sporulation, and stem lesions girdle the stem, causing the part above to wilt." },
      { title: "Pathogen", body: "Botrytis cinerea (genus Botrytis), with more than 200 host species. It sporulates profusely and reproduces rapidly, and is widely regarded as one of the plant pathogens with the highest risk of fungicide resistance." },
      { title: "Conditions for development", body: "Infection occurs at 18–23℃ with relative humidity ≥90% and several hours of leaf-surface condensation. Flowering and the period when spent flowers remain colonised after dipping are the most susceptible stages. Prolonged overcast weather, insufficient ventilation, dense planting and excessive nitrogen (rank growth) aggravate it." },
      { title: "Spread", body: "Conidia spread on air currents and in splashing water and enter through spent flowers, wounds and senescent tissue. Sclerotia and crop debris overwinter in the soil and on the greenhouse structure." },
    ],
    drugs: [
      { name: "Fludioxonil", body: "Interferes with the histidine-kinase osmoregulatory signalling pathway and shows no cross-resistance with commonly used fungicides. In trials it suppresses conidial germination more strongly than pyrimethanil and similar products, and the suspension concentrate (SC) can be added to the flower-dipping solution to prevent flower rot. It is the first line of defence against grey mould." },
      { name: "Cyprodinil + fludioxonil (mixture)", body: "Dual mode of action (inhibition of methionine biosynthesis plus interference with osmotic signalling) suppresses both conidial germination and hyphal growth; one of the most reliable mixtures for grey mould at present." },
      { name: "Boscalid", body: "An SDHI that inhibits succinate dehydrogenase and blocks energy metabolism. It strongly suppresses hyphal growth and shows no cross-resistance with benzimidazoles or dicarboximides." },
    ],
    note: "Resistance in grey mould develops very rapidly: do not apply the same mode of action more than 2 times in succession, and rotate FRAC groups. Ventilate to lower humidity before spraying, and remove spent flowers and diseased fruit from the greenhouse."
  },
  earlyBlight: {
    name: "Early blight",
    category: "Fungal disease",
    pathogen: "Alternaria solani",
    sections: [
      { title: "Background & impact", body: "A common leaf disease worldwide, severe in both open-field and protected cultivation. It starts on older leaves in the middle and lower canopy; in an epidemic, leaves die layer by layer and concentric lesions appear at the fruit calyx, with yield losses of up to 20–30%." },
      { title: "Symptoms & damage", body: "Dark brown circular to spindle-shaped lesions on leaves with distinct concentric rings, resembling a target; dark brown, sunken concentric lesions on the stem base and fruit pedicel." },
      { title: "Pathogen", body: "Alternaria solani; sporulation requires high humidity and the spores are highly tolerant of adverse conditions." },
      { title: "Conditions for development", body: "An epidemic can develop after 2 days at a daily mean temperature of 21℃ and humidity >70%, with 26–28℃ optimal. Poor nutrition, weak plants and ageing lower leaves predispose." },
      { title: "Spread", body: "Air currents and rain splash; seed-borne; crop debris overwinters in the soil; entry through stomata and wounds." },
    ],
    drugs: [
      { name: "Difenoconazole", body: "A DMI (FRAC 3) that inhibits the key enzyme in ergosterol biosynthesis. It is highly active against Alternaria and strongly systemic and curative; it is the standard product for early blight." },
      { name: "Azoxystrobin/pyraclostrobin (QoI)", body: "Inhibits electron transport at mitochondrial complex III and blocks penetration during spore germination, with outstanding protectant activity; rotate with DMI to prevent resistance." },
      { name: "Pyraclostrobin + metiram (mixture)", body: "Protectant plus curative, two pathways. Metiram is a multi-site fungicide to which resistance is unlikely, making the mixture well suited to a base spray before overcast weather." },
    ],
    note: "Lower old leaves are the inoculum reservoir; remove them early in the epidemic and take them out of the greenhouse. Do not apply QoI products more than 2 times in succession."
  },
  leafMould: {
    name: "Leaf mould",
    category: "Fungal disease",
    pathogen: "Passalora fulva",
    sections: [
      { title: "Background & impact", body: "A high-incidence disease specific to greenhouses, commonly called \"black fuzz\". After an epidemic the photosynthetic area drops sharply and yield losses reach 10–30%; it occurs almost every year in humid greenhouses." },
      { title: "Symptoms & damage", body: "White mould spots first appear on the underside of leaves and become grey-purple velvety sporulation (conidia); corresponding chlorotic yellow patches appear on the upper surface. In severe cases the whole leaf dries and curls, and flowers and fruit may also be affected." },
      { title: "Pathogen", body: "Passalora fulva, which attacks tomato specifically; many physiological races exist and it readily overcomes resistance genes." },
      { title: "Conditions for development", body: "20–25℃ and humidity >80%; poor ventilation, night condensation and dense, rank growth increase severity." },
      { title: "Spread", body: "Spores circulate within the greenhouse on air currents; seed-borne and overwinters in crop debris; enters through stomata." },
    ],
    drugs: [
      { name: "Difenoconazole/flusilazole (DMI)", body: "Inhibits sterol biosynthesis and strongly suppresses hyphal growth of P. fulva; good systemic activity when sprayed on the underside of leaves." },
      { name: "Pyraclostrobin (QoI)", body: "Broad-spectrum protectant that inhibits spore germination and appressorium formation. Leaf mould carries a resistance risk to QoI, so rotate with DMI." },
      { name: "Kasugamycin + copper oxychloride (mixture)", body: "Agricultural antibiotic plus copper, two pathways and multiple sites; reduces inoculum early in the epidemic with low resistance risk." },
    ],
    note: "Spray the underside of leaves. Widen row spacing and remove old leaves promptly to lower humidity, and seal the greenhouse for disinfection after the crop is finished to kill debris-borne inoculum."
  },
  powderyMildew: {
    name: "Powdery mildew",
    category: "Fungal disease",
    pathogen: "Leveillula taurica",
    sections: [
      { title: "Background & impact", body: "A common leaf disease of warm, relatively dry greenhouses; it spreads in spring and autumn when the day–night temperature difference is large. It causes premature leaf senescence and, in severe cases, yield losses of 10–20%." },
      { title: "Symptoms & damage", body: "White powdery mould patches (mycelium plus conidia) on the leaf surface, later coalescing to cover the leaf, which curls and turns yellow. Unlike most fungi, saturated humidity suppresses rather than favours powdery mildew." },
      { title: "Pathogen", body: "Leveillula taurica, with a wide host range." },
      { title: "Conditions for development", body: "Optimal at 20–28℃ and 50–75% humidity — warm and relatively dry with large day–night temperature differences. Weak light and excessive nitrogen (rank growth) aggravate it." },
      { title: "Spread", body: "Conidia spread long distances on air currents; the asexual cycle is very fast (about one generation in 7 days)." },
    ],
    drugs: [
      { name: "Bupirimate", body: "A specific powdery-mildew fungicide (FRAC 8, inhibitor of purine metabolism); highly selective and systemic, with consistent control." },
      { name: "Difenoconazole/myclobutanil (DMI)", body: "Inhibits sterol biosynthesis and has high curative activity." },
      { name: "Pyraclostrobin + sulphur", body: "QoI complemented by multi-site sulphur. Sulphur fumigation in the greenhouse (when the greenhouse temperature is <30℃) is inexpensive and almost no resistance develops." },
    ],
    note: "Powdery mildew readily becomes resistant — rotate three mode-of-action classes within a season; remove diseased leaves early in the epidemic and take them out of the greenhouse."
  },
  sclerotiniaStemRot: {
    name: "Sclerotinia stem rot",
    category: "Fungal disease",
    pathogen: "Sclerotinia sclerotiorum",
    sections: [
      { title: "Background & impact", body: "An important stem and fruit disease of cool, humid greenhouses. In winter–spring epidemics whole plants collapse and fruit becomes wet-rotten, with concentrated and severe losses." },
      { title: "Symptoms & damage", body: "Water-soaked brown lesions at the stem base and branch forks progress to soft rot, with white cottony mould and black, rat-dropping-like sclerotia on the surface. Fruit rot is covered with white mould and the whole plant dies." },
      { title: "Pathogen", body: "Sclerotinia sclerotiorum, with more than 400 host species; sclerotia survive in soil for 5–8 years and the pathogen is notoriously persistent." },
      { title: "Conditions for development", body: "15–25℃ and humidity >85%; outbreaks occur under low temperature, poor light, condensation inside the greenhouse and a dense canopy. It colonises senescent tissue such as spent flowers and old leaves first." },
      { title: "Spread", body: "Germinating sclerotia eject ascospores that spread on air currents; mycelium also spreads by contact; irrigation and field operations move sclerotia around." },
    ],
    drugs: [
      { name: "Procymidone", body: "A dicarboximide (FRAC 2) that interferes with osmotic signal transduction; it strongly inhibits mycelial growth and sclerotium formation of S. sclerotiorum. A traditional specific treatment (note the resistance risk with consecutive use)." },
      { name: "Iprodione", body: "Same FRAC 2 group, with good adhesion; suitable for directed sprays at the stem base." },
      { name: "Pyrimethanil + Bacillus subtilis", body: "Chemical suppression plus biological occupation of the niche, reducing secondary infection in the greenhouse." },
    ],
    note: "Spray the stem base and branch forks; pull out plants with visible sclerotia and bury them deeply outside. Reduce soil sclerotia with deep ploughing plus greenhouse sealing and crop rotation."
  },
  fusariumWilt: {
    name: "Fusarium wilt",
    category: "Fungal disease",
    pathogen: "Fusarium oxysporum f.sp. lycopersici",
    sections: [
      { title: "Background & impact", body: "A typical soil-borne vascular disease that is common in continuously cropped greenhouses. Plants die slowly and the soil becomes progressively more infested each year, making it a core component of continuous-cropping problems." },
      { title: "Symptoms & damage", body: "Plants wilt at midday on sunny days and recover in the evening; after several cycles they die. The vascular bundles are brown when the stem is cut, and pink mould (sporodochia) is often present on the roots." },
      { title: "Pathogen", body: "Fusarium oxysporum f.sp. lycopersici; chlamydospores survive in soil for 6–10 years." },
      { title: "Conditions for development", body: "Soil temperature 25–30℃, moist soil and many root wounds. Continuous cropping, acidic soil and nematode root damage aggravate it." },
      { title: "Spread", body: "Soil, irrigation water and infected seedlings; enters the xylem through root wounds and root hairs." },
    ],
    drugs: [
      { name: "Grafted resistant rootstock (KNVF series etc.)", body: "The only cure: replacing the root system with rootstock resistance genes gives more than 90% control." },
      { name: "Hymexazol drench", body: "Inhibits the fungal respiratory chain and is taken up by roots, with an additional root-promoting effect; drench at transplanting and early in the epidemic." },
      { name: "Paenibacillus polymyxa drench", body: "Colonises the rhizosphere and occupies the niche, and secretes antimicrobial substances; repeated use over years markedly reduces incidence." },
    ],
    note: "Fungicides are essentially ineffective once the pathogen is inside the xylem — the core measures are grafting plus soil disinfection (calcium cyanamide/dazomet sealing) and rotation of more than 5 years."
  },
  anthracnose: {
    name: "Anthracnose",
    category: "Fungal disease",
    pathogen: "Colletotrichum spp.",
    sections: [
      { title: "Background & impact", body: "Mainly damages fruit from colour break to maturity; concentrated fruit rot occurs in rainy or flood-irrigated greenhouses, and the disease can continue after harvest in storage and transport." },
      { title: "Symptoms & damage", body: "Water-soaked pale brown small circular lesions on ripe fruit, which become sunken and expand into concentric rings covered with pink, sticky spore masses; the fruit soft-rots." },
      { title: "Pathogen", body: "Colletotrichum spp." },
      { title: "Conditions for development", body: "25–30℃ and humidity >95%; severe where water stands, planting is dense and there are many wounds on the fruit surface." },
      { title: "Spread", body: "Spread by rain and irrigation splash; acervuli produce spores repeatedly; crop debris and seed are sources of inoculum." },
    ],
    drugs: [
      { name: "Prochloraz", body: "Inhibits sterol and lipid metabolism; strong penetrant and eradicant activity against Colletotrichum and good rain fastness; pre-harvest treatment also suppresses post-harvest rot." },
      { name: "Difenoconazole (DMI)", body: "Systemic and curative; apply protectively before colour break." },
      { name: "Pyraclostrobin (QoI)", body: "Protectant that blocks spore germination." },
    ],
    note: "Prevention is the main strategy: from colour break onward, spray every 7–10 days; avoid flood irrigation and standing water on fruit; remove diseased fruit promptly."
  },
  greyLeafSpot: {
    name: "Grey leaf spot",
    category: "Fungal disease",
    pathogen: "Stemphylium solani",
    sections: [
      { title: "Background & impact", body: "One of the fastest-spreading leaf-spot diseases in protected cultivation in recent years; in an outbreak under prolonged overcast, foggy weather it can destroy the foliage within a week." },
      { title: "Symptoms & damage", body: "Grey-brown, nearly circular small lesions on the leaf surface with dark brown margins and pale grey centres that tend to perforate; in wet conditions grey-black mould develops on both sides of the lesion." },
      { title: "Pathogen", body: "Stemphylium solani." },
      { title: "Conditions for development", body: "18–25℃ and humidity >80%; prolonged overcast weather, fog and fluctuating temperatures favour epidemics; old leaves deficient in potassium are more affected." },
      { title: "Spread", body: "Air currents plus splash; seed-borne; overwinters in crop debris." },
    ],
    drugs: [
      { name: "Pyraclostrobin + difenoconazole (mixture)", body: "QoI plus DMI, two modes of action suppressing both spore germination and hyphal growth; highly effective against Stemphylium." },
      { name: "Difenoconazole + azoxystrobin (mixture)", body: "Systemic curative plus protectant; spray before the epidemic develops." },
      { name: "Kasugamycin + copper oxychloride (mixture)", body: "Reduces inoculum on the surface with low resistance risk." },
    ],
    note: "It can be controlled together with early blight; focus on protectant sprays before and after periods of prolonged overcast weather."
  },
  rhizoctoniaSeedlingBlight: {
    name: "Rhizoctonia seedling blight",
    category: "Fungal disease",
    pathogen: "Rhizoctonia solani",
    sections: [
      { title: "Background & impact", body: "A soil-borne disease of seedlings; where seedbeds are cropped continuously for years, seedling death reaches 20–50%, making it one of the most feared problems in raising seedlings." },
      { title: "Symptoms & damage", body: "Elliptical dark brown, sunken, constricted lesions on the stem base. Seedlings wilt by day and recover at night, and after several cycles die standing (they do not topple, which distinguishes this from damping off)." },
      { title: "Pathogen", body: "Rhizoctonia solani, a soil-inhabiting fungus whose sclerotia survive in soil for several years." },
      { title: "Conditions for development", body: "Soil temperature 20–28℃, high humidity in the seedbed, dense sowing, weak light and alternating cold and warm conditions." },
      { title: "Spread", body: "Contaminated soil and substrate and irrigation water; mycelium spreads across the seedbed, collapsing patches of seedlings in a circle." },
    ],
    drugs: [
      { name: "Hymexazol seedbed drench", body: "Inhibits mycelial respiration and is systemic, promoting root growth; the classic specific treatment for Rhizoctonia blight and damping off." },
      { name: "Tolclofos-methyl", body: "Highly specific; inhibits mycelial cell division; long residual activity as a soil treatment." },
      { name: "Trichoderma harzianum incorporated into substrate", body: "Occupies the niche and parasitises the pathogen; protects throughout seedling raising and is used alternately with chemical fungicides." },
    ],
    note: "Substrate disinfection plus water control are fundamental; after symptoms appear, immediately spread dry fungicide-treated soil to stop patch spread and reduce watering."
  },
  septoriaLeafSpot: {
    name: "Septoria leaf spot",
    category: "Fungal disease",
    pathogen: "Septoria lycopersici",
    sections: [
      { title: "Background & impact", body: "A common leaf disease in older production areas (known as \"white spot\"); it spreads in rainy years, and successive leaf death leads to sunscald and yield loss." },
      { title: "Symptoms & damage", body: "2–5 mm \"fish-eye\" spots on leaves — dark brown margins with grey-white centres bearing black pycnidia; stems and fruit can also be affected." },
      { title: "Pathogen", body: "Septoria lycopersici." },
      { title: "Conditions for development", body: "Spores are only released at 22–26℃ and 92–94% humidity; it starts on older leaves in the middle and lower canopy and spreads quickly after rain." },
      { title: "Spread", body: "Pycnidia absorb water and eject spores, spread mainly by rain splash; seed and crop debris carry the pathogen." },
    ],
    drugs: [
      { name: "Difenoconazole (DMI)", body: "High curative activity, consistently effective against Septoria." },
      { name: "Azoxystrobin (QoI)", body: "Protectant plus local curative activity." },
      { name: "Copper oxychloride/copper hydroxide (copper fungicides)", body: "Multi-site protection; apply as a base before rain to prevent spore ejection and spread." },
    ],
    note: "Spray once before and once after rain; avoid overhead irrigation that hits the foliage and switch to drip irrigation."
  },
  verticilliumWilt: {
    name: "Verticillium wilt",
    category: "Fungal disease",
    pathogen: "Verticillium dahliae",
    sections: [
      { title: "Background & impact", body: "A soil-borne vascular disease, known together with Fusarium wilt as the \"two wilts\". It is more severe in cool greenhouse regions, accumulating year by year in continuously cropped land with losses of 10–30%." },
      { title: "Symptoms & damage", body: "Marginal yellowing and interveinal chlorosis of lower leaves, with wilting confined to one side (known locally as \"half-sider\"). The vascular bundles are light brown and the course is slower than Fusarium wilt." },
      { title: "Pathogen", body: "Verticillium dahliae; microsclerotia survive in soil for more than 10 years and the host range is very wide." },
      { title: "Conditions for development", body: "Cool conditions at 20–25℃ are favourable and it is suppressed above 30℃; low-lying clay soils and continuous cropping increase severity." },
      { title: "Spread", body: "Soil, irrigation water and debris; enters the xylem through root wounds." },
    ],
    drugs: [
      { name: "Grafted resistant rootstock + dazomet/calcium cyanamide sealed treatment", body: "The only reliable combination — microsclerotia lie deep and chemical drenches rarely reach them." },
      { name: "Bacillus subtilis drench", body: "Rhizosphere colonisation plus induced resistance; slows the course of the disease." },
      { name: "Hymexazol drench", body: "Supports suppression of early infection." },
    ],
    note: "Chemical treatment is largely ineffective and prevention is key; remove diseased plants promptly and drench the planting hole with disinfectant."
  },
  southernBlight: {
    name: "Southern blight",
    category: "Fungal disease",
    pathogen: "Sclerotium rolfsii",
    sections: [
      { title: "Background & impact", body: "A soil-borne disease of hot, humid seasons; localised outbreaks in summer and over-summering greenhouses kill plants in patches." },
      { title: "Symptoms & damage", body: "White silky mycelium spreads radially over the stem base, followed by brown sclerotia the size of rapeseed. Roots and stems rot and the whole plant wilts." },
      { title: "Pathogen", body: "Sclerotium rolfsii; sclerotia survive in soil for 5–6 years." },
      { title: "Conditions for development", body: "Optimal at soil temperature 30–35℃ with high humidity; severe in acidic, loose sandy loam." },
      { title: "Spread", body: "Sclerotia spread with soil and run-off water; mycelium creeps along the soil surface and infects neighbouring plants." },
    ],
    drugs: [
      { name: "Thifluzamide stem-base drench", body: "An SDHI with high activity against Rhizoctonia and Sclerotium and long residual activity (the same spectrum as the standard rice sheath blight product)." },
      { name: "Tolclofos-methyl soil treatment", body: "Inhibits sclerotium germination." },
      { name: "Quicklime to raise pH + Trichoderma harzianum broadcast at ploughing", body: "Alkaline conditions suppress sclerotia, together with mycoparasitism." },
    ],
    note: "After pulling out diseased plants, seal the holes with lime or fungicide-treated soil; control water and prevent waterlogging during hot weather."
  },
  stemBaseRot: {
    name: "Stem base rot",
    category: "Fungal disease",
    pathogen: "Rhizoctonia solani / Fusarium solani complex",
    sections: [
      { title: "Background & impact", body: "A soil-borne complex of the stem base from seedling to mature plant (Rhizoctonia plus Fusarium etc.), common where transplanting is too deep or soil temperature is low, causing failed establishment and gaps in the row." },
      { title: "Symptoms & damage", body: "The stem base near the soil surface turns brown, becomes constricted and the cortex rots, and plants become yellow and wilted; pale brown mould develops under high humidity." },
      { title: "Pathogen", body: "Complex infection by Rhizoctonia solani / Fusarium solani and others." },
      { title: "Conditions for development", body: "Around 24℃ and high humidity; deep transplanting, thick earthing-up, low soil temperature and flood irrigation increase severity." },
      { title: "Spread", body: "Contaminated soil and substrate; entry through wounds." },
    ],
    drugs: [
      { name: "Metalaxyl + hymexazol drench", body: "Covers both oomycetes and Rhizoctonia/Fusarium; first choice during transplanting and establishment." },
      { name: "Azoxystrobin drench", body: "QoI with systemic upward movement; long residual protection of the stem base." },
      { name: "Water control and warming after transplanting", body: "A key agronomic measure — avoid a persistent water film on the stem base." },
    ],
    note: "Plant so that the stem base sits 1 cm below the cotyledons; deep planting must be avoided. For affected plants, expose the stem base by removing soil and drench with fungicide."
  },
  phytophthoraRootRot: {
    name: "Phytophthora root rot",
    category: "Fungal disease",
    pathogen: "Phytophthora parasitica (oomycete)",
    sections: [
      { title: "Background & impact", body: "A root disease caused by oomycetes that often appears suddenly after flood irrigation in the greenhouse; it spreads fast and kills plants in patches." },
      { title: "Symptoms & damage", body: "Roots show brown rot with pale brown water-soaked areas on the surface; above ground, plants wilt at midday and recover in the evening, then die entirely at later stages." },
      { title: "Pathogen", body: "Phytophthora parasitica (oomycete)." },
      { title: "Conditions for development", body: "Greenhouse temperature 28–31℃, humidity >90% and water-saturated soil make epidemics very likely." },
      { title: "Spread", body: "Zoospores spread with irrigation water, so every watering spreads the disease; infested soil carries the pathogen." },
    ],
    drugs: [
      { name: "Oxathiapiprolin", body: "The new generation of oomycete-specific chemistry (FRAC 49, OSBP inhibitor) and currently the most active product against Phytophthora; can be applied as a drench or a spray." },
      { name: "Fluopicolide + propamocarb hydrochloride (mixture)", body: "Disrupts phospholipid membranes and inhibits phosphorylation at two sites; a highly effective oomycete mixture with strong curative activity." },
      { name: "Dimethomorph", body: "FRAC 40, inhibits cell-wall synthesis; used as a supporting drench." },
    ],
    note: "Water control comes first — switch to drip irrigation with small, frequent applications; drench with enough water volume to reach the root zone."
  },
  fusariumRootRot: {
    name: "Fusarium root rot",
    category: "Fungal disease",
    pathogen: "Fusarium solani",
    sections: [
      { title: "Background & impact", body: "A common root disease in continuously cropped greenhouses; the same pathogen as Fusarium wilt but predominantly causing root rot. It chronically weakens plant vigour and reduces yield by 10–25%." },
      { title: "Symptoms & damage", body: "Main and lateral roots show brown rot and the cortex peels off easily; vascular bundles are brown up to 10 cm above ground; above ground, plants are chlorotic and stunted." },
      { title: "Pathogen", body: "Fusarium solani." },
      { title: "Conditions for development", body: "It occurs from 10–35℃ with 25℃ optimal, and spreads quickly at humidity >80%; continuous cropping, heavy clay soil and severe root damage increase severity." },
      { title: "Spread", body: "Soil, water and debris; entry through wounds." },
    ],
    drugs: [
      { name: "Hymexazol + prochloraz drench", body: "Dual mode of action suppressing Fusarium mycelium and chlamydospores." },
      { name: "Fluopyram drench", body: "An SDHI with strong systemic activity and root-to-shoot translocation, also controlling nematodes (dual targets: nematodes and Fusarium)." },
      { name: "Paenibacillus polymyxa drench", body: "Biological occupation of the niche for sustained suppression." },
    ],
    note: "Same strategy as for Fusarium wilt: greenhouse sealing, crop rotation and avoiding root damage."
  },
  alternariaFruitRot: {
    name: "Alternaria fruit rot",
    category: "Fungal disease",
    pathogen: "Alternaria alternata",
    sections: [
      { title: "Background & impact", body: "A fungal disease mainly of ripe fruit and a common cause of rot in storage, transport and shelf life." },
      { title: "Symptoms & damage", body: "Brown, sunken circular lesions on the fruit surface bearing black mould; they expand into dry or soft rot." },
      { title: "Pathogen", body: "Alternaria alternata, a weak parasite that mostly enters through wounds or senescent tissue." },
      { title: "Conditions for development", body: "23–27℃ and humidity >90%; wounds on the fruit surface (cracking, insect damage, sunscald) are the entry points." },
      { title: "Spread", body: "Air currents plus splash; overwinters in debris." },
    ],
    drugs: [
      { name: "Pyraclostrobin + difenoconazole", body: "Dual mode of action, highly effective against Alternaria." },
      { name: "Prochloraz", body: "Good penetrant and eradicant activity." },
    ],
    note: "The key is to reduce wounds on the fruit surface — prevent cracking and insects and handle fruit gently at harvest; do not bring diseased fruit into the packing house."
  },
  sourRot: {
    name: "Sour rot",
    category: "Fungal disease",
    pathogen: "Geotrichum candidum",
    sections: [
      { title: "Background & impact", body: "A secondary fungal disease of ripe fruit at harvest and in storage and transport, occurring only on weak or wounded fruit; in hot, muggy greenhouses rotten fruit has a sour smell." },
      { title: "Symptoms & damage", body: "Water-soaked soft rot with juice leakage and wrinkled skin; later a white mould layer and a sour odour." },
      { title: "Pathogen", body: "Geotrichum candidum." },
      { title: "Conditions for development", body: "23–28℃ and humidity >85%; it infects only low-vigour ripe fruit and wounded fruit." },
      { title: "Spread", body: "Spread by contact through juice, tools and handling during harvest, storage and transport." },
    ],
    drugs: [
      { name: "Azoxystrobin/pyraclostrobin", body: "Supporting suppression in the field." },
      { name: "Chlorine dioxide/calcium hypochlorite post-harvest wash", body: "Reduces inoculum during storage and transport." },
    ],
    note: "There is no specific highly effective fungicide — the key measures are preventing wounds, harvesting promptly and pre-cooling and storing at low temperature on the same day (consistent with UC IPM guidance)."
  },
  lateBlight: {
    name: "Late blight",
    category: "Oomycete disease",
    pathogen: "Phytophthora infestans (oomycete)",
    sections: [
      { title: "Background & impact", body: "The world's most destructive oomycete disease of tomato. After a primary focus appears in a cool, humid greenhouse it can destroy the whole crop within 3–7 days. It is a close relative of potato late blight." },
      { title: "Symptoms & damage", body: "Water-soaked dark green lesions at leaf tips and margins turn brown rapidly, with sparse white sporulation rings on the underside; dark brown necrotic streaks on stems; firm, cloudy blue-brown marbled lesions on fruit (not soft rot)." },
      { title: "Pathogen", body: "Phytophthora infestans (oomycete), which reproduces extremely fast and can complete several generations in a week." },
      { title: "Conditions for development", body: "Optimal at 18–22℃, humidity >95% and more than 10 hours of leaf wetness; cool, humid nights followed by warmer days best favour the infection cycle." },
      { title: "Spread", body: "Sporangia spread rapidly within the greenhouse on air currents and zoospores move in water films; crop debris and infected seedlings are primary sources." },
    ],
    drugs: [
      { name: "Oxathiapiprolin", body: "Currently the most active product against oomycetes (FRAC 49, OSBP inhibitor); protectant plus local curative activity; first choice for containing primary foci." },
      { name: "Mandipropamid", body: "FRAC 40, inhibits cell-wall synthesis; field efficacy above 96% with good rain fastness." },
      { name: "Fluopicolide + propamocarb hydrochloride (mixture)", body: "Two sites with strong curative activity; rapidly reduces the epidemic after infection." },
      { name: "Cymoxanil + mancozeb (mixture)", body: "Short-acting, strongly curative cymoxanil plus long-acting, multi-site protectant mancozeb; apply every 5–7 days after infection." },
    ],
    note: "Pull out primary foci immediately and apply a whole-greenhouse protective spray; chemical control must be combined with humidity management (ventilation, drip irrigation), otherwise it is wasted."
  },
  dampingOff: {
    name: "Damping off",
    category: "Oomycete disease",
    pathogen: "Pythium aphanidermatum (oomycete)",
    sections: [
      { title: "Background & impact", body: "The classic sudden-death disease of cold, wet seedbeds; the first week after emergence is most dangerous, with seedlings collapsing flat on the ground in patches." },
      { title: "Symptoms & damage", body: "The stem base becomes water-soaked, constricted and thin as a thread, and seedlings topple suddenly; white cottony mycelium is visible on the seedbed surface." },
      { title: "Pathogen", body: "Pythium aphanidermatum (oomycete)." },
      { title: "Conditions for development", body: "Soil temperature 15–16℃, waterlogged seedbeds, dense sowing and weak light." },
      { title: "Spread", body: "Contaminated soil and substrate; zoospores spread rapidly in water films." },
    ],
    drugs: [
      { name: "Hymexazol drench", body: "Classic seedbed treatment; kills oomycetes and promotes strong seedlings." },
      { name: "Propamocarb hydrochloride drench", body: "Specific for Pythium." },
      { name: "Metalaxyl + hymexazol", body: "Full coverage of the oomycete plus Rhizoctonia seedbed disease complex." },
    ],
    note: "Water control plus spreading dry fungicide-treated soil is the emergency combination; steam sterilisation or solarisation of the substrate is the most thorough measure."
  },
  phytophthoraFruitRot: {
    name: "Phytophthora fruit rot",
    category: "Oomycete disease",
    pathogen: "Phytophthora parasitica",
    sections: [
      { title: "Background & impact", body: "A fruit disease of hot, rainy seasons (\"rot-fruit plague\"); it spreads most readily when rain is followed by sudden sunshine, and unripe fruit drops and rots in large numbers." },
      { title: "Symptoms & damage", body: "Water-soaked brown lesions and soft rot on near-ripe fruit with white mould on the affected area; fallen fruit become a source of infection." },
      { title: "Pathogen", body: "Phytophthora parasitica." },
      { title: "Conditions for development", body: "25–30℃ and humidity >85%; waterlogging and dense planting increase severity." },
      { title: "Spread", body: "Rain splash plus zoospores spread in water; overwinters in soil." },
    ],
    drugs: [
      { name: "Mandipropamid/oxathiapiprolin", body: "Highly effective against oomycetes; protectant before rain." },
      { name: "Dimethomorph + mancozeb (mixture)", body: "A standard curative plus protectant combination." },
    ],
    note: "Lay plastic film under the fruit trusses to separate fruit from soil and remove fallen diseased fruit promptly; respray immediately after rain."
  },
  bacterialWilt: {
    name: "Bacterial wilt",
    category: "Bacterial disease",
    pathogen: "Ralstonia solanacearum species complex (mostly R. pseudosolanacearum in China)",
    sections: [
      { title: "Background & impact", body: "A destructive bacterial disease of hot, rainy seasons that causes acute green wilt and death of whole plants; plant incidence can reach 30–100%. It cannot be cured and can only be prevented." },
      { title: "Symptoms & damage", body: "Acute wilting of the whole plant at midday while the leaves remain green, with brief recovery in the early morning, followed by green wilt within 3–5 days. Vascular bundles are brown when the stem is cut and white bacterial ooze can be squeezed out." },
      { title: "Pathogen", body: "Ralstonia solanacearum species complex (the dominant strains in China are now mostly assigned to R. pseudosolanacearum), a soil-inhabiting bacterium with more than 200 host species." },
      { title: "Conditions for development", body: "Activity starts at a soil temperature of 25℃ with 30–37℃ optimal; outbreaks occur when soil water content is >25% and after long rain followed by sunshine; severe in acidic soils." },
      { title: "Spread", body: "Soil, irrigation water, tools and infected seedlings; enters through root wounds." },
    ],
    drugs: [
      { name: "Grafted resistant rootstock (Solanum torvum lines etc.)", body: "Currently the only reliable measure, with 80–95% control." },
      { name: "Zhongshengmycin / zinc thiazole drench", body: "Inhibits bacterial ribosomes and membrane function, reducing the early population and delaying disease onset." },
      { name: "Calcium cyanamide soil disinfection + pH adjustment", body: "Kills soil inoculum before transplanting and improves acidic soil." },
    ],
    note: "Pull out diseased plants immediately and drench the planting hole with disinfectant; switch to drip irrigation to eliminate run-off between beds; do not grow solanaceous crops in an affected greenhouse for 3 years."
  },
  bacterialCanker: {
    name: "Bacterial canker",
    category: "Bacterial disease",
    pathogen: "Clavibacter michiganensis subsp. michiganensis",
    sections: [
      { title: "Background & impact", body: "A quarantine bacterial disease in which contaminated seed is the main source; after spreading through pruning it causes systemic death of the whole plant, with losses up to more than 70%." },
      { title: "Symptoms & damage", body: "Unilateral wilting and leaf curling of lower leaves with scorched margins; pale brown to white narrow, elongated canker streaks on stems with hollow, discoloured pith; \"bird's-eye\" spots on fruit (brown centre with a white halo)." },
      { title: "Pathogen", body: "Clavibacter michiganensis subsp. michiganensis (Gram-positive bacterium)." },
      { title: "Conditions for development", body: "Warm, humid conditions at 18–27℃ with long leaf wetness are most favourable; wounds from pruning and side-shoot removal are the main entry routes." },
      { title: "Spread", body: "Seed spreads the pathogen over long distances; within the greenhouse it spreads through sap, tools and rain splash." },
    ],
    drugs: [
      { name: "Hot-water seed treatment (55℃ for 25 minutes)", body: "The only treatment that reliably kills the pathogen inside seed; the first \"specific\" measure for bacterial canker control." },
      { name: "Copper hydroxide/copper oxychloride seedling spray", body: "Reduces bacteria on the surface in the seedbed (streptomycin is now restricted for use on vegetables, so copper products are the main alternative)." },
      { name: "Zinc thiazole/zhongshengmycin", body: "Supporting suppression in the field, combined with agronomic measures such as one tool per greenhouse and tool disinfection." },
    ],
    note: "Bag and remove suspect plants whole from the greenhouse; prune healthy plants before suspect ones and disinfect tools in between; ask for a phytosanitary certificate when buying seedlings."
  },
  bacterialSpeck: {
    name: "Bacterial speck",
    category: "Bacterial disease",
    pathogen: "Pseudomonas syringae pv. tomato",
    sections: [
      { title: "Background & impact", body: "A bacterial leaf and fruit disease of cool, humid greenhouses, common in seedbeds and early-spring greenhouses; it reduces photosynthesis and causes skin blemishes that downgrade fruit." },
      { title: "Symptoms & damage", body: "Small dark brown to black circular spots with yellow halos on leaves, which coalesce and kill the leaf; small brown raised spots on fruit resembling \"fly specks\"." },
      { title: "Pathogen", body: "Pseudomonas syringae pv. tomato." },
      { title: "Conditions for development", body: "Cooler than 25℃ and humidity >80%; severe with wind-driven rain splash and heavy dew." },
      { title: "Spread", body: "Seed-borne plus splash dispersal plus contact during field operations." },
    ],
    drugs: [
      { name: "Copper oxychloride/copper hydroxide", body: "Multi-site action of copper ions; the standard product for bacterial speck." },
      { name: "Zhongshengmycin", body: "An agricultural antibiotic that inhibits bacterial protein synthesis; rotate with copper." },
      { name: "Zinc thiazole", body: "Metal complexation inhibits bacterial enzyme systems; safe at the seedling stage." },
    ],
    note: "It shares a control programme with bacterial spot; avoid leaving foliage wet for long periods when irrigating."
  },
  bacterialPithNecrosis: {
    name: "Bacterial pith necrosis",
    category: "Bacterial disease",
    pathogen: "Pseudomonas corrugata",
    sections: [
      { title: "Background & impact", body: "A systemic bacterial disease that has increased in protected cultivation in recent years; it spreads after pruning in cool, low-light greenhouses and pith necrosis is difficult to treat." },
      { title: "Symptoms & damage", body: "Pale brown to dark brown streaks on the outside of stems with brown, hollow, foul-smelling pith; upper leaves yellow and wilt; bacterial ooze exudes from the stem surface under high humidity." },
      { title: "Pathogen", body: "Pseudomonas corrugata." },
      { title: "Conditions for development", body: "Low temperature and poor light, high humidity, excessive nitrogen (rank growth), pruning wounds and dense planting." },
      { title: "Spread", body: "Sap, tools and irrigation water; entry into the pith through wounds." },
    ],
    drugs: [
      { name: "Kasugamycin + copper oxychloride", body: "Agricultural antibiotic plus copper applied along the stem, suppressing bacteria external to the pith." },
      { name: "Zinc thiazole", body: "Paint the stem streaks and spray." },
      { name: "Prune on sunny mornings + single-stem training + wider plant spacing", body: "The agronomic core — fewer wounds and lower humidity." },
    ],
    note: "There is no systemic specific product; the priority is reducing wounds and humidity; remove severely affected plants entirely."
  },
  bacterialSpot: {
    name: "Bacterial spot",
    category: "Bacterial disease",
    pathogen: "Xanthomonas vesicatoria / X. euvesicatoria / X. perforans complex",
    sections: [
      { title: "Background & impact", body: "A bacterial leaf and fruit disease of hot, humid seasons, spreading after heavy rain and storms; scabby lesions on fruit directly lower market grade." },
      { title: "Symptoms & damage", body: "Irregular water-soaked lesions on leaves turning brown with yellow halos; raised brown scabby spots on young fruit; brown streaks on stems." },
      { title: "Pathogen", body: "Xanthomonas vesicatoria / X. euvesicatoria / X. perforans and related species (the same control approach applies)." },
      { title: "Conditions for development", body: "27–30℃ and high humidity; spreads after rainy periods and storms." },
      { title: "Spread", body: "Seed-borne, rain splash and contact during field operations." },
    ],
    drugs: [
      { name: "Copper oxychloride/copper hydroxide", body: "First choice among copper products; apply protectively before symptoms appear." },
      { name: "Thiodiazole-copper/zinc thiazole (organic copper)", body: "Good systemic activity and gentle on the fruit surface." },
      { name: "Zhongshengmycin", body: "Rotate with copper." },
    ],
    note: "Spray copper once before and once after storms; disinfect seed with hot-water treatment."
  },
  softRot: {
    name: "Soft rot",
    category: "Bacterial disease",
    pathogen: "Pectobacterium carotovorum",
    sections: [
      { title: "Background & impact", body: "A bacterial soft rot of fruit at harvest, common on fruit with pruning wounds and insect damage; diseased fruit leak juice with a foul smell and spread very rapidly." },
      { title: "Symptoms & damage", body: "Water-soaked discoloured lesions on the fruit surface rapidly become soft rot; the skin stays intact while the flesh breaks down and leaks juice with a foul odour." },
      { title: "Pathogen", body: "Pectobacterium carotovorum." },
      { title: "Conditions for development", body: "25–30℃ and high greenhouse humidity; wounds are always required." },
      { title: "Spread", body: "Splash water, insects and tools." },
    ],
    drugs: [
      { name: "Copper oxychloride/copper hydroxide", body: "Wound protection; spray before harvest." },
      { name: "Agronomic combination: short, flat pruning stubs + control of fruit-boring insects + gentle harvesting and handling", body: "No wounds means no soft rot." },
    ],
    note: "There is no systemic curative product; take diseased fruit out and bury it deeply."
  },
  tylcv: {
    name: "Tomato yellow leaf curl virus (TYLCV)",
    category: "Viral disease",
    pathogen: "Tomato yellow leaf curl virus (TYLCV, Geminiviridae)",
    sections: [
      { title: "Background & impact", body: "The number-one viral disease of protected cultivation, spread by whitefly; losses can reach 70–100% and it has destroyed large production areas in several provinces. Infection at the seedling stage causes the greatest loss." },
      { title: "Symptoms & damage", body: "New leaves become yellow, wrinkled and small with upward-curled margins and shortened internodes giving a bushy appearance; infected mature plants set far less fruit, which is small and of poor quality." },
      { title: "Pathogen", body: "Tomato yellow leaf curl virus (TYLCV, Geminiviridae), transmitted persistently by Bemisia tabaci, which remains infectious for life after acquiring the virus." },
      { title: "Conditions for development", body: "Epidemics occur in hot, dry seasons when whitefly populations are high; whitefly can transmit the virus after only 15 minutes of acquisition." },
      { title: "Spread", body: "Whitefly (biotypes B/Q) is the main vector; grafting and sap transmission are inefficient; seed transmission is essentially absent." },
    ],
    drugs: [
      { name: "TYLCV-resistant varieties (Ty-1 to Ty-5 gene lines)", body: "The only \"specific cure\" — mainstream resistant varieties can keep incidence below 5%." },
      { name: "Thiamethoxam/dinotefuran seedling drench + pyriproxyfen in the greenhouse", body: "Controlling the vector is equivalent to controlling the disease; one seedling drench protects for 20–30 days." },
      { name: "Chitosan oligosaccharide/lentinan", body: "Induces systemic resistance and alleviates symptoms — not a curative agent." },
    ],
    note: "There are no curative products. Insect exclusion (60-mesh netting + yellow sticky traps + seedling drench) and resistant varieties are the entire core strategy; clear out crop residues and volunteer seedlings before transplanting."
  },
  mosaicVirus: {
    name: "Mosaic virus (TMV/ToMV/CMV)",
    category: "Viral disease",
    pathogen: "Tobacco mosaic virus (TMV) / tomato mosaic virus (ToMV) / cucumber mosaic virus (CMV)",
    sections: [
      { title: "Background & impact", body: "A classic, long-established viral disease whose contact transmission lets it spread extremely fast during pruning; losses are 10–30% and heavier when mixed with CMV." },
      { title: "Symptoms & damage", body: "Yellow-green mosaic mottling on leaves, fern-leaf distortion or blister-like patches; flower-pattern mottling and necrotic streaks on fruit reduce marketable yield." },
      { title: "Pathogen", body: "Tobacco mosaic virus (TMV)/tomato mosaic virus (ToMV) — sap-transmitted and extremely stable outside the plant — together with cucumber mosaic virus (CMV, transmitted by aphids)." },
      { title: "Conditions for development", body: "Aggravated at temperatures >25℃ and by cross-contamination during pruning and side-shoot removal; CMV epidemics occur when aphid populations are high." },
      { title: "Spread", body: "Sap, tools and hands (TMV remains stable outside the plant for months); aphids transmit CMV non-persistently; seed can carry the virus on its surface." },
    ],
    drugs: [
      { name: "ToMV-resistant varieties (Tm-2² and other genes) + seed treatment", body: "Soak seed in 10% trisodium phosphate for 20 minutes or use dry-heat treatment to cut off the two main primary sources." },
      { name: "Thiamethoxam seedling drench + yellow sticky traps", body: "Suppresses aphids to prevent CMV." },
      { name: "Chitosan oligosaccharide/ningnanmycin", body: "Induces resistance and inhibits virus replication; alleviates but does not cure." },
    ],
    note: "Wash hands with soapy water between operations and soak tools in 10% skimmed milk or trisodium phosphate; remove infected plants immediately."
  },
  tswv: {
    name: "Tomato spotted wilt virus (TSWV)",
    category: "Viral disease",
    pathogen: "Tomato spotted wilt virus (TSWV, Tospoviridae)",
    sections: [
      { title: "Background & impact", body: "A globally quarantine-significant viral disease transmitted by thrips; it reaches explosive epidemics in greenhouse areas with poor thrips control and can cause total crop loss." },
      { title: "Symptoms & damage", body: "Concentric necrotic rings on leaves and brown streaks on stems; ring-shaped sunken yellow-brown lesions and distortion on fruit." },
      { title: "Pathogen", body: "Tomato spotted wilt virus (TSWV, Tospoviridae; formerly listed under Bunyaviridae); only thrips larvae acquire the virus and adults remain infectious for life." },
      { title: "Conditions for development", body: "Epidemics occur at high temperatures when thrips populations are large." },
      { title: "Spread", body: "Persistent transmission by thrips such as Frankliniella occidentalis; infected seedlings and cut flowers spread it over long distances." },
    ],
    drugs: [
      { name: "Spinetoram", body: "Acts on nicotinic acetylcholine receptors and is currently the most active product against adult and larval thrips, while being relatively safe for many natural enemies — controlling thrips means controlling TSWV." },
      { name: "TSWV-resistant varieties (Sw-5 gene lines)", body: "The main resistance source; thrips control must accompany it to prevent resistance breakdown." },
      { name: "Blue sticky-trap monitoring + weed clearing around the greenhouse", body: "Suppresses both thrips and virus sources." },
    ],
    note: "There are no curative products; the fact that thrips acquire the virus as larvae makes seedling-stage vector control the critical window."
  },
  tobrfv: {
    name: "Tomato brown rugose fruit virus (ToBRFV)",
    category: "Viral disease",
    pathogen: "Tomato brown rugose fruit virus (ToBRFV, genus Tobamovirus)",
    sections: [
      { title: "Background & impact", body: "A quarantine viral disease that has spread worldwide since 2014 and can overcome the Tm-2² resistance gene; brown wrinkled patches on fruit make it unsaleable, and many countries destroy affected crops on detection." },
      { title: "Symptoms & damage", body: "Brown patches and wrinkled, distorted skin on fruit; leaf symptoms are mild or a mosaic." },
      { title: "Pathogen", body: "Tomato brown rugose fruit virus (ToBRFV, genus Tobamovirus); contact transmission is extremely efficient, with stability outside the plant equal to TMV." },
      { title: "Conditions for development", body: "Any season; bumblebee pollination can also transmit the virus." },
      { title: "Spread", body: "Sap, hands, tools, clothing, containers and contaminated seed surfaces; not seed-transmitted and no vector." },
    ],
    drugs: [
      { name: "Commercial ToBRFV-resistant varieties (available from 2023)", body: "NRGene announced the first highly resistant commercial variety and Bayer and others have released multi-gene stacked varieties — a two-line defence of \"resistant varieties + hygiene and quarantine\". Resistance breakdown has been reported under high virus pressure, so variety resistance must be re-checked against local strains." },
      { name: "Hygiene and quarantine system (first line of defence where no curative product exists)", body: "Change clothes and wash hands before entering, disinfect tools with 2% sodium hydroxide or 10% trisodium phosphate, and require phytosanitary certificates for seedlings." },
      { name: "Remove infected plants immediately, seal and take them out of the greenhouse", body: "Stop work in the contact area and disinfect to prevent spread through field operations." },
    ],
    note: "There is no curative product; resistant varieties have been commercialised since 2023 but resistance sources are limited. Seedling nurseries and young plants of new varieties remain the biggest risk entry points — trial introduced varieties on a small area first."
  },
  aphids: {
    name: "Aphids",
    category: "Piercing-sucking insect",
    pathogen: "Myzus persicae / Aphis gossypii",
    sections: [
      { title: "Background & impact", body: "The most common piercing-sucking pest from seedling to mature plant; direct damage is limited, and the main harm is virus transmission (CMV and more than 50 other viruses) and honeydew-induced sooty mould." },
      { title: "Symptoms & damage", body: "Sap feeding on young shoots causes leaf curling and wrinkling; honeydew contaminates leaves and fruit and leads to sooty mould; virus transmission causes mosaic and fern-leaf symptoms." },
      { title: "Pest", body: "Green peach aphid (Myzus persicae)/cotton aphid (Aphis gossypii); they reproduce by parthenogenesis, with a generation every 5–7 days and exponential population growth." },
      { title: "Conditions for development", body: "Dry weather with little rain at 16–26℃ favours outbreaks; populations grow faster when natural enemies are absent in the greenhouse." },
      { title: "Spread", body: "Winged aphids migrate in on air currents and through greenhouse openings; infested seedlings introduce them at transplanting." },
    ],
    drugs: [
      { name: "Afidopyropen", body: "The new 9D mode of action makes aphids stop feeding quickly; no cross-resistance with existing products and safe for natural enemies; first choice during the harvest period." },
      { name: "Flonicamid", body: "9C, specific against piercing-sucking pests with long systemic residual activity." },
      { name: "Thiamethoxam seedbed drench", body: "4A systemic; one seedling-stage application protects for 20–30 days (with neonicotinoids, note pollinating bees and the pre-harvest interval)." },
    ],
    note: "Monitor with 20–25 yellow sticky traps per mu and fit 60-mesh insect netting over vents; control must also target virus transmission — treat as soon as aphids appear."
  },
  greenhouseWhitefly: {
    name: "Greenhouse whitefly",
    category: "Piercing-sucking insect",
    pathogen: "Trialeurodes vaporariorum",
    sections: [
      { title: "Background & impact", body: "The classic \"unsprayable\" year-round greenhouse pest: overlapping life stages and very rapid reproduction. Honeydew sooty mould plus virus transmission cause losses that often exceed 20%." },
      { title: "Symptoms & damage", body: "Adults and nymphs cluster on the underside of leaves and suck sap, causing chlorosis and curling; honeydew induces sooty mould that contaminates fruit; it transmits viruses." },
      { title: "Pest", body: "Trialeurodes vaporariorum; a single female lays 300+ eggs and a generation takes 25–30 days in summer." },
      { title: "Conditions for development", body: "Optimal reproduction at 18–21℃ and adult activity at 25–30℃; continuous cycling all year in the greenhouse." },
      { title: "Spread", body: "Spreads with seedlings, ventilation and field operations; the greenhouse is a year-round reservoir." },
    ],
    drugs: [
      { name: "Spirotetramat", body: "Mode of action 23, two-way systemic (xylem and phloem); kills eggs and nymphs with residual activity of more than 3 weeks; the standard product in whitefly programmes." },
      { name: "Pyriproxyfen", body: "7C insect growth regulator specific to eggs and nymphs (Israeli experience: consecutive use selects for resistance, so rotation is essential)." },
      { name: "Afidopyropen", body: "9D, fast-acting against adults with no cross-resistance." },
      { name: "Release of Encarsia formosa/Amblyseius swirskii", body: "Core of biological control, compatible with selective insecticides (use at the recommended intervals)." },
    ],
    note: "The iron rule of resistance management: never use the same mode of action for 2 consecutive generations — rotate 7C/23/28/9D each season; yellow sticky traps plus insect netting at greenhouse openings are fundamental."
  },
  silverleafWhitefly: {
    name: "Silverleaf whitefly (Bemisia tabaci)",
    category: "Piercing-sucking insect",
    pathogen: "Bemisia tabaci species complex",
    sections: [
      { title: "Background & impact", body: "More heat-tolerant and insecticide-resistant than greenhouse whitefly and the only effective vector of TYLCV; biotype Q (MED) has a broad resistance spectrum and is harder to control." },
      { title: "Symptoms & damage", body: "Sap feeding and honeydew sooty mould as with greenhouse whitefly, plus highly efficient and persistent transmission of TYLCV and other geminiviruses." },
      { title: "Pest", body: "Bemisia tabaci species complex; most active at 25–30℃ with a generation every 15–20 days." },
      { title: "Conditions for development", body: "Warmth-loving and drought-tolerant, with outbreaks in summer and autumn greenhouses; widely resistant to historical products such as organophosphates." },
      { title: "Spread", body: "Spreads long distances with flower and vegetable seedlings; short-distance movement on greenhouse air currents." },
    ],
    drugs: [
      { name: "Cyantraniliprole", body: "Mode of action 28; one of the most effective products against B. tabaci in recent multi-country trials. Registered for foliar spray, with trial data for drenching (drip application is off-label)." },
      { name: "Spiromesifen", body: "Mode of action 23, kills eggs and nymphs; forms the backbone of resistance management together with cyantraniliprole." },
      { name: "Pyriproxyfen/buprofezin", body: "IGRs suppress eggs and nymphs (resistance to pyriproxyfen has appeared in biotype Q, so consecutive use is limited)." },
      { name: "Afidopyropen", body: "9D, a fast-acting rotation partner." },
    ],
    note: "Do not use the same IRAC group within 21 days; drenching seedlings once (1 application) with a systemic insecticide before transplanting so they carry the product into the field is the key window for early suppression."
  },
  thrips: {
    name: "Thrips",
    category: "Piercing-sucking insect",
    pathogen: "Thrips palmi / Frankliniella occidentalis",
    sections: [
      { title: "Background & impact", body: "Tiny rasping-sucking pests that cause silvering and distortion on young leaves, flowers and fruit; more importantly they transmit TSWV and other viruses — a small pest with a large impact." },
      { title: "Symptoms & damage", body: "Rasping on young leaves produces silvery-grey streaks and curling; petals fade and young fruit develop corky scars; it transmits TSWV." },
      { title: "Pest", body: "Thrips palmi/Frankliniella occidentalis, about one generation in 15 days at 25–30℃; eggs are laid inside flowers and within leaf tissue." },
      { title: "Conditions for development", body: "Optimal at 25–30℃ and 60–80% humidity; severe in hot, dry greenhouses." },
      { title: "Spread", body: "Spreads on air currents and with seedlings; blue sticky traps can monitor it." },
    ],
    drugs: [
      { name: "Spinetoram", body: "Mode of action 5; highly toxic to adult and larval thrips and able to penetrate into flowers; the first choice for thrips control worldwide." },
      { name: "Chlorfenapyr", body: "Mode of action 13, mitochondrial oxidative uncoupling; fast-acting and complementary to the spinosyns." },
      { name: "Emamectin benzoate", body: "Mode of action 6 with translaminar activity; suppresses larvae hidden in flowers and leaf tissue." },
    ],
    note: "Use 30–40 blue sticky traps per mu; spray in the evening before flowers close; neonicotinoids have limited effect on thrips and harm pollinating bees."
  },
  twospottedSpiderMite: {
    name: "Two-spotted spider mite",
    category: "Mite",
    pathogen: "Tetranychus urticae",
    sections: [
      { title: "Background & impact", body: "The fastest-outbreaking spider mite in dry spring and autumn greenhouses, with a generation every 7–10 days; one of the most acaricide-resistant mite species worldwide." },
      { title: "Symptoms & damage", body: "Piercing-sucking on the underside of leaves produces grey-white chlorotic speckles; when dense, leaves dry, scorch and drop; it spins silk webbing to spread." },
      { title: "Pest", body: "Tetranychus urticae; outbreaks at 29–31℃ and humidity <55%." },
      { title: "Conditions for development", body: "High temperature and low humidity; worse on soft, nitrogen-rich foliage." },
      { title: "Spread", body: "Crawling plus silk threads dispersed by wind; carried on seedlings and tools." },
    ],
    drugs: [
      { name: "Bifenazate", body: "A specific acaricide that is fast-acting against adults and nymphs and shows no cross-resistance with common acaricides; field efficacy above 90% after 1 week and compatible with predatory mites, and first choice in resistant mite areas." },
      { name: "Etoxazole", body: "10B, inhibits chitin synthesis and is specific to eggs and young mites; the backbone for suppressing the next generation." },
      { name: "Spirodiclofen", body: "Mode of action 23, kills eggs and nymphs with about 4 weeks of residual activity." },
    ],
    note: "Rotate three categories — fast-acting, ovicidal and long-residual; spray to thoroughly cover the underside of leaves; Phytoseiulus persimilis plus bifenazate was the best combination in two years of field trials."
  },
  broadMite: {
    name: "Broad mite",
    category: "Mite",
    pathogen: "Polyphagotarsonemus latus",
    sections: [
      { title: "Background & impact", body: "A tiny mite of young shoots in greenhouses whose damage is easily mistaken for a virus or physiological disorder — if shoot tips become thin and curled, check for mites." },
      { title: "Symptoms & damage", body: "It concentrates on young tips and young fruit: young leaves are narrow, small and stiff with a glossy underside, and young fruit develop rusty-brown corky, rough skin." },
      { title: "Pest", body: "Polyphagotarsonemus latus; favours 16–23℃ and high humidity of 80–90% (the opposite of two-spotted spider mite)." },
      { title: "Conditions for development", body: "Warm and humid; severe in rainy greenhouses." },
      { title: "Spread", body: "Crawling, wind and seedlings." },
    ],
    drugs: [
      { name: "Abamectin", body: "Mode of action 6, glutamate-gated chloride channels (GluCl); highly active against all broad mite stages and translaminar into young tissue." },
      { name: "Spirodiclofen/bifenazate", body: "Rotate with abamectin to manage resistance." },
    ],
    note: "Target young shoots and the underside of leaves, every 7 days for 2 consecutive applications; distinguish from viruses: broad mite damage leaves a glossy, shiny underside."
  },
  tomatoRussetMite: {
    name: "Tomato russet mite",
    category: "Mite",
    pathogen: "Aculops lycopersici",
    sections: [
      { title: "Background & impact", body: "A tiny eriophyid mite that has increased in protected cultivation in recent years, only 0.2 mm long and hidden in galls on stems and leaves; by the time it is noticed the stems and leaves are often already rusty, with severe yield losses above 30%." },
      { title: "Symptoms & damage", body: "Rusty-brown, glossy patches on the underside of stems and leaves, stiff downward-curling leaves and longitudinal cracks on stems, resembling herbicide injury or a virus; rusty spots appear on fruit skin." },
      { title: "Pest", body: "Aculops lycopersici; reproduces fast in dry conditions at 25–32℃ (a generation in only 5–7 days)." },
      { title: "Conditions for development", body: "Outbreaks in hot, dry weather; spreads with seedlings and wind." },
      { title: "Spread", body: "Wind, seedlings and tools." },
    ],
    drugs: [
      { name: "Abamectin + etoxazole", body: "Abamectin penetrates into galls and kills all stages, while etoxazole suppresses eggs; 2 applications 7 days apart is the current main programme." },
      { name: "Sulphur suspension", body: "Multi-site (use with caution when greenhouse temperature >32℃ to avoid phytotoxicity)." },
      { name: "Remove severely affected plants whole", body: "Russet mites hide deep and are hard to reach with sprays; removal is the most economical way to prevent spread." },
    ],
    note: "Confirm with a magnifier on the underside of leaves; treat a 3 m radius around the detection point."
  },
  cottonBollworm: {
    name: "Cotton bollworm",
    category: "Chewing insect",
    pathogen: "Helicoverpa armigera",
    sections: [
      { title: "Background & impact", body: "The number-one fruit-boring lepidopteran pest; from full bloom to young fruit, one larva ruins one fruit, with borer incidence of 10–30% and secondary soft rot." },
      { title: "Symptoms & damage", body: "Larvae bore into young fruit and feed on the flesh; borer holes let in water and the fruit rots and drops; they also feed on flowers and young stems." },
      { title: "Pest", body: "Helicoverpa armigera; optimal at 25–28℃ and 70–90% humidity; adults emerge at night and lay eggs on new leaves and flower buds." },
      { title: "Conditions for development", body: "Overlapping generations; larvae enter fruit after the 3rd instar and are hard to reach with sprays — controlling them before the 3rd instar is an iron rule." },
      { title: "Spread", body: "Adults migrate into the greenhouse; eggs are laid singly on young tips and flower buds." },
    ],
    drugs: [
      { name: "Chlorantraniliprole", body: "Mode of action 28, ryanodine receptor modulator; fast-acting by ingestion, rain-fast, with residual activity of more than 15 days; one of the best current choices against lepidopteran larvae." },
      { name: "Emamectin benzoate", body: "Mode of action 6, fast-acting by ingestion, highly effective against young larvae." },
      { name: "Bacillus thuringiensis/nucleopolyhedrovirus", body: "Biological options, safe close to harvest." },
    ],
    note: "Monitor adult peaks with sex pheromone traps and light traps; spray 3–5 days after the egg-laying peak (1st–2nd instar); target young tips and flower buds."
  },
  tobaccoCutworm: {
    name: "Tobacco cutworm (Spodoptera litura)",
    category: "Chewing insect",
    pathogen: "Spodoptera litura",
    sections: [
      { title: "Background & impact", body: "A voracious polyphagous pest that hides by day and feeds at night after the 3rd instar, and can strip a leaf in one night; generations are short in hot seasons and outbreaks are very likely." },
      { title: "Symptoms & damage", body: "Larvae cluster on the underside of leaves and feed on the mesophyll leaving the epidermis (window-pane appearance); after the 4th instar they disperse, consume whole leaves and bore into fruit." },
      { title: "Pest", body: "Spodoptera litura, about one generation in 25 days at 28–30℃." },
      { title: "Conditions for development", body: "High temperature >28℃ and humidity >80%; severe immigration where weeds grow around the greenhouse." },
      { title: "Spread", body: "Adults migrate; egg masses are laid on the underside of leaves (covered with scales and easily recognised)." },
    ],
    drugs: [
      { name: "Emamectin benzoate + indoxacarb (tank mix)", body: "Modes of action 6 + 22A, a fast-acting plus long-lasting combination with 95%-level control of larvae before the 3rd instar." },
      { name: "Chlorantraniliprole", body: "Mode of action 28, long-lasting suppression." },
      { name: "Spodoptera litura nucleopolyhedrovirus (SpltNPV)", body: "Specific biological agent; apply at egg hatch." },
    ],
    note: "Removing egg masses and \"window-pane\" leaves is a low-cost, high-value measure; spray in the evening (larvae feed at night)."
  },
  beetArmyworm: {
    name: "Beet armyworm",
    category: "Chewing insect",
    pathogen: "Spodoptera exigua",
    sections: [
      { title: "Background & impact", body: "One of the most insecticide-resistant armyworms; it prefers hot, dry conditions, hides by day and feeds at night, sheltering in soil cracks and leaving a narrow control window." },
      { title: "Symptoms & damage", body: "Larvae chew leaves and bore into fruit; the older the larvae, the harder they are to control." },
      { title: "Pest", body: "Spodoptera exigua; the higher the temperature, the shorter and more overlapping the generations." },
      { title: "Conditions for development", body: "Prefers hot, dry conditions (the opposite of the moisture-loving tobacco cutworm), with outbreaks above 30℃." },
      { title: "Spread", body: "Adults migrate; egg masses are laid on the underside of leaves." },
    ],
    drugs: [
      { name: "Indoxacarb", body: "22A sodium channel blocker, fast-acting by ingestion, highly effective against young larvae and no cross-resistance with other modes of action." },
      { name: "Emamectin benzoate + chlorfenapyr", body: "Fast-acting combination for older larvae." },
      { name: "Spodoptera exigua nucleopolyhedrovirus (SeNPV)", body: "Specific biological agent; use at peak egg hatch." },
    ],
    note: "Spray before the 3rd instar and in the evening; clear weeds around the greenhouse to reduce egg-laying sites."
  },
  serpentineLeafminer: {
    name: "Serpentine leafminer (Liriomyza sativae)",
    category: "Leafminer",
    pathogen: "Liriomyza sativae",
    sections: [
      { title: "Background & impact", body: "A quarantine leafminer worldwide; larvae mine \"tunnels\" in leaves and temperature-driven reproduction is very fast (a generation in only 12–16 days)." },
      { title: "Symptoms & damage", body: "Larvae mine the leaf interior producing white serpentine tunnels; in severe cases several larvae per leaf kill the whole leaf; adult egg-laying punctures also damage leaves." },
      { title: "Pest", body: "Liriomyza sativae; favours 20–30℃ and is mainly driven by temperature." },
      { title: "Conditions for development", body: "Occurs year-round in the greenhouse; adults are attracted to yellow." },
      { title: "Spread", body: "Adult migration plus movement of seedlings and vegetables." },
    ],
    drugs: [
      { name: "Cyromazine", body: "Mode of action 17, interferes with chitinisation; systemic translocation into the mesophyll prevents larval pupation — the recognised first choice for leafminers." },
      { name: "Abamectin", body: "Translaminar activity kills larvae inside tunnels; a fast-acting supplement." },
      { name: "Yellow sticky traps + removal of infested lower leaves", body: "Reduces the pest population." },
    ],
    note: "Spray 3–5 days after a sudden increase in trap catches (egg-laying peak); mature larvae drop to the soil to pupate, so seal the greenhouse after harvest to kill pupae."
  },
  tomatoLeafminer: {
    name: "Tomato leafminer (Tuta absoluta)",
    category: "Leafminer",
    pathogen: "Tuta absoluta",
    sections: [
      { title: "Background & impact", body: "A quarantine pest that invaded China in 2017 and attacks tomato specifically; larvae mine leaves and bore into fruit, causing yield losses of 80–100%; it is the world's number-one invasive tomato pest." },
      { title: "Symptoms & damage", body: "Larvae mine the mesophyll producing translucent tunnels and bore into fruit and shoot tips; black frass is visible inside the mines, which distinguishes it from Liriomyza leafminers." },
      { title: "Pest", body: "Tuta absoluta; reproduction is greatest at 25℃, with 10–12 generations per year." },
      { title: "Conditions for development", body: "Generations complete at 15–30℃ and development is difficult above 35℃; it damages year-round in greenhouses." },
      { title: "Spread", body: "Adult migration, and movement of fruit and seedlings." },
    ],
    drugs: [
      { name: "Emamectin benzoate", body: "Mode of action 6, fast-acting and able to kill larvae inside tunnels; consistently listed among the most effective products in trials worldwide." },
      { name: "Spinetoram/spinosad", body: "Mode of action 5, fast-acting; suppresses adults and newly hatched larvae." },
      { name: "Cyantraniliprole", body: "Mode of action 28, strongly systemic; long-lasting suppression of larvae." },
      { name: "Mass trapping with sex pheromone + release of Amblyseius swirskii/Nesidiocoris tenuis", body: "The core of IPM, with 3–5 traps per mu." },
    ],
    note: "Resistance risk is very high (resistance to spinosad/diamides has appeared in several countries) — no more than 2 applications per season of the same mode of action; on detection, monitor the whole greenhouse and treat a surrounding buffer zone."
  },
  rootKnotNematode: {
    name: "Root-knot nematode",
    category: "Nematode",
    pathogen: "Meloidogyne incognita",
    sections: [
      { title: "Background & impact", body: "The number-one nematode problem in continuously cropped protected cultivation; root-knot galls cause chronic yellowing and wilting above ground, reducing yield by 20–50%. It survives in soil for years and is difficult to eradicate." },
      { title: "Symptoms & damage", body: "Bead-like root-knot galls and deformed, aged root systems; above ground, plants are chlorotic, stunted and wilted with small fruit." },
      { title: "Pest", body: "Meloidogyne incognita is the main species; optimal at soil temperature 25–30℃ and humidity 40–80%." },
      { title: "Conditions for development", body: "Severe in sandy soils, continuous cropping and flood irrigation; Mi gene resistance fails when soil temperature >28℃." },
      { title: "Spread", body: "Infested soil, irrigation water, seedlings and tools; second-stage juveniles move actively over short distances." },
    ],
    drugs: [
      { name: "Fluopyram drip irrigation", body: "An SDHI with strong systemic activity and root translocation that inhibits nematode energy metabolism; in trials it markedly reduced root-knot and increased yield (dual targets: nematodes and Fusarium)." },
      { name: "Abamectin drip irrigation", body: "Mode of action 6, contact plus translaminar activity suppressing larval populations (there is evidence of increased efficacy when mixed with fluopyram)." },
      { name: "Purpureocillium lilacinum/Pasteuria", body: "Sustained biological suppression whose effect accumulates with repeated use." },
      { name: "Grafted resistant rootstock (Mi gene rootstock)", body: "The most fundamental \"specific measure\"; in hot greenhouse areas watch for heat-related breakdown of resistance." },
    ],
    note: "Seal the greenhouse with calcium cyanamide/dazomet before transplanting; rotate crops in affected greenhouses or solarise the soil in an idle summer greenhouse; never raise seedlings in infested soil and never run irrigation water between beds."
  },
  blackCutworm: {
    name: "Black cutworm",
    category: "Soil insect",
    pathogen: "Agrotis ipsilon",
    sections: [
      { title: "Background & impact", body: "The classic soil pest of the seedling stage; it cuts seedling stems at night, causing gaps in the row, and can destroy a patch of newly transplanted seedlings overnight." },
      { title: "Symptoms & damage", body: "After the 3rd instar it hides in the soil by day and emerges at night to cut the stem base and drag seedlings into its burrow; it also feeds on fruit lying on the ground." },
      { title: "Pest", body: "Agrotis ipsilon; favours 13–25℃ and is severe in spring and autumn." },
      { title: "Conditions for development", body: "Severe in low-lying damp ground, weedy fields and plots with undecomposed organic fertiliser." },
      { title: "Spread", body: "Adults migrate and lay eggs on weeds and the soil surface." },
    ],
    drugs: [
      { name: "Emamectin benzoate drench", body: "Systemic plus stomach action; drench around affected plants in the evening." },
      { name: "Metarhizium anisopliae/Beauveria bassiana incorporated into soil and broadcast", body: "Fungal biocontrol is persistently effective against soil-dwelling larvae and can be used safely in organic greenhouses and during harvest." },
      { name: "Phoxim toxic soil/bait", body: "Traditionally effective and low-cost (degrades in light, so cover with soil after application). Registrations are mainly on cereals and cotton, so check that the label covers soil-treatment use when buying." },
      { name: "Sugar-acid solution/blacklight traps + hand collection in the early morning", body: "Economical and effective at low pest densities." },
    ],
    note: "Plough and solarise the soil before transplanting and clear weeds around the greenhouse."
  },
  slugsAndSnails: {
    name: "Slugs and snails",
    category: "Mollusc",
    pathogen: "Deroceras spp. / Bradybaena similaris",
    sections: [
      { title: "Background & impact", body: "Mollusc pests of wet, rainy greenhouses that feed at night on young leaves and young fruit and leave shiny slime trails; localised greenhouse losses can reach 20%." },
      { title: "Symptoms & damage", body: "Notches and holes in leaves, scratches on fruit and dried shiny slime bands; damage is most severe at the seedling stage." },
      { title: "Pest", body: "Deroceras slugs are active at 11–19℃ and Bradybaena similaris snails at 25–28℃; both hide by day, feed at night and prefer shade and moisture." },
      { title: "Conditions for development", body: "Most active at 20–30% soil water content, with outbreaks after watering and on rainy days." },
      { title: "Spread", body: "Crawl and spread; carried in with seedling soil and containers." },
    ],
    drugs: [
      { name: "Metaldehyde granules", body: "Specific stomach poison for molluscs (it damages the secretory cells, causing dehydration); broadcast on moist soil between plants — the recognised specific treatment." },
      { name: "Tea-seed cake water/lime barriers", body: "Barrier plus contact action as a supplement." },
      { name: "Evening baiting + hand collection at dawn", body: "Attack on both fronts." },
    ],
    note: "Control water and raise the bed surface to reduce humidity; spread lime barriers around the greenhouse."
  },
  heatStress: {
    name: "Heat stress (non-infectious)",
    category: "Physiological disorder",
    pathogen: "Prolonged high temperature (non-infectious)",
    sections: [
      { title: "Background & impact", body: "A common non-infectious physiological disorder of summer plastic tunnels: symptoms appear when ≥35℃ persists or the night temperature is ≥20℃, directly affecting fruit set and marketable yield." },
      { title: "Symptoms & damage", body: "Pollen abortion and flower/fruit drop; sunburn halos on fruit; more blossom-end rot; leaf margins scorched and curled upward." },
      { title: "Cause", body: "Non-infectious — pollen becomes inviable after flowers are held at >35℃ for 4 hours." },
      { title: "Conditions for development", body: "Poor ventilation, lack of shading and soil drought aggravate it." },
      { title: "Spread", body: "None — determined by the greenhouse thermal environment." },
    ],
    drugs: [
      { name: "Increase top ventilation + shade netting (10:00–14:00)", body: "Physical cooling is directly effective and is the \"specific cure\" for this disorder." },
      { name: "Small, frequent watering to conserve moisture + foliar seaweed extract/calcium sugar alcohol", body: "Improves plant heat tolerance." },
      { name: "Choose heat-tolerant varieties", body: "The fundamental solution for the summer crop." },
    ],
    note: "Non-infectious — no fungicide is needed; it often occurs together with sunscald and blossom-end rot."
  },
  coldStress: {
    name: "Cold stress (non-infectious)",
    category: "Physiological disorder",
    pathogen: "Prolonged low temperature (non-infectious)",
    sections: [
      { title: "Background & impact", body: "Chilling injury of winter–spring plastic tunnels: growth stops below 10℃, ceases below 5℃ and plants freeze to death at -1 to -2℃; pollen viability drops sharply below 13℃ and fruit set can fall to 1/3 of normal." },
      { title: "Symptoms & damage", body: "Leaves turn purple-red/chlorotic and growing points wrinkle; flower and fruit drop, and malformed fruit such as pointed or hollow fruit increase." },
      { title: "Cause", body: "Non-infectious — reduced enzyme activity and membrane fluidity, with photosynthesis and nutrient transport impaired." },
      { title: "Conditions for development", body: "Cold-wave nights, too-early ventilation and insufficient soil temperature." },
      { title: "Spread", body: "None." },
    ],
    drugs: [
      { name: "Multi-layer covering (inner screen + small arch) + night temperature monitoring", body: "Keeping warmth is the only correct answer." },
      { name: "Monopotassium phosphate + sugar-amino acid foliar spray", body: "Increases cell sap concentration for cold tolerance." },
      { name: "Reduce watering before a cold wave", body: "Wet cold damages seedlings more than dry cold." },
    ],
    note: "Remove covers gradually after the weather clears to prevent \"seedling flash\" (sudden wilting when tender growth is exposed to full sun); flower dipping for fruit set only works together with adequate warmth."
  },
  blossomEndRot: {
    name: "Blossom-end rot",
    category: "Physiological disorder",
    pathogen: "Calcium deficiency / uneven moisture (non-infectious)",
    sections: [
      { title: "Background & impact", body: "A physiological calcium deficiency (not a pathogen) in hot, dry seasons; black rot at the blossom end of young fruit makes it unsaleable, with incidence of 5–30%." },
      { title: "Symptoms & damage", body: "Water-soaked then dark brown dry rot at the blossom end of young fruit; mostly occurs during the swelling stage of the 1st–3rd trusses." },
      { title: "Cause", body: "Non-infectious — calcium transport is interrupted (alternating dry and wet soil, excessive transpiration, salinity inhibiting uptake)." },
      { title: "Conditions for development", body: "Hot, dry weather plus large fluctuations in soil moisture; excessive nitrogen (rank growth) competes with calcium." },
      { title: "Spread", body: "None." },
    ],
    drugs: [
      { name: "Balanced water supply (drip irrigation with small, frequent applications + mulching to conserve moisture)", body: "The first \"specific cure\" — most \"calcium deficiency\" is actually \"water deficiency\"." },
      { name: "Foliar calcium sugar alcohol/calcium chloride 0.3%", body: "From the young-fruit stage, every 7–10 days to deliver calcium rapidly into the fruit." },
      { name: "Reduce nitrogen and increase potassium + heavy irrigation to leach salts where salinisation occurs", body: "Improves the root-zone uptake environment." },
    ],
    note: "Soil-applied calcium is poorly absorbed; foliar application plus water management is the correct approach; link with fruit-cracking management."
  },
  fruitCracking: {
    name: "Fruit cracking",
    category: "Physiological disorder",
    pathogen: "Sudden moisture change / excessive temperature difference (non-infectious)",
    sections: [
      { title: "Background & impact", body: "A high-incidence physiological fruit defect at colour break: after a long dry spell followed by heavy irrigation, or with excessive day–night temperature differences, the skin and flesh grow out of step and the fruit splits, with marketable yield losses of up to 20–40%." },
      { title: "Symptoms & damage", body: "Radial or concentric cracks around the calyx; cracks are often followed by secondary Alternaria fruit rot and sour rot." },
      { title: "Cause", body: "Non-infectious — sudden moisture changes + excessive temperature differences + aged skin (insufficient calcium and boron makes the skin less elastic)." },
      { title: "Conditions for development", body: "Heavy irrigation after drought, sudden sunshine after rain and excessive leaf removal that exposes fruit to direct sun." },
      { title: "Spread", body: "None." },
    ],
    drugs: [
      { name: "Constant moisture (drip irrigation + mulching)", body: "The only fundamental \"specific cure\"." },
      { name: "Foliar calcium and boron (calcium sugar alcohol + fluid boron)", body: "Improves skin elasticity." },
      { name: "Keep leaves to shade fruit and avoid excessive leaf removal", body: "Reduces direct sun and sudden wetting of the fruit surface." },
    ],
    note: "Water control at colour break must be gradual; drain and reduce humidity promptly after rain."
  },
  sunscald: {
    name: "Sunscald",
    category: "Physiological disorder",
    pathogen: "Direct strong sunlight (non-infectious)",
    sections: [
      { title: "Background & impact", body: "Physiological burn from direct strong sunlight on the fruit surface; common when leaves are removed excessively or plants become rank and lodge, and fruit on the sun-facing side is ruined." },
      { title: "Symptoms & damage", body: "Leathery white sunken patches on the sun-facing side of fruit, later becoming black rot; leaves can also be scorched." },
      { title: "Cause", body: "Non-infectious — fruit surface temperature >40℃ plus strong UV radiation damage the tissue." },
      { title: "Conditions for development", body: "Excessive leaf removal, sudden sunshine after rain and summer midday." },
      { title: "Spread", body: "None." },
    ],
    drugs: [
      { name: "Keep leaves to shade fruit + shade netting (10:00–14:00)", body: "Physical shading is the only specific measure." },
      { name: "Balanced water supply", body: "Prevents leaf wilting and curling that expose the fruit surface." },
    ],
    note: "Harvest sunscalded fruit as soon as possible to prevent secondary Alternaria rot."
  },
}

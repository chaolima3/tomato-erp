// English display text for the authoritative formulas (backend FORMULA_PRESETS,
// 32 closed keys). Display-layer mapping only for preset_ copies; DB values and
// editor fields are untouched. desc = PRESET_DESC, source/name = FORMULA_PRESETS.
export default {
  yamazaki_tomato: {
    name: 'Yamazaki tomato formula',
    source: 'Yamazaki (Japan) 1978; Guo Shirong & Sun Jin, Soilless Cultivation (3rd ed.), China Agriculture Press, 2018',
    desc: 'Yamazaki Yasuya built this on the Japanese Enshi recipe, using tomato as the test crop and setting each element ratio from the apparent uptake concentration (nutrient uptake ÷ water uptake). The absolute concentration is therefore low (EC about 1.1–1.3), but the ratios match real tomato uptake, so imbalance hardly accumulates during continuous feeding.\nBest for: NFT / DFT (deep flow) / rockwool recirculating or semi-recirculating systems, long-season tomatoes from transplanting to pull-out.\nHow to use: 1/2 dose at seedling stage, raise to 1.2x after fruit set on the first truss, 1.6–2.0x at full fruiting with weekly leachate EC checks.\nCaution: CaO is only about 84 mg/L (≈Ca 60) — watch blossom-end rot in long recirculating runs; in hot, bright seasons raise the overall strength instead of only potassium.'
  },
  yamazaki_cucumber: {
    name: 'Yamazaki cucumber formula',
    source: 'Yamazaki (Japan); Guo Shirong & Sun Jin, Soilless Cultivation (3rd ed.)',
    desc: 'Yamazaki cucumber formula, derived with the same uptake-ratio method; both N and K run higher than the tomato version (N 194, K₂O 279). Cucumbers set fruit continuously and each plant drinks a lot, so concentration must keep up or "flower stopping" and curved fruit follow.\nBest for: greenhouse cucumbers in DFT, rockwool or coco slabs with a long harvest season.\nHow to use: 1/2–2/3 dose from transplanting until the first marketable fruit sets, full rate up to 1.3x at peak fruiting, EC held at 1.7–2.2.\nCaution: the original recipe carries no potassium sulfate — sulfur rides in on magnesium sulfate; substituting potassium chloride pushes chloride high during sensitive stages.'
  },
  yamazaki_pepper: {
    name: 'Yamazaki sweet pepper formula',
    source: 'Yamazaki (Japan); Guo Shirong & Sun Jin, Soilless Cultivation (3rd ed.)',
    desc: 'Yamazaki sweet pepper formula with high K and low Ca (K/Ca≈3.3) — the most potassium-leaning of the Yamazaki series. Pepper fruit demands much potassium, yet when calcium runs short the fruit pays first with softer walls.\nBest for: short-season sweet/blocky peppers from vegetative growth to the first crown set; greenhouse substrate growing.\nHow to use: 1/2 dose before flowering, full rate after fruit set, potassium may rise another 10–20% at colouring.\nCaution: for long-season peppers (6+ months of picking) raise CaO to 140–170 (≈Ca 100–120) or blossom-end rot risk is high; the app will flag the high K/Ca ratio.'
  },
  yamazaki_eggplant: {
    name: 'Yamazaki eggplant formula',
    source: 'Yamazaki (Japan); Guo Shirong & Sun Jin, Soilless Cultivation (3rd ed.)',
    desc: 'Yamazaki eggplant formula with the highest potassium of the series (K₂O 326, K₂O/CaO≈3.9), because eggplants carry fruit continuously at each node and every picking removes a large amount of potassium.\nBest for: greenhouse substrate or hydroponic eggplant after the first fruit sets, entering full fruiting.\nHow to use: 1/2 dose before the first flowers open, up to 1.5x once the second-stage fruits set, hold full rate to 1.3x through picking.\nCaution: calcium runs low as with sweet pepper and needs separate top-up in long crops; eggplant is also magnesium-sensitive — check magnesium first when interveinal chlorosis appears.'
  },
  yamazaki_melon: {
    name: 'Yamazaki melon formula',
    source: 'Yamazaki (Japan); Guo Shirong & Sun Jin, Soilless Cultivation (3rd ed.)',
    desc: 'Yamazaki melon formula with fairly high N and K (N 199, K₂O 279), suited to rapid fruit swelling.\nBest for: netted and thick-rind melons in substrate growing; the fruit-swelling stage matters most.\nHow to use: 1/2–2/3 dose during vine extension, full rate after fruit set, raise to 1.3–1.6x with controlled watering as the net forms.\nCaution: melons are very EC-sensitive — above 2.5 brings "fermented" and stalled fruit; lower EC 7–10 days before harvest to lift sugar.'
  },
  yuanshi_universal: {
    name: 'Enshi universal formula',
    source: 'Japanese Enshi standard solution (Hori 1966); universal nutrient solution, Soilless Cultivation',
    desc: 'The universal recipe of the Japan Horticultural Research Station (Hori 1966), built from measured uptake of each element and known in Japan as the "Enshi standard solution". Complete and well balanced for almost any crop, it is the most widely used base solution in Japanese soilless culture.\nBest for: a first hydroponic run through the whole loop; leafy greens (lettuce, spinach) and fruiting crops (tomato, cucumber, pepper) all work directly; often the control for new formulas.\nHow to use: EC 1.2–2.0; drop to 0.8–1.2 for seedlings, full rate in fruiting. Mix with rain or RO water (EC<0.3).\nCaution: fairly concentrated (N 240) — young seedlings stretch; replace the solution regularly in continuous leaf harvest to avoid sodium build-up.'
  },
  scau_tomato: {
    name: 'South China Agricultural University tomato formula',
    source: 'South China Agricultural University tomato nutrient solution formula, 1994',
    desc: 'A tomato recipe from South China Agricultural University (1994) for the southern climate. Compared with the Yamazaki version, CaO rises from 84 to about 140 (≈Ca 60→100) and the phosphorus source switches to monopotassium phosphate, matching southern heat, heavy evaporation and soft water.\nBest for: simple hydroponics and coco substrate in South/Southwest China; hot-season greenhouses.\nHow to use: EC about 1.2; strengthen to 1.2–1.5x in hot weather to offset transpiration and feed every 2–3 days.\nCaution: the original iron source is ferrous sulfate 13.9 + EDTA-2Na 18.6 chelated by hand; this system substitutes an equal amount of EDTA iron. Mixing ferrous sulfate directly fails above pH 6.5.'
  },
  scau_cucumber: {
    name: 'South China Agricultural University cucumber formula',
    source: 'South China Agricultural University cucumber nutrient solution formula',
    desc: 'The SCAU cucumber formula adds 53 mg/L ammonium nitrate for mixed nitrate/ammonium N; potassium comes from potassium nitrate plus potassium sulfate, so sulfur is also ample.\nBest for: long-season southern greenhouse cucumbers, especially where fruit quality (dry matter, flavour) matters.\nHow to use: EC about 1.9, full rate in fruiting; up to 2.2 under bright hot light.\nCaution: contains ammonium-N — halve it in cold, low-light periods (<15℃) or ammonium build-up hurts roots and suppresses Ca/Mg uptake.'
  },
  scau_watermelon: {
    name: 'South China Agricultural University watermelon formula',
    source: 'South China Agricultural University watermelon nutrient solution formula, 1978',
    desc: 'The SCAU 1978 watermelon formula is marked by very high phosphorus (P₂O₅ about 130), medium potassium and high calcium. Watermelon roots need phosphorus mainly from vine extension to fruit set; high P helps flower differentiation and root spread.\nBest for: grafted watermelon in hydroponics/substrate; also a good melon-family seedling formula.\nHow to use: full rate from vine extension, lift potassium another 20% at fruit swelling while cutting nitrogen to prevent "runaway vines".\nCaution: both CaO 237 and P₂O₅ 130 are high — split strictly into A/B tanks or it will surely precipitate; keep EC within 2.0 at swelling.'
  },
  sdau_tomato_pepper: {
    name: 'Shandong Agricultural University tomato/pepper formula',
    source: 'Shandong Agricultural University; Guo Shirong & Sun Jin, Soilless Cultivation (3rd ed.)',
    desc: 'The SDAU tomato/pepper universal formula carries very high calcium and magnesium (CaO 216, MgO 80, ≈Ca 154, Mg 48), designed for northern hard-water old greenhouses where soil Ca/Mg reserves are large but poorly available.\nBest for: North-China solar greenhouse soil growing with drip irrigation, or substrate growing in hard-water regions.\nHow to use: always test source-water Ca/Mg first and fill the background in the water panel — the system deducts it from targets automatically; otherwise calcium overshoots badly and antagonises potassium and boron.\nCaution: with 910 calcium nitrate tetrahydrate the actual CaO is about 216; with commercial 15.5-0-0 recalculate by CaO.'
  },
  hoagland_1: {
    name: 'Hoagland & Arnon 1950 (No. 1, high calcium)',
    source: 'Hoagland & Arnon 1950, Circular 347, Univ. of California, Table 1',
    desc: 'Hoagland & Arnon solution No. 1, proposed in 1938 and revised in 1950, gives 200 mg/L calcium — the higher-calcium version of the two Hoagland sets. It doubles as the standard reference solution of plant nutrition, cited over 20,000 times.\nBest for: calcium-demanding crops such as tomato, pepper and eggplant; the "standard treatment" in research; calcium-stress and blossom-end-rot studies.\nHow to use: EC about 2.0 at full strength; seedlings usually get 1/2 the macro dose.\nCaution: the original iron source is tartaric iron or Fe-EDDHA; this system substitutes EDTA iron. On high-pH (>6.5) water switch to EDDHA iron or it will precipitate.'
  },
  hoagland_arnon_1950: {
    name: 'Hoagland & Arnon 1950 (No. 2)',
    source: 'Hoagland & Arnon 1950, The water-culture method for growing plants without soil, Circular 347, Univ. of California',
    desc: 'Hoagland solution No. 2 trims calcium nitrate and raises ammonium-N from No. 1 (N 208, CaO 224); it is the most-cited hydroponic standard and the common "mother" of nutrient-solution formulas.\nBest for: hydroponic and sand culture of large crops like tomato; deficiency diagnosis; comparison against Yamazaki/Enshi.\nHow to use: EC about 2.0 at full strength; 1/2 for seedlings.\nCaution: the original offers both nitrate-salt and ammonium-salt variants whose pH drift differs greatly; this system shows the mixed-ammonium version — if you go all-nitrate, lower n_nh4.'
  },
  knop_1865: {
    name: 'Knop 1865 (the first hydroponic formula)',
    source: 'W. Knop 1865, the earliest artificial nutrient solution formula; micronutrients added later by others',
    desc: 'Knop 1865 is the first systematic artificial nutrient solution in history — only four salts: calcium nitrate, potassium nitrate, monopotassium phosphate and magnesium sulfate, widely regarded as the starting point of hydroponics.\nBest for: teaching demos that "plants can grow without soil"; verifying macro-element essentiality; the simplest model for understanding ion balance.\nHow to use: as originally written, 1 g/L calcium nitrate plus 0.25 g/L each of the other three; micronutrients must be added separately today (the original had none).\nCaution: phosphorus runs high (P₂O₅ 130) and potassium low (K₂O 200) — unfit for long-season fruit production; fine for short trials, potassium runs short over time.'
  },
  steiner_1961: {
    name: 'Steiner 1961 universal formula',
    source: 'A. A. Steiner 1961, universal nutrient solution (constant ion ratios, scalable to any EC)',
    desc: 'Steiner\'s 1961 "universal nutrient solution" fixes the cation/anion ratios first, then scales to the desired total ion concentration. Element ratios never change with EC — ideal for concentration-gradient trials.\nBest for: studying EC effects on yield/quality; controls that change only concentration, not ratio; also usable as a general production solution.\nHow to use: EC about 2.0 at standard strength (1.9 measured here); scale by 0.6/0.8/1.0/1.2x for gradients.\nCaution: sulfur is very high (S 109) and sulfate pushes EC up; reduce magnesium sulfate accordingly in hard-water areas.'
  },
  hewitt_1966: {
    name: 'Hewitt 1966 universal formula',
    source: 'E. J. Hewitt 1966, Sand and Water Culture Methods (Long Ashton system)',
    desc: 'The Long Ashton recipe of Hewitt 1966, a classic British research solution. Phosphorus relatively high and potassium low — a balanced design "so that no element becomes the limiting factor".\nBest for: nutrition diagnosis and deficiency/toxicity trials; micronutrient research; short pot and sand culture.\nHow to use: EC about 1.6 at full strength; wash the quartz sand first in sand culture.\nCaution: potassium is only about 151, so fruiting crops run short over time; the app flags K/Ca outside the usual range.'
  },
  naaldwijk_cucumber: {
    name: 'Naaldwijk Dutch greenhouse cucumber formula',
    source: 'Naaldwijk research station (Wageningen), the Netherlands; classic greenhouse cucumber nutrient solution',
    desc: 'The cucumber standard solution of the Dutch Naaldwijk station (now Wageningen BU Greenhouse Horticulture), the base recipe of Dutch rockwool cucumber production and since adopted widely by commercial nutrient lines.\nBest for: Dutch-style rockwool/coco cucumbers with high-frequency drip (10–20 times a day) and drain recollection.\nHow to use: EC about 1.9–2.2; deduct by drain ratio in recirculation and monitor sodium build-up.\nCaution: a little ammonium-N stabilises pH; aim at pH 5.5 with acid, not with more ammonium.'
  },
  nl_greenhouse_1989: {
    name: 'Dutch greenhouse research institute 1989 tomato formula',
    source: 'Dutch greenhouse horticulture research institute (Naaldwijk), 1989 tomato nutrient solution',
    desc: 'The 1989 tomato recipe of the Dutch greenhouse institute, the classic solution for European long-season tomatoes (10–11 months). High Ca and K with ammonium at only about 2%; pH stays stable and fruit firms well.\nBest for: rockwool/coco long-season tomatoes through the full winter-low-light + summer-high-light cycle.\nHow to use: EC 2.0–2.5; hold 2.0 in winter to protect roots, up to 2.5–3.0 in summer.\nCaution: both K 373 and Ca 206 run high — split strictly into A/B tanks; discard recollected solution once sodium passes 8 mmol/L.'
  },
  cooper_1979_nft: {
    name: 'Cooper 1979 NFT tomato formula',
    source: 'A. Cooper 1979, The ABC of NFT; published ion composition N 201, P 60, K 302, Ca 172, Mg 51, S 68 mg/L (elemental basis)',
    desc: 'The NFT-specific solution from Cooper\'s 1979 The ABC of NFT, with phosphorus at 60 mg/L — the highest of its kind. Roots in NFT sit in a film a few millimetres thick with almost no buffer, so phosphorus must stay available at all times.\nBest for: NFT (nutrient film technique) tomatoes; also shallow-flow systems with thin root mats.\nHow to use: EC about 2.3, pH 5.5–6.5; keep flow at 1–2 L/min so the film covers every root.\nCaution: high phosphorus locks zinc and iron — raise Zn to 0.3 and use DTPA/EDDHA iron in long runs; roots suffocate within 30 minutes of power loss, so NFT needs a backup pump.'
  },
  uf_ifas_stage1: {
    name: 'UF/IFAS HS796 tomato seedling (stage 1)',
    source: 'Hochmuth & Hochmuth, Nutrient Solution Formulation for Hydroponic Tomatoes in Florida, UF/IFAS HS796 (2024 rev.), Table 1 stage 1',
    desc: 'Stage 1 of the University of Florida IFAS staged tomato plan (transplanting to first-truss set). Nitrogen is deliberately held to 70 mg/L and K to 120 to prevent early stretch — stretched stems crack and groove, opening the door to soft rot, with misshapen fruit and heavy blossom-end rot to follow.\nBest for: the first 3–5 weeks after transplanting perlite/rockwool/NFT tomatoes.\nHow to use: follow N 70 strictly, rather too dilute than too strong; step up weekly to stage 2 (N 80, K₂O 145).\nCaution: the original table assumes irrigation water brings Ca 40–60 mg/L while this system charges all Ca to the fertiliser, so N may read 125; fill source-water Ca in the water panel or cut calcium nitrate yourself below the Ca target 150.'
  },
  uf_ifas_stage3: {
    name: 'UF/IFAS HS796 tomato stage 3 (2–3 trusses)',
    source: 'UF/IFAS HS796 Table 1 stage 3',
    desc: 'Stage 3 of the IFAS plan (2nd to 3rd truss set), N 100 and K₂O 180, bridging "vigour control" and "fruit feeding". Blossom-end rot and cracking peak here — the Ca/K balance matters most.\nBest for: perlite/rockwool/NFT tomatoes flowering and setting on trusses 2–3.\nHow to use: continue from stage 2 (N 80, K₂O 145), stepping up after each truss sets; Mg/S rise again at stage 4.\nCaution: potassium rising too fast antagonises calcium — at blossom-end rot cut K or add calcium nitrate rather than adding more K.'
  },
  uf_ifas_stage5: {
    name: 'UF/IFAS HS796 tomato fruiting (stage 5)',
    source: 'Hochmuth & Hochmuth, Nutrient Solution Formulation for Hydroponic Tomatoes in Florida, UF/IFAS HS796 (2024 rev.), Table 1 stage 5',
    desc: 'Stage 5 of the IFAS plan (5th truss to pull-out), N 150 and K₂O 240 — the yield-sprint recommendation. The core idea of the whole plan is "hold nitrogen early, feed potassium late", avoiding stretch and disease under Florida heat and humidity.\nBest for: mid/late harvest of perlite/rockwool/NFT tomatoes.\nHow to use: EC about 1.7–2.0, pH 5.8–6.2; fine-tune by leachate EC after each picking.\nCaution: as at stage 1, Ca is charged fully to the fertiliser — fill the water background when your water carries calcium, otherwise N runs high.'
  },
  yara_tomato_inert: {
    name: 'Yara greenhouse tomato (inert substrate · fruiting)',
    source: 'van der Lugt et al. 2026, Nutrient Solutions for Greenhouse Crops v5, Yara/Nouryon/SQM/Eurofins; tomato A/B-tank recipe for inert substrate',
    desc: 'The tomato inert-substrate recipe of the joint Yara/Nouryon/SQM/Eurofins manual Nutrient Solutions for Greenhouse Crops v5 (2026), given directly as tank A/B rates per 1000 L at 100x concentration. Its signature is 60 mg/L calcium chloride to trim nitrogen while adding calcium — calcium nitrate alone overshoots N, so the remaining calcium comes from CaCl₂.\nBest for: modern greenhouse tomatoes on rockwool, perlite or pumice with high-frequency drip and drain recollection.\nHow to use: target EC 2.6 (about 2.3 by salt estimate); pH 5.5; put calcium salts and iron chelate in tank A, phosphorus/sulfur and micros in tank B.\nCaution: chloride runs about 43 mg/L — tolerable for tomato but recheck in saline-water areas; K₂O 431 is high, so split tanks to avoid precipitation with calcium.'
  },
  yara_tomato_organic: {
    name: 'Yara greenhouse tomato (organic substrate · fruiting)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), tomato · organic substrate',
    desc: 'The organic-substrate (coco/peat) tomato version of the same manual. Organic substrates mineralise and release N and K themselves, so the fertiliser side sits 10–20% below the inert version to avoid double N supply and stretch.\nBest for: greenhouse tomatoes in coco slabs or peat bags; especially reused substrates already breaking down.\nHow to use: EC about 2.2, 0.1–0.3 lower than inert; buffer new coco first (wash salts + add calcium).\nCaution: coco is potassium-rich and can interfere with magnesium — when old leaves yellow between veins, check magnesium instead of adding nitrogen.'
  },
  yara_tomato_soil: {
    name: 'Yara greenhouse tomato (soil)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), tomato · soil',
    desc: 'The soil version of the same manual. These numbers are what the fertiliser still has to add — soil already supplies plenty of calcium and part of the potassium, so concentrations sit well below the substrate recipes (N 143, CaO only 114).\nBest for: greenhouse soil growing with drip side-dressing on fields already soil-tested with 1:2 extract data.\nHow to use: test soil EC and available P/K first, fill the background into the water/soil panel and the system deducts it; leach before side-dressing when soil EC>1.4.\nCaution: this is the only tomato recipe labelled for soil — using it as a hydroponic solution leaves calcium badly short.'
  },
  yara_cucumber_inert: {
    name: 'Yara greenhouse cucumber (inert substrate)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), cucumber · inert substrate',
    desc: 'The inert-substrate cucumber version of the same manual. Cucumbers need high N and set densely — N 238, K₂O 373 — with no extra potassium sulfate; sulfur rides in on magnesium sulfate.\nBest for: rockwool/coco greenhouse cucumbers picked daily through the season.\nHow to use: EC about 1.8 (target 2.2); 12–20 drips a day in fruiting, keep 20% drain.\nCaution: cucumbers are sodium-sensitive (root-zone limit 8 mmol/L); watch sodium closely in recirculation.'
  },
  yara_cucumber_soil: {
    name: 'Yara greenhouse cucumber (soil)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), cucumber · soil A/B-tank rates',
    desc: 'The soil cucumber version of the same manual, given directly as A/B tank rates. Soil supplies calcium and part of the potassium, so the fertiliser side is only N 121, K₂O 161, CaO 114.\nBest for: soil-tested greenhouse cucumber beds with drip side-dressing.\nHow to use: about 3.3 kg of fertiliser per mu per pass; leach when soil EC exceeds 1.4; cut potassium nitrate once available K passes 200 mg/kg.\nCaution: these are top-dressing rates with no basal fertiliser included; old beds in continuous cropping deserve extra attention to sodium and EC.'
  },
  yara_pepper_soil: {
    name: 'Yara greenhouse sweet pepper (soil)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), sweet pepper · soil A/B-tank rates',
    desc: 'The soil sweet-pepper version of the same manual. Sweet pepper ranks near the top of fruiting crops for calcium demand, yet the soil version gives only CaO 114 — it assumes exchangeable soil calcium is plentiful, an assumption sandy soils and new houses rarely meet.\nBest for: loam/clay-loam greenhouse sweet peppers on fields with soil exchangeable Ca >1500 mg/kg.\nHow to use: about 3.5 kg per mu per pass; when blossom-end rot appears with low soil calcium, raise calcium nitrate to 600–700.\nCaution: do not use this soil version as-is on sandy or acidic ground (pH<5.5).'
  },
  yara_eggplant_soil: {
    name: 'Yara greenhouse eggplant (soil)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), eggplant · soil A/B-tank rates',
    desc: 'The soil eggplant version of the same manual, matching the cucumber soil rates. Eggplant demands much magnesium — when the soil background falls short, raise magnesium sulfate from 250 to 370–450.\nBest for: greenhouse eggplant in soil at the top-dressing stage after the first fruits set.\nHow to use: about 3.3 kg per mu per pass; top-dress every 2–3 pickings together with soil EC monitoring.\nCaution: eggplant suffers badly from verticillium wilt in continuous cropping — no nutrient solution replaces rotation or grafting.'
  },
  yara_melon_soil: {
    name: 'Yara greenhouse melon (soil)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), melon · soil A/B-tank rates',
    desc: 'The soil melon version of the same manual: calcium nitrate down to 320 and potassium nitrate up to 400, leaning potassium overall to help sugar at swelling.\nBest for: greenhouse melons in soil from net formation to maturity.\nHow to use: about 3.1 kg per mu per pass; stop fertiliser and control water 10 days before maturity to lift sugar.\nCaution: melons are EC-sensitive — once soil EC passes 1.5, leach before top-dressing.'
  },
  yara_pepper_inert: {
    name: 'Yara greenhouse sweet pepper (inert substrate)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), sweet pepper · inert substrate',
    desc: 'The inert-substrate sweet-pepper version of the same manual. Sweet pepper is a high-calcium crop and CaO is set at 286 (≈Ca 204) — thin fruit skins show blossom-end rot the moment calcium runs short; K₂O is held at a medium 312 so potassium does not crowd out calcium.\nBest for: long-season rockwool/coco blocky peppers, 6 months or more of harvest.\nHow to use: EC about 1.9; keep calcium steady through fruit set rather than blindly raising K for sweetness.\nCaution: the manual adds 4 kg potassium sulfate for sulfur; swap magnesium sulfate for magnesium nitrate when magnesium runs short.'
  },
  yara_eggplant_inert: {
    name: 'Yara greenhouse eggplant (inert substrate)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), eggplant · inert substrate',
    desc: 'The inert-substrate eggplant version of the same manual. Eggplant needs exceptional magnesium (MgO 98, ≈Mg 59), so the manual adds 26 kg magnesium nitrate on top while giving only CaO 186 — eggplant tolerates calcium less well than pepper.\nBest for: rockwool/coco greenhouse eggplant at full fruiting after the first fruits set.\nHow to use: EC about 1.8; magnesium nitrate adds both Mg and N — account for the extra N in your totals.\nCaution: the Mg/Ca ratio leans high; monitor for calcium antagonism (leaf-margin burn) in long runs.'
  },
  yara_melon_inert: {
    name: 'Yara greenhouse melon (inert substrate)',
    source: 'Nutrient Solutions for Greenhouse Crops v5 (2026), melon · inert substrate',
    desc: 'The inert-substrate melon version of the same manual. Melons need little magnesium (MgO 54, ≈Mg 33), so magnesium sulfate is only 340 and sulfur drops to 45 with it; N and K lean high to drive fast swelling (N 237, K₂O 369).\nBest for: netted and thick-rind melons on rockwool/coco.\nHow to use: EC about 1.8; from net formation to pre-harvest control water to lift sugar, EC may go to 2.2–2.5.\nCaution: magnesium is low — on RO water without Mg top-up, old leaves yellow late in the crop.'
  }
}
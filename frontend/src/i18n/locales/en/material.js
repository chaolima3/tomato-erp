// English display text for the built-in material library (73 materials + category labels).
// Keys mirror zh/material.js exactly (check:i18n compares key sets). Source data lives in
// backend/app/fertilizer.py BUILTIN_MATERIALS and fertilizer_material_profiles.py; this file is a
// display-layer mapping only. Missing keys fall back to the Chinese backend text, never a bare key.
export default {
  "items": {
    "四水硝酸钙": {
      "name": "Calcium nitrate tetrahydrate",
      "category": "N fertilizer / Ca fertilizer",
      "formula": "Ca(NO₃)₂·4H₂O",
      "cas": "13477-34-4",
      "background": "Standard calcium source for hydroponic nutrient solutions — the Yamazaki, Enshi, Hoagland and Dutch classic per-mu recipes are all calculated on it. White crystals, extremely hygroscopic, so keep it sealed; physiologically neutral, long-term use does not shift the root-zone pH.",
      "scenes": "First-choice calcium source for hydroponics and substrate drip (put it in Tank A alone; it precipitates with phosphates/sulfates). Tomatoes need it throughout the season, with peak demand at fruit swelling. A 0.3–0.5% foliar spray relieves mild calcium deficiency.",
      "note": "The 354/945/590 mg/L in classic recipes (Yamazaki/Enshi/SCAU etc.) are all calculated on this salt",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硝酸钙": {
      "name": "Calcium nitrate",
      "category": "N fertilizer / Ca fertilizer",
      "formula": "5Ca(NO₃)₂·NH₄NO₃·10H₂O",
      "cas": "15245-12-2 (5Ca(NO₃)₂·NH₄NO₃·10H₂O double salt)",
      "background": "The standard commercial calcium fertilizer of European greenhouses (the Norwegian Yara product is the best known). It is a hydrated double salt of calcium nitrate and ammonium nitrate, with more nitrogen and stronger moisture uptake than the tetrahydrate.",
      "scenes": "Same uses as calcium nitrate tetrahydrate, but with more N and a little ammonium nitrogen — raise doses cautiously at seedling stage and in hot weather to avoid stretch; Yara manual recipes are calculated on it. Drip concentration is usually 0.1–0.2%.",
      "note": "Commercial 15.5-0-0+26.5CaO double salt; nitrate:ammonium ≈5:1 (pure salt NO₃-N 12.96, NH₄-N 2.59)",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硝酸铵": {
      "name": "Ammonium nitrate",
      "category": "N fertilizer",
      "formula": "NH₄NO₃",
      "cas": "6484-52-2",
      "background": "Classic nitrogen fertilizer with half nitrate and half ammonium N, industrialised after WWII; tightly controlled because it is explosive, so agricultural distribution in China is restricted and it is mostly used blended or in solution.",
      "scenes": "Fast-acting N source; in cool spells ammonium plus nitrate is absorbed quickly. But stretch risk is high and storage is dangerous, so in tomato recipes it is usually only a fine adjustment (e.g. the 42 mg/L level in Yamazaki cucumber), never a main N source.",
      "note": "Agricultural 34-0-0 (pure salt theoretical 35.0%); nitrate:ammonium = 1:1",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "尿素": {
      "name": "Urea",
      "category": "N fertilizer",
      "formula": "CO(NH₂)₂",
      "cas": "57-13-6",
      "background": "The world's most-used solid nitrogen fertilizer (Wöhler's synthesis of 1828, the first artificial organic compound), 46% amide N; in soil it must be hydrolysed by urease to ammonium and nitrate before mass uptake.",
      "scenes": "A 0.3–0.5% foliar spray is the fastest N top-up (high uptake, no leaf burn within that range); for drip apply 3–5 days in advance to leave time for conversion, which is slow and loss-prone in cool weather. Small amounts are used in hydroponics to adjust N form.",
      "note": "46-0-0 (pure salt theoretical 46.6%)",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸铵": {
      "name": "Ammonium sulfate",
      "category": "N fertilizer / S fertilizer",
      "formula": "(NH₄)₂SO₄",
      "cas": "7783-20-2",
      "background": "The oldest chemical nitrogen fertilizer (it began as a coking by-product), designed to supply both ammonium N and sulfur; physiologically acidic, so long-term sole use acidifies the root zone.",
      "scenes": "A good choice for nitrogen plus sulfur on alkaline/calcareous greenhouse soil; ammonium N is taken up directly in cool seasons. Never mix with alkaline materials (wood ash/lime); reduce the rate in salinised greenhouses.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "氯化铵": {
      "name": "Ammonium chloride",
      "category": "N fertilizer",
      "formula": "NH₄Cl",
      "cas": "12125-02-9",
      "background": "By-product nitrogen fertilizer of the combined-soda process, over 63% chloride; cheap but chloride-rich.",
      "scenes": "Tomato is a moderately chloride-sensitive crop — chloride hurts sugar content and worsens salinisation, so in principle it is not used; it is only cost-effective on field crops that tolerate chloride.",
      "note": "Agricultural 25% N grade (pure salt N 26.2%, Cl 66.3%)",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硝酸铵钙": {
      "name": "Calcium ammonium nitrate (CAN)",
      "category": "N fertilizer",
      "formula": "CAN 27-0-0 (limestone filler)",
      "cas": "15245-12-2 (same number as the calcium nitrate double salt; commercial CAN is a limestone-filled blend)",
      "background": "Europe's safety-enhanced ammonium nitrate (CAN): ammonium nitrate granulated with limestone into stable, non-hygroscopic prills; the declared Ca comes from the filler and is not water-soluble.",
      "scenes": "Safe and convenient for field top-dressing; but filler calcium cannot be counted as available Ca in a recipe (the note explains this), so it is of limited value in tomato drip recipes — usable for quick basal nitrogen.",
      "note": "CAN 27-0-0 as measured: nitrate 13.5 + ammonium 13.5; the declared 5.0% Ca comes from limestone filler (about 20%) and is not water-soluble, so recipes do not count it as available Ca. ≠ the 5Ca(NO₃)₂·NH₄NO₃·10H₂O double salt",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "碳酸氢铵": {
      "name": "Ammonium bicarbonate",
      "category": "N fertilizer",
      "formula": "NH₄HCO₃",
      "cas": "1066-33-7",
      "background": "A nitrogen fertilizer unique to China (the mainstay of the small nitrogen plants); it volatilises ammonia readily and 'loses weight' when stored in the open.",
      "scenes": "Only for deep placement with soil cover as a basal fertilizer; never for drip or foliar (burns leaves and roots); in a hot greenhouse the ammonia can gas the seedlings. In modern greenhouses it is basically used only for soil solarisation disinfection (ammonia fumigation).",
      "note": "Volatile, not for drip; basal only with soil cover",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "磷酸二氢铵(MAP)": {
      "name": "Monoammonium phosphate (MAP)",
      "category": "P fertilizer / N fertilizer",
      "formula": "NH₄H₂PO₄",
      "cas": "7722-76-1",
      "background": "The reference salt of high-P water-soluble fertilizer (12-61-0), physiologically acidic with a solution pH around 4.5; the phosphorus source of most classic recipes (Cooper and the Yara soil versions).",
      "scenes": "First-choice P source for hydroponics at seedling and flower-bud stage; strongly acidic, so it must be kept in a separate A/B tank from calcium. It carries 12% ammonium N — count it when balancing N forms.",
      "note": "Agricultural 12-61-0 (pure salt 12.2-61.7)",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "磷酸氢二铵(DAP)": {
      "name": "Diammonium phosphate (DAP)",
      "category": "P fertilizer / N fertilizer",
      "formula": "(NH₄)₂HPO₄ (product 18-46-0)",
      "cas": "7783-28-0",
      "background": "The world's best-selling solid P fertilizer (18-46-0) with stable, transport-friendly granules; solution pH around 8.0, physiologically alkaline, and it temporarily raises root-zone pH.",
      "scenes": "General basal and top-dressing; in drip it precipitates easily with calcium and magnesium in hard water, so acidify or apply separately. Ammonium N is high — at seedling stage be careful about stacking it with urea.",
      "note": "Agricultural 18-46-0 guaranteed value; pure (NH₄)₂HPO₄ theoretical 21.2-53.7, the excess is coating/impurities",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "磷酸二氢钾(MKP)": {
      "name": "Monopotassium phosphate (MKP)",
      "category": "P-K fertilizer",
      "formula": "KH₂PO₄",
      "cas": "7778-77-0",
      "background": "The 'golden salt' high in both P and K (0-52-34), physiologically neutral to slightly acidic, with high purity and few impurities — the signature material for foliar feeds and hydroponics.",
      "scenes": "Foliar spray at 0.2–0.3% during colouring/fruit swelling to boost sugar accumulation; the P-K source in hydroponics (both Yamazaki and UF-IFAS use it). Keep it in a separate tank from calcium; it is expensive, so use it only where needed.",
      "note": "Agricultural 0-52-34 (pure salt 0-52.2-34.6)",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "磷酸氢二钾(DKP)": {
      "name": "Dipotassium phosphate (DKP)",
      "category": "P-K fertilizer",
      "formula": "K₂HPO₄",
      "cas": "7758-11-4",
      "background": "MKP's alkaline twin (0-40-53), solution pH around 9; used in recipes that need a higher pH or more potassium.",
      "scenes": "Replaces MKP in hydroponics to adjust recipe pH and the P:K ratio; useful for high-K, low-P demand in late fruit swelling. Likewise never in the same tank as calcium.",
      "note": "0-40-53 grade (pure salt 0-40.7-54.1)",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "过磷酸钙": {
      "name": "Single superphosphate",
      "category": "P fertilizer",
      "formula": "Ca(H₂PO₄)₂+CaSO₄",
      "cas": "— (mixture: Ca(H₂PO₄)₂ + CaSO₄, with free acid)",
      "background": "The world's oldest chemical fertilizer (since Liebig's era around 1840), made by the sulfur–phosphate route; it carries much gypsum and free acid and has a sour smell.",
      "scenes": "Basal only (hole or furrow application), and better after composting with manure; cannot go into drip (insoluble and precipitates). Test the pH before use on acid soil.",
      "note": "Contains free acid and gypsum, unsuitable for drip",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "重过磷酸钙": {
      "name": "Triple superphosphate",
      "category": "P fertilizer",
      "formula": "Ca(H₂PO₄)₂·H₂O (product 0-46-0)",
      "cas": "— (mixture: mainly Ca(H₂PO₄)₂·H₂O, 0-46-0)",
      "background": "The concentrated version of superphosphate (no gypsum filler), with three times the phosphorus of ordinary superphosphate, so it ships far more efficiently.",
      "scenes": "An efficient basal P source; use with care on acid soils (P fixation); band 10–15 kg/mu before tomato transplanting. Not for drip.",
      "note": "Commercial TSP 0-46-0, CaO about 18–21% (about 13–15% Ca); pure monocalcium phosphate theoretical 0-60.6, CaO 24, the difference comes from phosphate-rock impurities and gypsum",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "磷酸": {
      "name": "Phosphoric acid",
      "category": "P fertilizer / acidifying",
      "formula": "H₃PO₄ (75%)",
      "cas": "7664-38-2 (75% agricultural grade)",
      "background": "Agricultural aqueous phosphoric acid from the wet or thermal process — both a P source and a strong acid; in drip systems it doubles as acid cleaning against scaling.",
      "scenes": "The first-choice acid for lowering pH and preventing precipitation in hard-water drip (dose it from the alkalinity); used alone for long it causes Ca/Mg shortage, so pair it with a calcium source. Handle with protection (corrosive).",
      "note": "75% H₃PO₄ equals P₂O₅ 54.3%; the 85% grade equals 61.6%; density about 1.58 g/mL",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "聚磷酸铵": {
      "name": "Ammonium polyphosphate (APP)",
      "category": "P fertilizer / N fertilizer",
      "formula": "(NH₄)₃P₃O₁₀ (product 10-34-0)",
      "cas": "68333-79-9 (APP liquid 10-34-0 standard grade)",
      "background": "The workhorse of US liquid fertilizer (10-34-0); chain polyphosphate gradually hydrolyses to orthophosphate in soil, and it is easy to transport and store.",
      "scenes": "P source for drip in cool weather (polyphosphate is not readily fixed by calcium, so it lasts longer); it chelates trace metals strongly and can prevent emitter scaling. Good for tomato from seedling to flower-bud differentiation.",
      "note": "Liquid APP standard grade 10-34-0; pure (NH₄)₃P₃O₁₀ theoretical 13.7-69.3",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硝酸钾": {
      "name": "Potassium nitrate",
      "category": "K fertilizer / N fertilizer",
      "formula": "KNO₃",
      "cas": "7757-79-1",
      "background": "The century-old 'saltpetre' (it began with Chilean nitrate mining and is now mostly synthetic): all-nitrate N plus high K, zero chloride and zero sulfur — the cleanest dual-nutrient salt in hydroponics.",
      "scenes": "Core material throughout the tomato season: the K workhorse at fruit swelling plus nitrate N that is safe against stretch; a 0.3–0.5% foliar spray promotes colouring. Fairly expensive, so use it precisely as the recipe specifies.",
      "note": "13.5-0-46 (pure salt 13.9-0-46.6)",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸钾": {
      "name": "Potassium sulfate (SOP)",
      "category": "K fertilizer / S fertilizer",
      "formula": "K₂SO₄",
      "cas": "7778-80-5",
      "background": "The representative chloride-free K fertilizer (mined or Mannheim process), 50–54% K₂O with 17% sulfur built in; suited to chloride-sensitive crops.",
      "scenes": "The value choice for potassium at tomato fruit swelling (drip, flush or basal all work); it supplies sulfur at the same time. Watch the total salt load in salinised greenhouses.",
      "note": "Agricultural qualified grade 50% K₂O (premium 51%, pure salt 54.1%); S is converted in proportion to K₂O",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "氯化钾": {
      "name": "Potassium chloride (MOP)",
      "category": "K fertilizer",
      "formula": "KCl",
      "cas": "7447-40-7",
      "background": "The absolute mainstay of world potash (60% K₂O, mined from carnallite/sylvite), the cheapest but with over 45% chloride.",
      "scenes": "Use with caution on tomato: chloride hurts quality and worsens salinisation; only small basal doses on lightly saline houses with moderate or better leaching, and avoid it within 60 days of harvest.",
      "note": "60% K₂O grade; high chloride, use with care on chloride-sensitive tomato or salinised soil",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸钾镁": {
      "name": "Potassium magnesium sulfate (langbeinite)",
      "category": "K fertilizer / Mg fertilizer",
      "formula": "K₂SO₄·2MgSO₄ (K-Mg fertilizer)",
      "cas": "14986-84-1 (anhydrous langbeinite)",
      "background": "A natural mineral K-Mg fertilizer (mined at the US Great Salt Lake and German deposits): K₂SO₄·2MgSO₄, three nutrients, chloride-free and with a low salt index.",
      "scenes": "A natural mineral source that gives tomato K together with Mg and S; friendly for basal application on acid soils (it does not acidify). Solubility is limited, so in hydroponics it is mostly used for soil flushing and basal application.",
      "note": "GB/T 20937 K-Mg fertilizer: K₂O≥22%, MgO≥10–11%, S≥22%, total nutrients 55%; pure potassium Epsom salt theoretical 22.7-19.4-23.2",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸镁": {
      "name": "Magnesium sulfate (Epsom salt)",
      "category": "Mg fertilizer / S fertilizer",
      "formula": "MgSO₄·7H₂O",
      "cas": "10034-99-8 (heptahydrate, Epsom salt)",
      "background": "The classic magnesium salt named after the Roman spa at Epsom, well soluble and cheap — the Mg source of virtually every hydroponic recipe.",
      "scenes": "Drip Mg top-up through the whole tomato season (peak demand at fruit swelling); a 1–2% foliar spray acts fast on yellowing leaves from Mg shortage. Keep it in a separate tank from calcium to avoid precipitation.",
      "note": "Magnesium sulfate heptahydrate, pure salt MgO 16.4%, S 13.0%",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硝酸镁": {
      "name": "Magnesium nitrate",
      "category": "Mg fertilizer / N fertilizer",
      "formula": "Mg(NO₃)₂·6H₂O",
      "cas": "13446-18-9 (hexahydrate)",
      "background": "A nitrate-N plus magnesium double salt, widely used in European greenhouses (the 26 kg in the Yara eggplant recipe is this product); dearer than magnesium sulfate but it carries N and no sulfate.",
      "scenes": "A quality choice for high-Mg hydroponic recipes (eggplant/melon); use it to replace part of the magnesium sulfate when the Mg-Ca antagonism needs fine tuning; also fine for foliar magnesium.",
      "note": "Magnesium nitrate hexahydrate, pure salt N 10.9%, MgO 15.7%",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "氯化钙": {
      "name": "Calcium chloride",
      "category": "Ca fertilizer",
      "formula": "CaCl₂ (anhydrous 94%)",
      "cas": "10043-52-4 (anhydrous) / 10035-04-8 (dihydrate)",
      "background": "The cheapest water-soluble calcium source (a by-product of chlor-alkali and ammonia-soda plants), an industrial desiccant; high chloride is its weakness.",
      "scenes": "The Yara manual uses it to cut the nitrogen from calcium nitrate while adding calcium (the 60 mg/L level); use it with care as a tomato foliar calcium (chloride burns leaf margins). Do not use where soil chloride is high.",
      "note": "Calculated as 94% anhydrous calcium chloride (pure CaCl₂: CaO 50.5%, Cl 63.9); for the 74% dihydrate grade change to CaO 38, Cl 48",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "石膏": {
      "name": "Gypsum",
      "category": "Ca fertilizer / S fertilizer",
      "formula": "CaSO₄·2H₂O",
      "cas": "10101-41-4 (calcium sulfate dihydrate)",
      "background": "The oldest soil amendment (known since the age of the Egyptian pyramids); it supplies calcium and sulfur without changing pH (a neutral salt).",
      "scenes": "First choice for reclaiming sodic soil (sodium damage) — calcium exchanges out sodium without raising pH; basal for heavy or sodium-damaged greenhouse soil, broadcast and ploughed in at 30–50 kg/mu.",
      "note": "Slightly soluble, basal/soil improvement only",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "石灰": {
      "name": "Lime (calcium carbonate)",
      "category": "Ca fertilizer / acidifying",
      "formula": "CaCO₃",
      "cas": "1317-65-3 (limestone) / 471-34-1 (calcium carbonate)",
      "background": "The thousand-year standard for correcting soil acidity (systematised in Europe from the 18th century), mainly CaCO₃, slow-acting and safe.",
      "scenes": "Basal on acid greenhouse soil (pH<5.8) to raise pH and supply calcium; tomato dislikes acidity, so spread 50–150 kg/mu and plough in before transplanting. Quicklime (CaO) must be slaked before use, at half the rate.",
      "note": "Calculated as 90% CaCO₃ commercial product (pure CaCO₃ is CaO 56%); insoluble in water, basal for acidity correction only",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "白云石粉": {
      "name": "Dolomite",
      "category": "Ca-Mg fertilizer / acidifying",
      "formula": "CaMg(CO₃)₂",
      "cas": "16389-88-1",
      "background": "A natural calcium-magnesium carbonate mineral with more magnesium than lime; the standard material for correcting acidity in US greenhouse substrates.",
      "scenes": "First choice for correcting acid, Mg-poor greenhouse soil (Ca and Mg together, close to tomato demand); pre-mix 3–6 kg/m³ into seedling substrate.",
      "note": "Pure dolomite CaO 30.4, MgO 21.9; insoluble in water, basal for acidity correction only",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "复合肥15-15-15": {
      "name": "Compound fertilizer 15-15-15",
      "category": "Compound fertilizer",
      "formula": "N-P₂O₅-K₂O 15-15-15",
      "cas": "— (commercial mixture with filler)",
      "background": "The classic balanced general compound fertilizer (both sulfate-of-potash and chloride-based types exist); balanced nutrients for broad use.",
      "scenes": "Starts at 30–50 kg/mu as basal for tomato; only the sulfate-of-potash type suits tomato (check the chloride declaration before buying). Solubility is only fair, so it is not recommended for drip.",
      "note": "Ordinary compound fertilizer contains filler and is not necessarily fully water-soluble",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "复合肥20-20-20": {
      "name": "Compound fertilizer 20-20-20",
      "category": "Compound fertilizer",
      "formula": "N-P₂O₅-K₂O 20-20-20",
      "cas": "— (commercial mixture, fully water-soluble)",
      "background": "The globally used water-soluble balanced fertilizer (it started with Peter's 20-20-20), with a complete micronutrient package — the entry-level standard fertilizer for horticultural soilless culture.",
      "scenes": "Drip to bring tomato seedlings and transplants through the recovery stage (EC is easy to control); switch to a high-K formula after flowering. Check for \"fully water-soluble + TE\" when buying.",
      "note": "Check the pack for a fully water-soluble declaration",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "复合肥12-6-24": {
      "name": "Compound fertilizer 12-6-24",
      "category": "Compound fertilizer",
      "formula": "N-P₂O₅-K₂O 12-6-24",
      "cas": "— (commercial mixture)",
      "background": "A high-K, low-P compound fertilizer for fruit swelling; N and P are held low to prevent excessive vegetative growth.",
      "scenes": "Flush or furrow top-dressing at tomato fruit swelling; not before fruit set (low P hurts flower buds). Mainly basal and top-dressing — test dissolving before using it in drip.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "复合肥15-5-25": {
      "name": "Compound fertilizer 15-5-25",
      "category": "Compound fertilizer",
      "formula": "N-P₂O₅-K₂O 15-5-25",
      "cas": "— (commercial mixture)",
      "background": "A water-soluble/compound fertilizer with a high N:K ratio, designed to keep vines growing while the fruit swells.",
      "scenes": "Flush when the vines look weak during fruiting; houses with excessive vigour should switch to a lower-N formula instead.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "水溶肥20-10-30": {
      "name": "Water-soluble fertilizer 20-10-30",
      "category": "Water-soluble fertilizer",
      "formula": "N-P₂O₅-K₂O 20-10-30",
      "cas": "— (commercial mixture, fully water-soluble + TE)",
      "background": "One of the standard high-K water-soluble grades, with nitrate/ammonium/amide N combined, fully water-soluble and with micronutrients.",
      "scenes": "The drip workhorse for tomato at fruit swelling and colouring (0.1–0.15% concentration); apply it alternately with Ca/Mg fertilizers to avoid precipitation.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "水溶肥12-5-40": {
      "name": "Water-soluble fertilizer 12-5-40",
      "category": "Water-soluble fertilizer",
      "formula": "N-P₂O₅-K₂O 12-5-40",
      "cas": "— (commercial mixture, fully water-soluble + TE)",
      "background": "An extra-high-K water-soluble fertilizer aimed at sugar content and colouring (a grade common in Israeli and Dutch greenhouses).",
      "scenes": "Drip from colouring to harvest; the key fertilizer for controlling vigour and improving quality — dilute proportionally when EC is high.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "水溶肥15-30-15": {
      "name": "Water-soluble fertilizer 15-30-15",
      "category": "Water-soluble fertilizer",
      "formula": "N-P₂O₅-K₂O 15-30-15",
      "cas": "— (commercial mixture, high-P type)",
      "background": "The classic 'starter' grade (Peter's 15-30-15 Bloom Booster), high in P to promote rooting and flower buds.",
      "scenes": "Drip or drench for tomato seedlings, transplant recovery and flower-bud differentiation; stop after flowering (excess P suppresses zinc and iron).",
      "note": "High-P type, promotes rooting and flower-bud differentiation",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "水溶肥13-7-40": {
      "name": "Water-soluble fertilizer 13-7-40",
      "category": "Water-soluble fertilizer",
      "formula": "N-P₂O₅-K₂O 13-7-40",
      "cas": "— (commercial mixture, high-K type)",
      "background": "The European greenhouse standard grade for fruit swelling: low P, high K, to prevent early senescence.",
      "scenes": "Drip from fruit set to harvest; alternate with magnesium sulfate in Mg-poor houses.",
      "note": "High-K type, for fruit swelling and colouring",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硝硫基复合肥15-15-15": {
      "name": "Nitrate-sulfur compound fertilizer 15-15-15",
      "category": "Compound fertilizer",
      "formula": "N-P₂O₅-K₂O 15-15-15 (nitrate-sulfur)",
      "cas": "— (commercial mixture, nitrate-N + potassium sulfate type)",
      "background": "The mainstream domestic 'nitrate-sulfur' compound fertilizer: the N source includes ammonium nitrate (6 nitrate + 9 ammonium), the K source is chloride-free potassium sulfate, and it acts faster than chloride-based compounds.",
      "scenes": "Safer than chloride-based compounds for tomato basal and early top-dressing; nitrate N acting quickly in cool seasons is an advantage. Use with care in drip (many impurities).",
      "note": "Contains nitrate N, fast-acting; sulfate-of-potash type, chloride-free, suits tomato basal/top-dressing",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "EDTA铁": {
      "name": "Iron EDTA (Fe-EDTA)",
      "category": "Micronutrients",
      "formula": "EDTA-Fe",
      "cas": "15708-41-5 (sodium ferric EDTA)",
      "background": "The most classic iron chelate (EDTA was synthesised in the 1930s, about 13% Fe); cheap and effective, but stable only to about pH 6.5 and it degrades in light.",
      "scenes": "The standard iron source for neutral to slightly acid hydroponics and drip (a micronutrient component of every classic recipe); switch to DTPA/EDDHA above pH 6.5. Foliar at the 0.1% level.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "EDTA锰": {
      "name": "Manganese EDTA (Mn-EDTA)",
      "category": "Micronutrients",
      "formula": "EDTA-Mn",
      "cas": "15375-84-5 (manganese disodium EDTA)",
      "background": "The chelated form of manganese (about 13% Mn), more resistant to fixation and more mobile than manganese sulfate.",
      "scenes": "Mn source for hydroponics and drip; more reliable than manganese sulfate on high-pH soils. Foliar at 0.1% when tomato shows Mn deficiency (interveinal chlorosis with small brown spots).",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "EDTA锌": {
      "name": "Zinc EDTA (Zn-EDTA)",
      "category": "Micronutrients",
      "formula": "EDTA-Zn",
      "cas": "14025-21-9 (zinc disodium EDTA)",
      "background": "A zinc chelate (about 15% Zn); the standard zinc source in water-soluble micronutrient premixes.",
      "scenes": "Zinc top-up by drip or hydroponics; used when tomato shows Zn deficiency (small, clustered leaves). Excess phosphorus induces Zn deficiency — watch high-P recipe houses.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "EDTA铜": {
      "name": "Copper EDTA (Cu-EDTA)",
      "category": "Micronutrients",
      "formula": "EDTA-Cu",
      "cas": "14025-15-1 (copper disodium EDTA)",
      "background": "A copper chelate (about 15% Cu), more stable and safer than inorganic copper.",
      "scenes": "Copper is fixed in peat and high-organic substrates, where chelated copper is more reliable; doses are tiny (0.05–0.1 mg/L) and excess hurts roots.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "EDDHA铁": {
      "name": "Iron EDDHA (Fe-EDDHA)",
      "category": "Micronutrients",
      "formula": "Fe-EDDHA",
      "cas": "16448-89-8 (sodium ferric ethylenediamine di(o-hydroxyphenylacetate))",
      "background": "The strongest iron chelate (red powder, about 6% Fe), still stable above pH 9; quality depends on the ortho-ortho isomer share (the higher the o-o, the better).",
      "scenes": "The 'last resort' for iron chlorosis on calcareous/alkaline greenhouse soil (pH>7.5) — the specific answer when EDTA fails; drip at the 1–2 g/plant level, expensive but effective.",
      "note": "Preferred on high-pH soil; 6% Fe grade",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "DTPA铁": {
      "name": "Iron DTPA (Fe-DTPA)",
      "category": "Micronutrients",
      "formula": "DTPA-Fe",
      "cas": "85702-52-1 (Fe-DTPA)",
      "background": "A medium-strong iron chelate (about 11% Fe), stable up to pH 7.5; the mainstream iron source in hydroponics (the Dutch greenhouse standard).",
      "scenes": "First-choice iron source for hydroponic and rockwool tomato (more pH-tolerant than EDTA, cheaper than EDDHA); also stable for drip on pH 7–7.5 greenhouse soil.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硼砂": {
      "name": "Borax",
      "category": "Micronutrients",
      "formula": "Na₂B₄O₇·10H₂O",
      "cas": "1303-96-4 (sodium tetraborate decahydrate)",
      "background": "The traditional boron fertilizer (industrial borax, about 11% B), alkaline and slow to dissolve in cold water.",
      "scenes": "Basal boron source (1–2 kg/mu — never overdo it, the boron toxicity window is very narrow); dissolve it in hot water before drip. Either borax or boric acid is enough.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硼酸": {
      "name": "Boric acid",
      "category": "Micronutrients",
      "formula": "H₃BO₃",
      "cas": "10043-35-3",
      "background": "The purest water-soluble boron source (17.5% B), slightly acidic and soluble in cold water — the standard boron source in hydroponic recipes.",
      "scenes": "A micronutrient component of all classic recipes; boron at flower-bud stage prevents \"flowers but no fruit\" and corky fruit skin. Foliar 0.1–0.2%, better too dilute than too strong.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸亚铁": {
      "name": "Ferrous sulfate",
      "category": "Micronutrients",
      "formula": "FeSO₄·7H₂O",
      "cas": "7782-63-0 (heptahydrate, copperas)",
      "background": "A cheap iron fertilizer (20% Fe, green crystals) that turns yellow-brown and useless once oxidised — must be mixed fresh; known as \"copperas\" in ancient times.",
      "scenes": "Basal on acid soil to correct acidity and supply iron; a foliar spray must be mixed and used at once (0.2% plus a little urea to aid uptake). Use chelated iron instead on alkaline houses.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸锰": {
      "name": "Manganese sulfate",
      "category": "Micronutrients",
      "formula": "MnSO₄·H₂O",
      "cas": "10034-96-5 (monohydrate)",
      "background": "The conventional manganese salt (32% Mn), soluble and cheap — the standard Mn source in hydroponic recipe conversions.",
      "scenes": "Mn source for hydroponics and drip (the 1.56 mg/L in classic recipes is this salt); it is fixed quickly on high-pH soil, so EDTA manganese is more stable there.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸锌": {
      "name": "Zinc sulfate",
      "category": "Micronutrients",
      "formula": "ZnSO₄·7H₂O",
      "cas": "7446-20-0 (heptahydrate) / 7446-19-7 (monohydrate)",
      "background": "The most common zinc fertilizer (23% Zn); a classic running from the Roman misnomer \"white copper ore\" to modern micronutrition.",
      "scenes": "Zinc top-up by drip or basal (0.5–1 kg/mu level); use EDTA zinc on alkaline soil. Excess P antagonises zinc — note this in high-P recipes.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸铜": {
      "name": "Copper sulfate",
      "category": "Micronutrients",
      "formula": "CuSO₄·5H₂O",
      "cas": "7758-99-8 (pentahydrate, blue vitriol)",
      "background": "The blue crystal \"blue vitriol\" (one ingredient of Bordeaux mixture), the most important copper compound in agricultural history.",
      "scenes": "Micronutrient copper source for hydroponics (the 0.08 mg/L level, a very small amount); also used to disinfect old greenhouses. Excess in soil is toxic — better too little than too much.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "钼酸钠": {
      "name": "Sodium molybdate",
      "category": "Micronutrients",
      "formula": "Na₂MoO₄·2H₂O",
      "cas": "10102-40-6 (dihydrate)",
      "background": "A water-soluble molybdenum source (39% Mo); molybdenum is the core of nitrate reductase — nitrate-based nutrition cannot do without it.",
      "scenes": "The standard Mo source in hydroponic recipes (0.03–0.87 mg/L); indispensable for tomato on all-nitrate nutrition. Doses are measured in mg — never weigh it by the gram.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "钼酸铵": {
      "name": "Ammonium molybdate",
      "category": "Micronutrients",
      "formula": "(NH₄)₆Mo₇O₂₄·4H₂O",
      "cas": "12027-67-7 (ammonium heptamolybdate tetrahydrate)",
      "background": "A classic analytical reagent that is also a fertilizer (54% Mo), carrying 6.8% more ammonium N than sodium molybdate.",
      "scenes": "Use either this or sodium molybdate; at such low micro doses the N contribution is negligible (the note explains this). Of laboratory origin, high purity.",
      "note": "Contains 6.8% ammonium N, but at micro doses the N contribution is negligible",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "UAN-32": {
      "name": "UAN-32 (urea ammonium nitrate solution)",
      "category": "N fertilizer",
      "formula": "Urea ammonium nitrate solution UAN-32",
      "cas": "— (mixed solution: urea 57-13-6 + ammonium nitrate 6484-52-2 + water)",
      "background": "Urea ammonium nitrate solution (32-0-0), the absolute mainstay of European and US liquid nitrogen, with all three N forms in roughly equal parts.",
      "scenes": "Liquid N source for large drip systems (injected directly by the fertigation unit); the three N forms relay each other, fast and slow together. See the note for the amide N conversion.",
      "note": "Contains amide N; apply in advance or convert at 0.6",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硝酸钙镁": {
      "name": "Calcium magnesium nitrate",
      "category": "N fertilizer / Ca-Mg fertilizer",
      "formula": "N 15.5-CaO 18-MgO 4",
      "cas": "— (commercial mixture: calcium nitrate + magnesium nitrate)",
      "background": "A European greenhouse 'calcium + magnesium' product (N 15.5 + CaO 18 + MgO 4) that saves you from balancing Ca and Mg yourself.",
      "scenes": "Replaces part of the calcium nitrate in tomato hydroponics while adding magnesium (avoiding the sulfur excess of too much magnesium sulfate); handy in houses with high blossom-end-rot risk.",
      "note": "",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "氨基酸水溶肥": {
      "name": "Amino acid water-soluble fertilizer",
      "category": "Organic water-soluble",
      "formula": "Amino acid WSF (as labelled)",
      "cas": "— (mixture: hydrolysed animal/plant protein amino acids + nutrients)",
      "background": "A fertilizer made by acid or enzymatic hydrolysis of protein raw materials (soybean meal, hair, leather offcuts) into amino acids that then complex nutrients; amino acids are natural chelators and signal molecules.",
      "scenes": "Drip or foliar for tomato at transplant recovery and in cold, low-light periods (better uptake, stress tolerance); it cannot replace macro-element fertilizers — it is a 'seasoning'. Look for the free amino acid content on the label.",
      "note": "Organic nutrients; adjust to the product label",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "腐植酸水溶肥": {
      "name": "Humic acid water-soluble fertilizer",
      "category": "Organic water-soluble",
      "formula": "Humic acid WSF (as labelled)",
      "cas": "— (mixture: humates)",
      "background": "Humates alkali-extracted from lignite or weathered coal, with the dual function of improving soil structure and chelating nutrients; industrialisation was promoted from the 1970s in China.",
      "scenes": "Drip before transplanting or after recovery to improve the soil and root growth; in salinised houses it complexes salts. Check the FA/HA content and water solubility (fulvic acid over brown humic acid).",
      "note": "Adjust to the product label",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "腐植酸钾": {
      "name": "Potassium humate",
      "category": "Organic potassium",
      "formula": "Potassium humate (HA≥50%, K₂O≈10%)",
      "cas": "68514-28-5 (potassium humate, natural polymer, variable grade)",
      "background": "The product of humic acid reacted with potassium hydroxide (HA≥50%, K₂O about 10%): an organic K source and a soil amendment.",
      "scenes": "Drip to improve the soil and supply K slowly to tomato; it dissolves slowly in cold water, so dissolve it in warm water first. Nutrient content is low — treat it as a \"functional fertilizer\", not a main K source.",
      "note": "Organic K that also improves soil; adjust actual K₂O to the pack label",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "黄腐酸钾": {
      "name": "Potassium fulvate",
      "category": "Organic potassium",
      "formula": "Potassium fulvate (FA≥50%, K₂O≈12%)",
      "cas": "— (mixture: potassium fulvate, FA≥50%)",
      "background": "The lowest-molecular-weight, most active fraction of humic acid (soluble in acid water), absorbed far faster than ordinary humates, with outstanding stress-tolerance effects.",
      "scenes": "Foliar or drip for tomato during recovery from cold, low light or phytotoxicity (0.05–0.1%); the 'first aid plus maintenance' fertilizer for rooting, establishing seedlings and lifting quality.",
      "note": "More water-soluble than potassium humate and absorbed faster; adjust to the pack label",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "海藻酸水溶肥": {
      "name": "Seaweed extract water-soluble fertilizer",
      "category": "Organic water-soluble",
      "formula": "Seaweed extract WSF (as labelled)",
      "cas": "— (mixture: seaweed extract, with alginic acid/betaine/cytokinin analogues)",
      "background": "An extract of brown algae such as Ascophyllum (Norwegian/French technology origin); its value lies in plant-hormone analogues and stress-tolerance actives rather than the nutrients themselves.",
      "scenes": "Spray at tomato seedling stage to promote rooting, at flowering to hold flowers, and during stress (cold/heat/phytotoxicity) recovery; run a small-scale test before mixing it with chemical fertilizers.",
      "note": "Main value is in actives such as alginic acid/betaine; nutrient content is low",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "糖醇钙": {
      "name": "Sugar-alcohol chelated calcium",
      "category": "Ca fertilizer",
      "formula": "Sugar-alcohol chelated Ca (CaO≈10%)",
      "cas": "— (mixture: sorbitol/xylitol-chelated calcium, CaO≈10%)",
      "background": "Sugar-alcohol chelation technology (promoted from the 2010s in Israel and China); the sugar alcohol acts as calcium's transport carrier and can move in the phloem — ordinary calcium barely moves there.",
      "scenes": "Foliar calcium at tomato young-fruit stage to prevent blossom-end rot (every 3–5 days); sugar-alcohol calcium is one of the few foliar calciums that reaches the fruit, but a soil calcium shortage still needs root feeding.",
      "note": "Fast foliar uptake, used to prevent blossom-end rot; cannot replace soil calcium",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "糖醇硼": {
      "name": "Sugar-alcohol chelated boron",
      "category": "Micronutrients",
      "formula": "Sugar-alcohol chelated B (B≈5%)",
      "cas": "— (mixture: sugar-alcohol chelated boron, B≈5%)",
      "background": "The same logic as sugar-alcohol calcium: boron moves poorly in the phloem and the sugar-alcohol carrier improves delivery to new tissues and fruit.",
      "scenes": "Boron spray at tomato flowering to hold flowers and fruit (narrow boron window, at 1500–2000x dilution); it mixes well with sugar-alcohol calcium.",
      "note": "The boron window is narrow — follow the label concentration, better dilute than strong",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "钙镁磷肥": {
      "name": "Calcium magnesium phosphate",
      "category": "P fertilizer / Ca-Mg fertilizer",
      "formula": "Ca₃(PO₄)₂+CaSiO₃+MgSiO₃",
      "cas": "— (mixture: Ca₃(PO₄)₂+CaSiO₃+MgSiO₃ glass)",
      "background": "A citrate-soluble P fertilizer developed in China (from the 1940s–50s) by high-temperature melting and water quenching; alkaline, with P released slowly by root acids.",
      "scenes": "First-choice basal P fertilizer for acid red-yellow soil greenhouses (P, Ca, Mg and Si in one, without acidifying); not for alkaline houses (it makes them more alkaline). Cannot be used in drip.",
      "note": "Citrate-soluble P, alkaline, suits basal on acid soil; not for drip",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "磷矿粉": {
      "name": "Rock phosphate",
      "category": "P fertilizer",
      "formula": "Phosphate rock powder (apatite)",
      "cas": "— (natural mineral: apatite)",
      "background": "Directly ground phosphate rock (P₂O₅ 25–30%), the extreme of slow-release P — release is measured in years.",
      "scenes": "Long-term improvement of strongly acid greenhouses (one heavy broadcast lasts 3–5 years); little effect on tomato in the current season, so it is only suitable composted with manure and applied as basal.",
      "note": "Slow-release P, basal only, released slowly by soil acidification",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "骨粉": {
      "name": "Bone meal",
      "category": "P fertilizer / Ca fertilizer",
      "formula": "Degelatinised bone meal",
      "cas": "— (degelatinised animal bone product: tricalcium phosphate + bone glue)",
      "background": "The earliest P fertilizer in agricultural history (common in Europe before Justus von Liebig), a slow-release P and Ca source plus a little N, friendly to organic growing.",
      "scenes": "Organic basal P source for tomato (30–50 kg/mu banded after composting); it is slow, so supplement the gap with water-soluble P in the current season.",
      "note": "Slow-release P and Ca, basal after composting",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "草木灰": {
      "name": "Wood ash",
      "category": "K fertilizer / alkalising",
      "formula": "K₂CO₃ etc. (straw ash)",
      "cas": "— (mixture: mainly K₂CO₃, strongly alkaline)",
      "background": "The oldest potassium fertilizer of farming civilisation (burning straw and returning the ash); potassium is present as potassium carbonate and the water extract is strongly alkaline.",
      "scenes": "Basal on acid greenhouse soil to supply K and reduce acidity; never mix with ammonium-N fertilizers, manure or superphosphate (ammonia volatilisation/P degradation); use with care in greenhouses as it can hurt roots.",
      "note": "Strongly alkaline; never mix with ammonium-N or superphosphate; not for drip",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "控释尿素": {
      "name": "Controlled-release urea",
      "category": "N fertilizer",
      "formula": "Coated urea (N≈44%)",
      "cas": "— (coated mixture, core urea 57-13-6)",
      "background": "Resin- or sulfur-coated urea (pioneered by O.M. Scott in the US in the 1960s), with a release period of 30–180 days set by the coating thickness.",
      "scenes": "One basal application for the whole tomato season (saves labour, avoids seedling burn, less leaching); release is slow at low soil temperature, so early-spring houses need a little quick-acting N as a starter.",
      "note": "Resin/sulfur-coated slow release, one basal application; granules cannot go into drip",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "商品有机肥": {
      "name": "Commercial organic fertilizer",
      "category": "Organic fertilizer",
      "formula": "NY/T 525 (organic matter ≥45%, total nutrients ≥5%)",
      "cas": "— (mixture, NY/T 525 standard: organic matter ≥45%, total nutrients ≥5%)",
      "background": "Commercial composted organic fertilizer made from manure, straw and similar materials under the NY/T 525-2021 standard, with mandatory limits on heavy metals and ascarid egg mortality.",
      "scenes": "The main basal fertilizer for tomato (300–500 kg/mu ploughed in), feeding the soil and preventing continuous-cropping problems; check the registered licence number — under-composted product burns roots.",
      "note": "Used as basal to improve soil; nutrients are low, not a main top-dressing",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "菜籽饼肥": {
      "name": "Rapeseed cake fertilizer",
      "category": "Organic fertilizer",
      "formula": "Rapeseed cake (composted)",
      "cas": "— (vegetable oil pressing by-product)",
      "background": "The cake left after pressing oil from rapeseed, a traditional 'fine fertilizer' good in both N and P; it contains glucosinolates that hydrolyse in soil and hurt roots if not composted.",
      "scenes": "Basal for tomato (80–150 kg/mu after composting) or hole top-dressing; it must be composted 20+ days until the sour smell is gone, and composting inside a greenhouse needs ammonia control.",
      "note": "Must be fully composted, otherwise it burns roots and attracts soil pests",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "豆饼肥": {
      "name": "Soybean cake fertilizer",
      "category": "Organic fertilizer",
      "formula": "Soybean cake (composted)",
      "cas": "— (vegetable oil pressing by-product)",
      "background": "The by-product of soybean oil pressing, the highest N among cake fertilizers (7%), a concentrated form of soybean-fixed nitrogen.",
      "scenes": "Basal or top-dressing to improve tomato quality (high sugar and good flavour is the old growers' consensus); it must also be fully composted to prevent root maggots.",
      "note": "Highest N among cake fertilizers; basal or top-dressing after composting",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "蚯蚓粪": {
      "name": "Vermicompost",
      "category": "Organic fertilizer",
      "formula": "Vermicompost",
      "cas": "— (biologically transformed organic matter)",
      "background": "Organic fertilizer transformed through the gut of earthworms — crumb structure, beneficial microbes and mild nutrients ('king of organic fertilizers'), with no risk of burning seedlings.",
      "scenes": "Mix 20–30% into tomato seedling substrate to prevent damping-off and get strong roots and seedlings; 100–200 kg/mu in the planting hole to improve the soil. It can be used generously — the safest organic fertilizer.",
      "note": "Mild and does not burn seedlings; suits seedling substrate and basal soil improvement",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫硝酸铵": {
      "name": "Ammonium sulfate nitrate (ASN)",
      "category": "N fertilizer / S fertilizer",
      "formula": "ASN (26-0-0+13S)",
      "cas": "— (mixture: ammonium sulfate + ammonium nitrate, ASN 26-0-0+13S)",
      "background": "The safety-enhanced, sulfur-added version of ammonium nitrate (widely used in Europe), with about 3:1 ammonium:nitrate and far less hygroscopic than ammonium nitrate.",
      "scenes": "Cool-season drip for tomato gives quick N plus sulfur; a good choice in sulfur-poor houses (pale yellow veins); the ammonium share is high, so limit the dose during vigorous growth.",
      "note": "Ammonium:nitrate ≈3:1; also supplies sulfur and is less hygroscopic than ammonium nitrate",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "硫酸钾钙镁": {
      "name": "Polyhalite (K-Ca-Mg-S)",
      "category": "K fertilizer / Ca-Mg-S fertilizer",
      "formula": "K₂Ca₂Mg(SO₄)₄·2H₂O polyhalite",
      "cas": "15278-29-2 (polyhalite, K₂Ca₂Mg(SO₄)₄·2H₂O)",
      "background": "A natural mineral from North Yorkshire, UK (ICL trade name Polysulphate), a world-class natural K-Ca-Mg-S four-in-one fertilizer that emerged after 2010, chloride-free with a low salt index.",
      "scenes": "Basal or early flush for tomato (K 14 + Ca 17 + Mg 6 + S 19%), releasing steadily over about 40 days; usable in organic growing. Medium solubility, so drip needs small, frequent doses.",
      "note": "Four-in-one low-chloride mineral fertilizer with a low salt index; releases slowly, suits basal/flush",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "磷酸脲": {
      "name": "Urea phosphate",
      "category": "P fertilizer / N fertilizer / acidifying",
      "formula": "CO(NH₂)₂·H₃PO₄",
      "cas": "4861-19-2",
      "background": "The adduct of urea and phosphoric acid (formula CH₇N₂O₅P), synthesised in the late 19th century and revived recently in fertigation; a 1% solution has pH≈1.9.",
      "scenes": "Acidic P source plus amide N for tomato drip (it lowers rhizosphere pH and activates Fe/Zn); good for hard-water anti-scaling and for improving alkaline houses. Never in the same tank as calcium fertilizer.",
      "note": "Strongly acidic (1% solution pH≈1.9), lowers rhizosphere pH and raises Ca/Fe availability",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "尿磷铵": {
      "name": "Urea ammonium phosphate",
      "category": "P fertilizer / N fertilizer",
      "formula": "Urea ammonium phosphate (about 28-28-0)",
      "cas": "— (mixture: urea + monoammonium phosphate, about 28-28-0)",
      "background": "A high-N-P water-soluble fertilizer blending or granulating urea with MAP, combining the persistence of amide N with the speed of ammonium N.",
      "scenes": "Drip for tomato from seedling to flower-bud differentiation (high P promotes rooting); amide N converts slowly in cool weather, so apply 3–5 days in advance.",
      "note": "A common material in high-P recipes, fully water-soluble",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "碳酸钾": {
      "name": "Potassium carbonate",
      "category": "K fertilizer",
      "formula": "K₂CO₃",
      "cas": "584-08-7",
      "background": "Purified from the main component of wood ash (the ancient 'potash'), a strongly alkaline, chloride-free K source (1% solution pH>11).",
      "scenes": "In tomato drip only after acidifying (used alone it burns roots and precipitates Ca/Mg); foliar 0.1–0.3% can suppress grey mould and powdery mildew while supplying K — the old greenhouse's folk 'K + alkali + disease control' three-in-one.",
      "note": "Chloride-free K source but strongly alkaline (1% solution pH>11); used alone it precipitates easily, so acidify",
      "source": "Built-in reference values; check the pack/test report before use"
    },
    "亚磷酸钾": {
      "name": "Potassium phosphite",
      "category": "K fertilizer / defence induction",
      "formula": "K₂HPO₃ (phosphite form)",
      "cas": "13977-65-6 (monopotassium phosphite; commercial products are mostly mono/dipotassium mixed solutions)",
      "background": "A phosphite-form potassium fertilizer (0-28-26 type grades); the phosphite ion is both a P source and a trigger of plant defence genes (especially effective against oomycetes), so it is both fertilizer and 'vaccine'.",
      "scenes": "Drip or foliar for tomato as support against late blight and buckeye rot (in concert with fungicides); phosphite P is normally not counted in P₂O₅ equivalence (the note explains this).",
      "note": "Phosphite P is normally not counted in P₂O₅ equivalence; its main role is defence induction — if the pack states P₂O₅, change it to the pack value",
      "source": "Built-in reference values; check the pack/test report before use"
    }
  },
  "cat": {
    "复合肥": "Compound fertilizer",
    "微量元素": "Micronutrients",
    "有机水溶肥": "Organic water-soluble",
    "有机肥": "Organic fertilizer",
    "有机钾肥": "Organic potassium",
    "氮肥": "N fertilizer",
    "氮肥/硫肥": "N fertilizer / S fertilizer",
    "氮肥/钙肥": "N fertilizer / Ca fertilizer",
    "氮肥/钙镁肥": "N fertilizer / Ca-Mg fertilizer",
    "水溶肥": "Water-soluble fertilizer",
    "磷肥": "P fertilizer",
    "磷肥/氮肥": "P fertilizer / N fertilizer",
    "磷肥/氮肥/调酸": "P fertilizer / N fertilizer / acidifying",
    "磷肥/调酸": "P fertilizer / acidifying",
    "磷肥/钙肥": "P fertilizer / Ca fertilizer",
    "磷肥/钙镁肥": "P fertilizer / Ca-Mg fertilizer",
    "磷钾肥": "P-K fertilizer",
    "钙肥": "Ca fertilizer",
    "钙肥/硫肥": "Ca fertilizer / S fertilizer",
    "钙肥/调酸": "Ca fertilizer / acidifying",
    "钙镁肥/调酸": "Ca-Mg fertilizer / acidifying",
    "钾肥": "K fertilizer",
    "钾肥/氮肥": "K fertilizer / N fertilizer",
    "钾肥/硫肥": "K fertilizer / S fertilizer",
    "钾肥/诱导抗病": "K fertilizer / defence induction",
    "钾肥/调碱": "K fertilizer / alkalising",
    "钾肥/钙镁硫肥": "K fertilizer / Ca-Mg-S fertilizer",
    "钾肥/镁肥": "K fertilizer / Mg fertilizer",
    "镁肥/氮肥": "Mg fertilizer / N fertilizer",
    "镁肥/硫肥": "Mg fertilizer / S fertilizer"
  }
}

<template>
  <div class="fert-page">
    <div class="card hero-card">
      <div>

        <p class="hint" v-html="$t('fmx.hero.hint1')"></p>
        <p class="hint">{{ $t('fmx.hero.hint2') }}</p>
      </div>
      <div class="hero-actions">
        <template v-if="canEdit">
          <el-button type="primary" @click="openNewRecipe('soil')">{{ $t('fmx.hero.new_soil') }}</el-button>
          <el-button @click="openNewRecipe('hydroponic')">{{ $t('fmx.hero.new_hydro') }}</el-button>
          <el-button @click="openSoilExample">{{ $t('fmx.hero.load_example') }}</el-button>
        </template>
      </div>
    </div>

    <div v-if="!canEdit" class="card read-only-banner">
      {{ $t('fmx.readonly.banner') }}
    </div>

    <!-- 需求 2026-11-30：配方编辑器从弹窗改为页面内切换（左侧导航不变，
         右侧整页切换；编辑页左上角"返回"回到配方库） -->
    <template v-if="!recipePage">
    <el-tabs v-model="tab" class="main-tabs">
      <el-tab-pane :label="$t('fmx.tab.recipes')" name="recipes">
        <div class="toolbar">
          <el-input v-model="recipeSearch" :placeholder="$t('fmx.search.recipe')" clearable style="max-width: 280px" />
          <span class="hint">{{ $t('fmx.count.recipes', { n: filteredRecipes.length }) }}</span>
        </div>
        <div class="hint-text" style="margin:6px 12px 0; line-height:1.6" v-html="$t('fmx.oxide.note')"></div>
        <div class="cat-chips">
          <button v-for="m in recipeModeOptions" :key="m.key" class="cat-chip" :class="{ on: recipeMode === m.key }" @click="recipeMode = m.key">
            {{ m.label }} ({{ m.count }})
          </button>
        </div>
        <div v-if="recipeMode === 'hydroponic'" class="mode-note hydro">
          {{ $t('fmx.note.hydro') }}
        </div>
        <div v-else-if="recipeMode === 'soil'" class="mode-note soil">
          {{ $t('fmx.note.soil') }}
        </div>

        <div v-if="loading" class="card loading-card">
          <el-skeleton :rows="4" animated />
        </div>
        <div v-else-if="!filteredRecipes.length" class="card empty-card">
          <div class="big">🧪</div>
          <div>{{ $t('fmx.empty.no_recipes') }}{{ canEdit ? $t('fmx.empty.owner_hint') : $t('fmx.empty.reader_hint') }}</div>
          <div v-if="canEdit" class="empty-actions">
            <el-button type="primary" @click="openNewRecipe('soil')">{{ $t('fmx.empty.new_soil') }}</el-button>

            <el-button @click="openSoilExample">{{ $t('fmx.empty.load_example') }}</el-button>
          </div>
        </div>
        <div v-else class="recipe-grid">
          <div v-for="r in filteredRecipes" :key="r.id" class="recipe-card">
            <div class="recipe-head">
              <div>
                <b>{{ presetText(r)?.name || r.name }}</b>
                <span class="badge stage">{{ enumLabel('ecStage', r.stage) }}</span>
                <span class="badge" :class="r.mode === 'soil' ? 'soil' : 'hydro'">{{ r.mode === 'soil' ? $t('fmx.tag.soil') : $t('fmx.tag.hydro') }}</span>
                <span class="badge" :class="r.status === 'approved' ? 'approved' : 'draft'">{{ r.status === 'approved' ? $t('fmx.tag.approved') : $t('fmx.tag.draft') }}</span>
                <span v-if="isPreset(r)" class="badge preset">{{ $t('fmx.tag.preset') }}</span>
              </div>
              <span class="hint">v{{ r.version }}</span>
            </div>

            <div v-if="r.mode === 'soil'" class="recipe-total strong">
              <span>{{ $t('fmx.card.per_mu') }} <b>{{ fmt(r.profile.per_mu_kg, 2) }} kg</b></span>
              <span>{{ $t('fmx.card.mu_area', { n: r.area_mu, w: r.water_per_mu_m3 }) }}</span>
              <span>EC {{ fmt(r.profile.ec_est, 2) }}</span>
            </div>
            <div v-else class="recipe-total strong">
              <span>{{ $t('fmx.card.final_ec') }} {{ fmt(r.profile.ec_est, 2) }}</span>
              <span>{{ $t('fmx.card.total_input') }} {{ fmt(r.profile.total_g_l, 2) }} g/L</span>
            </div>

            <div class="recipe-total">
              <span>{{ $t('fmx.card.grade') }} <b>{{ r.profile.grade_text }}</b></span>
              <span>NH₄ {{ fmt(r.profile.n_forms.n_nh4, 0) }} / Cl {{ fmt(r.profile.cl, 0) }}</span>
              <span v-if="r.dilution > 1">{{ $t('fmx.card.dilution', { n: r.dilution }) }}</span>
            </div>
            <div v-if="r.description" class="preset-desc">{{ firstLine(presetText(r)?.desc || r.description) }}</div>
            <el-button v-if="r.description" link type="primary" size="small" class="preset-more" @click="openRecipeDetail(r)">{{ $t('fmx.card.more_detail') }}</el-button>
            <div class="nutrient-line macro-line">
              <span v-for="k in macro" :key="k">{{ nutrientLabel(k) }} <b>{{ fmt(r.profile.actual[k], 1) }}</b></span>
            </div>
            <div class="nutrient-line micro-line">
              <span v-for="k in micro" :key="k">{{ nutrientLabel(k) }} <b>{{ fmt(r.profile.actual[k], 2) }}</b></span>
            </div>
            <div v-if="r.profile.warnings?.length" class="recipe-warn">
              {{ r.profile.warnings.slice(0, 2).map(warnText).join('; ') }}
              <span v-if="r.profile.warnings.length > 2">{{ $t('fmx.card.more_warnings', { n: r.profile.warnings.length }) }}</span>
            </div>
            <div class="recipe-actions">
              <el-button size="small" type="primary" plain @click="openCard(r)">{{ $t('fmx.card.op_card') }}</el-button>
              <el-button v-if="isPreset(r)" size="small" type="success" plain @click="loadPresetFromRecipe(r)">{{ $t('fmx.card.load_editor') }}</el-button>
              <template v-if="canEdit">
                <el-button v-if="!isPreset(r)" size="small" @click="openEditRecipe(r)">{{ $t('fmx.card.edit') }}</el-button>
                <el-button size="small" @click="duplicateRecipe(r)">{{ $t('fmx.card.copy') }}</el-button>
                <el-button size="small" v-if="r.status !== 'approved'" type="success" plain @click="approveRecipe(r)">{{ $t('fmx.card.publish') }}</el-button>
                <el-button size="small" v-else @click="unapproveRecipe(r)">{{ $t('fmx.card.unpublish') }}</el-button>
                <el-button size="small" @click="openHistory(r)">{{ $t('fmx.card.history') }}</el-button>

                <el-button v-if="!isPreset(r)" size="small" type="danger" plain @click="deleteRecipe(r)">{{ $t('fmx.card.delete_short') }}</el-button>
              </template>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane :label="$t('fmx.tab.materials', { n: materials.length })" name="materials">
        <div class="toolbar">
          <el-input v-model="materialSearch" :placeholder="$t('fmx.search.material')" clearable style="max-width: 280px" />
          <el-switch v-model="showBasal" :active-text="$t('fmx.mat.show_basal')" />
          <el-button v-if="canEdit" type="primary" plain @click="openNewMaterial">{{ $t('fmx.mat.custom') }}</el-button>
          <span class="hint">{{ $t('fmx.count.materials', { shown: filteredMaterials.length, builtin: materials.filter(m => m.builtin).length }) }}</span>
        </div>
        <div class="cat-chips">
          <button v-for="c in materialCats" :key="c.key" class="cat-chip" :class="{ on: materialCat === c.key }" @click="materialCat = c.key">
            {{ c.label }} ({{ c.count }})
          </button>
        </div>
        <div class="card">
          <div v-if="isMobile" class="m-card-list">
            <MobileCard v-for="row in filteredMaterials" :key="row.id" :title="matName(row)" :subtitle="matFormula(row)">
              <template #badges>
                <span class="tag">{{ matCategory(row) }}</span>
                <span v-if="row.builtin" class="badge ok">{{ $t('fmx.tag.builtin') }}</span>
              </template>
              <dl>
                <div>
                  <dt>N / P₂O₅ / K₂O</dt>
                  <dd>{{ fmt(row.n, 1) }} / {{ fmt(row.p, 1) }} / {{ fmt(row.k, 1) }}</dd>
                </div>
                <div>
                  <dt>CaO / MgO / S</dt>
                  <dd>{{ fmt(row.ca, 1) }} / {{ fmt(row.mg, 1) }} / {{ fmt(row.s, 1) }}</dd>
                </div>
                <div>
                  <dt>{{ $t('fmx.mat.n_forms') }}</dt>
                  <dd>{{ fmt(row.n_no3, 1) }} / {{ fmt(row.n_nh4, 1) }} / {{ fmt(row.n_amide, 1) }}</dd>
                </div>
                <div>
                  <dt>Cl / Na</dt>
                  <dd>{{ fmt(row.cl, 1) }} / {{ fmt(row.na, 1) }}</dd>
                </div>
                <div class="m-card__wide">
                  <dt>{{ $t('fmx.mat.micro_pct') }}</dt>
                  <dd>{{ microText(row) || '—' }}</dd>
                </div>
                <div>
                  <dt>{{ $t('fmx.mat.solubility') }}</dt>
                  <dd>{{ enumLabel('solubility', row.solubility) || '—' }}</dd>
                </div>
                <div>
                  <dt>{{ $t('fmx.mat.applicable') }}</dt>
                  <dd>{{ tagsText(row) || '—' }}</dd>
                </div>
              </dl>
              <template #actions>
                <el-button @click="openMaterialProfile(row)">{{ $t('fmx.mat.profile_title') }}</el-button>
                <el-button v-if="canEdit" @click="openEditMaterial(row)">{{ $t('fmx.card.edit') }}</el-button>
                <el-button v-if="canEdit && !row.builtin" type="danger" plain @click="deleteMaterial(row)">{{ $t('fmx.card.delete_short') }}</el-button>
              </template>
            </MobileCard>
            <div v-if="!filteredMaterials.length" class="empty">{{ $t('fmx.profile.empty') }}</div>
          </div>
          <div v-else class="table-wrap">
            <el-table :data="filteredMaterials" size="small" max-height="580">
              <el-table-column :label="$t('fmx.mat.name')" min-width="170" fixed>
                <template #default="{ row }">
                  <span class="mat-link" :title="$t('fmx.mat.profile_title')" @click="openMaterialProfile(row)">{{ matName(row) }}</span>
                  <el-tag v-if="row.builtin" size="small" type="info">{{ $t('fmx.tag.builtin') }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column :label="$t('fmx.mat.formula')" min-width="155">
                <template #default="{ row }">{{ matFormula(row) }}</template>
              </el-table-column>
              <el-table-column :label="$t('fmx.mat.category')" width="125">
                <template #default="{ row }">{{ matCategory(row) }}</template>
              </el-table-column>
              <el-table-column :label="$t('fmx.mat.applicable')" width="110">
                <template #default="{ row }"><span class="tags-text">{{ tagsText(row) }}</span></template>
              </el-table-column>
              <el-table-column label="N/P₂O₅/K₂O" width="130">
                <template #default="{ row }">{{ fmt(row.n, 1) }} / {{ fmt(row.p, 1) }} / {{ fmt(row.k, 1) }}</template>
              </el-table-column>
              <el-table-column label="CaO/MgO/S" width="130">
                <template #default="{ row }">{{ fmt(row.ca, 1) }} / {{ fmt(row.mg, 1) }} / {{ fmt(row.s, 1) }}</template>
              </el-table-column>
              <el-table-column :label="$t('fmx.mat.n_forms')" width="155">
                <template #default="{ row }">{{ fmt(row.n_no3, 1) }} / {{ fmt(row.n_nh4, 1) }} / {{ fmt(row.n_amide, 1) }}</template>
              </el-table-column>
              <el-table-column :label="$t('fmx.mat.micro_pct')" min-width="190">
                <template #default="{ row }">{{ microText(row) }}</template>
              </el-table-column>
              <el-table-column label="Cl/Na" width="90">
                <template #default="{ row }">{{ fmt(row.cl, 1) }} / {{ fmt(row.na, 1) }}</template>
              </el-table-column>
              <el-table-column :label="$t('fmx.mat.solubility')" width="75">
                <template #default="{ row }">{{ enumLabel('solubility', row.solubility) }}</template>
              </el-table-column>
              <el-table-column v-if="canEdit" :label="$t('fmx.mat.action')" width="120" fixed="right">
                <template #default="{ row }">
                  <el-button size="small" @click="openEditMaterial(row)">{{ $t('fmx.card.edit') }}</el-button>
                  <el-button v-if="!row.builtin" size="small" type="danger" plain @click="deleteMaterial(row)">{{ $t('fmx.card.delete_short') }}</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>
    </template>

    <!-- 配方编辑（页面内切换，2026-11-30） -->
    <div v-else class="card recipe-page">
      <div class="rp-topbar">
        <el-button @click="recipePage = false">{{ $t('fmx.edit.back') }}</el-button>
        <b>{{ recipeForm.id ? $t('fmx.edit.title') : $t('fmx.new.title') }}</b>
        <span class="hint-text">{{ $t('fmx.edit.tip') }}</span>
      </div>
      <div v-if="recipeForm.mode === 'hydroponic'" class="hydro-banner" v-html="$t('fmx.hydro_banner')"></div>

      <div class="form-grid">
        <div class="field"><label>{{ $t('fmx.form.name') }}</label><el-input v-model="recipeForm.name" :placeholder="$t('fmx.form.name_ph')" /></div>
        <div class="field"><label>{{ $t('fmx.form.stage') }}</label>
          <el-select v-model="recipeForm.stage" style="width:100%" @change="onStageChange">
            <el-option v-for="s in stages" :key="s" :value="s" :label="s" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fmx.form.mode') }}</label>
          <el-select v-model="recipeForm.mode" style="width:100%" @change="onModeChange">
            <el-option value="soil" :label="$t('fmx.form.mode_soil')" />
            <el-option value="hydroponic" :label="$t('fmx.tag.hydro')" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fmx.form.apply') }}</label>
          <el-select v-model="recipeForm.apply_method" style="width:100%">
            <el-option v-for="m in applyMethods" :key="m" :value="m" :label="enumLabel('fertApply', m)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fmx.form.water_l') }}</label><el-input-number v-model="recipeForm.water_l" :min="1" :step="100" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('fmx.form.dilution') }}</label><el-input-number v-model="recipeForm.dilution" :min="1" :step="1" controls-position="right" style="width:100%" /></div>
        <template v-if="recipeForm.mode === 'soil'">
          <div class="field"><label>{{ $t('fmx.form.area') }}</label><el-input-number v-model="recipeForm.area_mu" :min="0" :step="0.1" controls-position="right" style="width:100%" /></div>
          <div class="field"><label>{{ $t('fmx.form.water_per_mu') }}</label><el-input-number v-model="recipeForm.water_per_mu_m3" :min="0" :step="0.5" controls-position="right" style="width:100%" /></div>
          <div class="field"><label>{{ $t('fmx.form.plants') }}</label><el-input-number v-model="recipeForm.plants_per_mu" :min="0" :step="100" controls-position="right" style="width:100%" /></div>
          <div class="field"><label>{{ $t('fmx.form.freq_days') }}</label><el-input-number v-model="recipeForm.frequency_days" :min="0" :step="1" controls-position="right" style="width:100%" /></div>
        </template>
        <div class="field"><label>{{ $t('fmx.form.tolerance') }}</label><el-input-number v-model="recipeForm.tolerance_pct" :min="5" :max="60" :step="5" controls-position="right" style="width:100%" /></div>
        <div class="field full"><label>{{ $t('fmx.form.note') }}</label><el-input v-model="recipeForm.note" :placeholder="$t('fmx.form.note_ph')" /></div>
      </div>

      <div class="soil-summary" :class="{ over: preview.over_soil_limit }">
        <template v-if="recipeForm.mode === 'soil'">
          <div><span>{{ $t('fmx.summary.per_mu') }}</span><b>{{ fmt(preview.per_mu_kg, 2) }} kg</b><small>{{ $t('fmx.card.mu_area', { n: recipeForm.area_mu, w: recipeForm.water_per_mu_m3 }) }}</small></div>
          <div><span>{{ $t('fmx.summary.tank') }}</span><b>{{ fmt(preview.total_kg_tank, 2) }} kg</b><small>{{ fmt(recipeForm.water_l, 0) }} L</small></div>
          <div v-if="preview.g_per_plant > 0"><span>{{ $t('fmx.summary.per_plant') }}</span><b>{{ fmt(preview.g_per_plant, 2) }} g</b><small>{{ $t('fmx.summary.per_plant_small', { n: recipeForm.plants_per_mu }) }}</small></div>
          <div><span>{{ $t('fmx.summary.ec_est') }}</span><b>{{ fmt(preview.ec_est, 2) }}</b><small>{{ $t('fmx.summary.soluble', { v: fmt(preview.soluble_salt_g_l, 2) }) }}</small></div>
        </template>
        <template v-else>
          <div><span>{{ $t('fmx.summary.final_ec') }}</span><b>{{ fmt(preview.ec_est, 2) }}</b></div>
          <div><span>{{ $t('fmx.summary.tank') }}</span><b>{{ fmt(preview.total_kg_tank, 2) }} kg</b><small>{{ fmt(recipeForm.water_l, 0) }} L</small></div>
          <div><span>{{ $t('fmx.card.total_input') }}</span><b>{{ fmt(preview.total_g_l, 2) }} g/L</b></div>
        </template>
      </div>

      <div class="target-card">
        <div class="target-head">
          <b>{{ $t('fmx.target.head') }}</b>
          <span class="hint">{{ $t('fmx.target.hint') }}</span>
          <el-button size="small" @click="applyStageTargets">{{ $t('fmx.target.use_stage') }}</el-button>
          <el-button size="small" @click="showMicroTargets = !showMicroTargets">{{ showMicroTargets ? $t('fmx.target.micro_collapse') : $t('fmx.target.micro_expand') }}</el-button>
        </div>
        <div class="target-grid">
          <div v-for="k in macroTargets" :key="k" class="target-item">
            <label>{{ nutrientLabel(k) }}</label>
            <el-input-number v-model="recipeForm.targets[k]" :min="0" :max="targetMax[k] || 1000" :step="0.1" :precision="3" :controls="false" style="width:100%" />
            <small v-if="preview.ranges?.[k]">{{ $t('fmx.target.range', { min: fmt(preview.ranges[k].min, 1), max: fmt(preview.ranges[k].max, 1) }) }}</small>
          </div>
          <template v-if="showMicroTargets">
            <div v-for="k in microTargets" :key="'m-' + k" class="target-item micro-target">
              <label>{{ nutrientLabel(k) }}</label>
              <el-input-number v-model="recipeForm.targets[k]" :min="0" :max="targetMax[k] || 10" :step="0.01" :precision="3" :controls="false" style="width:100%" />
              <small v-if="preview.ranges?.[k]">{{ $t('fmx.target.range', { min: fmt(preview.ranges[k].min, 2), max: fmt(preview.ranges[k].max, 2) }) }}</small>
            </div>
          </template>
        </div>
        <div class="s-note">{{ $t('fmx.target.s_note', { v: fmt(preview.actual?.s, 1) }) }}</div>
      </div>

      <div class="context-card">
        <div class="section-head">
          <b>{{ $t('fmx.context.head') }}</b>
          <el-button size="small" @click="showContext = !showContext">{{ showContext ? $t('fmx.context.collapse') : $t('fmx.context.expand') }}</el-button>
        </div>
        <div v-if="showContext" class="target-grid">
          <div v-for="f in contextFields" :key="f.key" class="target-item">
            <label>{{ f.label }}</label>
            <el-input-number v-model="recipeForm.context[f.key]" :min="0" :step="f.step" :precision="f.precision" :controls="false" style="width:100%" />
          </div>
        </div>
        <div class="hint" style="margin-top:6px">{{ $t('fmx.context.hint') }}</div>
      </div>

      <div class="editor-section">
        <div class="section-head">
          <b>{{ $t('fmx.editor.head') }}</b>
          <span class="hint">{{ $t('fmx.editor.hint') }}</span>
        </div>
        <div class="add-row">
          <el-select v-model="newItem.material_id" filterable :placeholder="$t('fmx.editor.select_ph')" style="flex:1; min-width:260px">
            <el-option v-for="m in selectableMaterials" :key="m.id" :value="m.id"
                       :label="$t('fmx.editor.material_opt', { name: matName(m), n: fmt(m.n, 1), p: fmt(m.p, 1), k: fmt(m.k, 1) })" />
          </el-select>
          <el-input-number v-model="newItem.amount" :min="0" :step="1" :precision="2" :controls="false" placeholder="mg/L" style="width:140px" />
          <el-button type="primary" @click="addItem">{{ $t('fmx.editor.add') }}</el-button>
          <el-button v-if="canEdit" @click="applySolver">{{ $t('fmx.editor.solve') }}</el-button>
          <el-switch v-model="showBasal" :active-text="$t('fmx.mat.show_basal')" />
        </div>
        <div v-if="isMobile" class="m-card-list">
          <MobileCard v-for="(row, idx) in recipeItems" :key="idx" :title="matNameBy(row.material_name)"
                      :subtitle="'A/B: ' + tankOf(row)">
            <template #badges>
              <span class="badge" :class="tankOf(row) === 'A' ? 'ok' : 'warn'">{{ $t('fmx.tag.tank', { t: tankOf(row) }) }}</span>
              <span v-if="isBasal(row)" class="badge warn">{{ $t('fmx.tag.basal') }}</span>
            </template>
            <dl>
              <div class="m-card__wide">
                <dt>{{ $t('fmx.editor.amount') }}</dt>
                <dd><el-input-number v-model="row.amount" :min="0" :step="1" :precision="2" :controls="false" style="width:130px" /></dd>
              </div>
              <div><dt>N</dt><dd>{{ fmt(contrib(row, 'n'), 1) }}</dd></div>
              <div><dt>P₂O₅</dt><dd>{{ fmt(contrib(row, 'p'), 1) }}</dd></div>
              <div><dt>K₂O</dt><dd>{{ fmt(contrib(row, 'k'), 1) }}</dd></div>
              <div><dt>CaO</dt><dd>{{ fmt(contrib(row, 'ca'), 1) }}</dd></div>
              <div><dt>MgO</dt><dd>{{ fmt(contrib(row, 'mg'), 1) }}</dd></div>
              <div><dt>S</dt><dd>{{ fmt(contrib(row, 's'), 1) }}</dd></div>
            </dl>
            <template #actions>
              <el-button type="danger" plain @click="removeItem(idx)">{{ $t('fmx.card.delete_short') }}</el-button>
            </template>
          </MobileCard>
          <div v-if="!recipeItems.length" class="empty">{{ $t('fmx.editor.empty') }}</div>
        </div>
        <div v-else class="table-wrap">
          <el-table :data="recipeItems" size="small" max-height="280">
            <el-table-column :label="$t('fmx.mat.name')" min-width="170">
              <template #default="{ row }">
                <span>
                  {{ matNameBy(row.material_name) }}
                  <el-tag size="small" :type="tankOf(row) === 'A' ? 'success' : 'warning'">{{ $t('fmx.tag.tank', { t: tankOf(row) }) }}</el-tag>
                  <el-tag v-if="isBasal(row)" size="small" type="danger">{{ $t('fmx.tag.basal') }}</el-tag>
                </span>
              </template>
            </el-table-column>
            <el-table-column :label="$t('fmx.editor.amount')" width="110">
              <template #default="{ row }"><el-input-number v-model="row.amount" :min="0" :step="1" :precision="2" :controls="false" size="small" style="width:95px" /></template>
            </el-table-column>
            <el-table-column label="N" width="65"><template #default="{ row }">{{ fmt(contrib(row, 'n'), 1) }}</template></el-table-column>
            <el-table-column label="P₂O₅" width="70"><template #default="{ row }">{{ fmt(contrib(row, 'p'), 1) }}</template></el-table-column>
            <el-table-column label="K₂O" width="70"><template #default="{ row }">{{ fmt(contrib(row, 'k'), 1) }}</template></el-table-column>
            <el-table-column label="CaO" width="65"><template #default="{ row }">{{ fmt(contrib(row, 'ca'), 1) }}</template></el-table-column>
            <el-table-column label="MgO" width="65"><template #default="{ row }">{{ fmt(contrib(row, 'mg'), 1) }}</template></el-table-column>
            <el-table-column label="S" width="60"><template #default="{ row }">{{ fmt(contrib(row, 's'), 1) }}</template></el-table-column>
            <el-table-column :label="$t('fmx.mat.action')" width="70">
              <template #default="{ $index }"><el-button size="small" type="danger" plain @click="removeItem($index)">{{ $t('fmx.card.delete_short') }}</el-button></template>
            </el-table-column>
            <template #empty><div class="empty">{{ $t('fmx.editor.empty') }}</div></template>
          </el-table>
        </div>
      </div>

      <div class="result-card">
        <div class="section-head">
          <b>{{ $t('fmx.result.head') }}</b>
          <span class="hint">{{ $t('fmx.result.grade', { v: preview.grade_text }) }} · {{ $t('fmx.result.total', { v: fmt(preview.total_g_l, 2) }) }} · {{ $t('fmx.result.soluble', { v: fmt(preview.soluble_salt_g_l, 2) }) }}<span v-if="(preview.dilution || 1) > 1"> · {{ $t('fmx.result.stock', { v: fmt(preview.stock_g_l, 2) }) }}</span></span>
        </div>
        <div class="nutrient-grid">
          <div v-for="k in macroTargets" :key="k" class="nutrient-cell" :class="ratioClass(k)">
            <span>{{ nutrientLabel(k) }}</span>
            <b>{{ fmt(preview.actual?.[k], 2) }}</b>
            <small v-if="preview.ranges?.[k]">{{ $t('fmx.result.target_range', { min: fmt(preview.ranges[k].min, 1), max: fmt(preview.ranges[k].max, 1) }) }}</small>
          </div>
          <div class="nutrient-cell">
            <span>{{ $t('fmx.result.s_only') }}</span>
            <b>{{ fmt(preview.actual?.s, 2) }}</b>
            <small>{{ $t('fmx.result.from_mats') }}</small>
          </div>
        </div>
        <div class="nutrient-grid micro-grid">
          <div v-for="k in micro" :key="k" class="nutrient-cell small" :class="ratioClass(k)">
            <span>{{ nutrientLabel(k) }}</span>
            <b>{{ fmt(preview.actual?.[k], 3) }}</b>
            <small v-if="preview.ranges?.[k]">{{ $t('fmx.result.target_range', { min: fmt(preview.ranges[k].min, 2), max: fmt(preview.ranges[k].max, 2) }) }}</small>
          </div>
        </div>

        <div class="analysis-line">
          <span>NO₃-N <b>{{ fmt(preview.n_forms?.n_no3, 1) }}</b></span>
          <span>NH₄-N <b>{{ fmt(preview.n_forms?.n_nh4, 1) }}</b></span>
          <span>{{ $t('fmx.result.amide_n') }} <b>{{ fmt(preview.n_forms?.n_amide, 1) }}</b></span>
          <span>Cl <b>{{ fmt(preview.cl, 0) }}</b> mg/L</span>
          <span>Na <b>{{ fmt(preview.na, 0) }}</b> mg/L</span>
          <span>K/Ca <b>{{ fmt(safety.kCa, 2) }}</b></span>
          <span>Mg/Ca <b>{{ fmt(safety.mgCa, 2) }}</b></span>
          <span>{{ $t('fmx.result.nh4_pct') }} <b>{{ fmt(safety.nh4Pct, 1) }}%</b></span>
        </div>

        <div class="tank-grid">
          <div class="tank-card">
            <b>{{ $t('fmx.result.tank_a') }}</b>
            <div v-if="preview.tanks?.a?.items?.length">
              <div v-for="(it, i) in preview.tanks.a.items" :key="'a' + i">{{ matNameBy(it.material_name) }} <b>{{ fmt(it.grams_tank, 1) }} g</b></div>
            </div>
            <div v-else class="hint">{{ $t('fmx.result.none') }}</div>
            <div class="tank-total">{{ $t('fmx.result.tank_total', { v: fmt(preview.tanks?.a?.total_g, 1) }) }}</div>
          </div>
          <div class="tank-card b">
            <b>{{ $t('fmx.result.tank_b') }}</b>
            <div v-if="preview.tanks?.b?.items?.length">
              <div v-for="(it, i) in preview.tanks.b.items" :key="'b' + i">{{ matNameBy(it.material_name) }} <b>{{ fmt(it.grams_tank, 1) }} g</b></div>
            </div>
            <div v-else class="hint">{{ $t('fmx.result.none') }}</div>
            <div class="tank-total">{{ $t('fmx.result.tank_total', { v: fmt(preview.tanks?.b?.total_g, 1) }) }}</div>
          </div>
        </div>

        <div class="dry-line">
          {{ $t('fmx.result.dry_head') }}<b>{{ preview.grade_text }}</b>
          <span>{{ $t('fmx.result.dry_tail') }}</span>
        </div>
        <div v-if="previewError" class="recipe-warn">{{ previewError }}</div>
        <div v-if="preview.warnings?.length" class="warning-list">
          <div v-for="(w, i) in preview.warnings" :key="i" class="recipe-warn">{{ warnText(w) }}</div>
        </div>
      </div>

      <div class="rp-footer">
        <el-button @click="recipePage = false">{{ $t('fmx.common.cancel') }}</el-button>
        <el-button v-if="canEdit" @click="applySolver">{{ $t('fmx.editor.solve') }}</el-button>
        <el-button v-if="canEdit" type="primary" :loading="saving" @click="saveRecipe">{{ $t('fmx.footer.save') }}</el-button>
      </div>
    </div>

    <!-- 原料编辑 -->
    <el-dialog v-model="materialDialog" class="material-dialog" :title="materialForm.id ? $t('fmx.matdlg.title_edit') : $t('fmx.matdlg.title_new')" width="min(820px, 96vw)">
      <div class="form-grid">
        <div class="field"><label>{{ $t('fmx.matdlg.name') }}</label><el-input v-model="materialForm.name" :disabled="!!materialForm.builtin" :placeholder="$t('fmx.matdlg.name_ph')" /></div>
        <div class="field"><label>{{ $t('fmx.matdlg.formula') }}</label><el-input v-model="materialForm.formula" :placeholder="$t('fmx.matdlg.formula_ph')" /></div>
        <div class="field"><label>{{ $t('fmx.mat.category') }}</label><el-input v-model="materialForm.category" :placeholder="$t('fmx.matdlg.category_ph')" /></div>
        <div class="field"><label>{{ $t('fmx.matdlg.state') }}</label>
          <el-select v-model="materialForm.state" style="width:100%">
            <el-option :label="$t('fmx.matdlg.solid')" value="固体" /><el-option :label="$t('fmx.matdlg.liquid')" value="液体" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fmx.matdlg.use_method') }}</label>
          <el-select v-model="materialForm.use_tags" multiple style="width:100%">
            <el-option v-for="t in useTagOptions" :key="t.value" :value="t.value" :label="t.label" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fmx.mat.solubility') }}</label>
          <el-select v-model="materialForm.solubility" style="width:100%">
            <el-option :label="$t('fmx.matdlg.high')" value="高" /><el-option :label="$t('fmx.matdlg.mid')" value="中" /><el-option :label="$t('fmx.matdlg.low')" value="低" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fmx.matdlg.purity') }}</label><el-input-number v-model="materialForm.purity" :min="0" :max="100" :step="1" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('fmx.matdlg.source') }}</label><el-input v-model="materialForm.source" :placeholder="$t('fmx.matdlg.source_ph')" /></div>
      </div>
      <div class="hint-text" style="margin:10px 0">{{ $t('fmx.matdlg.nutrient_hint') }}</div>
      <div class="target-grid">
        <div v-for="k in nutrients" :key="k" class="target-item">
          <label>{{ nutrientLabel(k) }}（%）</label>
          <el-input-number v-model="materialForm[k]" :min="0" :max="100" :step="0.1" :precision="2" :controls="false" style="width:100%" />
        </div>
      </div>
      <div class="target-grid" style="margin-top:8px">
        <div class="target-item"><label>{{ $t('fmx.matdlg.no3_n') }}</label><el-input-number v-model="materialForm.n_no3" :min="0" :max="100" :step="0.1" :precision="2" :controls="false" style="width:100%" /></div>
        <div class="target-item"><label>{{ $t('fmx.matdlg.nh4_n') }}</label><el-input-number v-model="materialForm.n_nh4" :min="0" :max="100" :step="0.1" :precision="2" :controls="false" style="width:100%" /></div>
        <div class="target-item"><label>{{ $t('fmx.matdlg.amide_n') }}</label><el-input-number v-model="materialForm.n_amide" :min="0" :max="100" :step="0.1" :precision="2" :controls="false" style="width:100%" /></div>
        <div class="target-item"><label>Cl（%）</label><el-input-number v-model="materialForm.cl" :min="0" :max="100" :step="0.1" :precision="2" :controls="false" style="width:100%" /></div>
        <div class="target-item"><label>Na（%）</label><el-input-number v-model="materialForm.na" :min="0" :max="100" :step="0.1" :precision="2" :controls="false" style="width:100%" /></div>
      </div>
      <div class="field" style="margin-top:10px"><label>{{ $t('fmx.form.note') }}</label><el-input v-model="materialForm.note" /></div>
      <template #footer>
        <el-button @click="materialDialog = false">{{ $t('fmx.common.cancel') }}</el-button>
        <el-button type="primary" :loading="savingMaterial" @click="saveMaterial">{{ $t('fmx.matdlg.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 需求 2026-11-30：原「权威配方库」弹窗已删除——权威配方作为 preset_ 副本
         直接在配方库列表中展示（带权威配方徽标），
         「载入编辑器」能力合并进配方卡片的操作区 -->

    <!-- 配方详情：试验背景与适用场景 -->
    <el-dialog v-model="presetDetailDialog" :title="presetDetail?.name || $t('fmx.detail.title')" width="min(760px, 96vw)" top="6vh">
      <div v-if="presetDetail" class="preset-detail">
        <div class="preset-tags">
          <span class="badge" :class="presetDetail.preset_mode === 'soil' ? 'soil' : 'hydro'">{{ presetDetail.preset_mode === 'soil' ? $t('fmx.tag.soil') : $t('fmx.tag.hydro_pure') }}</span>
          <span v-if="presetDetail.family" class="badge preset">{{ presetDetail.family }}</span>
          <span v-if="presetDetail.crop" class="badge crop">{{ presetDetail.crop }}</span>
          <span class="badge stage">{{ presetDetail.stage }}</span>
          <span class="badge ec">EC≈{{ fmt(presetDetail.ec, 2) }}</span>
        </div>
        <div class="detail-source"><b>{{ $t('fmx.detail.source_label') }}</b>{{ presetDetail.source }}</div>
        <div class="detail-body">
          <p v-for="(line, i) in presetDetailLines" :key="i">{{ line }}</p>
        </div>
        <div class="detail-nutrients">
          <div class="nutrient-line macro-line">
            <span>N <b>{{ fmt(presetDetail.targets.n, 1) }}</b></span>
            <span>P₂O₅ <b>{{ fmt(presetDetail.targets.p, 1) }}</b></span>
            <span>K₂O <b>{{ fmt(presetDetail.targets.k, 1) }}</b></span>
            <span>CaO <b>{{ fmt(presetDetail.targets.ca, 1) }}</b></span>
            <span>MgO <b>{{ fmt(presetDetail.targets.mg, 1) }}</b></span>
            <span>S <b>{{ fmt(presetDetail.targets.s, 1) }}</b></span>
          </div>
          <div class="nutrient-line micro-line">
            <span>Fe <b>{{ fmt(presetDetail.targets.fe, 2) }}</b></span>
            <span>Mn <b>{{ fmt(presetDetail.targets.mn, 2) }}</b></span>
            <span>B <b>{{ fmt(presetDetail.targets.b, 2) }}</b></span>
            <span>Zn <b>{{ fmt(presetDetail.targets.zn, 2) }}</b></span>
            <span>Cu <b>{{ fmt(presetDetail.targets.cu, 2) }}</b></span>
            <span>Mo <b>{{ fmt(presetDetail.targets.mo, 3) }}</b></span>
          </div>
        </div>
        <div class="preset-amounts">
          <span v-for="it in presetDetail.items" :key="it.material_id">{{ matNameBy(it.material_name) }} <b>{{ fmt(it.amount, 2) }}</b></span>
        </div>
      </div>
      <template #footer>
        <el-button @click="presetDetailDialog = false">{{ $t('fmx.common.close') }}</el-button>

      </template>
    </el-dialog>

    <!-- 操作卡 -->
    <el-dialog v-model="cardDialog" :title="$t('fmx.opcard.title')" width="min(620px, 96vw)">
      <div v-if="cardRecipe" class="operation-card">
        <h3>{{ presetText(cardRecipe)?.name || cardRecipe.name }}</h3>
        <div class="op-meta">{{ enumLabel('ecStage', cardRecipe.stage) }} · {{ cardRecipe.mode === 'soil' ? $t('fmx.tag.soil') : $t('fmx.tag.hydro') }} · v{{ cardRecipe.version }} · {{ cardRecipe.status === 'approved' ? $t('fmx.tag.approved') : $t('fmx.tag.draft') }}</div>
        <div v-if="cardRecipe.mode === 'soil'" class="op-big">
          {{ $t('fmx.summary.per_mu') }} <b>{{ fmt(cardRecipe.profile.per_mu_kg, 2) }} kg</b>
          <small>{{ $t('fmx.opcard.big_soil_small', { n: cardRecipe.area_mu, w: cardRecipe.water_per_mu_m3, t: fmt(cardRecipe.profile.total_kg_tank, 2) }) }}</small>
        </div>
        <div v-else class="op-big">
          {{ $t('fmx.card.final_ec') }} <b>{{ fmt(cardRecipe.profile.ec_est, 2) }}</b>
          <small>{{ $t('fmx.opcard.big_hydro_small', { t: fmt(cardRecipe.profile.total_kg_tank, 2), l: fmt(cardRecipe.water_l, 0) }) }}</small>
        </div>
        <div v-if="cardRecipe.description" class="op-desc">
          <div class="op-desc-title">{{ $t('fmx.opcard.bg_title') }}</div>
          <p v-for="(line, i) in String(presetText(cardRecipe)?.desc || cardRecipe.description).split('\n').filter(Boolean)" :key="i">{{ line }}</p>
          <div v-if="cardRecipe.source || presetText(cardRecipe)" class="op-desc-src">{{ $t('fmx.opcard.source', { v: presetText(cardRecipe)?.source || cardRecipe.source }) }}</div>
        </div>
        <div class="op-grid">
          <div class="op-tank">
            <b>{{ $t('fmx.tag.tank', { t: 'A' }) }}</b>
            <div v-for="(it, i) in (cardRecipe.profile.tanks?.a?.items || [])" :key="'ca' + i">{{ matNameBy(it.material_name) }} <b>{{ fmt(it.grams_tank, 1) }} g</b></div>
            <div v-if="!(cardRecipe.profile.tanks?.a?.items || []).length" class="hint">{{ $t('fmx.result.none') }}</div>
            <div class="tank-total">{{ $t('fmx.result.tank_total', { v: fmt(cardRecipe.profile.tanks?.a?.total_g, 1) }) }}</div>
          </div>
          <div class="op-tank b">
            <b>{{ $t('fmx.tag.tank', { t: 'B' }) }}</b>
            <div v-for="(it, i) in (cardRecipe.profile.tanks?.b?.items || [])" :key="'cb' + i">{{ matNameBy(it.material_name) }} <b>{{ fmt(it.grams_tank, 1) }} g</b></div>
            <div v-if="!(cardRecipe.profile.tanks?.b?.items || []).length" class="hint">{{ $t('fmx.result.none') }}</div>
            <div class="tank-total">{{ $t('fmx.result.tank_total', { v: fmt(cardRecipe.profile.tanks?.b?.total_g, 1) }) }}</div>
          </div>
        </div>
        <div class="op-steps">
          <div>{{ $t('fmx.opcard.step1') }}</div>
          <div v-if="(cardRecipe.dilution || 1) > 1">{{ $t('fmx.opcard.step2_dilute', { d: fmt(cardRecipe.water_l / (cardRecipe.dilution || 1), 0), f: fmt(cardRecipe.water_l, 0) }) }}</div>
          <div v-else>{{ $t('fmx.opcard.step2_direct', { f: fmt(cardRecipe.water_l, 0) }) }}</div>
          <div>{{ $t('fmx.opcard.step3', { m: enumLabel('fertApply', cardRecipe.apply_method), freq: freqText }) }}</div>
          <div>{{ $t('fmx.opcard.step4') }}</div>
        </div>
        <div v-if="cardRecipe.profile.warnings?.length" class="op-warnings">
          <div v-for="(w, i) in cardRecipe.profile.warnings" :key="i">⚠️ {{ warnText(w) }}</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="cardDialog = false">{{ $t('fmx.common.close') }}</el-button>
        <el-button @click="exportRecipe(cardRecipe)">{{ $t('fmx.opcard.export_csv') }}</el-button>
        <el-button type="primary" @click="printCard">{{ $t('fmx.opcard.print') }}</el-button>
      </template>
    </el-dialog>

    <!-- 版本历史 -->
    <el-dialog v-model="historyDialog" :title="$t('fmx.history.title')" width="min(760px, 96vw)">
      <div v-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in historyRows" :key="row.version" :title="'v' + row.version"
                    :subtitle="row.updated_by">
          <template #badges>
            <span class="badge" :class="row.snapshot?.recipe?.status === 'approved' ? 'ok' : 'warn'">
              {{ row.snapshot?.recipe?.status === 'approved' ? $t('fmx.tag.approved') : $t('fmx.tag.draft') }}
            </span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('fmx.history.time') }}</dt>
              <dd>{{ row.created_at }}</dd>
            </div>
            <div>
              <dt>{{ $t('fmx.history.per_mu') }}</dt>
              <dd>{{ fmt(row.snapshot?.profile?.per_mu_kg, 2) }}</dd>
            </div>
          </dl>
        </MobileCard>
        <div v-if="!historyRows.length" class="empty">{{ $t('fmx.history.empty') }}</div>
      </div>
      <el-table v-else :data="historyRows" size="small">
        <el-table-column prop="version" :label="$t('fmx.history.version')" width="70" />
        <el-table-column prop="updated_by" :label="$t('fmx.history.by')" width="140" />
        <el-table-column prop="created_at" :label="$t('fmx.history.time')" min-width="170" />
        <el-table-column :label="$t('fmx.history.status')" width="90">
          <template #default="{ row }">{{ row.snapshot?.recipe?.status === 'approved' ? $t('fmx.tag.approved') : $t('fmx.tag.draft') }}</template>
        </el-table-column>
        <el-table-column :label="$t('fmx.history.per_mu')" width="95">
          <template #default="{ row }">{{ fmt(row.snapshot?.profile?.per_mu_kg, 2) }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 原料档案：CAS / 来历背景 / 适用场景 -->
    <el-dialog v-model="profileVisible" :title="profileMat ? $t('fmx.profile.title', { name: matName(profileMat) }) : ''" width="min(640px, 96vw)" top="5vh">
      <div v-if="profileMat">
        <div class="mp-tags">
          <span class="tag">{{ matCategory(profileMat) }}</span>
          <span v-if="profileMat.state" class="mp-chip">{{ enumLabel('matState', profileMat.state) }}</span>
          <span v-if="profileMat.solubility" class="mp-chip">{{ $t('fmx.profile.solubility_v', { v: enumLabel('solubility', profileMat.solubility) }) }}</span>
          <span v-if="profileMat.builtin" class="mp-chip">{{ $t('fmx.profile.builtin_ref') }}</span>
        </div>
        <div class="mp-section mp-id">
          <div class="mp-row"><span class="mp-k">{{ $t('fmx.mat.formula') }}</span><b>{{ matFormula(profileMat) || '—' }}</b></div>
          <div class="mp-row"><span class="mp-k">{{ $t('fmx.profile.cas') }}</span><b>{{ matCas(profileMat) || $t('fmx.profile.cas_custom') }}</b></div>
          <div class="mp-row"><span class="mp-k">{{ $t('fmx.matdlg.use_method') }}</span><span>{{ tagsText(profileMat) }}</span></div>
          <div class="mp-row"><span class="mp-k">{{ $t('fmx.profile.nutrient_pct') }}</span><span>
            {{ ['n','p','k','ca','mg','s','fe','mn','zn','cu','b','mo'].filter(k => +profileMat[k] > 0)
               .map(k => ({ n: 'N', p: 'P₂O₅', k: 'K₂O', ca: 'CaO', mg: 'MgO', s: 'S',
                            fe: 'Fe', mn: 'Mn', zn: 'Zn', cu: 'Cu', b: 'B', mo: 'Mo' }[k])
                        + ' ' + fmt(profileMat[k], 1)).join(' · ') || '—' }}
          </span></div>
        </div>
        <template v-if="profileMat.background || profileMat.scenes">
          <div class="mp-section">
            <div class="mp-h">{{ $t('fmx.profile.background') }}</div>
            <div class="mp-body">{{ matBackground(profileMat) }}</div>
          </div>
          <div class="mp-section">
            <div class="mp-h">{{ $t('fmx.profile.scenes') }}</div>
            <div class="mp-body">{{ matScenes(profileMat) }}</div>
          </div>
        </template>
        <div v-if="matNote(profileMat)" class="mp-note">📌 {{ matNote(profileMat) }}</div>
        <div v-if="matSource(profileMat)" class="mp-src">{{ matSource(profileMat) }}</div>
        <div v-if="!profileMat.background && !profileMat.scenes && !profileMat.note" class="hint-text" style="margin-top:8px">
          {{ $t('fmx.profile.empty_hint') }}
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useIsMobile } from '../utils/responsive'
import { csvRow } from '../utils/csv'
import MobileCard from '../components/MobileCard.vue'
import { i18n, enumLabel } from '../i18n'
import presetI18nZh from '../i18n/locales/zh/fmx-preset'
import presetI18nEn from '../i18n/locales/en/fmx-preset'
import materialI18nZh from '../i18n/locales/zh/material'
import materialI18nEn from '../i18n/locales/en/material'

// 原料库文案（73 种 background/scenes/name/formula/cas/note）体量大，按需注册进
// i18n 命名空间 material，避免打进首屏公共语言包；check:i18n 会按此注册读取键集合。
i18n.global.mergeLocaleMessage('zh', { material: materialI18nZh })
i18n.global.mergeLocaleMessage('en', { material: materialI18nEn })

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

const { t, locale } = useI18n()
const auth = useAuthStore()
const canEdit = computed(() => auth.isAdmin || auth.activeFarm?.role === 'owner')
const isMobile = useIsMobile()
const tab = ref('recipes')
const materials = ref([])
const recipes = ref([])
const stages = ref([])
const stageTargets = ref({})
const labels = ref({})
const nutrients = ref([])
const macro = ref([])
const micro = ref([])
const macroTargets = ref([])
const microTargets = ref([])
const targetMax = ref({})
const applyMethods = ref(['滴灌', '冲施', '叶面', '基施'])
const useTagOptions = computed(() => [
  { value: 'fertigation', label: t('fmx.tagopt.fertigation') },
  { value: 'basal', label: t('fmx.tagopt.basal') },
  { value: 'foliar', label: t('fmx.tagopt.foliar') },
  { value: 'drip', label: t('fmx.tagopt.drip') }
])
const recipeSearch = ref('')
const recipeMode = ref('all')
const loading = ref(true)
const materialSearch = ref('')
const showBasal = ref(false)
const materialCat = ref('all')
const showMicroTargets = ref(false)
const showContext = ref(false)

const recipePage = ref(false)
const recipeForm = ref({})
const recipeItems = ref([])
const newItem = ref({ material_id: '', amount: null })
const saving = ref(false)
const preview = ref(emptyPreview())
const previewError = ref('')
let previewTimer = null
let previewSeq = 0

const materialDialog = ref(false)
const materialForm = ref({})
const savingMaterial = ref(false)

const presetDetailDialog = ref(false)
const presetDetail = ref(null)
const presetDetailLines = computed(() =>
  String(presetDetail.value?.description || '').split('\n').map(s => s.trim()).filter(Boolean))
const firstLine = s => String(s || '').split('\n')[0]
const openRecipeDetail = r => {
  const pt = presetText(r)
  presetDetail.value = {
    name: pt?.name || r.name, source: pt?.source || r.source || r.note,
    description: pt?.desc || r.description,
    stage: enumLabel('ecStage', r.stage), family: presetFamily(r.family), crop: presetCrop(r.crop),
    preset_mode: r.mode === 'soil' ? 'soil' : 'hydroponic',
    ec: r.profile?.ec_est || 0,
    targets: r.profile?.actual || {},
    items: (r.items || r.profile?.items || []).map(it => ({
      material_id: it.material_id, material_name: it.material_name, amount: it.amount
    }))
  }
  presetDetailDialog.value = true
}

const cardDialog = ref(false)
const cardRecipe = ref(null)
// 操作卡步骤 3 的施用频次文案（依赖 cardRecipe 与语言）
const freqText = computed(() => cardRecipe.value?.frequency_days
  ? t('fmx.opcard.freq_days', { n: cardRecipe.value.frequency_days })
  : t('fmx.opcard.freq_as_needed'))
const historyDialog = ref(false)
const historyRows = ref([])

const FALLBACK_LABELS = {
  n: 'N 氮', p: 'P₂O₅ 磷', k: 'K₂O 钾', ca: 'CaO 钙', mg: 'MgO 镁', s: 'S 硫',
  fe: 'Fe 铁', mn: 'Mn 锰', zn: 'Zn 锌', cu: 'Cu 铜', b: 'B 硼', mo: 'Mo 钼'
}
const ALL_NUTRIENTS = ['n', 'p', 'k', 'ca', 'mg', 's', 'fe', 'mn', 'zn', 'cu', 'b', 'mo']
const ALL_MACRO = ['n', 'p', 'k', 'ca', 'mg', 's']
const ALL_MICRO = ['fe', 'mn', 'zn', 'cu', 'b', 'mo']
const contextFields = computed(() => [
  { key: 'water_ca', label: t('fmx.context.water_ca'), step: 5, precision: 1 },
  { key: 'water_mg', label: t('fmx.context.water_mg'), step: 2, precision: 2 },
  { key: 'water_hco3', label: t('fmx.context.water_hco3'), step: 10, precision: 0 },
  { key: 'water_ec', label: t('fmx.context.water_ec'), step: 0.1, precision: 2 },
  { key: 'soil_p', label: t('fmx.context.soil_p'), step: 1, precision: 1 },
  { key: 'soil_k', label: t('fmx.context.soil_k'), step: 1, precision: 1 },
  { key: 'soil_ec', label: t('fmx.context.soil_ec'), step: 0.1, precision: 2 }
])
labels.value = FALLBACK_LABELS
nutrients.value = ALL_NUTRIENTS
macro.value = ALL_MACRO
micro.value = ALL_MICRO
macroTargets.value = ALL_MACRO.filter(k => k !== 's')
microTargets.value = ALL_MICRO

function emptyPreview() {
  return {
    actual: {}, stock_actual: {}, targets: {}, targets_effective: {}, ranges: {}, ratio: {},
    n_forms: {}, dry_percent: {}, grade_text: '0-0-0', total_g_l: 0, total_g_tank: 0,
    total_kg_tank: 0, per_mu_kg: 0, g_per_plant: 0, ec_est: 0, soluble_salt_g_l: 0, stock_g_l: 0,
    tanks: { a: { items: [], total_g: 0 }, b: { items: [], total_g: 0 } },
    warnings: [], cl: 0, na: 0, over_soil_limit: false, water_l: 0
  }
}

const fmt = (v, d = 2) => (v == null || isNaN(+v) ? '—' : (+v).toFixed(d).replace(/\.0+$/, ''))
const materialById = id => materials.value.find(m => m.id === id)
const isPreset = r => String(r?.id || '').startsWith('preset_')
// 英文模式下的养分行标签：labels（后端/FALLBACK_LABELS）混合符号与中文，EN 下换成纯符号
const EN_NUTRIENT_LABELS = {
  n: 'N (nitrate+N)', p: 'P₂O₅', k: 'K₂O', ca: 'CaO', mg: 'MgO', s: 'S',
  fe: 'Fe', mn: 'Mn', zn: 'Zn', cu: 'Cu', b: 'B', mo: 'Mo'
}
const nutrientLabel = k => (locale.value === 'en'
  ? EN_NUTRIENT_LABELS[k] || labels.value[k] || k
  : labels.value[k] || k)
// 权威配方副本（preset_ 前缀 id）的 name/source/description 按当前语言显示；
// key 优先从 id 解析（后端格式 preset_<farm8>_<key>），解析失败按 zh 原名反查兜底
const presetKeys = Object.keys(presetI18nZh)
const presetText = r => {
  if (!isPreset(r)) return null
  const rest = String(r?.id || '').slice('preset_'.length)
  const byId = rest.includes('_') ? rest.split('_', 1)[1] : rest
  const key = presetKeys.includes(byId) ? byId
    : presetKeys.find(k => presetI18nZh[k].name === r?.name)
  return key ? (locale.value === 'en' ? presetI18nEn : presetI18nZh)[key] || null : null
}
const microText = m => micro.value.map(k => `${nutrientLabel(k)} ${fmt(m[k], 2)}`).join(' · ')
// 权威配方的体系/作物标签来自后端 PRESET_META（中文封闭集合），英文界面查表，
// 未命中回退原文（后端新增体系不会显示空白/裸 key）。
const PRESET_FAMILY_EN = {
  山崎系列: 'Yamazaki series',
  '园试/国内高校': 'Enshi / Chinese universities',
  国际经典: 'International classics',
  'UF/IFAS 分阶段': 'UF/IFAS staged plan',
  'Yara 温室手册': 'Yara greenhouse manual'
}
const PRESET_CROP_EN = {
  通用: 'Universal', 番茄: 'Tomato', 黄瓜: 'Cucumber', 甜椒: 'Sweet pepper', 茄子: 'Eggplant',
  甜瓜: 'Melon', 西瓜: 'Watermelon', '番茄/辣椒': 'Tomato / chilli'
}
const presetFamily = v => (locale.value === 'en' ? PRESET_FAMILY_EN[v] || v : v)
const presetCrop = v => (locale.value === 'en' ? PRESET_CROP_EN[v] || v : v)
// 配方告警由后端按当前配方动态拼出中文（含数值），英文界面按模板回填同一组数值；
// 模板未命中时保留原文，绝不丢信息。
const WARN_EN = [
  [/^还没填施用面积或每亩用水量/, () => 'Application area or water per mu is not filled in, so the per-mu rate cannot be judged.'],
  [/^按当前面积\/水量折合 ([\d.]+) kg\/亩\/次，超过土培建议上限 (\d+) kg\/亩/, m => `At the current area/water this works out to ${m[1]} kg/mu/application, above the soil guideline limit of ${m[2]} kg/mu — reduce the dose or add more water.`],
  [/^成品总投料约 ([\d.]+) g\/L/, m => `Total material input about ${m[1]} g/L — fairly salty; trial on a small area first to avoid root burn.`],
  [/^估算 EC 约 ([\d.]+) mS\/cm/, m => `Estimated EC about ${m[1]} mS/cm — high; dilute or cut the dose.`],
  [/^氯离子约 (\d+) mg\/L/, m => `Chloride about ${m[1]} mg/L — high; avoid chloride fertilizers during sensitive tomato stages.`],
  [/^钠离子约 (\d+) mg\/L/, m => `Sodium about ${m[1]} mg/L — high; watch for salinisation.`],
  [/^铵态氮占总氮 (\d+)%/, m => `Ammonium N is ${m[1]}% of total N — high; in cool weather and at seedling stage it antagonises Ca/Mg, so lower the ammonium share.`],
  [/^含酰胺态氮/, () => 'Contains amide N (urea/ammonium bicarbonate): apply 3–7 days ahead or count it at 0.6; do not mix with alkaline pesticides.'],
  [/^K₂O\/CaO 比约 ([\d.]+)/, m => `K₂O/CaO ratio about ${m[1]}, outside the usual tomato range of 1.0–1.7; watch K-Ca antagonism.`],
  [/^MgO\/CaO 比约 ([\d.]+)/, m => `MgO/CaO ratio about ${m[1]}, outside the usual tomato range of 0.2–0.6; watch the Mg-Ca balance.`],
  [/^钙与磷\/硫浓度较高/, () => 'Calcium and P/S concentrations are high and may precipitate: always split into A/B tanks, dissolve separately and mix after dilution.'],
  [/^配方含基施类原料/, () => 'The recipe contains basal-type materials (lime/gypsum/superphosphate/ordinary compound fertilizer etc.) and cannot go straight into drip lines; switch to soluble materials.'],
  [/^水源 HCO₃⁻ 约 (\d+) mg\/L/, m => `Source water HCO₃⁻ about ${m[1]} mg/L — hard; acidify or monitor pH to avoid Ca/Mg precipitation.`],
  [/^水源 EC 约 ([\d.]+) mS\/cm/, m => `Source water EC about ${m[1]} mS/cm — high; deduct the water's salt load when calculating fertilizer amounts.`],
  [/^土壤速效磷约 (\d+) mg\/kg/, m => `Soil available P about ${m[1]} mg/kg — high; the P target can come down to avoid fixing zinc and iron.`],
  [/^土壤速效钾约 (\d+) mg\/kg/, m => `Soil available K about ${m[1]} mg/kg — high; the K target can come down.`],
  [/^土壤 EC 约 ([\d.]+) mS\/cm/, m => `Soil EC about ${m[1]} mS/cm — high; confirm salinisation first, then decide the flush rate.`]
]
const warnText = w => {
  if (locale.value !== 'en') return w
  for (const [re, fn] of WARN_EN) {
    const m = String(w).match(re)
    if (m) return fn(m)
  }
  return w
}
// 原料库文案查表：中文模式下直接显示后端中文（后端是唯一事实源）；英文模式按
// 「中文原料名 → 词条」查 material 命名空间（后端 BUILTIN_MATERIALS 的 name 就是
// 稳定标识，用拼音 key 反而会随改名漂移）。逐字段回退：EN 词条缺某字段 → 后端原文，
// 整条未命中（新增/自建原料）→ 全中文原文，绝不显示裸 key 或空白。
const materialEntry = m => (locale.value === 'en' ? materialI18nEn.items[String(m?.name || '')] : null)
const matName = m => materialEntry(m)?.name || m?.name || ''
const matNameBy = name => matName({ name })
const matFormula = m => materialEntry(m)?.formula || m?.formula || ''
const matCas = m => materialEntry(m)?.cas || m?.cas || ''
const matBackground = m => materialEntry(m)?.background || m?.background || ''
const matScenes = m => materialEntry(m)?.scenes || m?.scenes || ''
const matNote = m => { const e = materialEntry(m); return (e ? e.note : m?.note) || '' }
// 「自定义」是后端给自建原料写的 source 占位值（用户可改），英文界面按显示层翻译。
const matSource = m => {
  const e = materialEntry(m)
  const v = (e ? e.source : m?.source) || ''
  return locale.value === 'en' && v === '自定义' ? 'Custom' : v
}
const matCategory = m => {
  const c = m?.category
  if (locale.value === 'en' && materialI18nEn.cat[c]) return materialI18nEn.cat[c]
  return enumLabel('matCat', c) || c || ''
}
const tagsText = m => String(m.use_tags || '').split(',').filter(Boolean)
  .map(x => useTagOptions.value.find(o => o.value === x)?.label || x).join(' / ')
const isFertigation = m => String(m.use_tags || '').includes('fertigation') || String(m.use_tags || '').includes('drip')
const isBasal = m => String(m.use_tags || '').includes('basal') && !isFertigation(m)
const filteredRecipes = computed(() => {
  const q = recipeSearch.value.trim().toLowerCase()
  return recipes.value.filter(r => {
    if (recipeMode.value !== 'all' && (r.mode || 'soil') !== recipeMode.value) return false
    return !q || (r.name + ' ' + r.stage + ' ' + r.mode).toLowerCase().includes(q)
  })
})
const recipeModeOptions = computed(() => [
  { key: 'all', label: t('fmx.mode.all'), count: recipes.value.length },
  { key: 'soil', label: t('fmx.mode.soil'), count: recipes.value.filter(r => (r.mode || 'soil') === 'soil').length },
  { key: 'hydroponic', label: t('fmx.mode.hydro'), count: recipes.value.filter(r => r.mode === 'hydroponic').length }
])
const filteredMaterials = computed(() => {
  const q = materialSearch.value.trim().toLowerCase()
  return materials.value.filter(m => {
    if (!showBasal.value && isBasal(m)) return false
    if (materialCat.value && materialCat.value !== 'all' && catKey(m) !== materialCat.value) return false
    return !q || [matName(m), m.name, m.formula, m.category, m.use_tags].some(v => String(v || '').toLowerCase().includes(q))
  })
})
const catKey = m => {
  const c = String(m.category || '其他')
  if (c.includes('有机')) return '有机'
  if (c.includes('复合肥') || c.includes('水溶肥')) return '复合/水溶'
  if (c.includes('微量元素')) return '微量元素'
  const seg = c.split('/')[0]
  if (seg.includes('磷')) return '磷肥'
  if (seg.includes('钾')) return '钾肥'
  if (seg.includes('氮')) return '氮肥'
  if (seg.includes('钙')) return '钙肥'
  if (seg.includes('镁')) return '镁肥'
  return '其他'
}
const MATERIAL_CATS = ['氮肥', '磷肥', '钾肥', '钙肥', '镁肥', '复合/水溶', '微量元素', '有机', '其他']
// 类目 key（与 catKey 返回值比较用，保留中文）→ i18n 后缀映射
const CAT_I18N = {
  '氮肥': 'nitrogen', '磷肥': 'phosphorus', '钾肥': 'potassium', '钙肥': 'calcium',
  '镁肥': 'magnesium', '复合/水溶': 'compound', '微量元素': 'micro', '有机': 'organic', '其他': 'other'
}
const materialCats = computed(() => {
  const list = materials.value.filter(m => showBasal.value || !isBasal(m))
  return [{ key: 'all', label: t('fmx.cat.all'), count: list.length }].concat(
    MATERIAL_CATS.map(k => ({ key: k, label: t('fmx.cat.' + CAT_I18N[k]), count: list.filter(m => catKey(m) === k).length }))
      .filter(c => c.count))
})
const selectableMaterials = computed(() => materials.value.filter(m => showBasal.value || isFertigation(m)))
const safety = computed(() => {
  const a = preview.value.actual || {}
  const waterCa = +(recipeForm.value.context?.water_ca || 0)
  const waterMg = +(recipeForm.value.context?.water_mg || 0)
  const ca = (+a.ca || 0) + waterCa
  const mg = (+a.mg || 0) + waterMg
  const n = +a.n || 0
  return {
    kCa: ca > 0 ? (+a.k || 0) / ca : 0,
    mgCa: ca > 0 ? mg / ca : 0,
    nh4Pct: n > 0 ? ((preview.value.n_forms?.n_nh4 || 0) / n * 100) : 0
  }
})

async function load() {
  loading.value = true
  try {
    const [m, r, s] = await Promise.all([
      client.get('/fertilizer_materials'),
      client.get('/fertilizer_recipes'),
      client.get('/fertilizer_stages')
    ])
    materials.value = m.data
    recipes.value = r.data
    stages.value = s.data.stages
    stageTargets.value = s.data.targets
    labels.value = s.data.labels || FALLBACK_LABELS
    nutrients.value = s.data.nutrients || ALL_NUTRIENTS
    macro.value = s.data.macro || ALL_MACRO
    micro.value = s.data.micro || ALL_MICRO
    macroTargets.value = macro.value.filter(k => k !== 's')
    microTargets.value = micro.value
    targetMax.value = s.data.target_max || {}
    applyMethods.value = s.data.apply_methods || applyMethods.value
  } finally {
    loading.value = false
  }
}

function emptyTargets(stage = '通用') {
  const base = stageTargets.value[stage] || stageTargets.value['通用'] || {}
  const out = {}
  nutrients.value.forEach(k => { out[k] = +base[k] || 0 })
  return out
}

function emptyContext() {
  return { water_ca: 0, water_mg: 0, water_hco3: 0, water_ec: 0, soil_p: 0, soil_k: 0, soil_ec: 0 }
}

function buildPayload() {
  return {
    name: recipeForm.value.name, stage: recipeForm.value.stage, mode: recipeForm.value.mode,
    apply_method: recipeForm.value.apply_method, water_l: +recipeForm.value.water_l || 1000,
    area_mu: +recipeForm.value.area_mu || 0, water_per_mu_m3: +recipeForm.value.water_per_mu_m3 || 0,
    dilution: +recipeForm.value.dilution || 1, plants_per_mu: +recipeForm.value.plants_per_mu || 0,
    frequency_days: +recipeForm.value.frequency_days || 0,
    tolerance_pct: +recipeForm.value.tolerance_pct || 15,
    targets: recipeForm.value.targets, context: recipeForm.value.context,
    note: recipeForm.value.note || '',
    items: recipeItems.value.map(it => ({ material_id: it.material_id, amount: +it.amount || 0 }))
  }
}

function schedulePreview() {
  if (!recipePage.value) return
  previewError.value = ''
  clearTimeout(previewTimer)
  previewTimer = setTimeout(async () => {
    const seq = ++previewSeq
    try {
      const r = await client.post('/fertilizer_preview', buildPayload())
      if (seq === previewSeq) preview.value = r.data.profile
    } catch (e) {
      if (seq === previewSeq) previewError.value = e.response?.data?.detail || t('fmx.msg.preview_failed')
    }
  }, 300)
}

function openNewRecipe(mode = 'soil') {
  const soil = mode === 'soil'
  recipeForm.value = {
    id: '', name: '', stage: '通用', mode, apply_method: soil ? '冲施' : '叶面',
    water_l: soil ? 6000 : 1000, area_mu: soil ? 1 : 0, water_per_mu_m3: soil ? 6 : 0,
    dilution: 1, plants_per_mu: soil ? 2200 : 0, frequency_days: soil ? 7 : 0,
    tolerance_pct: 15, note: '', targets: emptyTargets('通用'), context: emptyContext()
  }
  recipeItems.value = []
  newItem.value = { material_id: '', amount: null }
  preview.value = emptyPreview()
  showMicroTargets.value = false
  showContext.value = false
  recipePage.value = true
  schedulePreview()
}

async function openEditRecipe(r) {
  const full = (await client.get('/fertilizer_recipes/' + r.id)).data
  recipeForm.value = {
    id: full.id, name: full.name, stage: full.stage, mode: full.mode || 'soil',
    apply_method: full.apply_method || '滴灌', water_l: full.water_l,
    area_mu: full.area_mu || 0, water_per_mu_m3: full.water_per_mu_m3 || 0,
    dilution: full.dilution || 1, plants_per_mu: full.plants_per_mu || 0,
    frequency_days: full.frequency_days || 0, tolerance_pct: full.tolerance_pct || 15,
    note: full.note || '', targets: { ...emptyTargets(full.stage), ...(full.profile.targets || {}) },
    context: { ...emptyContext(), ...(full.context || {}) }
  }
  recipeItems.value = (full.profile.items || []).map(it => ({ ...it }))
  preview.value = full.profile
  newItem.value = { material_id: '', amount: null }
  recipePage.value = true
  schedulePreview()
}

function onStageChange(stage) {
  if (!recipeForm.value.id) recipeForm.value.targets = emptyTargets(stage)
}
function applyStageTargets() {
  recipeForm.value.targets = emptyTargets(recipeForm.value.stage)
  ElMessage.success(t('fmx.msg.stage_applied'))
}
function onModeChange(mode) {
  if (mode === 'hydroponic') {
    recipeForm.value.area_mu = 0
    recipeForm.value.water_per_mu_m3 = 0
    recipeForm.value.plants_per_mu = 0
    recipeForm.value.water_l = 1000
    recipeForm.value.apply_method = '叶面'
  } else {
    recipeForm.value.area_mu = recipeForm.value.area_mu || 1
    recipeForm.value.water_per_mu_m3 = recipeForm.value.water_per_mu_m3 || 6
    recipeForm.value.water_l = recipeForm.value.water_l || 6000
    recipeForm.value.plants_per_mu = recipeForm.value.plants_per_mu || 2200
    recipeForm.value.apply_method = '冲施'
  }
}

function addMaterialSnapshot(mat, amount) {
  recipeItems.value.push({
    material_id: mat.id, material_name: mat.name, category: mat.category || '',
    use_tags: mat.use_tags || 'fertigation', solubility: mat.solubility || '高', amount,
    n: mat.n, p: mat.p, k: mat.k, ca: mat.ca, mg: mat.mg, s: mat.s,
    fe: mat.fe, mn: mat.mn, zn: mat.zn, cu: mat.cu, b: mat.b, mo: mat.mo,
    n_no3: mat.n_no3, n_nh4: mat.n_nh4, n_amide: mat.n_amide, cl: mat.cl, na: mat.na
  })
}
async function addItem() {
  const mat = materialById(newItem.value.material_id)
  const amount = +newItem.value.amount
  if (!mat) { ElMessage.warning(t('fmx.msg.select_material')); return }
  if (!(amount > 0)) { ElMessage.warning(t('fmx.msg.amount_required')); return }
  if (isBasal(mat)) {
    if (!(await confirmAction(t('fmx.msg.basal_confirm'), t('fmx.msg.basal_title'), { type: 'warning' }))) return
  }
  const existing = recipeItems.value.find(it => it.material_id === mat.id)
  if (existing) existing.amount = +existing.amount + amount
  else addMaterialSnapshot(mat, amount)
  newItem.value = { material_id: '', amount: null }
}
function removeItem(i) { recipeItems.value.splice(i, 1) }
function contrib(row, k) { return (+row.amount || 0) * (+row[k] || 0) / 100 / (+recipeForm.value.dilution || 1) }
function tankOf(row) {
  const name = String(row.material_name || '')
  const cat = String(row.category || '')
  const isB = name.includes('磷') || name.includes('硫酸') || cat.includes('微量元素') ||
    name.includes('EDTA') || name.includes('EDDHA') || name.includes('DTPA') ||
    name.includes('硼') || name.includes('钼') || name.includes('磷酸')
  return isB ? 'B' : 'A'
}
function ratioClass(k) {
  const r = preview.value.ratio?.[k]
  if (r == null) return ''
  const tol = (ALL_MICRO.includes(k) ? 0.30 : (+recipeForm.value.tolerance_pct || 15) / 100)
  return r >= 1 - tol && r <= 1 + tol ? 'good' : 'bad'
}

async function applySolver(showMessage = true) {
  if (!canEdit.value) return
  try {
    const r = await client.post('/fertilizer_solve', buildPayload())
    recipeItems.value = (r.data.items || []).map(it => ({ ...it }))
    if (showMessage) {
      const residual = r.data.residual || {}
      const bad = Object.entries(residual).filter(([k, v]) => k !== 's' && Math.abs(+v) > 1)
      ElMessage.success(bad.length ? t('fmx.msg.solve_partial') : t('fmx.msg.solve_done'))
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('fmx.msg.solve_failed'))
  }
}

/* 需求 2026-11-30：权威配方库弹窗合并进配方库列表——权威配方卡片直接
   「载入编辑器」。数据来自配方库的 preset_ 副本行（前端不再请求
   /fertilizer_presets；播种源 FORMULA_PRESETS 仍由后端启动时维护）。 */
function loadPresetFromRecipe(r) {
  const soil = (r.mode || 'soil') === 'soil'
  // 需求 2026-12-01 M2：targets/items 统一安全解析——历史 preset 行可能存 JSON
  // 字符串或损坏值，裸 JSON.parse 会抛异常导致「载入编辑器」静默无反应
  const safeParse = v => {
    if (typeof v !== 'string') return v
    try { return JSON.parse(v) } catch { return null }
  }
  const tg = safeParse(r.targets) || {}
  const its = safeParse(r.items)
  openNewRecipe(soil ? 'soil' : 'hydroponic')
  recipeForm.value.name = r.name + t('fmx.msg.my_adjust_suffix')
  recipeForm.value.stage = r.stage
  recipeForm.value.water_l = r.water_l
  recipeForm.value.dilution = r.dilution || 1
  recipeForm.value.apply_method = r.apply_method || (soil ? '冲施' : '滴灌')
  recipeForm.value.area_mu = r.area_mu
  recipeForm.value.water_per_mu_m3 = r.water_per_mu_m3
  recipeForm.value.plants_per_mu = r.plants_per_mu
  recipeForm.value.frequency_days = r.frequency_days
  recipeForm.value.targets = { ...emptyTargets(r.stage), ...tg }
  recipeForm.value.note = r.note || ''
  showMicroTargets.value = true
  recipeItems.value = []
  ;(Array.isArray(its) ? its : []).forEach(it => {
    const mat = materialById(it.material_id)
    if (mat) addMaterialSnapshot(mat, it.amount)
  })
  schedulePreview()
  ElMessage.info(t('fmx.msg.preset_loaded'))
}

async function openSoilExample() {
  openNewRecipe('soil')
  recipeForm.value.name = t('fmx.msg.example_name')
  recipeForm.value.stage = '膨果期'
  recipeForm.value.targets = emptyTargets('膨果期')
  recipeForm.value.water_l = 6000
  recipeForm.value.area_mu = 1
  recipeForm.value.water_per_mu_m3 = 6
  recipeForm.value.plants_per_mu = 2200
  recipeForm.value.frequency_days = 7
  recipeForm.value.apply_method = '冲施'
  recipeForm.value.context = { ...emptyContext(), water_ca: 80, water_mg: 20, water_hco3: 200, water_ec: 0.8 }
  recipeForm.value.note = t('fmx.msg.example_note')
  await applySolver(false)
  schedulePreview()
  ElMessage.info(t('fmx.msg.example_loaded'))
}

async function saveRecipe() {
  if (!canEdit.value) return
  if (!recipeForm.value.name.trim()) { ElMessage.warning(t('fmx.msg.name_required')); return }
  if (!recipeItems.value.length) { ElMessage.warning(t('fmx.msg.items_required')); return }
  if (preview.value.over_soil_limit) {
    if (!(await confirmAction(
      t('fmx.msg.over_limit_msg', { v: fmt(preview.value.per_mu_kg, 2) }),
      t('fmx.msg.over_limit_title'),
      { type: 'warning', confirmButtonText: t('fmx.msg.over_limit_confirm'), cancelButtonText: t('fmx.msg.over_limit_cancel') }
    ))) return
  }
  if (saving.value) return
  saving.value = true
  try {
    const payload = buildPayload()
    if (recipeForm.value.id) await client.put('/fertilizer_recipes/' + recipeForm.value.id, payload)
    else await client.post('/fertilizer_recipes', payload)
    recipePage.value = false
    await load()
    ElMessage.success(t('fmx.msg.saved'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('fmx.msg.save_failed'))
  } finally { saving.value = false }
}

async function duplicateRecipe(r) {
  const full = (await client.get('/fertilizer_recipes/' + r.id)).data
  await client.post('/fertilizer_recipes', {
    name: full.name + t('fmx.msg.copy_suffix'), stage: full.stage, mode: full.mode, apply_method: full.apply_method,
    water_l: full.water_l, area_mu: full.area_mu, water_per_mu_m3: full.water_per_mu_m3,
    dilution: full.dilution, plants_per_mu: full.plants_per_mu, frequency_days: full.frequency_days,
    tolerance_pct: full.tolerance_pct, note: full.note, context: full.context,
    targets: full.profile.targets,
    items: (full.profile.items || []).map(it => ({ material_id: it.material_id, amount: it.amount }))
  })
  await load()
  ElMessage.success(t('fmx.msg.copied'))
}
async function approveRecipe(r) {
  await client.post('/fertilizer_recipes/' + r.id + '/approve')
  await load()
  ElMessage.success(t('fmx.msg.published'))
}
async function unapproveRecipe(r) {
  await client.post('/fertilizer_recipes/' + r.id + '/unapprove')
  await load()
  ElMessage.success(t('fmx.msg.unpublished'))
}
async function deleteRecipe(r) {
  if (isPreset(r)) { ElMessage.warning(t('fmx.msg.preset_no_delete')); return }
  if (!(await confirmAction(t('fmx.msg.delete_recipe_confirm', { name: r.name }), t('fmx.msg.delete_recipe_title'), { type: 'warning' }))) return
  await client.delete('/fertilizer_recipes/' + r.id)
  await load()
  ElMessage.success(t('fmx.msg.deleted'))
}
async function openHistory(r) {
  const res = await client.get('/fertilizer_recipes/' + r.id + '/versions')
  historyRows.value = res.data
  historyDialog.value = true
}
function openCard(r) {
  cardRecipe.value = r
  cardDialog.value = true
}
function printCard() {
  window.print()
}
function exportRecipe(r) {
  const p = r.profile
  const pt = presetText(r)
  const rows = [
    [t('fmx.csv.recipe'), pt?.name || r.name], [t('fmx.csv.stage'), enumLabel('ecStage', r.stage)], [t('fmx.csv.mode'), r.mode === 'soil' ? t('fmx.tag.soil') : t('fmx.tag.hydro')],
    [t('fmx.csv.status'), r.status === 'approved' ? t('fmx.tag.approved') : t('fmx.tag.draft')], [t('fmx.csv.version'), r.version],
    [t('fmx.csv.area'), r.area_mu], [t('fmx.csv.water_per_mu'), r.water_per_mu_m3], [t('fmx.csv.per_mu'), p.per_mu_kg],
    [t('fmx.csv.tank'), p.total_kg_tank], [t('fmx.csv.ec_est'), p.ec_est], [t('fmx.csv.grade'), p.grade_text], [],
    [t('fmx.csv.material'), t('fmx.csv.amount'), t('fmx.csv.ab_tank'), ...nutrients.value.map(k => nutrientLabel(k))]
  ]
  ;(p.items || []).forEach(it => rows.push([
    matNameBy(it.material_name), it.amount, tankOf(it),
    ...nutrients.value.map(k => (it.amount * (+it[k] || 0) / 100 / (r.dilution || 1)).toFixed(3))
  ]))
  rows.push([], [t('fmx.csv.result'), t('fmx.csv.actual'), t('fmx.csv.target'), t('fmx.csv.min'), t('fmx.csv.max'), t('fmx.csv.grade_pct')])
  nutrients.value.forEach(k => rows.push([nutrientLabel(k), p.actual[k], p.targets[k],
    p.ranges?.[k]?.min ?? '', p.ranges?.[k]?.max ?? '', p.dry_percent?.[k] ?? '']))
  rows.push([], [t('fmx.csv.tank_a'), 'g'], ...(p.tanks?.a?.items || []).map(it => [matNameBy(it.material_name), it.grams_tank]))
  rows.push([t('fmx.csv.tank_b'), 'g'], ...(p.tanks?.b?.items || []).map(it => [matNameBy(it.material_name), it.grams_tank]))
  rows.push([], [t('fmx.csv.warnings')], ...(p.warnings || []).map(w => [warnText(w)]))
  const csv = rows.map(row => csvRow(row)).join('\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' }))
  a.download = t('fmx.csv.filename', { name: (pt?.name || r.name).replace(/[\\/:*?"<>|]/g, '_') })
  a.click()
  URL.revokeObjectURL(a.href)
  ElMessage.success(t('fmx.msg.export_csv'))
}

function blankMaterial() {
  return {
    id: '', name: '', formula: '', category: '其他', state: '固体', note: '',
    use_tags: ['fertigation'], purity: 100, solubility: '高', source: '自定义',
    n_no3: 0, n_nh4: 0, n_amide: 0, cl: 0, na: 0,
    ...Object.fromEntries(nutrients.value.map(k => [k, 0]))
  }
}
function openNewMaterial() {
  materialForm.value = blankMaterial()
  materialDialog.value = true
}
function openEditMaterial(m) {
  const tags = String(m.use_tags || 'fertigation').split(',').filter(Boolean)
  materialForm.value = { ...m, use_tags: tags }
  materialDialog.value = true
}
async function saveMaterial() {
  if (!materialForm.value.name.trim()) { ElMessage.warning(t('fmx.msg.material_name_required')); return }
  savingMaterial.value = true
  try {
    const payload = { ...materialForm.value, name: materialForm.value.name.trim() }
    if (materialForm.value.id) await client.put('/fertilizer_materials/' + materialForm.value.id, payload)
    else await client.post('/fertilizer_materials', payload)
    materialDialog.value = false
    await load()
    ElMessage.success(t('fmx.msg.material_saved'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('fmx.msg.save_failed'))
  } finally { savingMaterial.value = false }
}
async function deleteMaterial(m) {
  if (!(await confirmAction(t('fmx.msg.delete_material_confirm', { name: matName(m) }), t('fmx.msg.delete_material_title'), { type: 'warning' }))) return
  await client.delete('/fertilizer_materials/' + m.id)
  await load()
  ElMessage.success(t('fmx.msg.deleted'))
}

/* ---------- 原料档案弹窗：CAS / 来历背景 / 适用场景 ---------- */
const profileVisible = ref(false)
const profileMat = ref(null)
function openMaterialProfile(m) {
  profileMat.value = m
  profileVisible.value = true
}

watch(recipeForm, () => schedulePreview(), { deep: true })
watch(recipeItems, () => schedulePreview(), { deep: true })
onMounted(load)
onUnmounted(() => clearTimeout(previewTimer))
</script>

<style scoped>
.mat-link { cursor: pointer; color: var(--primary-dark, #2f5d3a); font-weight: 600; border-bottom: 1px dashed currentColor; }
.mat-link:hover { opacity: .8; }
.mp-tags { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.mp-chip { font-size: 12px; color: var(--muted); background: var(--bg, #f3f4f6); padding: 2px 8px; border-radius: 10px; }
.mp-id { border: 1px dashed var(--line); border-radius: 10px; padding: 8px 12px; background: var(--bg, #fafafa); }
.mp-row { display: flex; gap: 10px; font-size: 13px; padding: 3px 0; line-height: 1.6; }
.mp-k { color: var(--muted); min-width: 84px; flex-shrink: 0; }
.mp-row b { color: #1f2937; }
.mp-section { margin-top: 12px; }
.mp-h { font-size: 13px; font-weight: 700; color: var(--primary-dark, #2f5d3a); margin-bottom: 4px; }
.mp-body { font-size: 13px; line-height: 1.75; color: #374151; }
.mp-note { margin-top: 12px; font-size: 12.5px; color: #92400e; background: #fffbeb; border-radius: 8px; padding: 8px 10px; line-height: 1.6; }
.mp-src { margin-top: 8px; font-size: 11.5px; color: var(--muted); }

:global(.material-dialog .el-dialog__body) { max-height: 72vh; overflow-y: auto; }
.fert-page { display: flex; flex-direction: column; gap: 14px; }
.hero-card { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap; background: linear-gradient(135deg, #f0fdf4, #f8fafc); }

.hero-card .hint { max-width: 820px; line-height: 1.6; }
.hero-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.read-only-banner { background: #eff6ff; border-color: #bfdbfe; color: #1d4ed8; font-size: 13px; }
.main-tabs :deep(.el-tabs__header) { margin-bottom: 12px; }
.toolbar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.hint { color: var(--muted); font-size: 12px; }
.cat-chips { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.cat-chip { border: 1px solid var(--line); background: transparent; color: var(--muted); border-radius: 999px; padding: 4px 12px; font-size: 12px; cursor: pointer; }
.cat-chip:hover { color: var(--text); border-color: var(--primary); }
.cat-chip.on { background: var(--primary); border-color: var(--primary); color: #fff; }

.preset-tags { display: flex; gap: 4px; flex-wrap: wrap; }
.preset-tags .badge { margin-left: 0; }
.badge.crop { background: #e0f2fe; color: #075985; }
.badge.ec { background: #f1f5f9; color: #334155; }

.mode-note { border-radius: 8px; padding: 8px 12px; font-size: 12px; line-height: 1.6; margin-bottom: 10px; }
.mode-note.hydro { background: #eff6ff; border: 1px solid #bfdbfe; color: #1d4ed8; }
.mode-note.soil { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; }
.preset-detail { display: flex; flex-direction: column; gap: 10px; }
.detail-source { font-size: 12px; color: var(--muted); line-height: 1.6; }
.detail-body p { font-size: 13px; line-height: 1.8; color: #334155; margin-bottom: 6px; }
.detail-nutrients { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px 10px; }
.op-desc { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 12px; margin-bottom: 10px; }
.op-desc-title { font-size: 12px; font-weight: 600; color: #334155; margin-bottom: 6px; }
.op-desc p { font-size: 12px; line-height: 1.75; color: #475569; margin-bottom: 4px; }
.op-desc-src { font-size: 11px; color: var(--muted); margin-top: 6px; padding-top: 6px; border-top: 1px dashed #cbd5e1; }
.preset-amounts { display: flex; flex-wrap: wrap; gap: 4px 10px; font-size: 11px; color: var(--muted); background: #fff; border-radius: 6px; padding: 6px 8px; }
.preset-amounts b { color: var(--text); }

.empty-card { text-align: center; color: var(--muted); padding: 30px; }
.empty-card .big { font-size: 34px; margin-bottom: 8px; }
.empty-actions { display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; margin-top: 12px; }
.recipe-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 12px; }
.recipe-card { background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 14px;
  /* 需求 2026-11-30：grid 同行卡片等高拉伸，flex column + 按钮区 margin-top:auto 贴底，
     消除按钮下方的大段空白 */
  display: flex; flex-direction: column; }
.recipe-head { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }
.recipe-head b { font-size: 15px; }
.badge { display: inline-block; border-radius: 999px; padding: 1px 7px; font-size: 11px; margin-left: 4px; vertical-align: middle; }
.stage { background: var(--primary-soft); color: var(--primary-dark); }
.soil { background: #dcfce7; color: #166534; }
.hydro { background: #e0f2fe; color: #075985; }
.approved { background: #dcfce7; color: #166534; }
.draft { background: #fef3c7; color: #92400e; }
.preset { background: #ede9fe; color: #5b21b6; }
.recipe-total { display: flex; gap: 14px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin: 7px 0; }
.recipe-total.strong { color: var(--text); font-size: 13px; }
.recipe-total.strong b { color: #166534; font-size: 15px; }
.nutrient-line { display: flex; gap: 8px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin: 4px 0; }
.nutrient-line b { color: var(--text); }
.macro-line b { color: var(--primary-dark); }
.recipe-warn { background: #fffbeb; color: #b45309; border-radius: 6px; padding: 6px 8px; font-size: 12px; margin-top: 6px; line-height: 1.5; }
.recipe-actions { display: flex; gap: 6px; flex-wrap: wrap; margin-top: auto; padding-top: 10px; }
/* 需求 2026-11-30：配方编辑器从弹窗改页面内切换 */
.rp-topbar { display: flex; align-items: center; gap: 14px; margin-bottom: 12px; }
.rp-topbar b { font-size: 16px; }
.rp-footer { margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--line);
  display: flex; gap: 10px; justify-content: flex-end; }
.hydro-banner { background: #eff6ff; border: 1px solid #bfdbfe; color: #1d4ed8; border-radius: 8px; padding: 10px 12px; font-size: 13px; margin-bottom: 12px; line-height: 1.6; }
.soil-summary { display: flex; gap: 20px; flex-wrap: wrap; background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px; padding: 10px 12px; margin: 8px 0 12px; }
.soil-summary > div { display: flex; flex-direction: column; gap: 1px; min-width: 120px; }
.soil-summary span { font-size: 11px; color: var(--muted); }
.soil-summary b { font-size: 20px; color: #166534; }
.soil-summary small { font-size: 10px; color: var(--muted); }
.soil-summary.over { background: #fff7ed; border-color: #fdba74; }
.soil-summary.over b { color: #c2410c; }
.target-card, .context-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px; margin: 12px 0; }
.target-head { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }
.target-head b { font-size: 13px; }
.target-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 8px; }
.target-item label { display: block; font-size: 11px; color: var(--muted); margin-bottom: 3px; }
.target-item small { display: block; font-size: 10px; color: var(--muted); margin-top: 2px; }
.micro-target { background: #f1f5f9; border-radius: 6px; padding: 5px; }
.s-note { font-size: 11px; color: var(--muted); margin-top: 8px; }
.editor-section { margin-top: 12px; }
.section-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }
.add-row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 8px; }
.result-card { background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px; padding: 12px; margin-top: 12px; }
.nutrient-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 6px; }
.nutrient-cell { background: #fff; border: 1px solid #d1fae5; border-radius: 8px; padding: 7px 8px; display: flex; flex-direction: column; gap: 2px; }
.nutrient-cell span { font-size: 11px; color: var(--muted); }
.nutrient-cell b { font-size: 16px; color: #166534; }
.nutrient-cell small { font-size: 10px; color: var(--muted); }
.nutrient-cell.good { border-color: #86efac; }
.nutrient-cell.bad { border-color: #fca5a5; background: #fff7f7; }
.nutrient-cell.bad b { color: #b91c1c; }
.micro-grid { margin-top: 6px; }
.nutrient-cell.small b { font-size: 13px; }
.analysis-line { display: flex; gap: 10px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin: 10px 0; }
.analysis-line b { color: var(--text); }
.tank-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.tank-card { background: #fff; border: 1px solid #bbf7d0; border-radius: 8px; padding: 8px 10px; font-size: 12px; line-height: 1.7; }
.tank-card.b { border-color: #fde68a; background: #fffbeb; }
.tank-card b { color: var(--text); }
.tank-total { margin-top: 5px; padding-top: 5px; border-top: 1px dashed #d1d5db; color: var(--muted); font-size: 11px; }
.dry-line { display: flex; flex-wrap: wrap; gap: 8px; font-size: 11px; color: var(--muted); margin-top: 8px; padding-top: 6px; border-top: 1px dashed #bbf7d0; }
.warning-list { display: flex; flex-direction: column; gap: 4px; margin-top: 6px; }
.operation-card h3 { font-size: 18px; margin-bottom: 3px; }
.op-meta { font-size: 12px; color: var(--muted); margin-bottom: 10px; }
.op-big { background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 9px; padding: 10px 12px; display: flex; flex-direction: column; gap: 2px; margin-bottom: 10px; }
.op-big b { font-size: 24px; color: #166534; }
.op-big small { font-size: 11px; color: var(--muted); }
.op-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.op-tank { border: 1px solid #bbf7d0; border-radius: 8px; padding: 8px 10px; font-size: 12px; line-height: 1.8; }
.op-tank.b { border-color: #fde68a; background: #fffbeb; }
.op-steps { font-size: 12px; line-height: 1.8; margin-top: 10px; color: #374151; }
.op-warnings { margin-top: 8px; font-size: 11px; color: #b45309; background: #fffbeb; border-radius: 6px; padding: 6px 8px; line-height: 1.6; }
.tags-text { font-size: 11px; }
.hint-text { font-size: 12px; color: var(--muted); }
.empty { color: var(--muted); font-size: 13px; padding: 12px 0; }
@media (max-width: 760px) {
  .recipe-grid { grid-template-columns: 1fr; }

  .target-grid, .nutrient-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hero-card { padding: 14px; }
  .hero-actions { width: 100%; }
  .hero-actions .el-button { flex: 1; }
  .tank-grid, .op-grid { grid-template-columns: 1fr; }
  .soil-summary { gap: 10px; }
  .soil-summary > div { min-width: 45%; }
  .recipe-actions .el-button { flex: 1; }
}
</style>

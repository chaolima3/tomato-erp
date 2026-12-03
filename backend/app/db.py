# -*- coding: utf-8 -*-
"""SQLite 连接与建表"""
import os
import shutil
import sqlite3

from .config import BASE_DIR, DB_PATH, harden_file
from .logging_setup import get_logger

log = get_logger('tomato.db')

# 随仓库分发的只读演示库模板（仅含合成数据）。首次启动、库不存在时自动复制为运行库，
# 让项目主页默认就有演示数据可看；之后所有改动只写 backend/data/tomato.db。
# BASE_DIR 是 backend/，所以项目根 = dirname(BASE_DIR)。
DEMO_DB = os.path.join(os.path.dirname(BASE_DIR), 'demo', 'tomato.db')

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    id TEXT PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT, created_at TEXT, role TEXT DEFAULT 'worker');
CREATE TABLE IF NOT EXISTS revoked_sessions(
    token_id TEXT PRIMARY KEY, user_id TEXT, expires_at REAL);
CREATE INDEX IF NOT EXISTS idx_revoked_sessions_expiry ON revoked_sessions(expires_at);
CREATE TABLE IF NOT EXISTS farms(
    id TEXT PRIMARY KEY, name TEXT, area REAL, lat REAL, lon REAL, greenhouse_delta REAL, created_at TEXT);
CREATE TABLE IF NOT EXISTS farm_members(
    user_id TEXT, farm_id TEXT, role TEXT, PRIMARY KEY(user_id, farm_id));

CREATE TABLE IF NOT EXISTS expenses(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, category TEXT, item TEXT, amount REAL, note TEXT,
    is_cash INTEGER DEFAULT 1, payable INTEGER DEFAULT 0, paid INTEGER DEFAULT 1,
    source TEXT, source_id TEXT);
CREATE TABLE IF NOT EXISTS incomes(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, variety TEXT, variety_id TEXT,
    weight REAL, price REAL, amount REAL, channel TEXT,
    grade TEXT, customer TEXT, paid INTEGER DEFAULT 1, received_amount REAL, harvest_id TEXT);
CREATE TABLE IF NOT EXISTS logs(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, type TEXT, detail TEXT, dosage TEXT, note TEXT);
    CREATE TABLE IF NOT EXISTS inventory(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, category TEXT, unit TEXT, stock REAL, min REAL, price REAL,
    supplier TEXT, batch_no TEXT, expiry_date TEXT, sub_unit TEXT, sub_per_unit REAL,
    n_pct REAL, p_pct REAL, k_pct REAL, avg_cost REAL);
CREATE TABLE IF NOT EXISTS contacts(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, type TEXT, phone TEXT, wechat TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS batches(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, start_date TEXT, end_date TEXT, status TEXT, note TEXT,
    remain_value REAL, expected_yield REAL, sowing_date TEXT, planted_area REAL);
CREATE TABLE IF NOT EXISTS varieties(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, name TEXT, plant_date TEXT, gdd_scale REAL, note TEXT,
    sowing_date TEXT);
CREATE TABLE IF NOT EXISTS usages(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, name TEXT, category TEXT, unit TEXT,
    qty REAL, price REAL, amount REAL, note TEXT, inventory_id TEXT, variety_id TEXT);
CREATE TABLE IF NOT EXISTS purchase_templates(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, category TEXT, unit TEXT, qty REAL, note TEXT, template TEXT);
CREATE TABLE IF NOT EXISTS experiments(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, name TEXT, purpose TEXT,
    hypothesis TEXT, design TEXT, start_date TEXT, end_date TEXT, status TEXT, note TEXT, conclusion TEXT);
CREATE TABLE IF NOT EXISTS experiment_treatments(
    id TEXT PRIMARY KEY, farm_id TEXT, experiment_id TEXT, name TEXT, is_control INTEGER, desc TEXT,
    reps INTEGER, input_cost REAL, note TEXT);
CREATE TABLE IF NOT EXISTS experiment_plots(
    id TEXT PRIMARY KEY, farm_id TEXT, experiment_id TEXT, treatment_id TEXT,
    code TEXT, location TEXT, note TEXT, sort_order INTEGER, area REAL);
CREATE TABLE IF NOT EXISTS experiment_obs(
    id TEXT PRIMARY KEY, farm_id TEXT, experiment_id TEXT, plot_id TEXT,
    date TEXT, metric TEXT, value REAL, unit TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS stage_records(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, variety_id TEXT, stage_name TEXT, actual_date TEXT);
CREATE TABLE IF NOT EXISTS tasks(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, variety_id TEXT,
    title TEXT, type TEXT, due_date TEXT, status TEXT, priority INTEGER,
    note TEXT, done_at TEXT, log_id TEXT, plan_key TEXT, truss TEXT,
    skip_reason TEXT, skip_by TEXT, skip_at TEXT, done_by_id TEXT);
CREATE TABLE IF NOT EXISTS media(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, type TEXT, filename TEXT, path TEXT,
    note TEXT, date TEXT, log_id TEXT, expense_id TEXT, obs_id TEXT, inv_id TEXT, income_id TEXT,
    scout_id TEXT, treat_id TEXT);
CREATE TABLE IF NOT EXISTS environment(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, slot TEXT,
    temp REAL, humidity REAL, note TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS pest_scouting(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, pest_name TEXT,
    location TEXT, area REAL, severity TEXT, plants INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS pest_treatments(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, pest_name TEXT,
    product TEXT, dosage TEXT, dilution TEXT, method TEXT, safe_interval INTEGER,
    safe_until TEXT, cost REAL, operator TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS harvests(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, variety_id TEXT, date TEXT,
    grade TEXT, weight REAL, price REAL, channel TEXT, customer TEXT, settle_mode TEXT,
    income_id TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS income_payments(
    id TEXT PRIMARY KEY, farm_id TEXT, income_id TEXT, date TEXT, amount REAL, note TEXT);
CREATE TABLE IF NOT EXISTS fertigations(
    id TEXT PRIMARY KEY, farm_id TEXT, batch_id TEXT, date TEXT, kind TEXT, method TEXT,
    formula TEXT, ec REAL, ph REAL, water_amount REAL, water_unit TEXT,
    fertilizer_amount REAL, note TEXT);
CREATE TABLE IF NOT EXISTS plots(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, area REAL, length REAL, width REAL,
    rows INTEGER, plants INTEGER, variety_id TEXT, last_crop TEXT, rotation_note TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS plot_rotations(
    id TEXT PRIMARY KEY, farm_id TEXT, plot_id TEXT, batch_id TEXT, year TEXT, crop TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS task_templates(
    id TEXT PRIMARY KEY, farm_id TEXT, key TEXT, title TEXT, type TEXT,
    offset_days INTEGER, repeat_days INTEGER, until_days INTEGER, note TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS inventory_purchases(
    id TEXT PRIMARY KEY, farm_id TEXT, inventory_id TEXT, date TEXT, qty REAL,
    unit_price REAL, amount REAL, supplier TEXT, batch_no TEXT, expiry_date TEXT, payable INTEGER DEFAULT 0, note TEXT);
CREATE TABLE IF NOT EXISTS audit_logs(
    id TEXT PRIMARY KEY, farm_id TEXT, user_id TEXT, username TEXT, action TEXT,
    resource TEXT, resource_id TEXT, status INTEGER, detail TEXT, ip TEXT,
    scope TEXT DEFAULT 'farm', created_at TEXT);
CREATE TABLE IF NOT EXISTS handovers(
    id TEXT PRIMARY KEY, farm_id TEXT, date TEXT, from_user TEXT, from_name TEXT,
    to_user TEXT, to_name TEXT, todo TEXT, note TEXT, task_ids TEXT, created_by TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS schedules(
    id TEXT PRIMARY KEY, farm_id TEXT, date TEXT, user_id TEXT, user_name TEXT,
    start_time TEXT, end_time TEXT, role TEXT, note TEXT, created_by TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS fertilizer_materials(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, formula TEXT, category TEXT, state TEXT,
    n REAL, p REAL, k REAL, ca REAL, mg REAL, s REAL, fe REAL, mn REAL, zn REAL, cu REAL, b REAL, mo REAL,
    n_no3 REAL DEFAULT 0, n_nh4 REAL DEFAULT 0, n_amide REAL DEFAULT 0, cl REAL DEFAULT 0, na REAL DEFAULT 0,
    use_tags TEXT DEFAULT 'fertigation', purity REAL DEFAULT 100, solubility TEXT DEFAULT '高',
    source TEXT, builtin_version TEXT, deleted_at TEXT,
    note TEXT, builtin INTEGER DEFAULT 0, created_at TEXT);
CREATE TABLE IF NOT EXISTS fertilizer_recipes(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, stage TEXT, water_l REAL, targets TEXT,
    mode TEXT DEFAULT 'soil', area_mu REAL DEFAULT 0, water_per_mu_m3 REAL DEFAULT 0,
    dilution REAL DEFAULT 1, plants_per_mu REAL DEFAULT 0, frequency_days REAL DEFAULT 0,
    apply_method TEXT DEFAULT '滴灌', tolerance_pct REAL DEFAULT 15, context TEXT,
    version INTEGER DEFAULT 1, status TEXT DEFAULT 'draft', updated_by TEXT, updated_at TEXT,
    approved_by TEXT, approved_at TEXT, approved_version INTEGER,
    note TEXT, created_by TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS fertilizer_recipe_items(
    id TEXT PRIMARY KEY, farm_id TEXT, recipe_id TEXT, material_id TEXT, material_name TEXT,
    amount REAL, unit TEXT, n REAL, p REAL, k REAL, ca REAL, mg REAL, s REAL,
    fe REAL, mn REAL, zn REAL, cu REAL, b REAL, mo REAL,
    n_no3 REAL DEFAULT 0, n_nh4 REAL DEFAULT 0, n_amide REAL DEFAULT 0,
    cl REAL DEFAULT 0, na REAL DEFAULT 0, use_tags TEXT DEFAULT 'fertigation', solubility TEXT DEFAULT '高');
CREATE TABLE IF NOT EXISTS fertilizer_recipe_versions(
    id TEXT PRIMARY KEY, farm_id TEXT, recipe_id TEXT, version INTEGER,
    snapshot TEXT, updated_by TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS price_cache(
    code TEXT PRIMARY KEY, data TEXT, fetched_date TEXT);
-- 传感器设备：令牌只存 sha256，明文仅在创建/轮换时返回一次
CREATE TABLE IF NOT EXISTS devices(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, kind TEXT DEFAULT 'env',
    token_hash TEXT, enabled INTEGER DEFAULT 1, auto_fill INTEGER DEFAULT 1,
    last_seen_at TEXT, last_temp REAL, last_humidity REAL, last_lux REAL,
    last_battery REAL, last_rssi INTEGER, readings INTEGER DEFAULT 0,
    note TEXT, created_by TEXT, created_at TEXT);
-- 原始读数：保留时序，便于画曲线与排查；环境表的早/中/晚是它的聚合视图
CREATE TABLE IF NOT EXISTS device_readings(
    id TEXT PRIMARY KEY, farm_id TEXT, device_id TEXT, ts TEXT,
    temp REAL, humidity REAL, lux REAL, soil_moisture REAL,
    battery REAL, rssi INTEGER, extra TEXT, created_at TEXT);
-- 育种材料：一条记录 = 一个品种/品系，genotype/quant 用 JSON 存性状观测
CREATE TABLE IF NOT EXISTS breeding_lines(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, code TEXT DEFAULT '',
    role TEXT DEFAULT '亲本', generation TEXT DEFAULT 'P',
    genotype TEXT DEFAULT '{}', quant TEXT DEFAULT '{}', parents TEXT DEFAULT '{}',
    note TEXT, created_by TEXT, created_at TEXT);
-- 杂交设计：目标性状 + 推演结果快照 + 进度状态
CREATE TABLE IF NOT EXISTS breeding_crosses(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, p1_id TEXT, p2_id TEXT,
    generation TEXT DEFAULT 'F2', targets TEXT DEFAULT '{}', result TEXT DEFAULT '{}',
    status TEXT DEFAULT '设计中', note TEXT, parent_hash TEXT,
    created_by TEXT, created_at TEXT);
-- 选择记录：世代-家系-单株三级，带选/淘汰理由与标记结果
CREATE TABLE IF NOT EXISTS breeding_selections(
    id TEXT PRIMARY KEY, farm_id TEXT, cross_id TEXT, line_id TEXT,
    year TEXT, generation TEXT, family_no TEXT, plant_no TEXT,
    selected INTEGER DEFAULT 1, reason TEXT, marker_result TEXT,
    observed_by TEXT, observed_at TEXT, created_by TEXT, created_at TEXT);
-- 育种目标模板：一套目标性状 + 权重 + 连锁参数，可复用于所有组合
CREATE TABLE IF NOT EXISTS breeding_goals(
    id TEXT PRIMARY KEY, farm_id TEXT, name TEXT, targets TEXT DEFAULT '{}',
    weights TEXT DEFAULT '{}', linkage TEXT DEFAULT '[]', note TEXT,
    created_by TEXT, created_at TEXT);

CREATE INDEX IF NOT EXISTS idx_expenses_farm ON expenses(farm_id, batch_id);
CREATE INDEX IF NOT EXISTS idx_incomes_farm ON incomes(farm_id, batch_id);
CREATE INDEX IF NOT EXISTS idx_logs_farm ON logs(farm_id, batch_id);
CREATE INDEX IF NOT EXISTS idx_usages_farm ON usages(farm_id, batch_id);
CREATE INDEX IF NOT EXISTS idx_batches_farm ON batches(farm_id);
CREATE INDEX IF NOT EXISTS idx_media_farm ON media(farm_id, batch_id);
CREATE INDEX IF NOT EXISTS idx_stage_records_farm ON stage_records(farm_id, batch_id);
CREATE INDEX IF NOT EXISTS idx_tasks_farm ON tasks(farm_id, batch_id, due_date);
CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_plan ON tasks(farm_id, batch_id, plan_key)
    WHERE plan_key IS NOT NULL AND plan_key <> '';
CREATE INDEX IF NOT EXISTS idx_exp_plots_farm ON experiment_plots(farm_id, experiment_id);
CREATE INDEX IF NOT EXISTS idx_exp_obs_farm ON experiment_obs(farm_id, experiment_id);
CREATE INDEX IF NOT EXISTS idx_env_farm ON environment(farm_id, batch_id, date);
CREATE INDEX IF NOT EXISTS idx_scout_farm ON pest_scouting(farm_id, batch_id, date);
CREATE INDEX IF NOT EXISTS idx_treat_farm ON pest_treatments(farm_id, batch_id, safe_until);
CREATE INDEX IF NOT EXISTS idx_harvest_farm ON harvests(farm_id, batch_id, variety_id, date);
CREATE INDEX IF NOT EXISTS idx_payments_farm ON income_payments(farm_id, income_id);
CREATE INDEX IF NOT EXISTS idx_fert_farm ON fertigations(farm_id, batch_id, date);
CREATE INDEX IF NOT EXISTS idx_plots_farm ON plots(farm_id);
CREATE INDEX IF NOT EXISTS idx_rotations_farm ON plot_rotations(farm_id, plot_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_task_templates_farm ON task_templates(farm_id, key);
CREATE INDEX IF NOT EXISTS idx_purchases_farm ON inventory_purchases(farm_id, inventory_id, date);
CREATE INDEX IF NOT EXISTS idx_audit_farm ON audit_logs(farm_id, created_at);
CREATE INDEX IF NOT EXISTS idx_handovers_farm ON handovers(farm_id, date);
CREATE INDEX IF NOT EXISTS idx_schedules_farm_date ON schedules(farm_id, date, user_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_fertilizer_material_name ON fertilizer_materials(farm_id, name);
CREATE INDEX IF NOT EXISTS idx_fertilizer_recipes_farm ON fertilizer_recipes(farm_id, created_at);
CREATE INDEX IF NOT EXISTS idx_fertilizer_items_recipe ON fertilizer_recipe_items(farm_id, recipe_id);
CREATE INDEX IF NOT EXISTS idx_fertilizer_versions_recipe ON fertilizer_recipe_versions(farm_id, recipe_id, version);
CREATE UNIQUE INDEX IF NOT EXISTS idx_devices_farm_name ON devices(farm_id, name);
-- 设备上报按令牌查设备：没有这条索引就是每次全表扫（审计发现）。
-- 用普通索引而不是 UNIQUE：令牌本身随机，唯一性由生成方式保证；
-- 唯一索引一旦碰到历史脏数据会让 init_db 抛错，整个服务起不来。
CREATE INDEX IF NOT EXISTS idx_devices_token ON devices(token_hash);
CREATE INDEX IF NOT EXISTS idx_device_readings_farm_ts ON device_readings(farm_id, ts);
CREATE INDEX IF NOT EXISTS idx_device_readings_dev_ts ON device_readings(farm_id, device_id, ts);
CREATE UNIQUE INDEX IF NOT EXISTS idx_breeding_line_name ON breeding_lines(farm_id, name);
CREATE INDEX IF NOT EXISTS idx_breeding_crosses_farm ON breeding_crosses(farm_id, created_at);
CREATE INDEX IF NOT EXISTS idx_breeding_sel_cross ON breeding_selections(farm_id, cross_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_breeding_goal_name ON breeding_goals(farm_id, name);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _add_cols(conn, table, cols):
    have = {r[1] for r in conn.execute('PRAGMA table_info(%s)' % table).fetchall()}
    for name, decl in cols:
        if name not in have:
            conn.execute('ALTER TABLE %s ADD COLUMN %s %s' % (table, name, decl))


def _migrate_preset_recipe_ids(conn):
    """内置配方 id 从全局 preset_<key> 改为农场内 preset_<farm8>_<key>。

    旧库迁移时把已有行改名，否则第二个农场播种时会撞全局主键。
    """
    rows = conn.execute("SELECT id, farm_id FROM fertilizer_recipes "
                        "WHERE substr(id, 1, 7) = 'preset_'").fetchall()
    for row in rows:
        rest = row['id'][len('preset_'):]
        if rest.startswith(str(row['farm_id'])[:8] + '_'):
            continue  # 已是新格式
        new_id = 'preset_%s_%s' % (str(row['farm_id'])[:8], rest)
        if conn.execute('SELECT 1 FROM fertilizer_recipes WHERE id=?', (new_id,)).fetchone():
            # 目标已存在（迁移被重复执行过）：删掉这条重复的旧行，避免留下改不动也删不掉的孤儿
            conn.execute('DELETE FROM fertilizer_recipe_items WHERE recipe_id=?', (row['id'],))
            conn.execute('DELETE FROM fertilizer_recipe_versions WHERE recipe_id=?', (row['id'],))
            conn.execute('DELETE FROM fertilizer_recipes WHERE id=?', (row['id'],))
            continue
        conn.execute('UPDATE fertilizer_recipe_items SET recipe_id=? WHERE recipe_id=?',
                     (new_id, row['id']))
        conn.execute('UPDATE fertilizer_recipe_versions SET recipe_id=? WHERE recipe_id=?',
                     (new_id, row['id']))
        conn.execute('UPDATE fertilizer_recipes SET id=? WHERE id=?', (new_id, row['id']))


def _get_schema_version(conn):
    return int(conn.execute('PRAGMA user_version').fetchone()[0] or 0)


def _set_schema_version(conn, version):
    conn.execute('PRAGMA user_version=%d' % int(version))


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    # 迁移：users 补 role 列（admin / worker）
    _add_cols(conn, 'users', [('role', "TEXT DEFAULT 'worker'")])
    # 迁移：token 版本（改密码/重置密码/禁用账号时递增，旧 token 立即失效）
    _add_cols(conn, 'users', [('token_version', 'INTEGER DEFAULT 0')])
    conn.execute('UPDATE users SET token_version=0 WHERE token_version IS NULL')
    # 迁移：媒体关联列
    _add_cols(conn, 'media', [('obs_id', 'TEXT'), ('inv_id', 'TEXT'), ('income_id', 'TEXT'), ('scout_id', 'TEXT')])
    # 迁移：收入增加等级/客户/赊账
    _add_cols(conn, 'incomes', [('grade', 'TEXT'), ('customer', 'TEXT'), ('paid', 'INTEGER DEFAULT 1'),
                                ('received_amount', 'REAL'), ('harvest_id', 'TEXT')])
    # 迁移：库存增加供应商/批次/保质期/换算/养分
    _add_cols(conn, 'inventory', [('supplier', 'TEXT'), ('batch_no', 'TEXT'), ('expiry_date', 'TEXT'),
                                  ('sub_unit', 'TEXT'), ('sub_per_unit', 'REAL'),
                                  ('n_pct', 'REAL'), ('p_pct', 'REAL'), ('k_pct', 'REAL')])
    # 迁移：库存移动加权平均成本。price 保留「最后一次进价」口径，avg_cost 才用于
    # 领用消耗成本——以前 price 被每次入库直接覆盖，第二笔低价入库会把全部库存改价。
    _add_cols(conn, 'inventory', [('avg_cost', 'REAL')])
    # 迁移：任务增加穗次
    _add_cols(conn, 'tasks', [('truss', 'TEXT')])
    # 迁移：任务责任链字段（完成人 id、跳过原因/人/时间）——done_by/done_at 由服务端写，
    # 客户端传值一律忽略；跳过需要留原因供 owner 复盘。
    _add_cols(conn, 'tasks', [('done_by_id', 'TEXT'), ('skip_reason', 'TEXT'),
                              ('skip_by', 'TEXT'), ('skip_at', 'TEXT')])
    # 迁移：批次实际种植面积（亩）。亩均指标的分母：未填时回退农场面积；
    # 以前一律按农场面积算，棚内只种了部分地块时亩产会被稀释。
    _add_cols(conn, 'batches', [('planted_area', 'REAL')])
    # 迁移：审计作用域。审计 2026-11-29 P1-1——站点管理员操作（重置密码/删号）
    # 不归属任何农场，farm_id 为空。过去这类记录直接被丢弃，等于没有审计；
    # 现在用 scope 区分：'farm'（农场内）与 'site'（站点级）。
    _add_cols(conn, 'audit_logs', [('scope', "TEXT DEFAULT 'farm'")])
    conn.execute("UPDATE audit_logs SET scope='farm' WHERE scope IS NULL OR scope=''")
    # 迁移：试验增加假设/设计/结论，小区增加排序（随机排列）
    _add_cols(conn, 'experiments', [('hypothesis', 'TEXT'), ('design', 'TEXT'), ('conclusion', 'TEXT')])
    _add_cols(conn, 'experiment_plots', [('sort_order', 'INTEGER'), ('area', 'REAL')])
    # 迁移：随机区组/株数；试验软删除与随机化留档
    _add_cols(conn, 'experiment_plots', [('block', 'INTEGER'), ('plants', 'INTEGER')])
    _add_cols(conn, 'experiments', [('deleted_at', 'TEXT'), ('randomization', 'TEXT')])
    # 迁移：成本口径 / 采购赊账 / 采收结算 / 回款 / 水肥单位 / 领用关联 / 试验成本
    _add_cols(conn, 'expenses', [('is_cash', 'INTEGER DEFAULT 1'), ('payable', 'INTEGER DEFAULT 0'),
                                 ('paid', 'INTEGER DEFAULT 1'), ('source', 'TEXT'), ('source_id', 'TEXT')])
    _add_cols(conn, 'batches', [('expected_yield', 'REAL')])
    # 迁移：播种日。积温阶段阈值按「从播种」口径定义，起算日必须是播种日而非定植日，
    # 否则苗床期 250~350 GDD 被丢掉，开花/坐果会整体晚 1~2 个月。
    _add_cols(conn, 'batches', [('sowing_date', 'TEXT')])
    _add_cols(conn, 'varieties', [('sowing_date', 'TEXT')])
    # 迁移：配方原料记录纯度（品种规格 74%/50% 等），影响实际投料量
    _add_cols(conn, 'fertilizer_recipe_items', [('purity', 'REAL DEFAULT 100')])
    _add_cols(conn, 'usages', [('inventory_id', 'TEXT'), ('variety_id', 'TEXT')])
    _add_cols(conn, 'harvests', [('customer', 'TEXT'), ('settle_mode', 'TEXT'), ('income_id', 'TEXT')])
    _add_cols(conn, 'fertigations', [('water_unit', 'TEXT'), ('fertilizer_type', 'TEXT'),
                                     ('soil_moisture', 'TEXT')])
    _add_cols(conn, 'inventory_purchases', [('payable', 'INTEGER DEFAULT 0')])
    _add_cols(conn, 'experiment_treatments', [('input_cost', 'REAL')])
    _add_cols(conn, 'media', [('treat_id', 'TEXT'), ('task_id', 'TEXT'),
                              ('created_by', 'TEXT'), ('created_at', 'TEXT')])
    # 迁移：记录人/记录时间、任务负责人/完成人、强采留痕、用药作废
    for t in ('expenses', 'incomes', 'income_payments', 'harvests', 'logs', 'environment',
              'pest_scouting', 'pest_treatments', 'fertigations', 'usages', 'inventory_purchases'):
        _add_cols(conn, t, [('created_by', 'TEXT'), ('created_at', 'TEXT')])
    _add_cols(conn, 'tasks', [('created_by', 'TEXT'), ('created_at', 'TEXT'),
                              ('assignee_id', 'TEXT'), ('done_by', 'TEXT')])
    _add_cols(conn, 'harvests', [('force', 'INTEGER DEFAULT 0'), ('force_by', 'TEXT'), ('force_note', 'TEXT')])
    _add_cols(conn, 'pest_treatments', [('voided', 'INTEGER DEFAULT 0')])
    _add_cols(conn, 'handovers', [('task_ids', 'TEXT')])
    # 育种组合快照指纹：亲本改动后能标出「快照已过期」
    _add_cols(conn, 'breeding_crosses', [('parent_hash', 'TEXT')])
    # 迁移：自制肥配方的土培用量链、N 形态、原料适用性、版本与发布
    _add_cols(conn, 'fertilizer_materials', [
        ('n_no3', 'REAL DEFAULT 0'), ('n_nh4', 'REAL DEFAULT 0'), ('n_amide', 'REAL DEFAULT 0'),
        ('cl', 'REAL DEFAULT 0'), ('na', 'REAL DEFAULT 0'),
        ('use_tags', "TEXT DEFAULT 'fertigation'"), ('purity', 'REAL DEFAULT 100'),
        ('solubility', "TEXT DEFAULT '高'"), ('source', 'TEXT'),
        ('builtin_version', 'TEXT'), ('deleted_at', 'TEXT')])
    _add_cols(conn, 'fertilizer_recipes', [
        ('mode', "TEXT DEFAULT 'soil'"), ('area_mu', 'REAL DEFAULT 0'),
        ('water_per_mu_m3', 'REAL DEFAULT 0'), ('dilution', 'REAL DEFAULT 1'),
        ('plants_per_mu', 'REAL DEFAULT 0'), ('frequency_days', 'REAL DEFAULT 0'),
        ('apply_method', "TEXT DEFAULT '滴灌'"), ('tolerance_pct', 'REAL DEFAULT 15'),
        ('context', 'TEXT'), ('version', 'INTEGER DEFAULT 1'),
        ('status', "TEXT DEFAULT 'draft'"), ('updated_by', 'TEXT'), ('updated_at', 'TEXT'),
        ('approved_by', 'TEXT'), ('approved_at', 'TEXT'),
        # 审批通过时锁定的配方版本号：编辑回到 draft 后，成员看到的仍是最后批准的那一版
        ('approved_version', 'INTEGER')])
    _add_cols(conn, 'fertilizer_recipe_items', [
        ('n_no3', 'REAL DEFAULT 0'), ('n_nh4', 'REAL DEFAULT 0'), ('n_amide', 'REAL DEFAULT 0'),
        ('cl', 'REAL DEFAULT 0'), ('na', 'REAL DEFAULT 0'),
        ('use_tags', "TEXT DEFAULT 'fertigation'"), ('solubility', "TEXT DEFAULT '高'")])
    # 迁移：设备归属标识。旧库只有 token_hash，无法校验「请求声称的设备」与令牌是否
    # 匹配（拿错令牌会静默写到别的设备上）。device_key 可选，不填则保持仅凭令牌的旧行为。
    # kind 原本是死字段（建了列、写死 'env'、无人读取），现在承载板卡类型。
    _add_cols(conn, 'devices', [('device_key', 'TEXT')])
    version = _get_schema_version(conn)

    # ---------- 一次性数据修复（只在版本落后时执行，避免每次启动都重跑） ----------
    if version < 1:
        # 环境记录去重后建立“农场+茬+日期+时段”唯一约束，防止弱网重复提交
        dup_groups = conn.execute(
            'SELECT farm_id, batch_id, date, COALESCE(slot,\'\') AS s FROM environment '
            'GROUP BY farm_id, batch_id, date, COALESCE(slot,\'\') HAVING COUNT(*) > 1').fetchall()
        for d in dup_groups:
            rows = conn.execute(
                'SELECT id FROM environment WHERE farm_id=? AND batch_id=? AND date=? AND COALESCE(slot,\'\')=? '
                'ORDER BY rowid DESC', (d['farm_id'], d['batch_id'], d['date'], d['s'])).fetchall()
            for r in rows[1:]:
                conn.execute('DELETE FROM environment WHERE id=?', (r['id'],))
        # 试验数据完整性：先合并重复小区/观测，再建唯一索引（避免旧库重复数据导致启动失败）
        dup_codes = conn.execute(
            'SELECT farm_id, experiment_id, code FROM experiment_plots '
            'WHERE code IS NOT NULL GROUP BY farm_id, experiment_id, code HAVING COUNT(*)>1').fetchall()
        for d in dup_codes:
            rows = conn.execute(
                'SELECT id FROM experiment_plots WHERE farm_id=? AND experiment_id=? AND code=? ORDER BY rowid',
                (d['farm_id'], d['experiment_id'], d['code'])).fetchall()
            keep = rows[0]['id']
            for r in rows[1:]:
                conn.execute('UPDATE experiment_obs SET plot_id=? WHERE farm_id=? AND plot_id=?',
                             (keep, d['farm_id'], r['id']))
                conn.execute('DELETE FROM experiment_plots WHERE id=?', (r['id'],))
        dup_obs = conn.execute(
            'SELECT farm_id, experiment_id, plot_id, date, metric, COUNT(*) c FROM experiment_obs '
            'GROUP BY farm_id, experiment_id, plot_id, date, metric HAVING COUNT(*)>1').fetchall()
        for d in dup_obs:
            rows = conn.execute(
                'SELECT id FROM experiment_obs WHERE farm_id=? AND experiment_id=? AND plot_id=? '
                'AND date=? AND metric=? ORDER BY rowid DESC',
                (d['farm_id'], d['experiment_id'], d['plot_id'], d['date'], d['metric'])).fetchall()
            for r in rows[1:]:
                conn.execute('DELETE FROM experiment_obs WHERE id=?', (r['id'],))
        # 迁移：合并同名农资（领用按名称扣减，必须保证农场内名称唯一）
        dups = conn.execute(
            'SELECT farm_id, name FROM inventory GROUP BY farm_id, name HAVING COUNT(*)>1').fetchall()
        for d in dups:
            rows = conn.execute('SELECT id, stock FROM inventory WHERE farm_id=? AND name=? ORDER BY rowid',
                                (d['farm_id'], d['name'])).fetchall()
            total = sum(r['stock'] or 0 for r in rows)
            conn.execute('UPDATE inventory SET stock=? WHERE id=?', (total, rows[0]['id']))
            for r in rows[1:]:
                conn.execute('DELETE FROM inventory WHERE id=?', (r['id'],))

    # ---------- 每次启动都安全执行的幂等项 ----------
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_env_unique ON environment '
                 '(farm_id, batch_id, date, COALESCE(slot,\'\'))')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_plot_code_unique '
                 'ON experiment_plots(farm_id, experiment_id, code)')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_obs_unique '
                 'ON experiment_obs(farm_id, experiment_id, plot_id, date, metric)')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_inventory_farm_name ON inventory(farm_id, name)')
    # 清理已废弃的邀请码表
    conn.execute('DROP TABLE IF EXISTS invite_codes')
    # 唯一管理员：若系统中没有管理员，提升最早注册的用户（rowid 即插入顺序）。
    # 审计 2026-12-02 P3-18：自动提升「任意最早注册账号」可能把从未参与农场
    # 管理的 viewer 直接抬成站点管理员。现在只提升**已有农场成员关系**的账号
    # （真实参与使用者），并打日志告警；无人可提升时提示用 create_admin.py。
    n_admin = conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
    if n_admin == 0:
        oldest = conn.execute(
            'SELECT u.id, u.username FROM users u '
            'JOIN farm_members m ON m.user_id=u.id '
            'ORDER BY u.created_at, u.rowid LIMIT 1').fetchone()
        if oldest:
            conn.execute("UPDATE users SET role='admin' WHERE id=?", (oldest['id'],))
            log.warning('系统无管理员：已自动提升最早参与农场管理的账号 %s 为站点管理员，'
                        '请核对；建议改用 create_admin.py 显式建号', oldest['username'])
        else:
            log.warning('系统无管理员且无农场成员，请用 create_admin.py 创建管理员')

    # ---------- v2：修复历史脏数据 + 配方版本唯一约束 ----------
    if version < 2:
        _scrub_non_finite(conn)
        _migrate_preset_recipe_ids(conn)
        _dedupe_recipe_versions(conn)
        _set_schema_version(conn, 2)

    # ---------- v3：审计 16.7 的历史脏数据修复 ----------
    # 只修「会让接口 500 或让业务判断失真」的已知脏值，不重写全部历史文本。
    if version < 3:
        _repair_dirty_rows(conn)
        _set_schema_version(conn, 3)

    # ---------- v4：审计作用域（审计 2026-11-29 P1-1） ----------
    # scope 列已在上面用 _add_cols 补过，这里只把版本号推上去。
    if version < 4:
        _set_schema_version(conn, 4)

    conn.commit()
    conn.close()

    # 审计 2026-11-29 P2-1：数据库文件默认按 umask 落成 0644，同机账号可直接读走
    # 全库（客户、金额、用药记录）。收紧到 0600；容器里属主可能对不上，失败只告警。
    harden_file(DB_PATH, 0o600)


def seed_demo_if_empty():
    """首次启动且运行库不存在时，从 demo/tomato.db 复制一份演示库。

    只做「库文件不存在」这一种情况，绝不覆盖已有数据；演示库本身不含任何真实
    账号或个人信息，登录账号通过环境变量或文档说明。返回 True 表示已装载。
    """
    if os.path.exists(DB_PATH) or not os.path.exists(DEMO_DB):
        return False
    try:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        shutil.copyfile(DEMO_DB, DB_PATH)
        harden_file(DB_PATH, 0o600)
        log.info('已从演示库装载初始数据：%s（演示账号见 README）', DB_PATH)
        return True
    except OSError:
        log.warning('装载演示库失败：%s', DEMO_DB, exc_info=True)
        return False


# 列声明类型缓存：{table: {column: 'INTEGER'|'REAL'|'TEXT'|...}}
_COLUMN_TYPES = {}


def column_types(table):
    """返回该表 {列名: 声明类型}，供写库前按 SQLite 声明类型收口标量。

    审计发现：int()/float() 出现在业务逻辑里、校验之前，字符串或对象会直接抛 500。
    有了声明类型，就能在最前面把 list/dict/非数字字符串一律挡成 400。
    """
    if table in _COLUMN_TYPES:
        return _COLUMN_TYPES[table]
    conn = get_conn()
    try:
        rows = conn.execute('PRAGMA table_info(%s)' % table).fetchall()
    finally:
        conn.close()
    types = {r[1]: (r[2] or '').upper() for r in rows}
    _COLUMN_TYPES[table] = types
    return types


def _repair_dirty_rows(conn):
    """v3 一次性修复：有限性、枚举、空收入品种、采购模板 qty 类型。"""
    # 1) farms.area 的 Infinity / 非正值 → 恢复为 1 亩（否则 /api/auth/me、/api/farms 永久 500）
    conn.execute('UPDATE farms SET area=1 WHERE area IS NULL OR area<=0 OR area>1e300 OR area<-1e300')
    conn.execute('UPDATE farms SET lat=39.9 WHERE lat IS NULL OR lat>90 OR lat<-90')
    conn.execute('UPDATE farms SET lon=116.4 WHERE lon IS NULL OR lon>180 OR lon<-180')
    conn.execute('UPDATE farms SET greenhouse_delta=3 WHERE greenhouse_delta IS NULL '
                 'OR greenhouse_delta>20 OR greenhouse_delta<-20')
    # 2) purchase_templates.qty 的 Infinity / 文本 → REAL（列表序列化会因 Infinity 500）
    try:
        conn.execute("UPDATE purchase_templates SET qty=0 WHERE qty IS NOT NULL AND typeof(qty)='text' "
                     "AND CAST(qty AS REAL)=0 AND qty NOT IN ('0','0.0')")
        conn.execute("UPDATE purchase_templates SET qty=CAST(qty AS REAL) WHERE typeof(qty)='text'")
        conn.execute('UPDATE purchase_templates SET qty=0 WHERE qty>1e300 OR qty<-1e300')
    except sqlite3.OperationalError:
        pass
    # 3) 空品种收入：报表按品种分组会多出一行空白
    conn.execute("UPDATE incomes SET variety='未指定' WHERE variety IS NULL OR TRIM(variety)=''")
    # 4) 试验状态历史值 'ongoing' 不在枚举内，编辑即 400
    conn.execute("UPDATE experiments SET status='进行中' WHERE status='ongoing'")
    # 5) 茬期状态只允许 active/closed；其它值会让「当前茬」判定错乱
    conn.execute("UPDATE batches SET status='closed' WHERE status IS NULL OR status NOT IN ('active','closed')")
    # 6) 环境/农事里空的内容（旧版无必填）
    conn.execute("UPDATE logs SET type='其他' WHERE type IS NULL OR TRIM(type)=''")


# 需要清理 Infinity 的数值列（NaN 在 SQLite 里存成 NULL，不需要处理）
_NUMERIC_COLUMNS = {
    'expenses': ('amount',),
    'incomes': ('weight', 'price', 'amount', 'received_amount'),
    'harvests': ('weight', 'price'),
    'usages': ('qty', 'price', 'amount'),
    'inventory': ('stock', 'min', 'price', 'sub_per_unit', 'n_pct', 'p_pct', 'k_pct'),
    'inventory_purchases': ('qty', 'unit_price', 'amount'),
    'income_payments': ('amount',),
    'environment': ('temp', 'humidity'),
    'fertigations': ('ec', 'ph', 'water_amount', 'fertilizer_amount'),
    'pest_scouting': ('area', 'plants'),
    'pest_treatments': ('safe_interval', 'cost'),
    'experiment_obs': ('value',),
    'experiment_plots': ('area', 'block', 'plants', 'sort_order'),
    'experiment_treatments': ('reps', 'input_cost'),
    'plots': ('area', 'length', 'width', 'rows', 'plants'),
    'batches': ('remain_value', 'expected_yield'),
}


def _scrub_non_finite(conn):
    """把历史遗留的 Infinity 置 0。

    这类值会被 JSON 序列化拒绝，导致整张列表接口 500；清掉后页面即可恢复。
    """
    for table, cols in _NUMERIC_COLUMNS.items():
        for col in cols:
            try:
                conn.execute('UPDATE %s SET %s=0 WHERE %s > 1e300 OR %s < -1e300'
                             % (table, col, col, col))
            except sqlite3.OperationalError:
                pass


def _dedupe_recipe_versions(conn):
    """配方版本表按 (farm_id, recipe_id, version) 去重后加唯一索引，防止并发编辑产生重复版本"""
    rows = conn.execute(
        'SELECT farm_id, recipe_id, version, COUNT(*) c FROM fertilizer_recipe_versions '
        'GROUP BY farm_id, recipe_id, version HAVING COUNT(*)>1').fetchall()
    for d in rows:
        keep = conn.execute(
            'SELECT id FROM fertilizer_recipe_versions WHERE farm_id=? AND recipe_id=? AND version=? '
            'ORDER BY rowid DESC LIMIT 1',
            (d['farm_id'], d['recipe_id'], d['version'])).fetchone()
        conn.execute('DELETE FROM fertilizer_recipe_versions WHERE farm_id=? AND recipe_id=? '
                     'AND version=? AND id<>?',
                     (d['farm_id'], d['recipe_id'], d['version'], keep['id']))
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_recipe_version_unique '
                 'ON fertilizer_recipe_versions(farm_id, recipe_id, version)')

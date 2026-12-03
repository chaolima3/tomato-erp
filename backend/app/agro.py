# -*- coding: utf-8 -*-
"""GDD 积温生长预测 + 病虫害风险预警（设置从 farms 表读取，棚内环境优先）"""
import datetime
import json
import time
import urllib.request

from fastapi import APIRouter, Depends

from . import db
from .deps import get_farm_ctx
from .logging_setup import get_logger
from .pest_details import PEST_DETAILS
from .pesticide_encyclopedia import PESTICIDES

log = get_logger('tomato.agro')
router = APIRouter(prefix='/api')

GDD_BASE = 10.0   # 番茄生长下限温度（℃）
GDD_UPPER = 30.0  # 上限温度，超过按此值封顶
# 棚外气象回退到棚内时，湿度的修正量（封闭拱棚夜间比外界高 8~10 个百分点，
# 这是叶片结露、灰霉/晚疫侵染的前提）。以前只给温度 +delta，湿度一分不加。
GREENHOUSE_HUMIDITY_DELTA = 8.0
GROWTH_STAGES = [
    ('出苗', 60),
    ('两叶一心', 180),
    ('现蕾', 500),
    ('开花', 680),
    ('挂果(坐果)', 820),
    ('第一穗转色', 1300),
    ('第一穗成熟采收', 1500),
]

# 番茄主要病虫害发生条件
# category: 病原分类；tmin/tmax: 适宜发病温度(℃)；hmin/hmax: 适宜相对湿度(%)
# 数据来源（2026-11 校准）：科普中国、省级农业农村厅植保资料、Plantwise/CABI 知识库、
# Bayer 作物病害指南、UC IPM、中国大百科全书、昆虫学报/生态学报等期刊文献。
# 说明：土传病害（枯萎病、青枯病、根结线虫）的 t/h 为土壤温湿度或对应气象代理值。
PESTS = [
    # ---- 真菌病害 ----
    # humidity_basis: 湿度/结露在一天里的哪个时段才是侵染窗口——
    #   'night'  = 夜间/凌晨叶面结露型（灰霉、晚疫等低温高湿病害）。这些病害的侵染
    #              发生在夜间结露的数小时里，温度必须看夜间温度（白天棚温升到 20℃+
    #              反而抑制），湿度看当日最高湿/结露。
    #   'day'    = 白天叶面湿润（雨水飞溅、白天持续高湿）
    #   'mean'   = 干燥型（红蜘蛛、白粉病等），用日均湿度
    #   'none'   = 与湿度无因果关系的（病毒病看媒介昆虫、生理性病害看温度）
    # 审计 2026-12-02 P0：以前只按 hmin>=80 二分（高湿用日最高湿、其余用日均），
    # 且温度一律取「当日最高温」，导致灰霉这种典型低温高湿病害在冬春棚
    # （棚内最高温仅 14~17℃）整季判「低风险」——真正该防时系统沉默。
    {'name': '灰霉病', 'category': '真菌病害', 'pathogen': '灰葡萄孢菌(Botrytis cinerea)', 'tmin': 12, 'tmax': 25, 'hmin': 90, 'hmax': 100,
     'humidity_basis': 'night', 'note': '低温高湿：侵染适温 15~25℃，0~30℃ 均可侵染；夜间 12~20℃ + 叶面结露数小时是冬春棚爆发主因',
     'desc': '12~25℃、相对湿度≥90% 的低温高湿；花期最易侵染，放风降湿是关键'},
    {'name': '早疫病', 'category': '真菌病害', 'pathogen': '茄链格孢菌(Alternaria solani)', 'tmin': 20, 'tmax': 28, 'hmin': 75, 'hmax': 100,
     'humidity_basis': 'day',
     'desc': '日均温 21℃、相对湿度>70% 持续 2 天即发病，26~28℃ 最适，多从下部老叶起'},
    {'name': '叶霉病', 'category': '真菌病害', 'pathogen': '褐孢霉(Passalora fulva)', 'tmin': 15, 'tmax': 28, 'hmin': 80, 'hmax': 100,
     'humidity_basis': 'day', 'note': '侵染适温 20~25℃，15℃ 以上即可发病；冬春棚高湿寡照时高发',
     'desc': '15~28℃、相对湿度>80%；通风不良、种植过密时病斑扩展快'},
    {'name': '白粉病', 'category': '真菌病害', 'pathogen': '鞑靼内丝白粉菌(Leveillula taurica)', 'tmin': 20, 'tmax': 30, 'hmin': 45, 'hmax': 85, 'desc': '温暖偏干：27℃ 最适，分生孢子在 52~75% 湿度即可萌发，接近饱和的高湿反而抑制'},
    {'name': '菌核病', 'category': '真菌病害', 'pathogen': '核盘菌(Sclerotinia sclerotiorum)', 'tmin': 15, 'tmax': 25, 'hmin': 85, 'hmax': 100, 'desc': '15~25℃、相对湿度>85%；低温寡照、棚内结露多时暴发，先侵衰老叶和残花'},
    {'name': '枯萎病', 'category': '真菌病害', 'pathogen': '尖孢镰刀菌番茄专化型(Fusarium oxysporum f.sp. lycopersici)', 'tmin': 25, 'tmax': 30, 'hmin': 85, 'hmax': 100, 'desc': '土传：土温 28℃ 左右、土壤潮湿、连作或伤根时发病重，病株逐渐萎蔫'},
    {'name': '炭疽病', 'category': '真菌病害', 'pathogen': '炭疽菌(Colletotrichum spp.)', 'tmin': 25, 'tmax': 30, 'hmin': 95, 'hmax': 100, 'desc': '25~30℃、相对湿度>95%，主要为害着色至成熟果实；积水、密植加重'},
    {'name': '灰叶斑病', 'category': '真菌病害', 'pathogen': '茄匐柄霉(Stemphylium solani)', 'tmin': 18, 'tmax': 25, 'hmin': 80, 'hmax': 100, 'desc': '18~25℃、相对湿度>80%；连阴天、多雾、温度忽高忽低时易流行'},
    {'name': '立枯病', 'category': '真菌病害', 'pathogen': '立枯丝核菌(Rhizoctonia solani)', 'tmin': 20, 'tmax': 28, 'hmin': 85, 'hmax': 100, 'desc': '苗期土传：24℃ 最适、相对湿度>85%；播种过密、光照弱、忽冷忽热易发'},
    {'name': '斑枯病', 'category': '真菌病害', 'pathogen': '番茄壳针孢菌(Septoria lycopersici)', 'tmin': 22, 'tmax': 26, 'hmin': 90, 'hmax': 100, 'desc': '22~26℃，相对湿度达 92~94% 孢子才溢出；下部老叶先发病，可致大量落叶'},
    {'name': '黄萎病', 'category': '真菌病害', 'pathogen': '大丽轮枝菌(Verticillium dahliae)', 'tmin': 20, 'tmax': 28, 'hmin': 80, 'hmax': 100, 'desc': '土传：22~28℃ 易发病，25℃ 左右最适；<20℃ 或 >30℃ 受抑制，连作田重'},
    {'name': '白绢病', 'category': '真菌病害', 'pathogen': '齐整小核菌(Sclerotium rolfsii)', 'tmin': 28, 'tmax': 35, 'hmin': 85, 'hmax': 100, 'desc': '高温高湿：菌丝发育适温 32~33℃，最高 40℃；茎基出现白色绢丝状菌丝和油菜籽状菌核'},
    {'name': '茎基腐病', 'category': '真菌病害', 'pathogen': '立枯丝核菌/茄病镰孢等复合侵染(Rhizoctonia solani / Fusarium solani)', 'tmin': 20, 'tmax': 28, 'hmin': 85, 'hmax': 100, 'desc': '苗期至成株茎基部发病：适温 24℃ 左右、棚内高湿；定植过深、地温低伤根时重'},
    {'name': '疫霉根腐病', 'category': '真菌病害', 'pathogen': '寄生疫霉(Phytophthora parasitica)', 'tmin': 26, 'tmax': 31, 'hmin': 90, 'hmax': 100, 'desc': '棚温 28~31℃、相对湿度>90% 时极易流行；大水漫灌、连作棚发病重'},
    {'name': '镰孢根腐病', 'category': '真菌病害', 'pathogen': '茄病镰孢(Fusarium solani)', 'tmin': 20, 'tmax': 30, 'hmin': 80, 'hmax': 100, 'desc': '土传：10~35℃ 均可发病、25℃ 最适、湿度>80% 传播快；连作、土壤黏重、伤根时重'},
    {'name': '黑斑病', 'category': '真菌病害', 'pathogen': '交链孢(Alternaria alternata)', 'tmin': 23, 'tmax': 27, 'hmin': 90, 'hmax': 100, 'desc': '23~27℃、相对湿度>90%；主要为害果实，病斑凹陷并生黑色霉层，多从伤口或果梗处侵入'},
    {'name': '酸腐病', 'category': '真菌病害', 'pathogen': '白地霉(Geotrichum candidum)', 'tmin': 23, 'tmax': 30, 'hmin': 85, 'hmax': 100, 'desc': '23~28℃、相对湿度>85%；只侵生活力衰弱或带伤口的成熟果实，软腐流汁并有酸味'},
    # ---- 卵菌病害 ----
    {'name': '晚疫病', 'category': '卵菌病害', 'pathogen': '致病疫霉(Phytophthora infestans)', 'tmin': 10, 'tmax': 24, 'hmin': 90, 'hmax': 100,
     'humidity_basis': 'night', 'note': '孢子囊形成需 RH>95%；10~13℃ 时游动孢子即可侵染，18~22℃ 最适；低温高湿连阴天最危险',
     'desc': '10~24℃，18~22℃ 最适，孢子囊形成需相对湿度>95%；叶面结露时 10~13℃ 游动孢子即可侵染'},
    {'name': '猝倒病', 'category': '卵菌病害', 'pathogen': '瓜果腐霉(Pythium aphanidermatum)', 'tmin': 15, 'tmax': 20, 'hmin': 90, 'hmax': 100, 'desc': '苗期低温高湿：土温 15~16℃、苗床积水时蔓延最快；控水提温、通风降湿'},
    {'name': '绵疫病', 'category': '卵菌病害', 'pathogen': '寄生疫霉(Phytophthora parasitica)', 'tmin': 25, 'tmax': 30, 'hmin': 85, 'hmax': 100, 'desc': '25~30℃、相对湿度>85%，雨后骤晴最易流行；主要为害未成熟果实'},
    # ---- 细菌病害 ----
    {'name': '青枯病', 'category': '细菌病害', 'pathogen': '青枯雷尔氏菌(Ralstonia solanacearum)', 'tmin': 25, 'tmax': 37, 'hmin': 85, 'hmax': 100, 'desc': '高温高湿：病菌 30~37℃ 最适，土温 25℃ 开始活动；土壤含水量>25%、久雨转晴时暴发'},
    {'name': '溃疡病', 'category': '细菌病害', 'pathogen': '密执安棒形杆菌(Clavibacter michiganensis)', 'tmin': 18, 'tmax': 27, 'hmin': 85, 'hmax': 100, 'desc': '温暖潮湿、结露时间长最利发病(18~27℃)；种子带菌，整枝伤口和雨水飞溅传播'},
    {'name': '细菌性斑点病', 'category': '细菌病害', 'pathogen': '丁香假单胞菌番茄致病变种(Pseudomonas syringae pv. tomato)', 'tmin': 15, 'tmax': 25, 'hmin': 80, 'hmax': 100, 'desc': '偏凉高湿：25℃ 以下、相对湿度>80%；风雨飞溅和农事操作传播，露水重时发病重'},
    {'name': '细菌性髓部坏死', 'category': '细菌病害', 'pathogen': '皱纹假单胞菌(Pseudomonas corrugata)', 'tmin': 20, 'tmax': 30, 'hmin': 85, 'hmax': 100, 'desc': '低温寡照、棚内湿度大是基本条件；经整枝伤口侵入，栽植过密、氮肥偏多加重'},
    {'name': '疮痂病', 'category': '细菌病害', 'pathogen': '野油菜黄单胞菌疮痂致病变种(Xanthomonas vesicatoria)', 'tmin': 27, 'tmax': 30, 'hmin': 85, 'hmax': 100, 'desc': '27~30℃ 高温高湿，多雨或暴风雨后易流行；主要为害幼果和青果'},
    {'name': '软腐病', 'category': '细菌病害', 'pathogen': '胡萝卜软腐欧文氏菌(Pectobacterium carotovorum)', 'tmin': 25, 'tmax': 32, 'hmin': 80, 'hmax': 100, 'desc': '25~30℃ 最适、棚内高湿；经整枝伤口和虫伤侵入，病果软腐并有腥臭味'},
    # ---- 病毒病害 ----
    {'name': '黄化曲叶病毒病', 'category': '病毒病害', 'pathogen': 'TYLCV', 'tmin': 20, 'tmax': 35, 'hmin': 0, 'hmax': 80, 'humidity_basis': 'none', 'desc': '由烟粉虱持久传播；高温干旱虫量大时流行，防虫网+黄板阻断媒介是关键'},
    {'name': '花叶病毒病', 'category': '病毒病害', 'pathogen': 'TMV/ToMV/CMV', 'tmin': 20, 'tmax': 35, 'hmin': 0, 'hmax': 80, 'humidity_basis': 'none', 'desc': '经汁液、农具和蚜虫传播；高温(>25℃)、整枝打杈交叉污染时加重'},
    {'name': '斑萎病毒病', 'category': '病毒病害', 'pathogen': 'TSWV', 'tmin': 20, 'tmax': 35, 'hmin': 0, 'hmax': 80, 'humidity_basis': 'none', 'desc': '由蓟马传播，仅幼虫期获毒后终身带毒；高温、蓟马发生量大时流行'},
    {'name': '褐色皱果病毒病', 'category': '病毒病害', 'pathogen': 'ToBRFV', 'tmin': 18, 'tmax': 35, 'hmin': 0, 'hmax': 85, 'humidity_basis': 'none', 'desc': '检疫性病害，可突破 Tm-2² 抗性；汁液/农具/手接触传播，果实褐斑皱缩，无特效药'},
    # ---- 刺吸式害虫 ----
    {'name': '蚜虫', 'category': '刺吸式害虫', 'pathogen': '桃蚜/棉蚜(Myzus persicae / Aphis gossypii)', 'tmin': 16, 'tmax': 26, 'hmin': 0, 'hmax': 75, 'desc': '温暖干燥：16~26℃ 繁殖快，相对湿度<75% 有利；同时传播病毒，黄板+药剂'},
    {'name': '白粉虱', 'category': '刺吸式害虫', 'pathogen': '温室白粉虱(Trialeurodes vaporariorum)', 'tmin': 18, 'tmax': 30, 'hmin': 0, 'hmax': 80, 'desc': '棚室周年发生：繁殖适温 18~21℃，成虫活动 25~30℃；趋嫩趋黄，防虫网+黄板'},
    {'name': '烟粉虱', 'category': '刺吸式害虫', 'pathogen': '烟粉虱(Bemisia tabaci)', 'tmin': 25, 'tmax': 30, 'hmin': 0, 'hmax': 80, 'desc': '喜温耐旱，成虫 25~30℃ 最活跃；传播黄化曲叶病毒，须防虫网隔离'},
    {'name': '蓟马', 'category': '刺吸式害虫', 'pathogen': '棕榈蓟马/西花蓟马(Thrips palmi / Frankliniella occidentalis)', 'tmin': 15, 'tmax': 32, 'hmin': 50, 'hmax': 80, 'desc': '适温 25~30℃，相对湿度 60~80% 最适，过湿不利；锉吸嫩叶花果并传毒，蓝板诱杀'},
    # ---- 螨类 ----
    {'name': '红蜘蛛(二斑叶螨)', 'category': '螨类', 'pathogen': '二斑叶螨(Tetranychus urticae)', 'tmin': 29, 'tmax': 31, 'hmin': 0, 'hmax': 55, 'desc': '高温低湿：发育适温 29~31℃、相对湿度 35~55%；春秋棚室最重，适当增湿可抑制'},
    {'name': '茶黄螨', 'category': '螨类', 'pathogen': '侧多食跗线螨(Polyphagotarsonemus latus)', 'tmin': 16, 'tmax': 23, 'hmin': 80, 'hmax': 95, 'desc': '温暖高湿：16~23℃、相对湿度 80~90%(与红蜘蛛相反)；聚集嫩尖幼果为害'},
    {'name': '番茄刺皮瘿螨', 'category': '螨类', 'pathogen': '番茄刺皮瘿螨(Aculops lycopersici)', 'tmin': 25, 'tmax': 32, 'hmin': 0, 'hmax': 60, 'desc': '高温干燥时繁殖快；茎叶变褐锈色、果皮锈斑，虫体仅 0.2mm，需放大镜查叶背'},
    # ---- 咀嚼式害虫 ----
    {'name': '棉铃虫', 'category': '咀嚼式害虫', 'pathogen': '棉铃虫(Helicoverpa armigera)', 'tmin': 25, 'tmax': 28, 'hmin': 70, 'hmax': 90, 'desc': '25~28℃、相对湿度 70~90% 最适；蛀果为害，盛花期至幼果期重点防治'},
    {'name': '斜纹夜蛾', 'category': '咀嚼式害虫', 'pathogen': '斜纹夜蛾(Spodoptera litura)', 'tmin': 25, 'tmax': 32, 'hmin': 70, 'hmax': 95, 'desc': '喜温：各虫态适温 28~30℃、相对湿度>80%；3 龄前用药，4 龄后暴食抗药'},
    {'name': '甜菜夜蛾', 'category': '咀嚼式害虫', 'pathogen': '甜菜夜蛾(Spodoptera exigua)', 'tmin': 25, 'tmax': 32, 'hmin': 30, 'hmax': 70, 'desc': '喜高温干旱，温度越高世代越短且重叠；昼伏夜出，3 龄前群集、4 龄后暴食'},
    # ---- 潜叶害虫 / 线虫 ----
    {'name': '美洲斑潜蝇', 'category': '潜叶害虫', 'pathogen': '美洲斑潜蝇(Liriomyza sativae)', 'tmin': 20, 'tmax': 30, 'hmin': 50, 'hmax': 85, 'desc': '主要受温度驱动：20~30℃ 一代仅 12~16 天，湿度影响较小；成虫趋黄，幼虫潜叶成蛀道'},
    {'name': '番茄潜叶蛾', 'category': '潜叶害虫', 'pathogen': '番茄潜叶蛾(Tuta absoluta)', 'tmin': 20, 'tmax': 30, 'hmin': 30, 'hmax': 85, 'desc': '检疫性入侵害虫：25℃ 繁殖力最强，15~30℃ 可完成世代，35℃ 幼虫和蛹不能发育'},
    {'name': '根结线虫', 'category': '线虫', 'pathogen': '南方根结线虫(Meloidogyne incognita)', 'tmin': 25, 'tmax': 30, 'hmin': 40, 'hmax': 80, 'desc': '土传：土温 25~30℃、土壤湿度 40~80% 最适；砂质土和连作棚发病重，高温闷棚消毒'},
    # ---- 地下害虫 / 软体动物 ----
    {'name': '小地老虎', 'category': '地下害虫', 'pathogen': '小地老虎(Agrotis ipsilon)', 'tmin': 13, 'tmax': 25, 'hmin': 60, 'hmax': 95, 'desc': '喜温暖潮湿：发育适温 13~25℃，春秋两季重；夜间咬断幼苗茎基造成缺苗断垄'},
    {'name': '蛞蝓/蜗牛', 'category': '软体动物', 'pathogen': '野蛞蝓/同型巴蜗牛(Deroceras spp. / Bradybaena similaris)', 'tmin': 11, 'tmax': 28, 'hmin': 80, 'hmax': 100, 'desc': '喜阴湿：蛞蝓 11~19℃、土壤含水量 20~30% 最活跃，蜗牛 25~28℃；夜出啃食嫩叶幼果'},
    # ---- 生理性病害（risk 区间为“易发条件”，不是病原适宜范围） ----
    {'name': '高温障碍', 'category': '生理性病害', 'pathogen': '持续高温(非侵染性)', 'tmin': 32, 'tmax': 45, 'hmin': 0, 'hmax': 100, 'humidity_basis': 'none', 'desc': '日温≥35℃ 持续 4 小时或夜温≥20℃：花粉败育、落花落果、果面灼伤；需遮阳通风降温'},
    {'name': '低温障碍', 'category': '生理性病害', 'pathogen': '持续低温(非侵染性)', 'tmin': -5, 'tmax': 12, 'hmin': 0, 'hmax': 100, 'humidity_basis': 'none', 'desc': '低于 10℃ 生长缓慢、5℃ 停止生长、-1~-2℃ 冻死；花粉 <13℃ 活力骤降，坐果率不足 1/3'},
    {'name': '脐腐病', 'category': '生理性病害', 'pathogen': '缺钙/水分不均(非侵染性)', 'tmin': 25, 'tmax': 45, 'hmin': 0, 'hmax': 70, 'humidity_basis': 'none', 'desc': '高温干旱 + 土壤忽干忽湿导致钙运输中断；幼果脐部水渍状后变黑褐干腐，补钙需配合作物水分管理'},
    {'name': '裂果', 'category': '生理性病害', 'pathogen': '水分骤变/温差过大(非侵染性)', 'tmin': 25, 'tmax': 45, 'hmin': 0, 'hmax': 75, 'humidity_basis': 'none', 'desc': '久旱后骤灌、昼夜温差过大使果皮与果肉生长不同步；转色期最易发生，保持水分稳定最关键'},
    {'name': '日灼病', 'category': '生理性病害', 'pathogen': '强光直射(非侵染性)', 'tmin': 30, 'tmax': 50, 'hmin': 0, 'hmax': 70, 'humidity_basis': 'none', 'desc': '高温强光直射果面致表皮革质化白斑；摘叶过度、植株徒长时更重，可留叶遮果或遮阳'},
]


def _http_get_json(url, timeout=15):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


# GDD 页每次都会请求 Open-Meteo（最坏 2×15s 串行）。按坐标+起始日缓存 1 小时：
# 积温按天变化，1 小时陈旧度完全可以接受，但能把页面打开时间从数秒降到毫秒级。
_GDD_WEATHER_CACHE = {}
_GDD_WEATHER_TTL = 3600


def _fetch_weather(lat, lon, start_date):
    """获取每日最高/最低温与最高/最低湿度，返回 {date: {tmax,tmin,hmax,hmin}}"""
    # 审计 2026-12-02 P2-10：start_date 来自 DB（sowing_date 等只校验 ISO 格式，
    # 无范围约束），填 1940 年会让 archive API 全量拉取数十年日数据、内存与
    # 响应放大，缓存键还随日期被无限挤占。起算日钳制到近两年。
    start_date = max(str(start_date),
                     (datetime.date.today() - datetime.timedelta(days=730)).isoformat())
    cache_key = (round(float(lat), 3), round(float(lon), 3), str(start_date))
    hit = _GDD_WEATHER_CACHE.get(cache_key)
    if hit and time.time() - hit[0] < _GDD_WEATHER_TTL:
        return hit[1]
    result = {}
    daily_vars = "temperature_2m_max,temperature_2m_min,relative_humidity_2m_max,relative_humidity_2m_min"
    key_map = {
        'tmax': 'temperature_2m_max', 'tmin': 'temperature_2m_min',
        'hmax': 'relative_humidity_2m_max', 'hmin': 'relative_humidity_2m_min',
    }

    def _parse(daily):
        for i, t in enumerate(daily.get('time', [])):
            rec = {'tmax': None, 'tmin': None, 'hmax': None, 'hmin': None}
            for k, src in key_map.items():
                arr = daily.get(src, [])
                rec[k] = arr[i] if i < len(arr) else None
            if t not in result:
                result[t] = rec

    try:
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
               "&daily=%s&timezone=Asia%%2FShanghai&past_days=92&forecast_days=16" % (lat, lon, daily_vars))
        _parse(_http_get_json(url).get('daily', {}))
    except Exception:
        log.warning('GDD 预报数据获取失败 lat=%s lon=%s', lat, lon, exc_info=True)
    if result and start_date < min(result.keys()):
        try:
            url = ("https://archive-api.open-meteo.com/v1/archive?latitude=%s&longitude=%s"
                   "&start_date=%s&end_date=%s&daily=%s&timezone=Asia%%2FShanghai"
                   % (lat, lon, start_date, min(result.keys()), daily_vars))
            _parse(_http_get_json(url).get('daily', {}))
        except Exception:
            log.warning('GDD 历史归档获取失败 start=%s', start_date, exc_info=True)
    # 只在拿到数据时缓存，失败不缓存（否则网络恢复后要等一小时）
    if result:
        _GDD_WEATHER_CACHE[cache_key] = (time.time(), result)
        if len(_GDD_WEATHER_CACHE) > 200:   # 简单上限，避免无界增长
            oldest = sorted(_GDD_WEATHER_CACHE.items(), key=lambda kv: kv[1][0])[:50]
            for k, _ in oldest:
                _GDD_WEATHER_CACHE.pop(k, None)
    return result


# 病虫害风险只需要近 3 天 + 未来 7 天；单独小范围请求并缓存，避免每次打开页面都等 Open-Meteo。
_PEST_WEATHER_CACHE = {}
_PEST_WEATHER_TTL = 2 * 60 * 60
_PEST_WEATHER_LAST_ERROR = {}
# 审计 2026-11-30 L8：两处此前无上限（同文件 _GDD_WEATHER_CACHE 有 200 条上限，
# 这里补齐），超限删最旧，避免随农场数 × 天数慢性泄漏。
_PEST_WEATHER_CACHE_MAX = 200
_PEST_WEATHER_ERROR_MAX = 200


def _trim_pest_cache():
    if len(_PEST_WEATHER_CACHE) > _PEST_WEATHER_CACHE_MAX:
        oldest = sorted(list(_PEST_WEATHER_CACHE.items()), key=lambda kv: kv[1][0])[:50]
        for k, _ in oldest:
            _PEST_WEATHER_CACHE.pop(k, None)
    if len(_PEST_WEATHER_LAST_ERROR) > _PEST_WEATHER_ERROR_MAX:
        for k in list(_PEST_WEATHER_LAST_ERROR)[:len(_PEST_WEATHER_LAST_ERROR) - _PEST_WEATHER_ERROR_MAX]:
            _PEST_WEATHER_LAST_ERROR.pop(k, None)


def _fetch_pest_weather(lat, lon, start_date):
    """返回 (weather_map, cached, stale, error)。缓存 30 分钟；网络失败时优先用旧缓存。"""
    key = (round(float(lat), 3), round(float(lon), 3), start_date)
    now = time.time()
    cached = _PEST_WEATHER_CACHE.get(key)
    if cached and now - cached[0] < _PEST_WEATHER_TTL:
        return cached[1], True, False, ''
    daily_vars = "temperature_2m_max,temperature_2m_min,relative_humidity_2m_max,relative_humidity_2m_min"
    key_map = {
        'tmax': 'temperature_2m_max', 'tmin': 'temperature_2m_min',
        'hmax': 'relative_humidity_2m_max', 'hmin': 'relative_humidity_2m_min',
    }
    result = {}
    try:
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
               "&daily=%s&timezone=Asia%%2FShanghai&past_days=4&forecast_days=10"
               % (lat, lon, daily_vars))
        daily = _http_get_json(url, timeout=8).get('daily', {})
        for i, t in enumerate(daily.get('time', [])):
            rec = {}
            for k, src in key_map.items():
                arr = daily.get(src, [])
                rec[k] = arr[i] if i < len(arr) else None
            result[t] = rec
        if not result:
            raise RuntimeError('empty daily weather')
        _PEST_WEATHER_CACHE[key] = (now, result)
        _trim_pest_cache()
        _PEST_WEATHER_LAST_ERROR.pop(key, None)
        return result, False, False, ''
    except Exception as e:
        log.warning('病虫害气象数据获取失败 lat=%s lon=%s: %s', lat, lon, str(e)[:120])
        _PEST_WEATHER_LAST_ERROR[key] = str(e)[:200]
        _trim_pest_cache()
        if cached:
            return cached[1], True, True, str(e)[:200]
        return {}, False, False, str(e)[:200]


def _longest_run(flags):
    """最长连续命中天数（病害流行看的是连续适期，不是累计天数）"""
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _load_env(conn, farm_id, batch_id, start_date, end_date=None):
    """读取棚内环境记录，按日期平均；返回 {date: {temp, humidity, tmax, tmin}}"""
    if not batch_id:
        return {}
    sql = 'SELECT date, temp, humidity FROM environment WHERE farm_id=? AND batch_id=? AND date>=?'
    args = [farm_id, batch_id, start_date]
    if end_date:
        sql += ' AND date<=?'
        args.append(end_date)
    rows = conn.execute(sql, args).fetchall()
    grouped = {}
    for r in rows:
        grouped.setdefault(r['date'], []).append(r)
    out = {}
    for d, items in grouped.items():
        temps = [i['temp'] for i in items if i['temp'] is not None]
        hums = [i['humidity'] for i in items if i['humidity'] is not None]
        if not temps and not hums:
            continue
        out[d] = {
            'temp': round(sum(temps) / len(temps), 1) if temps else None,
            'humidity': round(sum(hums) / len(hums), 1) if hums else None,
            'tmax': max(temps) if temps else None,
            'tmin': min(temps) if temps else None,
            # 审计3 P2-3：当日最高湿度。叶片结露/高湿时段才是侵染窗口，判定要用日最高；
            # 以前只产出 tmax 漏了 hmax，棚内高湿病害（灰霉/晚疫/菌核）恒走日均值 →
            # 棚内实测覆盖越好越不报警。
            'hmax': max(hums) if hums else None,
            # 当日温度记录条数：单时段记录只能代表一次观测，不能当日均温用
            'n_temp': len(temps),
            'n_hum': len(hums),
        }
    return out


@router.get('/gdd')
def gdd(batch: str = None, variety: str = None, ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    farm = conn.execute('SELECT lat, lon, greenhouse_delta FROM farms WHERE id=?',
                        (ctx['farm_id'],)).fetchone()
    lat = _num(farm['lat'] if farm else None, 39.9)
    lon = _num(farm['lon'] if farm else None, 116.4)
    delta = _num(farm['greenhouse_delta'] if farm else None, 3.0)
    start_date = None
    plant_date = None
    sowing_date = None
    start_source = ''
    gdd_scale = 1.0
    variety_name = None
    records = []
    if batch:
        row = conn.execute('SELECT start_date, sowing_date FROM batches WHERE id=? AND farm_id=?',
                           (batch, ctx['farm_id'])).fetchone()
        if row:
            plant_date = row['start_date']
            sowing_date = row['sowing_date'] or ''
    if variety:
        vrow = conn.execute('SELECT * FROM varieties WHERE id=? AND farm_id=?',
                            (variety, ctx['farm_id'])).fetchone()
        if vrow:
            variety_name = vrow['name']
            if vrow['plant_date']:
                plant_date = vrow['plant_date']
            if vrow['sowing_date']:
                sowing_date = vrow['sowing_date']
            gdd_scale = _num(vrow['gdd_scale'], 1.0) if vrow['gdd_scale'] not in (None, '') else 1.0
    # 阶段阈值 GROWTH_STAGES 是「从播种」口径（出苗 60 / 两叶一心 180 只在苗床期出现），
    # 所以起算日必须是播种日。没有播种日时才回退到定植日，并明确标记，
    # 由前端提示「未填播种日，积温会少算苗床期 250~350℃·d」。
    if sowing_date:
        start_date = sowing_date
        start_source = 'sowing'
    elif plant_date:
        start_date = plant_date
        start_source = 'plant'
    if batch:
        if variety:
            records = [dict(r) for r in conn.execute(
                'SELECT * FROM stage_records WHERE farm_id=? AND batch_id=? AND variety_id=? ORDER BY actual_date',
                (ctx['farm_id'], batch, variety)).fetchall()]
        else:
            records = [dict(r) for r in conn.execute(
                "SELECT * FROM stage_records WHERE farm_id=? AND batch_id=? AND (variety_id IS NULL OR variety_id='') ORDER BY actual_date",
                (ctx['farm_id'], batch)).fetchall()]
    # 审计 H6：以前 start_date 可能为 None，`_load_env(..., None)` 里 `date >= NULL`
    # 永假 → 棚内实测记录被完全忽略，返回 env_days=0 却毫无提示。
    # 现在把兜底提前到查询之前：没有日期时用今天，至少不会静默丢弃实测数据。
    if not start_date:
        start_date = datetime.date.today().isoformat()
        start_source = 'today'
    env_map = _load_env(conn, ctx['farm_id'], batch, start_date) if batch else {}
    conn.close()
    today = datetime.date.today()
    today_s = today.isoformat()
    temps = _fetch_weather(lat, lon, start_date)
    daily = []
    cum = 0.0
    forecast_cum = 0.0
    all_days = sorted(set(temps.keys()) | set(env_map.keys()))
    for d in all_days:
        if d < start_date:
            continue
        rec = temps.get(d) or {}
        env = env_map.get(d)
        tmax, tmin = rec.get('tmax'), rec.get('tmin')
        if env and env['temp'] is not None:
            if (env.get('n_temp') or 0) >= 2 and env.get('tmax') is not None and env.get('tmin') is not None:
                # ≥2 时段：日最高/最低的平均才是日均温（早中晚实测覆盖昼夜）
                tavg = (env['tmax'] + env['tmin']) / 2.0
                source = '棚内'
            else:
                # 单时段记录只代表一次观测：中午 24℃ 被当日均温会把当日 GDD 虚高 10℃·d 以上。
                # 只展示温度、不计入积温，等当天补齐 ≥2 个时段后自动计入。
                tavg = env['temp']
                source = '棚内单时段'
        else:
            if tmax is None and tmin is None:
                continue
            if tmin is None:
                tavg = tmax
            elif tmax is None:
                tavg = tmin
            else:
                tavg = (tmax + tmin) / 2.0
            tavg += delta
            source = '棚外'
        g = max(0.0, min(tavg, GDD_UPPER) - GDD_BASE)
        if source == '棚内单时段':
            g = 0.0   # 单时段观测不参与积温，防止把正午高温直接当日均温
        # 未来预报的天数单独累加：current_gdd 只能代表「到今天为止」，
        # 把 15 天预报算进「当前积温」会让用户以为苗已经长到那个阶段了。
        # 审计3 P2-2：未来日的 cum 要含预报积温（cum + forecast_cum），阶段推演
        # 才能给出预计日期——以前未来日 cum 冻结在今天的值，predicted 恒 False，
        # 16 天预报算了但从未参与推演。
        if d <= today_s:
            cum += g
            cum_shown = cum
        else:
            forecast_cum += g
            cum_shown = cum + forecast_cum
        daily.append({'date': d, 'tmax': tmax, 'tmin': tmin, 'temp': round(tavg, 1),
                      'source': source, 'gdd': round(g, 1),
                      'cum': round(cum_shown, 1), 'is_forecast': d > today_s})
    # 阶段阈值（应用品种积温系数）
    scaled_stages = [(name, round(thr * gdd_scale, 1)) for name, thr in GROWTH_STAGES]
    # 校准：按阶段顺序找最靠后的实际记录作为基准，反推实际积温
    records_map = {r['stage_name']: r for r in records}
    actual_map = {}
    cal_records = []
    calibration_factor = 1.0
    calibration_base = None
    for name, model_thr in scaled_stages:
        r = records_map.get(name)
        if not r:
            continue
        actual_gdd = None
        for d in daily:
            # 审计3：只在校准里用「已实测」的累计；未来日的 cum 含预报积温，
            # 不能拿去反推实际校准系数
            if not d['is_forecast'] and d['date'] >= r['actual_date']:
                actual_gdd = d['cum']
                break
        if model_thr and actual_gdd is not None:
            factor = actual_gdd / model_thr if model_thr > 0 else 1.0
            actual_map[name] = {'date': r['actual_date'], 'gdd': round(actual_gdd, 1)}
            cal_records.append({'stage': name, 'date': r['actual_date'],
                                'gdd': round(actual_gdd, 1), 'model_gdd': model_thr, 'factor': round(factor, 3)})
            calibration_base = name
    # 稳健校准：以前只用"最靠后的一条记录"当基准，一次记录错就会把后续全部阈值带偏
    # （晚记 10 天 ≈ 成熟期推后 370 GDD）。现在要求 ≥2 条记录、取系数中位数、
    # 并截断到 0.80~1.25，单条记录只作展示不参与校准。
    cal_factors = sorted(c['factor'] for c in cal_records)
    if len(cal_factors) >= 2:
        mid = len(cal_factors) // 2
        median = (cal_factors[mid] if len(cal_factors) % 2
                  else (cal_factors[mid - 1] + cal_factors[mid]) / 2.0)
        calibration_factor = min(max(median, 0.80), 1.25)
    else:
        calibration_factor = 1.0
        calibration_base = None
    base_idx = -1
    if calibration_base:
        for i, (nm, _thr) in enumerate(scaled_stages):
            if nm == calibration_base:
                base_idx = i
                break
    stages = []
    for i, (name, thr) in enumerate(scaled_stages):
        if name in actual_map:
            eff_thr = actual_map[name]['gdd']
            date = actual_map[name]['date']
            reached, predicted, actual, calibrated = True, False, True, True
        else:
            apply_cal = (i > base_idx) and (calibration_factor != 1.0)
            eff_thr = thr * calibration_factor if apply_cal else thr
            date = None
            for d in daily:
                if d['cum'] >= eff_thr:
                    date = d['date']
                    break
            reached = date is not None and date <= today_s
            predicted = date is not None and date > today_s
            actual, calibrated = False, apply_cal
        stages.append({'name': name, 'gdd': round(eff_thr, 1), 'orig_gdd': thr,
                       'date': date, 'reached': reached, 'predicted': predicted,
                       'actual': actual, 'calibrated': calibrated})
    reached_stages = [s for s in stages if s['reached'] or s['actual']]
    pending = [s for s in stages if not (s['reached'] or s['actual'])]
    if not reached_stages:
        current = '未达' + stages[0]['name']
    else:
        current = reached_stages[-1]['name']
        if pending:
            current += ' → ' + pending[0]['name']
    return {
        'lat': lat, 'lon': lon, 'start_date': start_date,
        # start_source: sowing=播种日起算（正确口径）/ plant=未填播种日、退回定植日（少算苗床期）
        'start_source': start_source,
        'sowing_date': sowing_date or '', 'plant_date': plant_date or '',
        'base_temp': GDD_BASE, 'upper_temp': GDD_UPPER, 'greenhouse_delta': delta,
        'gdd_scale': round(gdd_scale, 3), 'variety_id': variety, 'variety_name': variety_name,
        'current_gdd': round(cum, 1),
        'forecast_gdd': round(forecast_cum, 1),
        'today': today_s,
        'current_stage': current, 'stages': stages, 'daily': daily,
        'env_days': sum(1 for d in daily if d['source'] == '棚内'),
        'env_days_single': sum(1 for d in daily if d['source'] == '棚内单时段'),
        'weather_days': sum(1 for d in daily if d['source'] == '棚外'),
        'calibration': {'factor': round(calibration_factor, 3), 'based_on': calibration_base,
                        'records': cal_records,
                        'records_count': len(cal_records),
                        # 单条记录就能把成熟期推后一个多月，前端据此提示置信度
                        'low_confidence': len(cal_records) < 2},
    }


@router.get('/pesticides')
def pesticide_list(ctx: dict = Depends(get_farm_ctx)):
    """农药百科：56 种市售常见农药按防治对象分类，含机理/来历/主治/用法/轮换提示。"""
    return PESTICIDES


@router.get('/pests/names')
def pest_names(ctx: dict = Depends(get_farm_ctx)):
    """50 种病虫害名录 + 每种的详情（背景/危害/病原/条件/传播/特效药），供前端点卡片弹窗。"""
    out = []
    for p in PESTS:
        item = {'name': p['name'], 'category': p['category'], 'pathogen': p.get('pathogen', ''),
                't_range': '%d~%d℃' % (p['tmin'], p['tmax']),
                'h_range': '%d~%d%%' % (p['hmin'], p['hmax']), 'desc': p['desc']}
        detail = PEST_DETAILS.get(p['name'])
        if detail:
            item['sections'] = [list(s) for s in detail['sections']]
            item['drugs'] = [list(d) for d in detail['drugs']]
            item['drug_note'] = detail['note']
        out.append(item)
    return out


@router.get('/pests')
def pests(batch: str = None, ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    farm = conn.execute('SELECT lat, lon, greenhouse_delta FROM farms WHERE id=?',
                        (ctx['farm_id'],)).fetchone()
    lat = _num(farm['lat'] if farm else None, 39.9)
    lon = _num(farm['lon'] if farm else None, 116.4)
    delta = _num(farm['greenhouse_delta'] if farm else None, 3.0)
    today = datetime.date.today()
    start = (today - datetime.timedelta(days=3)).isoformat()
    end = (today + datetime.timedelta(days=7)).isoformat()
    env_map = _load_env(conn, ctx['farm_id'], batch, start, end) if batch else {}
    # 本茬已发现的病害（巡查记录）：只取最近 30 天、且本茬的。
    # 用途是把「田里已经发生了」和「天气模型预测会适合发生」分开呈现——
    # 以前只看天气，棚里已经烂了果也照样报「低风险」，用户没有干预依据。
    occurred = {}
    if batch:
        rows = conn.execute(
            'SELECT pest_name, MAX(date) AS last_date, '
            "MAX(CASE severity WHEN '重' THEN 3 WHEN '中' THEN 2 WHEN '轻' THEN 1 ELSE 0 END) AS sev_rank, "
            'COUNT(*) AS n '
            'FROM pest_scouting WHERE farm_id=? AND batch_id=? AND date>=? '
            'GROUP BY pest_name',
            (ctx['farm_id'], batch, (today - datetime.timedelta(days=30)).isoformat())).fetchall()
        sev_name = {3: '重', 2: '中', 1: '轻', 0: ''}
        for r in rows:
            occurred[r['pest_name']] = {'last_date': r['last_date'],
                                        'severity': sev_name.get(r['sev_rank'], ''),
                                        'records': r['n']}
    conn.close()
    temps, weather_cached, weather_stale, weather_error = _fetch_pest_weather(lat, lon, start)
    day_data = {}
    for d in sorted(set(temps.keys()) | set(env_map.keys())):
        if d < start or d > end:
            continue
        env = env_map.get(d)
        rec = temps.get(d) or {}
        if env and env['temp'] is not None and env['humidity'] is not None:
            # 棚内：用当日实测的最高温（多条记录则取最大）代表白天高温时段
            t_day = env['tmax'] if env.get('tmax') is not None else env['temp']
            # 棚内湿度以当日最高值为准（叶片结露/高湿时段才是侵染窗口）
            h_day = env.get('hmax') if env.get('hmax') is not None else env['humidity']
            # 夜间温度：叶面结露发生在夜间，结露型病害的侵染温度必须看夜间。
            # 棚内有多时段记录时取最低（夜里最冷的那次）；只有单条记录时它就是夜温近似。
            t_night = env['tmin'] if env.get('tmin') is not None else env['temp']
            day_data[d] = {'t': t_day, 't_night': t_night, 'h': h_day, 'h_mean': env['humidity'],
                           'is_leaf_wet': bool(env.get('hmax') is not None and env['hmax'] >= 90),
                           'source': '棚内'}
        elif (rec.get('tmax') is not None and rec.get('tmin') is not None
              and rec.get('hmax') is not None and rec.get('hmin') is not None):
            # 棚外回退：温度 + 增温；湿度不能只加温度不加湿——
            # 封闭拱棚夜间比外界高 8~10 个百分点是侵染的前提条件。
            hmax_in = min(100.0, rec['hmax'] + GREENHOUSE_HUMIDITY_DELTA)
            hmin_in = min(100.0, rec['hmin'] + GREENHOUSE_HUMIDITY_DELTA)
            t_mean_in = (rec['tmax'] + rec['tmin']) / 2.0 + delta
            # 夜间近似：棚外最低温 + 棚内增温（拱棚夜间保温，比外界高 2~4℃）
            t_night_in = rec['tmin'] + max(2.0, delta)
            day_data[d] = {'t': t_mean_in,
                           't_night': t_night_in,
                           'h': hmax_in,
                           'h_mean': (hmax_in + hmin_in) / 2.0,
                           'is_leaf_wet': hmax_in >= 90,
                           'source': '棚外'}
    if not day_data:
        from fastapi import HTTPException
        raise HTTPException(502, '气象数据获取失败' + ('：' + weather_error if weather_error else ''))
    actual_days = sum(1 for x in day_data.values() if x['source'] == '棚内')
    days_sorted = sorted(day_data)
    tavg = sum(x['t'] for x in day_data.values()) / len(day_data)
    havg = sum(x['h'] for x in day_data.values()) / len(day_data)
    out = []
    for p in PESTS:
        # 逐日判定温度与湿度。三类湿度口径（见 PESTS 的 humidity_basis 注释）：
        #   night → 夜间结露型：温度看夜间温度（白天棚温高反而抑制），湿度看日最高湿
        #   day   → 白天湿润型：温度看日最高温，湿度看日最高湿
        #   mean  → 干燥型：温度看日均温，湿度看日均湿（上限约束为主）
        #   none  → 与湿度无因果（病毒病看媒介昆虫、生理性看温度）：只看温度
        basis = p.get('humidity_basis') or ('day' if p['hmin'] >= 80 else 'mean')
        flags = []
        for d in days_sorted:
            x = day_data[d]
            if basis == 'night':
                t_use = x.get('t_night', x['t'])
                ok_h = x['h'] >= p['hmin'] and x['h'] <= p['hmax']
            elif basis == 'mean':
                t_use = x['t']
                ok_h = p['hmin'] <= x['h_mean'] <= p['hmax']
            elif basis == 'none':
                t_use = x['t']
                ok_h = True
            else:   # 'day'
                t_use = x['t']
                ok_h = x['h'] >= p['hmin'] and x['h'] <= p['hmax']
            ok_t = p['tmin'] <= t_use <= p['tmax']
            flags.append(1 if (ok_t and ok_h) else 0)
        suitable_days = sum(flags)
        longest = _longest_run(flags)

        # 低温高湿加分项：结露型病害在「夜间 10~20℃ + 叶面湿润」时风险显著高于
        # 单纯落在宽温区间的日子。冬春棚这正是最常见、也最该干预的组合，单独提到「中」。
        low_wet_days = 0
        if basis == 'night':
            low_wet_days = sum(
                1 for d in days_sorted
                if day_data[d]['is_leaf_wet']
                and 10 <= day_data[d].get('t_night', day_data[d]['t']) <= 20
                and p['tmin'] <= day_data[d].get('t_night', day_data[d]['t']) <= p['tmax'])

        # 风险分级：连续 ≥3 天为高（真菌/卵菌侵染需要持续适期），连续 ≥2 天为中，
        # 单日只作为提示不算中——以前「1 天就报中」会一次刷出十几个中风险，造成报警疲劳。
        if longest >= 3 or suitable_days >= 5:
            risk = '高'
        elif longest >= 2 or suitable_days >= 3:
            risk = '中'
        elif low_wet_days >= 2:
            risk = '中'   # 低温高湿已持续两天：先报中，提示放风降湿
        else:
            risk = '低'
        # 已发现 = 硬事实，不能因为天气模型算「低」就从列表里消失。
        # 注意：不改 ``risk`` 的业务含义（risk 仍表示「天气有多适合发病」），
        # 另给 ``occurred`` 事实字段，并在此处把展示风险抬到「中」的下限，
        # 避免前端默认「只显示中/高」把已发生的病害藏起来。
        hit = occurred.get(p['name'])
        if hit:
            risk = '中' if risk == '低' else risk
        out.append({'name': p['name'], 'category': p['category'], 'pathogen': p.get('pathogen', ''),
                    'risk': risk, 'suitable_days': suitable_days, 'consecutive_days': longest,
                    'low_wet_days': low_wet_days,
                    'occurred': bool(hit),
                    'occurred_last_date': hit['last_date'] if hit else '',
                    'occurred_severity': hit['severity'] if hit else '',
                    'occurred_records': hit['records'] if hit else 0,
                    't_range': '%d~%d℃' % (p['tmin'], p['tmax']),
                    'h_range': '%d~%d%%' % (p['hmin'], p['hmax']),
                    'h_basis': {'night': '日最高/夜间温度', 'day': '日最高', 'mean': '日均',
                                'none': '不判湿度'}[basis],
                    'desc': p['desc'], 'note': p.get('note') or ''})
    order = {'高': 0, '中': 1, '低': 2}
    out.sort(key=lambda x: order[x['risk']])
    wet_days = sum(1 for x in day_data.values() if x['is_leaf_wet'])
    return {
        'tavg': round(tavg, 1), 'havg': round(havg, 1),
        'greenhouse_delta': delta, 'today': today.isoformat(), 'days': len(day_data),
        'actual_days': actual_days, 'forecast_days': len(day_data) - actual_days,
        # 让使用者能看懂"为什么没报警"：高湿天数够不够、温度对不对
        'leaf_wet_days': wet_days,
        'h_basis': '结露型病害看夜间温度 + 日最高湿度；干燥型用日均湿度；病毒/生理性病害不判湿度',
        'humidity_delta': GREENHOUSE_HUMIDITY_DELTA,
        'trace': [{'date': d, 't': round(day_data[d]['t'], 1),
                   't_night': round(day_data[d].get('t_night', day_data[d]['t']), 1),
                   'h_max': round(day_data[d]['h'], 1),
                   'h_mean': round(day_data[d]['h_mean'], 1),
                   'leaf_wet': day_data[d]['is_leaf_wet'],
                   'source': day_data[d]['source']} for d in days_sorted],
        'lat': lat, 'lon': lon, 'pests': out,
        'weather_cached': weather_cached, 'weather_stale': weather_stale,
        'weather_error': weather_error,
    }

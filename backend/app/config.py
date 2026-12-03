# -*- coding: utf-8 -*-
"""路径与密钥配置"""
import os
import secrets

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # backend/
DATA_DIR = os.environ.get('TOMATO_DATA_DIR') or os.path.join(BASE_DIR, 'data')
UPLOAD_DIR = os.environ.get('TOMATO_UPLOAD_DIR') or os.path.join(DATA_DIR, 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)
# 数据库路径可覆盖：测试用临时库，生产保持默认。
# 之前只有后端/data/tomato.db 一个写死的位置，测试只能跑在真实库上——
# 冒烟脚本改一次数据就是改一次生产数据。
DB_PATH = os.environ.get('TOMATO_DB_PATH') or os.path.join(DATA_DIR, 'tomato.db')

# 首个管理员引导：全新数据库允许匿名注册第一个账号（自动成为管理员）
# 公网部署务必保持关闭（0），用 create_admin.py 在服务器上直接创建管理员，避免被抢注
BOOTSTRAP_OPEN = os.environ.get('TOMATO_BOOTSTRAP_OPEN', '0') == '1'

# 调试模式：开启 /docs 与 /openapi.json（生产关闭，避免接口信息泄露）
DEBUG = os.environ.get('TOMATO_DEBUG', '0') == '1'

# CORS 来源：默认不启用跨源（同源反代/本地 Vite 代理都不需要 CORS）。
# 只有前后端确实分域部署时，才显式配置逗号分隔的来源列表。
_CORS = os.environ.get('TOMATO_CORS_ORIGINS', '')
CORS_ORIGINS = [o.strip() for o in _CORS.split(',') if o.strip()]

# 前端构建产物目录（存在则由后端直接托管 SPA，部署只需反代一个端口）
STATIC_DIR = os.environ.get('TOMATO_STATIC_DIR') or \
    os.path.join(os.path.dirname(BASE_DIR), 'frontend', 'dist')

# 弱密钥检测（占位符/常见弱值），启动时告警
_WEAK_SECRETS = {
    'please-change-me', 'please-change-me-to-a-long-random-string', 'change-me',
    'secret', 'tomato', '123456',
}
JWT_SECRET_IS_WEAK = (
    os.environ.get('TOMATO_JWT_SECRET', '') in _WEAK_SECRETS
    or (os.environ.get('TOMATO_JWT_SECRET', '') != '' and len(os.environ.get('TOMATO_JWT_SECRET', '')) < 16)
)

# JWT 密钥：优先环境变量 TOMATO_JWT_SECRET，否则首次自动生成并保存到 data/secret.key
_SECRET_FILE = os.path.join(DATA_DIR, 'secret.key')


def harden_file(path, mode=0o600):
    """把敏感文件权限收紧到 mode；失败只告警不阻断启动。

    审计 2026-11-29 P2-1：之前只有「新建」路径用 0600（os.open 的 mode 参数），
    已存在的 secret.key 是直接 open() 读取的，权限保持 0644 不变——修复从未作用到
    存量部署。而 0644 的 JWT 签名密钥在多用户主机上可被同机账号读取，
    攻击者据此离线伪造任意用户（含 admin）的 token。

    这里对**已存在**的文件也补 chmod；容器里数据目录是宿主机挂载卷，
    属主可能与容器内 uid 不一致，chmod 失败不能拖垮启动，故只记警告。
    """
    try:
        os.chmod(path, mode)
    except OSError:
        try:
            from .logging_setup import get_logger
            get_logger('tomato.config').warning(
                '无法收紧 %s 的权限（目标 %o），请手工执行 chmod %o %s',
                path, mode, mode, path)
        except Exception:
            pass


def _load_secret():
    env = os.environ.get('TOMATO_JWT_SECRET')
    if env:
        return env
    if os.path.exists(_SECRET_FILE):
        with open(_SECRET_FILE, 'r', encoding='utf-8') as f:
            s = f.read().strip()
        if s:
            # 存量文件也要收紧权限，否则上面的加固只对新建实例生效
            harden_file(_SECRET_FILE, 0o600)
            return s
    s = secrets.token_hex(32)
    # 审计3 P3：JWT 密钥按 0644 落盘，多用户主机上同机账号可读 → 可伪造任意用户
    # token。显式 0600（open() 的 mode 参数受 umask 影响，这里用 os.open 保证）。
    fd = os.open(_SECRET_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(s)
    harden_file(_SECRET_FILE, 0o600)
    return s


JWT_SECRET = _load_secret()
# 自动/手工 secret.key 也要满足最小长度，避免把弱密钥文件拷进部署目录
JWT_SECRET_IS_WEAK = JWT_SECRET_IS_WEAK or len(JWT_SECRET) < 32
ACCESS_TTL = 60 * 30          # access token 30 分钟
REFRESH_TTL = 60 * 60 * 24 * 7  # refresh token 7 天
MEDIA_TTL = 60 * 60 * 12      # 图片/视频访问 token 12 小时（不用于接口鉴权）

# Cookie 安全属性：
#   auto（默认）—— 请求走 HTTPS（含反代 X-Forwarded-Proto: https）时加 Secure，
#                  否则不加（裸机 HTTP 部署时加了 Secure 浏览器根本不回传，登录会静默失效）
#   1 / 0       —— 强制开 / 关
COOKIE_SECURE = os.environ.get('TOMATO_COOKIE_SECURE', 'auto').strip().lower()

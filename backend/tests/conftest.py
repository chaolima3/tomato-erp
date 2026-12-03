# -*- coding: utf-8 -*-
"""pytest 公共夹具。

关键点：**测试永远不碰生产库**。
TOMATO_DB_PATH / TOMATO_DATA_DIR / TOMATO_UPLOAD_DIR 必须在导入 app 之前设好，
config.py 在导入时就会读这些变量并建目录。
"""
import os
import tempfile

import pytest

# ---- 必须在 import app 之前设置 ----
_TMP = tempfile.mkdtemp(prefix='tomato_test_')
os.environ['TOMATO_DATA_DIR'] = _TMP
os.environ['TOMATO_UPLOAD_DIR'] = os.path.join(_TMP, 'uploads')
os.environ['TOMATO_DB_PATH'] = os.path.join(_TMP, 'test.db')
os.environ['TOMATO_JWT_SECRET'] = 'test_only_secret_0123456789abcdef0123456789'
os.environ['TOMATO_BOOTSTRAP_OPEN'] = '0'
os.environ['TOMATO_DEBUG'] = '0'
os.environ['TOMATO_CORS_ORIGINS'] = ''

import sys  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from starlette.testclient import TestClient  # noqa: E402

from app import db, security  # noqa: E402
from app.main import app  # noqa: E402

OWNER_PW = 'Owner#2026Test'
EDITOR_PW = 'Editor#2026Test'
VIEWER_PW = 'Viewer#2026Test'


@pytest.fixture(scope='session', autouse=True)
def _init_db():
    db.init_db()


@pytest.fixture(scope='session')
def farm_id():
    return 'ab6ef96d39994a75b4a915a689a3409e'


@pytest.fixture(scope='session')
def accounts():
    """建三个角色账号 + 一个农场 + 成员关系。返回 {角色: (id, username, password)}。"""
    conn = db.get_conn()
    try:
        import datetime
        import uuid
        now = datetime.datetime.now().isoformat(timespec='seconds')
        for username, password, role in (('farmowner', OWNER_PW, 'admin'),
                                         ('editor01', EDITOR_PW, 'worker'),
                                         ('viewer01', VIEWER_PW, 'worker')):
            conn.execute("INSERT INTO users(id,username,password_hash,created_at,role) VALUES(?,?,?,?,?)",
                         (uuid.uuid4().hex, username, security.hash_password(password), now, role))
        conn.execute("INSERT INTO farms(id,name,area,lat,lon,greenhouse_delta,created_at) "
                     "VALUES(?,?,?,?,?,?,?)",
                     ('ab6ef96d39994a75b4a915a689a3409e', '测试农场', 1.0, 39.9, 116.4, 3.0, now))
        # 用刚插入的真实 id 建成员关系
        rows = {r['username']: r['id'] for r in conn.execute('SELECT id,username FROM users')}
        conn.execute('INSERT INTO farm_members(user_id,farm_id,role) VALUES(?,?,?)',
                     (rows['farmowner'], 'ab6ef96d39994a75b4a915a689a3409e', 'owner'))
        conn.execute('INSERT INTO farm_members(user_id,farm_id,role) VALUES(?,?,?)',
                     (rows['editor01'], 'ab6ef96d39994a75b4a915a689a3409e', 'editor'))
        conn.execute('INSERT INTO farm_members(user_id,farm_id,role) VALUES(?,?,?)',
                     (rows['viewer01'], 'ab6ef96d39994a75b4a915a689a3409e', 'viewer'))
        conn.commit()
        return {
            'owner': (rows['farmowner'], 'farmowner', OWNER_PW),
            'editor': (rows['editor01'], 'editor01', EDITOR_PW),
            'viewer': (rows['viewer01'], 'viewer01', VIEWER_PW),
        }
    finally:
        conn.close()


@pytest.fixture()
def client():
    """每个用例一个干净的客户端：Cookie 不跨用例残留，登录态互不污染。"""
    return TestClient(app)


def login(client, username, password, farm='ab6ef96d39994a75b4a915a689a3409e'):
    """登录并返回该客户端的会话（Cookie 已在 client 上）。"""
    r = client.post('/api/auth/login', json={'username': username, 'password': password},
                    headers={'X-Farm-Id': farm})
    assert r.status_code == 200, r.text
    return r


def csrf_of(client):
    """从客户端 Cookie 里取 CSRF 双提交令牌。

    注意：httpx 的 ``client.cookies`` 迭代出来的是 cookie **名**（字符串），
    Cookie 对象要从 ``client.cookies.jar`` 里取。
    """
    for c in client.cookies.jar:
        if c.name == 'tomato_csrf':
            return c.value
    return ''


def auth_headers(client, farm='ab6ef96d39994a75b4a915a689a3409e'):
    """写操作必须带的两个头：X-Farm-Id 与 X-CSRF-Token。"""
    return {'X-Farm-Id': farm, 'X-CSRF-Token': csrf_of(client)}

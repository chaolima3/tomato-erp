# -*- coding: utf-8 -*-
"""登录限速回归（审计 2026-12-02 P2-16：防爆破核心机制此前零测试覆盖）。

覆盖：IP+用户名双维度失败锁定、成功登录清零、超长 username 被模型上限拦截
（审计 2026-12-02 P2-2）、限速键截断后功能正常。用例结束后清空进程内计数器，
避免污染同 session 的其它登录测试。
"""
import pytest

import app.main as main_mod

from .conftest import OWNER_PW

PROBE_USER = 'ratelimit_probe_user'


def _try(client, username='farmowner', password='wrong-password'):
    return client.post('/api/auth/login',
                       json={'username': username, 'password': password},
                       headers={'X-Farm-Id': 'ab6ef96d39994a75b4a915a689a3409e'})


@pytest.fixture(autouse=True)
def _clean_rate_limit():
    yield
    with main_mod._fail_lock:
        main_mod._failures.clear()


def test_fifth_failure_locks(client):
    """连续 5 次失败后，同 IP+用户名的第 6 次尝试 429。"""
    for _ in range(main_mod._FAIL_MAX):
        assert _try(client, PROBE_USER).status_code in (400, 401)
    r = _try(client, PROBE_USER)
    assert r.status_code == 429
    assert '尝试次数过多' in r.json()['detail']


def test_success_login_clears_counter(client, accounts):
    """连续失败后正确登录 → 该用户名的失败计数清零，可再正常失败 4 次才锁定。

    语义说明：成功登录只清「登录成功那个用户名」的键，其它用户名的失败计数
    不受影响——受害者登录不能替攻击者清爆破计数，这是防爆破的正确行为。
    """
    for _ in range(main_mod._FAIL_MAX - 1):
        assert _try(client).status_code in (400, 401)
    assert _try(client, 'farmowner', OWNER_PW).status_code == 200
    for _ in range(main_mod._FAIL_MAX - 1):
        assert _try(client).status_code in (400, 401)


def test_oversized_username_rejected_by_model(client):
    """审计 2026-12-02 P2-2：65+ 字符 username 被 max_length=64 拦截（422），
    不再进入限速键，超长字段无法撑大 _failures。"""
    r = _try(client, 'u' * 65)
    assert r.status_code == 422
    with main_mod._fail_lock:
        assert not any(k.endswith('u' * 65) for k in main_mod._failures)


def test_fail_key_truncated_to_64(client):
    """防御纵深：即便绕过模型校验，_fail_key 也把用户名截断到 64 字符。"""
    key = main_mod._fail_key(type('R', (), {'client': None})(), 'u' * 100)
    assert key.endswith('u' * 64)
    assert len(key.split('|', 1)[1]) == 64


def test_windowed_failures_expire(client):
    """窗口外的失败计数不参与判定：把时间戳拨出窗口后应可继续尝试。"""
    for _ in range(main_mod._FAIL_MAX):
        assert _try(client, PROBE_USER).status_code in (400, 401)
    key = main_mod._fail_key(
        type('R', (), {'client': type('C', (), {'host': 'testclient'})()})(), PROBE_USER)
    with main_mod._fail_lock:
        arr = main_mod._failures.get(key)
        assert arr, '失败计数应已写入'
        main_mod._failures[key] = [t - main_mod._FAIL_WINDOW - 1 for t in arr]
    assert _try(client, PROBE_USER).status_code in (400, 401)
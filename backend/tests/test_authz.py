# -*- coding: utf-8 -*-
"""授权矩阵：角色读写边界、字段级脱敏、农场隔离。

这些用例直接对应审计报告里的活体越权测试，改成可重复执行的回归。
"""
import pytest

from .conftest import auth_headers


@pytest.fixture()
def owner_client(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    return client


@pytest.fixture()
def editor_client(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['editor'][1], 'password': accounts['editor'][2]})
    return client


@pytest.fixture()
def viewer_client(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['viewer'][1], 'password': accounts['viewer'][2]})
    return client


# ---------------- 读权限 ----------------

def test_viewer_cannot_read_financial_data(viewer_client, farm_id):
    r = viewer_client.get('/api/expenses', headers={'X-Farm-Id': farm_id})
    assert r.status_code == 403


def test_editor_cannot_read_financial_data(editor_client, farm_id):
    r = editor_client.get('/api/expenses', headers={'X-Farm-Id': farm_id})
    assert r.status_code == 403


def test_owner_can_read_financial_data(owner_client, farm_id):
    r = owner_client.get('/api/expenses', headers={'X-Farm-Id': farm_id})
    assert r.status_code == 200


# ---------------- 写权限 ----------------

def test_viewer_cannot_create_daily_record(viewer_client, farm_id):
    r = viewer_client.post('/api/logs',
                           json={'date': '2026-01-01', 'type': '其他', 'detail': 'x'},
                           headers=auth_headers(viewer_client, farm_id))
    assert r.status_code == 403


def test_editor_can_create_daily_record(editor_client, farm_id):
    r = editor_client.post('/api/logs',
                           json={'date': '2026-01-01', 'type': '其他', 'detail': 'editor-probe'},
                           headers=auth_headers(editor_client, farm_id))
    assert r.status_code == 200, r.text


def test_editor_cannot_create_financial_record(editor_client, farm_id):
    r = editor_client.post('/api/expenses',
                           json={'date': '2026-01-01', 'category': '其他', 'item': 'x', 'amount': 1},
                           headers=auth_headers(editor_client, farm_id))
    assert r.status_code == 403


def test_owner_can_create_financial_record(owner_client, farm_id):
    r = owner_client.post('/api/expenses',
                          json={'date': '2026-01-01', 'category': '其他', 'item': 'owner-probe',
                                'amount': 1},
                          headers=auth_headers(owner_client, farm_id))
    assert r.status_code == 200, r.text


# ---------------- 字段级脱敏 ----------------

def test_editor_harvest_list_hides_price(editor_client, farm_id):
    r = editor_client.get('/api/harvests', headers={'X-Farm-Id': farm_id})
    assert r.status_code == 200
    for row in r.json():
        assert 'price' not in row
        assert 'customer' not in row


def test_editor_usage_list_hides_amount(editor_client, farm_id):
    r = editor_client.get('/api/usages', headers={'X-Farm-Id': farm_id})
    assert r.status_code == 200
    for row in r.json():
        assert 'amount' not in row
        assert 'price' not in row


def test_editor_inventory_hides_price(editor_client, farm_id):
    r = editor_client.get('/api/inventory', headers={'X-Farm-Id': farm_id})
    assert r.status_code == 200
    for row in r.json():
        assert 'price' not in row


# ---------------- 删除权限 ----------------

def test_viewer_cannot_delete(viewer_client, farm_id):
    r = viewer_client.delete('/api/logs/nonexistent', headers=auth_headers(viewer_client, farm_id))
    assert r.status_code == 403


def test_editor_can_delete_own_record(editor_client, farm_id):
    r = editor_client.post('/api/logs',
                           json={'date': '2026-01-01', 'type': '其他', 'detail': 'to-delete'},
                           headers=auth_headers(editor_client, farm_id))
    assert r.status_code == 200, r.text
    rid = r.json()['id']
    d = editor_client.delete('/api/logs/' + rid, headers=auth_headers(editor_client, farm_id))
    assert d.status_code == 200


# ---------------- 农场隔离 ----------------

def test_non_admin_cannot_access_other_farm(editor_client):
    r = editor_client.get('/api/logs', headers={'X-Farm-Id': 'de' * 16})
    assert r.status_code == 403


def test_malformed_farm_id_is_404(editor_client):
    r = editor_client.get('/api/logs', headers={'X-Farm-Id': '..'})
    assert r.status_code == 404


def test_missing_farm_header_is_400(editor_client):
    r = editor_client.get('/api/logs')
    assert r.status_code == 400


def test_admin_cannot_use_nonexistent_farm(owner_client):
    r = owner_client.get('/api/logs', headers={'X-Farm-Id': 'ab' * 16})
    assert r.status_code == 404


def test_admin_cannot_use_path_traversal_farm_id(owner_client):
    r = owner_client.get('/api/logs', headers={'X-Farm-Id': '../../etc'})
    assert r.status_code == 404


# ---------------- 成员管理 ----------------

def test_non_admin_cannot_list_accounts(editor_client):
    assert editor_client.get('/api/admin/accounts').status_code == 403


def test_admin_can_list_accounts(owner_client):
    assert owner_client.get('/api/admin/accounts').status_code == 200

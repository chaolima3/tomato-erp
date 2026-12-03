# -*- coding: utf-8 -*-
"""2026-11-30 复审回归：会话吊销、财务媒体、育种表清理、CSRF/CORS。"""
import io
import uuid
import zipfile

import pytest
from starlette.testclient import TestClient

from app import db
from app.main import app

from .conftest import auth_headers


@pytest.fixture()
def owner_client(client, accounts):
    r = client.post('/api/auth/login',
                    json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture()
def viewer_client(client, accounts):
    r = client.post('/api/auth/login',
                    json={'username': accounts['viewer'][1], 'password': accounts['viewer'][2]})
    assert r.status_code == 200, r.text
    return client


def _upload_png(owner_client, farm_id, expense_id=''):
    png = b'\x89PNG\r\n\x1a\n' + b'0' * 32
    params = {'type': 'image', 'filename': 'receipt.png'}
    if expense_id:
        params['expense'] = expense_id
    r = owner_client.post('/api/media/upload', params=params, content=png,
                          headers={**auth_headers(owner_client, farm_id),
                                   'Content-Type': 'application/octet-stream'})
    assert r.status_code == 200, r.text
    return r.json()


def test_financial_media_is_hidden_from_non_owner(owner_client, accounts, farm_id):
    expense_id = uuid.uuid4().hex
    conn = db.get_conn()
    try:
        conn.execute('INSERT INTO expenses(id,farm_id,date,category,item,amount) VALUES(?,?,?,?,?,?)',
                     (expense_id, farm_id, '2026-01-01', '其他', 'owner-only-receipt', 123))
        conn.commit()
    finally:
        conn.close()

    media = _upload_png(owner_client, farm_id, expense_id)
    with TestClient(app) as viewer:
        login = viewer.post('/api/auth/login',
                            json={'username': accounts['viewer'][1], 'password': accounts['viewer'][2]})
        assert login.status_code == 200, login.text
        assert viewer.get('/api/expenses', headers={'X-Farm-Id': farm_id}).status_code == 403

        listed = viewer.get('/api/media', headers={'X-Farm-Id': farm_id})
        assert listed.status_code == 200
        assert all(str(row.get('expense_id') or '') != expense_id for row in listed.json())

        token = login.json()['media_token']
        denied = viewer.get(media['path'] + '?t=' + token)
        assert denied.status_code == 403


def test_logout_revokes_access_refresh_and_media(owner_client, farm_id):
    login = owner_client.post('/api/auth/login',
                              json={'username': 'farmowner', 'password': 'Owner#2026Test'})
    media_token = login.json()['media_token']
    media = _upload_png(owner_client, farm_id)
    cookies = {c.name: c.value for c in owner_client.cookies.jar}
    old_access, old_refresh = cookies['tomato_access'], cookies['tomato_refresh']

    assert owner_client.post('/api/auth/logout', headers=auth_headers(owner_client, farm_id)).status_code == 200
    assert owner_client.get('/api/auth/me', headers={'Authorization': 'Bearer ' + old_access}).status_code == 401
    assert owner_client.get(media['path'] + '?t=' + media_token).status_code == 401

    with TestClient(app) as replay:
        r = replay.post('/api/auth/refresh', json={'refresh_token': old_refresh})
        assert r.status_code == 401


def test_refresh_rotation_rejects_reuse(owner_client):
    cookies = {c.name: c.value for c in owner_client.cookies.jar}
    old_access, old_refresh = cookies['tomato_access'], cookies['tomato_refresh']
    first = owner_client.post('/api/auth/refresh', json={})
    assert first.status_code == 200, first.text
    assert owner_client.get('/api/auth/me').status_code == 200
    assert owner_client.get('/api/auth/me', headers={'Authorization': 'Bearer ' + old_access}).status_code == 401

    with TestClient(app) as replay:
        r = replay.post('/api/auth/refresh', json={'refresh_token': old_refresh})
        assert r.status_code == 401


def test_register_with_cookie_requires_csrf(owner_client):
    body = {'username': 'csrf_probe_' + uuid.uuid4().hex[:8], 'password': 'CsrfProbe#2026'}
    assert owner_client.post('/api/auth/register', json=body).status_code == 403
    assert owner_client.post('/api/auth/register', json=body,
                             headers=auth_headers(owner_client)).status_code == 200


def test_empty_cors_does_not_allow_development_origin(client):
    r = client.options('/api/auth/me', headers={
        'Origin': 'http://localhost:5173',
        'Access-Control-Request-Method': 'GET',
    })
    assert 'access-control-allow-origin' not in r.headers


def test_breeding_tables_are_cleared_deleted_and_exported(owner_client):
    farm = owner_client.post('/api/farms', json={'name': '育种清理回归农场'},
                             headers=auth_headers(owner_client)).json()
    fid = farm['id']
    conn = db.get_conn()
    try:
        conn.execute('INSERT INTO breeding_lines(id,farm_id,name) VALUES(?,?,?)',
                     (uuid.uuid4().hex, fid, 'line'))
        conn.execute('INSERT INTO breeding_crosses(id,farm_id,name) VALUES(?,?,?)',
                     (uuid.uuid4().hex, fid, 'cross'))
        conn.execute('INSERT INTO breeding_selections(id,farm_id) VALUES(?,?)',
                     (uuid.uuid4().hex, fid))
        conn.execute('INSERT INTO breeding_goals(id,farm_id,name) VALUES(?,?,?)',
                     (uuid.uuid4().hex, fid, 'goal'))
        conn.commit()
    finally:
        conn.close()

    exported = owner_client.get('/api/export/all', headers={'X-Farm-Id': fid})
    assert exported.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exported.content)) as z:
        names = set(z.namelist())
    for table in ('breeding_lines', 'breeding_crosses', 'breeding_selections', 'breeding_goals'):
        assert table + '.csv' in names

    cleared = owner_client.post('/api/clear', headers=auth_headers(owner_client, fid))
    assert cleared.status_code == 200, cleared.text
    deleted = owner_client.delete('/api/farms/' + fid, headers=auth_headers(owner_client, fid))
    assert deleted.status_code == 200, deleted.text

    conn = db.get_conn()
    try:
        for table in ('breeding_lines', 'breeding_crosses', 'breeding_selections', 'breeding_goals'):
            assert conn.execute('SELECT COUNT(*) FROM ' + table + ' WHERE farm_id=?', (fid,)).fetchone()[0] == 0
    finally:
        conn.close()

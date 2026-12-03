# -*- coding: utf-8 -*-
"""操作审计：记录写操作（谁在哪个农场改了什么）。

保留策略：**不自动清理**。以前设计成「每农场保留最近 2000 条」，但任何低权账号
都能用大量无害写把早期证据挤出窗口，等于给越权者提供擦除手段。
需要归档时请自行按 created_at 导出后另存，不要在这里加自动删除。
"""
import datetime
import uuid

from fastapi import APIRouter, Depends

from . import db
from .deps import get_current_user, get_farm_ctx, require_owner, require_site_admin

router = APIRouter(prefix='/api')


def record(farm_id, user_id, username, action, resource, resource_id,
           status, detail, ip, scope='farm'):
    """写一条审计记录。

    scope='farm'：农场内写操作，farm_id 必填，农场主在自己农场的审计页里看。
    scope='site' ：站点级操作（管理员重置成员密码、删号），farm_id 为空，
                   只有站点管理员能在 /api/admin/audit_logs 里看到。

    审计 2026-11-29 P1-1：过去这里对 farm_id 为空直接 return，而站点管理员
    操作恰好不经过 get_farm_ctx，于是「管理员重置密码」这类最敏感的操作
    一条痕迹都不留。
    """
    if scope != 'site' and not farm_id:
        return
    conn = db.get_conn()
    try:
        conn.execute(
            'INSERT INTO audit_logs(id,farm_id,user_id,username,action,resource,resource_id,'
            'status,detail,ip,scope,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
            (uuid.uuid4().hex, farm_id or '', user_id or '', username or '', action, resource,
             resource_id or '', int(status), detail or '', ip or '', scope,
             datetime.datetime.now().isoformat(timespec='seconds')))
        # 不自动删除审计记录：低权账号可通过大量无害写把早期证据挤出 2000 条窗口
        conn.commit()
    finally:
        conn.close()


@router.get('/audit_logs')
def list_logs(limit: int = 200, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    limit = min(max(int(limit or 200), 1), 1000)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM audit_logs WHERE farm_id=? AND COALESCE(scope,'farm')='farm' "
            'ORDER BY rowid DESC LIMIT ?', (ctx['farm_id'], limit)).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


@router.get('/admin/audit_logs')
def list_site_logs(limit: int = 200, user: dict = Depends(get_current_user)):
    """站点级审计：管理员账号变更等不归属任何农场的操作记录（仅站点管理员）。"""
    require_site_admin(user)
    limit = min(max(int(limit or 200), 1), 1000)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM audit_logs WHERE COALESCE(scope,'farm')='site' "
            'ORDER BY rowid DESC LIMIT ?', (limit,)).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]

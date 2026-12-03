# -*- coding: utf-8 -*-
"""图片/视频上传与管理

相对基础实现的加固：
- 扩展名白名单 + 100MB 大小限制
- 文件按农场分目录存储，路径服务端生成（不可控）
- 访问文件需带 access token（?t=），防未授权下载
"""
import datetime
import os
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from . import db, security
from .config import UPLOAD_DIR
from .deps import get_farm_ctx, is_owner_ctx, require_writer
from .logging_setup import get_logger

log = get_logger('tomato.media')

router = APIRouter(prefix='/api')
file_router = APIRouter()

MEDIA_MIME = {
    '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png',
    '.gif': 'image/gif', '.webp': 'image/webp', '.bmp': 'image/bmp',
    '.mp4': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime',
}
ALLOWED_EXTS = set(MEDIA_MIME.keys())
MAX_SIZE = 100 * 1024 * 1024  # 100MB
MIME_TO_EXT = {
    'image/jpeg': '.jpg', 'image/png': '.png', 'image/gif': '.gif',
    'image/webp': '.webp', 'image/bmp': '.bmp',
    'video/mp4': '.mp4', 'video/webm': '.webm', 'video/quicktime': '.mov',
}


def sniff_media(head):
    """按文件头判断真实类型，返回 MIME 或 None。

    审计 16.4：以前只信扩展名，任意字节改名 .png 就能上传，并被当作 image/jpeg 回放。
    """
    head = head or b''
    if head.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if head.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if head[:6] in (b'GIF87a', b'GIF89a'):
        return 'image/gif'
    if head.startswith(b'BM'):
        return 'image/bmp'
    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
        return 'image/webp'
    if head[4:8] == b'ftyp':
        return 'video/quicktime' if head[8:12] == b'qt  ' else 'video/mp4'
    if head.startswith(b'\x1a\x45\xdf\xa3'):
        return 'video/webm'
    return None


def media_dir(farm_id):
    """农场媒体目录。farm_id 直接参与路径拼接，一律按 uuid 格式收口（审计3 P1-1）：
    `os.path.basename('..') == '..'`，靠 basename 防不住 `..`。"""
    if not re.fullmatch(r'[0-9a-f]{32}', str(farm_id or '')):
        raise HTTPException(404, 'not found')
    return os.path.join(UPLOAD_DIR, farm_id)


@router.get('/media')
def list_media(batch: str = None, limit: int = 0, offset: int = 0,
               ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    sql = 'SELECT * FROM media WHERE farm_id=?'
    args = [ctx['farm_id']]
    if batch:
        sql += ' AND batch_id=?'
        args.append(batch)
    # 财务凭证（开销/收入/采购）只允许农场主查看；编辑/只读成员不能通过
    # 媒体列表绕过 /expenses、/incomes 的字段级财务权限。
    if not is_owner_ctx(ctx):
        sql += " AND COALESCE(expense_id,'')='' AND COALESCE(income_id,'')='' AND COALESCE(inv_id,'')=''"
    sql += ' ORDER BY rowid'
    if limit and int(limit) > 0:
        sql += ' LIMIT ? OFFSET ?'
        args += [min(int(limit), 5000), max(int(offset or 0), 0)]
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.post('/media/upload')
async def upload(request: Request, ctx: dict = Depends(get_farm_ctx),
                 batch: str = '', type: str = 'image', filename: str = '',
                 note: str = '', log: str = '', expense: str = '', obs: str = '',
                 inv: str = '', income: str = '', scout: str = '', treat: str = '', task: str = ''):
    require_writer(ctx)
    # 传输体预检：先看 Content-Length 再读入内存，防止超大请求拖垮服务
    cl = request.headers.get('content-length')
    if cl is None or not cl.isdigit():
        raise HTTPException(411, '请提供 Content-Length 后重试')
    if int(cl) > MAX_SIZE:
        raise HTTPException(413, '文件超过 100MB 限制')
    data = await request.body()
    if not data:
        raise HTTPException(400, '空文件')
    if len(data) > MAX_SIZE:
        raise HTTPException(413, '文件超过 100MB 限制')
    # 按文件头判真实类型：伪造扩展名的可执行文件/音频不再能落盘
    real_mime = sniff_media(data[:32])
    if real_mime is None:
        raise HTTPException(400, '文件内容不是受支持的图片或视频格式')
    kind = 'video' if real_mime.startswith('video/') else 'image'
    if type not in ('image', 'video'):
        type = kind
    if type != kind:
        raise HTTPException(400, '文件内容与上传类型不一致（%s）' % real_mime)
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTS or MEDIA_MIME.get(ext) != real_mime:
        # 扩展名不匹配时按真实类型落盘，而不是把图片叫 .mp4
        ext = MIME_TO_EXT[real_mime]
    fname = uuid.uuid4().hex + ext
    fdir = media_dir(ctx['farm_id'])
    os.makedirs(fdir, exist_ok=True)
    with open(os.path.join(fdir, fname), 'wb') as f:
        f.write(data)
    mid = uuid.uuid4().hex
    web_path = '/media/%s/%s' % (ctx['farm_id'], fname)
    today = datetime.date.today().isoformat()
    conn = db.get_conn()
    try:
        conn.execute(
            'INSERT INTO media(id,farm_id,batch_id,type,filename,path,note,date,log_id,expense_id,obs_id,inv_id,income_id,scout_id,treat_id,task_id,created_by,created_at) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (mid, ctx['farm_id'], batch, type, filename, web_path, note, today,
             log or None, expense or None, obs or None, inv or None, income or None,
             scout or None, treat or None, task or None,
             ctx['user']['id'], datetime.datetime.now().isoformat(timespec='seconds')))
        conn.commit()
    finally:
        conn.close()
    return {'id': mid, 'farm_id': ctx['farm_id'], 'batch_id': batch, 'type': type,
            'filename': filename, 'path': web_path, 'note': note, 'date': today,
            'log_id': log or None, 'expense_id': expense or None, 'obs_id': obs or None,
            'inv_id': inv or None, 'income_id': income or None,
            'scout_id': scout or None, 'treat_id': treat or None, 'task_id': task or None}


@router.delete('/media/{mid}')
def delete_media(mid: str, ctx: dict = Depends(get_farm_ctx)):
    require_writer(ctx)
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT path, created_by FROM media WHERE id=? AND farm_id=?',
                           (mid, ctx['farm_id'])).fetchone()
        if not row:
            raise HTTPException(404, '记录不存在')
        is_owner = ctx.get('role') == 'owner' or (ctx.get('user') or {}).get('role') == 'admin'
        # 审计 2026-11-30 L5：created_by 为空（历史数据）时也要拦——
        # 以前 `row['created_by'] and ...` 的写法让 editor 可以删任何空属主记录。
        if not is_owner and (row['created_by'] or '') != ctx['user']['id']:
            raise HTTPException(403, '只能删除自己上传的图片/视频')
        conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mid, ctx['farm_id']))
        conn.commit()
    finally:
        conn.close()
    if row['path']:
        fname = os.path.basename(row['path'])
        fpath = os.path.join(media_dir(ctx['farm_id']), fname)
        if os.path.exists(fpath):
            try:
                os.remove(fpath)
            except OSError:
                log.warning('媒体文件删除失败（记录已删，文件残留）: %s', fpath)
    return {'ok': True}


@file_router.get('/media/{farm_id}/{fname}')
def serve_media(farm_id: str, fname: str, t: str = ''):
    """媒体文件访问：校验 token 版本 + 农场成员归属，并做目录穿越防护。

    审计3：只接受 media token——以前也收 access token，30 分钟全权 token
    出现在 URL 里会进浏览器历史与代理日志；farm_id 按 uuid 格式收口
    （basename 防不住 `..`，admin 曾可借 /media/../tomato.db 越界读 data 目录）。
    """
    try:
        payload = security.decode(t, expected='media')
    except Exception:
        raise HTTPException(401, '无权访问')
    fname = os.path.basename(fname)
    if not fname or fname in ('.', '..') or not re.fullmatch(r'[0-9a-f]{32}', farm_id or ''):
        raise HTTPException(404, 'not found')
    uid = payload.get('sub')
    if not uid:
        raise HTTPException(401, '无权访问')
    conn = db.get_conn()
    try:
        u = conn.execute('SELECT role, token_version FROM users WHERE id=?', (uid,)).fetchone()
        if not u or int(payload.get('ver', 0)) != int(u['token_version'] or 0):
            raise HTTPException(401, '登录已失效，请重新登录')
        if security.is_session_revoked(conn, payload, t):
            raise HTTPException(401, '登录已失效，请重新登录')
        is_owner = (u['role'] or 'worker') == 'admin'
        if not is_owner:
            member = conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                                  (uid, farm_id)).fetchone()
            if not member:
                raise HTTPException(403, '无权查看该农场的图片/视频')
            is_owner = (member['role'] or 'viewer') == 'owner'
        if not is_owner:
            # 文件名本身不足以判断业务归属，必须回查 media 行：
            # 财务凭证图片不能因为“是农场成员”就被下载。
            row = conn.execute(
                'SELECT expense_id, income_id, inv_id FROM media WHERE farm_id=? AND path=?',
                (farm_id, '/media/%s/%s' % (farm_id, fname))).fetchone()
            if row and any(row[k] for k in ('expense_id', 'income_id', 'inv_id')):
                raise HTTPException(403, '无权查看财务凭证')
    finally:
        conn.close()
    fpath = os.path.join(media_dir(farm_id), fname)
    if not os.path.exists(fpath):
        raise HTTPException(404, 'not found')
    ext = os.path.splitext(fname)[1].lower()
    ctype = MEDIA_MIME.get(ext, 'application/octet-stream')
    if ctype.startswith('image/') or ctype.startswith('video/'):
        return FileResponse(fpath, media_type=ctype,
                            headers={'Cache-Control': 'private, no-store'})
    return FileResponse(fpath, media_type=ctype)

# -*- coding: utf-8 -*-
"""统一日志：以前全站没有 logging，异常被 except: pass 全部吞掉，线上出问题只能猜。

规则（针对单进程小系统，避免噪音）：
- 5xx / 鉴权失败 / 外部数据源失败 → WARNING 以上，能看到；
- 预期内的业务拒绝（400/403/404）不记录；
- 日志输出到 stderr，Docker / systemd 自然收集。
"""
import logging
import sys

_CONFIGURED = False
_LOG_FORMAT = '%(asctime)s %(levelname)s [%(name)s] %(message)s'


def setup_logging(level=logging.INFO):
    global _CONFIGURED
    if _CONFIGURED:
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(level)
    # 访问日志由 uvicorn 控制，避免与业务日志重复
    logging.getLogger('uvicorn.access').propagate = False
    _CONFIGURED = True


def get_logger(name):
    setup_logging()
    return logging.getLogger(name)

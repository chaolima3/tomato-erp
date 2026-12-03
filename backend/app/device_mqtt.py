# -*- coding: utf-8 -*-
"""可选的 MQTT 接入：订阅设备主题 → 复用 device.ingest_payload 入库。

只有设置了 `TOMATO_MQTT_BROKER` 才会启动；未安装 paho-mqtt 时只记一条告警，
不影响主服务。适合「设备 → Mosquitto → 本系统」的部署方式。

环境变量
  TOMATO_MQTT_BROKER   broker 地址（如 127.0.0.1 或 mqtt.example.com），留空则关闭
  TOMATO_MQTT_PORT     端口，默认 1883（TLS 时用 8883）
  TOMATO_MQTT_USER/PASS  可选认证
  TOMATO_MQTT_TLS      置 1 启用 TLS
  TOMATO_MQTT_TOPIC    订阅主题，默认 `tomato/+/env`
  TOMATO_MQTT_TOKEN    默认设备令牌；设置后设备报文可以只发 {"temp":..,"humidity":..}
                       （⚠️ 共享令牌是弱身份，一台泄露=全部设备可伪造；配置它时
                       strict_topic 默认自动开启，见下）
  TOMATO_MQTT_STRICT_TOPIC  是否要求主题里的 `<name>` 与令牌绑定的设备一致。
                       默认值按身份强度分档：显式设置以设置为准；未设置且配置了
                       全局共享令牌 → 默认开启（弱身份必须搭配主题归属校验）；
                       未设置且未配全局令牌（每设备自带 token）→ 默认关闭，
                       兼容把主题写死成 tomato/esp32-1/env 的老固件。
                       报文超过 64KB 直接丢弃（审计 2026-12-02 P2-12/P3-31）。

报文格式（JSON）
  {"device_key":"<可选，声明自己是哪台设备>", "token":"<可选，覆盖默认令牌>",
   "device_id":"<可选，令牌对应设备 id，仅用于核对>",
   "temp":25.3, "humidity":61, "lux":12000, "soil_moisture":38,
   "battery":88, "rssi":-61, "ts":1730000000}

归属校验：报文带 `device_key` 时，必须与设备的 device_key / 名称 / id 之一相符，
否则拒绝。不带则只认令牌（向后兼容）。
"""
import json
import os

from fastapi import HTTPException

from . import db
from .device import find_device, ingest_payload
from .logging_setup import get_logger

log = get_logger('tomato.mqtt')

_client = None
_config = {}


def _bool(v):
    return str(v or '').strip().lower() in ('1', 'true', 'yes', 'on')


def _strict_topic_default():
    """strict_topic 默认值：共享令牌场景强制开，独立令牌场景保持兼容关闭。"""
    raw = (os.environ.get('TOMATO_MQTT_STRICT_TOPIC') or '').strip()
    if raw:
        return _bool(raw)
    # 未显式设置：配置了全局共享令牌（弱身份）→ 开；每设备自带 token → 关
    return bool((os.environ.get('TOMATO_MQTT_TOKEN') or '').strip())


# 审计 2026-12-02 P2-12/P3-31：报文只有几个数值字段，64KB 上限绰绰有余；
# 恶意/故障设备投递超大报文不再消耗 json.loads 的解析内存。
MQTT_PAYLOAD_MAX_BYTES = 64 * 1024


def start():
    """启动后台订阅；返回 client 或 None。失败不影响主服务。"""
    global _client, _config
    broker = (os.environ.get('TOMATO_MQTT_BROKER') or '').strip()
    if not broker:
        return None
    try:
        import paho.mqtt.client as mqtt
    except Exception:
        log.warning('已配置 TOMATO_MQTT_BROKER，但未安装 paho-mqtt；'
                    'MQTT 接入未启动。安装：pip install paho-mqtt')
        return None

    _config = {
        'topic': (os.environ.get('TOMATO_MQTT_TOPIC') or 'tomato/+/env').strip(),
        'token': (os.environ.get('TOMATO_MQTT_TOKEN') or '').strip(),
        # 主题里的设备名是否强制做归属校验。
        # 审计 2026-12-02 P2-12：默认值按身份强度分档——
        #   - 显式设置 TOMATO_MQTT_STRICT_TOPIC 时以设置为准；
        #   - 未设置且配置了全局共享令牌（TOMATO_MQTT_TOKEN）→ 默认**开启**：
        #     共享令牌是弱身份（一台设备被提取=全部设备可伪造），必须搭配
        #     主题归属校验才能冒充任意设备；
        #   - 未设置且未配全局令牌（报文自带 token）→ 默认关闭：每设备独立
        #     令牌是强身份，且老固件把主题写死成 tomato/esp32-1/env，强制
        #     校验会把它们全部拒掉。
        'strict_topic': _strict_topic_default(),
    }
    host = broker
    try:
        port = int(os.environ.get('TOMATO_MQTT_PORT') or
                   (8883 if _bool(os.environ.get('TOMATO_MQTT_TLS')) else 1883))
    except (TypeError, ValueError):
        log.warning('TOMATO_MQTT_PORT 配置无效，MQTT 接入未启动')
        return None

    try:
        client = mqtt.Client(client_id='tomato-bridge', clean_session=True)
    except TypeError:                      # paho-mqtt 2.x 改用 CallbackAPIVersion
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id='tomato-bridge')

    user = os.environ.get('TOMATO_MQTT_USER')
    if user:
        client.username_pw_set(user, os.environ.get('TOMATO_MQTT_PASS') or None)
    if _bool(os.environ.get('TOMATO_MQTT_TLS')):
        client.tls_set()

    client.on_connect = _on_connect
    client.on_message = _on_message
    client.on_disconnect = _on_disconnect
    client.reconnect_delay_set(min_delay=2, max_delay=60)
    try:
        client.connect_async(host, port, keepalive=60)
        client.loop_start()
    except Exception as e:
        log.warning('MQTT 连接失败（%s:%s）：%s', host, port, e)
        return None
    _client = client
    log.info('MQTT 接入已启动 %s:%s topic=%s', host, port, _config['topic'])
    return client


def stop():
    global _client
    if _client is not None:
        try:
            _client.loop_stop()
            _client.disconnect()
        except Exception:
            pass
        _client = None


def _on_connect(client, _userdata, _flags, rc):
    if rc == 0:
        topic = _config.get('topic') or 'tomato/+/env'
        client.subscribe(topic, qos=1)
        log.info('MQTT 已连接，订阅 %s', topic)
    else:
        log.warning('MQTT 连接被拒绝 rc=%s', rc)


def _on_disconnect(client, _userdata, rc):
    log.warning('MQTT 断开 rc=%s（会自动重连）', rc)


def _on_message(_client, _userdata, msg):
    if len(msg.payload) > MQTT_PAYLOAD_MAX_BYTES:
        log.warning('MQTT 报文超过 %dKB 上限（topic=%s）',
                    MQTT_PAYLOAD_MAX_BYTES // 1024, msg.topic)
        return
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
    except Exception:
        log.warning('MQTT 报文不是 JSON（topic=%s）', msg.topic)
        return
    if not isinstance(payload, dict):
        log.warning('MQTT 报文不是对象（topic=%s）', msg.topic)
        return

    token = payload.pop('token', '') or _config.get('token') or ''
    device_id = payload.pop('device_id', '')
    # 设备归属标识，优先用报文显式声明的 device_key；其次（可选、默认关闭）用主题里的名字。
    claimed = payload.pop('device_key', '')
    if not claimed and _config.get('strict_topic'):
        parts = msg.topic.split('/')
        if len(parts) >= 2 and parts[1]:
            claimed = parts[1]
    if not isinstance(token, str):
        log.warning('MQTT 报文 token 类型错误')
        return

    conn = db.get_conn()
    try:
        device = find_device(conn, token)
        if not device:
            log.warning('MQTT 令牌无效或设备已停用（topic=%s）', msg.topic)
            return
        if device_id and isinstance(device_id, str) and device_id not in ('', device['id']):
            log.warning('MQTT device_id 与令牌不匹配：%s', device_id)
            return
        out = ingest_payload(conn, device, payload, claimed_key=claimed or None)
        conn.commit()
        log.info('MQTT 入库 %s %s', device['name'], out.get('ts'))
    except HTTPException as e:
        # 归属校验/字段校验失败属于预期内业务拒绝，给出明确原因，未命中时与旧版一样只记告警
        log.warning('MQTT 报文被拒（topic=%s）：%s', msg.topic, e.detail)
    except Exception as e:
        log.warning('MQTT 报文入库失败：%s', e)
    finally:
        conn.close()

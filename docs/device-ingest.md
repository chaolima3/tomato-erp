# 通用设备上报接入（任何能联网的开发板）

本系统的设备上报**就是一条带请求头的 HTTP POST**，不绑定 ESP32、不绑定任何语言或 SDK。
任何能发 HTTP 请求的板子（ESP32 / ESP8266 / Arduino + 网口 / 树莓派 / Linux 小主机 /
带 shell 的路由器）都能用同一套协议接入；MQTT 只是可选的第二种通道。

> 协议本身没有为本项目定制的东西：JSON body + 一个 `X-Device-Token` 请求头。
> 换句话说，`curl` 一行就能当一台设备。

---

## 1. 协议契约

### 1.1 端点

| 项目 | 值 |
|---|---|
| 方法 / 路径 | `POST /api/device/ingest` |
| 鉴权 | 请求头 `X-Device-Token: <设备令牌>`（**只认请求头**，不接受 `?token=` 或 body 里的 token） |
| Content-Type | `application/json` |
| 响应 | JSON，`200` = 成功；`400` / `401` / `403` = 见第 4 节 |

设备令牌在「棚内环境 → 设备管理 → 添加设备」时生成，**明文只显示一次**，
服务端库里只存 SHA-256。丢了就用「换令牌」重新生成（旧令牌立刻失效）。

### 1.2 字段表

所有字段都是可选的；但**至少要有一个测量量**（`temp` / `humidity` / `lux` /
`soil_moisture`），否则这条报文按「心跳」处理（见 1.3）。

| 字段 | 类型 | 范围（实测自 `backend/app/device.py` 的 `RANGES` / `_as_int`） | 单位 | 说明 |
|---|---|---|---|---|
| `temp` | 数字 | `-40.0 ~ 80.0` | ℃ | 空气温度，入库保留 2 位小数 |
| `humidity` | 数字 | `0.0 ~ 100.0` | % | 空气相对湿度 |
| `lux` | 数字 | `0.0 ~ 200000.0` | lx | 光照度 |
| `soil_moisture` | 数字 | `0.0 ~ 100.0` | % | 土壤含水率（体积/重量比均可，按你的标定） |
| `battery` | 数字 | `0.0 ~ 100.0` | % | 电量。**不是**测量量：单独出现仍算心跳 |
| `rssi` | **整数** | `-200 ~ 10` | dBm | 信号强度。必须整数（`-61.0` 也接受，`-61.5` 拒绝） |
| `extra` | 对象或数组 | UTF-8 编码后 ≤ **2048 字节** | — | 排查信息（固件版本、原始读数等），不要塞大对象 |
| `ts` | 任意标量 | 截断到 40 字符 | — | 设备端时间，**只写进 `extra.device_ts`**；入库时间一律以服务端为准 |
| `device_key` | 字符串 | ≤ 40，仅 ASCII 可见字符 | — | 可选。声明「我是哪台设备」，服务端会校验归属（见 3.2） |
| `token` | 字符串 | — | — | **仅 MQTT** 用：报文里携带自己的令牌，覆盖服务端全局兜底令牌 |

数值字段接受 JSON 数字或「数字字符串」（`"25.3"` 会被转成 `25.3`）。
`null` 或空字符串 `""` 视为「本字段未提供」。`true/false` 会被当成格式错误。

### 1.3 心跳语义

**不带任何测量量**的报文 = 心跳：

```json
{"rssi": -58, "battery": 87}
```

心跳只更新设备的在线状态（`last_seen_at`）、电量和信号，不写 `device_readings`，
也不会触发「自动补棚内环境」。响应里会带 `"heartbeat": true`。
没接传感器的板子可以先只发心跳，后台就能看到它在线。

> 报文里写 `"heartbeat": true` 并不会被特殊识别——**有没有测量量**才是判定依据。
> 现有 ESP32 固件在无传感器时发的 `{"heartbeat": true}` 正是因此落到心跳分支。

### 1.4 响应体

成功（写了一条读数）：

```json
{"ok": true, "device_id": "d8ec…", "reading_id": "3217…", "ts": "2026-12-02T13:06:48",
 "slot": null, "environment": null}
```

成功（心跳）：

```json
{"ok": true, "heartbeat": true, "device_id": "d8ec…", "ts": "2026-12-02T13:07:09"}
```

- `slot` / `environment`：这条读数是否被自动补进当前茬的早/中/晚环境记录
  （`null` = 没补；`created` / `updated` = 补了）。设备开启「自动补环境」且当前有
  active 茬时才会补，并且**人工记录优先**：该时段已经有人工记录就不覆盖。

---

## 2. 两种通道对照

| | HTTP | MQTT |
|---|---|---|
| 板子需要 | 能发 HTTP 请求即可 | MQTT 客户端库 |
| 服务端需要 | 系统在跑 | 一台 broker + 后端装 `paho-mqtt`，并设 `TOMATO_MQTT_BROKER` |
| 鉴权 | 请求头 `X-Device-Token` | 报文里的 `"token"` 字段；没带则用 `TOMATO_MQTT_TOKEN` 全局兜底 |
| 设备标识 | body 里的 `device_key`（可选） | 报文里的 `device_key`（可选）；主题 `<name>` 仅在你开了 `TOMATO_MQTT_STRICT_TOPIC=1` 时校验 |
| 主题 | — | `tomato/<name>/env`（后端订阅 `TOMATO_MQTT_TOPIC`，默认 `tomato/+/env`） |
| 传输安全 | 公网必须 HTTPS（TLS） | 公网用 8883 + TLS，broker 侧配用户名/密码与 ACL |
| 断网缓存 | 建议板子本地缓存最近 N 条，恢复后补传 | 同左（QoS 1 只保证到 broker，不保证到本系统） |
| 适用 | 单机/内网直连、最省依赖 | 多设备、板子在另一个网段、需要 broker 统一入口 |

两种通道**共用同一套入库逻辑**（`backend/app/device.py: ingest_payload`），
字段、范围、心跳、人工优先、90 天保留都完全一致。

MQTT 报文示例：

```json
{"token": "<本设备的令牌>", "device_key": "gh1",
 "temp": 25.3, "humidity": 61, "rssi": -61}
```

---

## 3. 设备归属校验（可选，向后兼容）

### 3.1 它是解决什么问题的

服务端只按令牌查设备。以前如果 A 设备烧了 B 设备的令牌，读数会**静默**写到 B 上，
排查起来非常困难。现在可以让设备在报文里声明自己是谁，服务端核对：

- **不声明** → 行为与以前完全一致，只认令牌（现有固件不受影响）。
- **声明了但和令牌绑定的设备不符** → 拒绝（HTTP `403` / MQTT 丢弃并记日志）。

### 3.2 怎么声明

在报文里加 `device_key`。它必须与令牌所属设备的以下任一值相符：

1. 设备的 `device_key`（建设备时填的那个，推荐，改名不影响它）；
2. 设备的显示名称（`name`）；
3. 设备的内部 id。

`device_key` 在设备管理 API 里可选填（`POST /api/devices` 或 `PUT /api/devices/{id}`
带 `"device_key": "gh1"`），同一农场内不允许重复。不填就是 `null`。

### 3.3 MQTT 主题名

`TOMATO_MQTT_STRICT_TOPIC=1` 时，主题 `tomato/<name>/env` 里的 `<name>` 也会参与校验。
**默认关闭**，因为现有固件把主题写死成 `tomato/esp32-1/env`，打开会把老设备全部拒掉。
多设备部署时建议打开，并把主题写成 `tomato/<device_key>/env`。

---

## 4. 错误码

| 状态 | 含义 | 常见原因 / 处理 |
|---|---|---|
| `200` | 成功（读数或心跳） | — |
| `400` | 请求体或字段不合法 | body 不是 JSON 对象；字段不是数字；数值超范围；`rssi` 不是整数；`extra` 超 2048 字节。响应 `detail` 有具体中文原因 |
| `401` | 设备令牌无效或已停用 | 令牌复制带了空格/换行；令牌被轮换过；设备被停用；令牌填成了别的设备 |
| `403` | `device_key` 与令牌不匹配 | 令牌属于另一台设备；`device_key` 拼错。**去掉 `device_key` 只发令牌即可恢复旧行为** |

`400` 的典型响应：

```json
{"detail": "温度 超出合理范围 -40.0~80.0℃"}
```

服务端拒绝的读数**不会入库**，也不会污染积温/病虫预警（范围校验就是为此存在的）。

---

## 5. 五种板卡的可复制示例

以下示例都只依赖板子自带能力，复制改 3 个变量就能跑：
`BASE_URL`（服务地址）、`DEVICE_TOKEN`（设备令牌）、可选 `DEVICE_KEY`。

### 5.1 ESP32 / MicroPython（最小可用）

只保留「读传感器 + 上报」的最小逻辑；MQTT 回退与断网缓存可按需自行扩展。

```python
import json, socket, time, network
from machine import I2C, Pin

BASE_URL   = "http://192.168.1.100:8000"   # 公网用 https://
TOKEN      = "在后台生成的设备令牌"
DEVICE_KEY = "gh1"                         # 可选；不填就不校验归属
WIFI_SSID, WIFI_PASS = "你的WiFi", "你的密码"
I2C_SCL, I2C_SDA, SHT31_ADDR = 9, 8, 0x44

def wifi():
    w = network.WLAN(network.STA_IF); w.active(True)
    if not w.isconnected():
        w.connect(WIFI_SSID, WIFI_PASS)
        for _ in range(100):
            if w.isconnected(): break
            time.sleep_ms(200)
    return w

def read_sht31(i2c):
    i2c.writeto(SHT31_ADDR, b"\x2c\x06"); time.sleep_ms(20)
    d = i2c.readfrom(SHT31_ADDR, 6)
    t = -45 + 175 * (((d[0] << 8) | d[1]) / 65535.0)
    h = 100 * (((d[3] << 8) | d[4]) / 65535.0)
    return round(t, 2), round(min(100.0, max(0.0, h)), 2)

def post(body):
    host, _, port = BASE_URL.split("//", 1)[1].partition(":")
    port = int(port or 80)
    data = json.dumps(body)
    req = ("POST /api/device/ingest HTTP/1.1\r\nHost: %s:%d\r\n"
           "Content-Type: application/json\r\nX-Device-Token: %s\r\n"
           "Content-Length: %d\r\nConnection: close\r\n\r\n%s"
           % (host, port, TOKEN, len(data), data))
    s = socket.socket(); s.settimeout(8)
    try:
        s.connect(socket.getaddrinfo(host, port)[0][-1])
        s.send(req.encode())
        return s.recv(64).split(b"\r\n", 1)[0].decode()
    finally:
        s.close()

w = wifi()
i2c = I2C(0, scl=Pin(I2C_SCL), sda=Pin(I2C_SDA), freq=100000)
while True:
    t, h = read_sht31(i2c)                      # 没接传感器就发 {"rssi": ...} 心跳
    body = {"temp": t, "humidity": h, "rssi": w.status("rssi")}
    if DEVICE_KEY:
        body["device_key"] = DEVICE_KEY
    print(post(body))
    time.sleep(60)
```

> 自己写裸 socket 时注意：HTTPS 需要 `ssl.wrap_socket(...)` 并烧录 CA 证书；
> 现成固件里已经有这段，公网部署直接用它。

### 5.2 Arduino / ESP8266 / ESP32（C++，手写 HTTP POST）

`WiFiClient` 是 ESP8266/ESP32 通用的；改为 `WiFi.h`（ESP32）或 `ESP8266WiFi.h`（ESP8266）。
不使用任何第三方 HTTP 库，避免装库。

```cpp
#include <WiFi.h>              // ESP8266 改成 #include <ESP8266WiFi.h>

const char* WIFI_SSID  = "你的WiFi";
const char* WIFI_PASS  = "你的密码";
const char* SERVER_HOST = "192.168.1.100";   // 不要带 http://
const int   SERVER_PORT = 8000;              // 公网 HTTPS 用 WiFiClientSecure + port 443
const char* TOKEN      = "在后台生成的设备令牌";
const char* DEVICE_KEY = "gh1";              // 不需要校验就留空 ""

void postReading(float temp, float hum, int rssi) {
  String body = String("{\"temp\":") + String(temp, 2) +
                ",\"humidity\":" + String(hum, 2) +
                ",\"rssi\":" + String(rssi) +
                ",\"device_key\":\"" + DEVICE_KEY + "\"}";
  WiFiClient client;
  if (!client.connect(SERVER_HOST, SERVER_PORT)) {
    Serial.println("connect failed"); return;
  }
  client.print(String("POST /api/device/ingest HTTP/1.1\r\n") +
               "Host: " + SERVER_HOST + ":" + String(SERVER_PORT) + "\r\n" +
               "Content-Type: application/json\r\n" +
               "X-Device-Token: " + TOKEN + "\r\n" +
               "Content-Length: " + body.length() + "\r\n" +
               "Connection: close\r\n\r\n" + body);
  // 读第一行状态码就够判断
  String status = client.readStringUntil('\n');
  Serial.println(status);            // 期望 "HTTP/1.1 200 OK"
  client.stop();
}

void setup() {
  Serial.begin(115200);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(500);
  Serial.println(WiFi.localIP());
}

void loop() {
  // 这里换成你的传感器读数；没接就只发心跳 body = "{\"rssi\":-58}"
  postReading(25.3, 61.5, WiFi.RSSI());
  delay(60000);
}
```

> **HTTPS**：把 `WiFiClient` 换成 `WiFiClientSecure`，`client.setCACert(ca_pem)`，
> 端口用 443，并用 `client.connect(SERVER_HOST, 443)`。公网上**不要**用
> `setInsecure()` 跳过证书校验。
>
> **心跳**：把 body 改成 `{"rssi":-58}`（不含任何测量量）即为心跳。

### 5.3 树莓派 / Linux（Python，标准库 urllib）

无第三方依赖，适合放进 crontab；需要的话也可换 `requests`（见下方注释）。

```python
#!/usr/bin/env python3
"""树莓派/Linux 设备上报。crontab: */1 * * * * /usr/bin/python3 /opt/tomato_report.py"""
import json, os, urllib.request

BASE_URL   = os.environ.get("TOMATO_URL", "http://192.168.1.100:8000")
TOKEN      = os.environ.get("TOMATO_TOKEN", "在后台生成的设备令牌")
DEVICE_KEY = os.environ.get("TOMATO_DEVICE_KEY", "gh1")   # 可选

payload =  {"temp": 25.3, "humidity": 61.5, "rssi": -61}
if DEVICE_KEY:
    payload["device_key"] = DEVICE_KEY

req = urllib.request.Request(
    BASE_URL.rstrip("/") + "/api/device/ingest",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json", "X-Device-Token": TOKEN},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        print(r.status, r.read().decode())
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read().decode())     # 401=令牌错, 400=字段错, 403=归属不符
```

真实传感器读数用 `python3 -c "import board, adafruit_sht31d"` 之类读出来填进 `payload`
即可；也可以直接跑本仓库的自检脚本验证通路：

```bash
./scripts/test-device-ingest.sh http://192.168.1.100:8000 <DEVICE_TOKEN> gh1
```

### 5.4 通用 shell（curl，任何有 shell 的板子）

一行命令，路由器/OpenWrt/任何 Linux 都能跑：

```bash
curl -sS -X POST http://192.168.1.100:8000/api/device/ingest \
  -H 'Content-Type: application/json' \
  -H 'X-Device-Token: 在后台生成的设备令牌' \
  -d '{"temp":25.3,"humidity":61.5,"rssi":-61,"device_key":"gh1"}'
```

- 去掉 `"device_key"` 就回到「只认令牌」的旧行为。
- 心跳：`-d '{"rssi":-58}'`。
- 返回值判断：`curl -o /dev/null -w '%{http_code}' ...`，`200` 即成功。
- crontab 每 5 分钟：`*/5 * * * * /usr/bin/curl -sS ... >/dev/null 2>&1`

### 5.5 Node.js（fetch，Node 18+）

```js
// node --experimental-default-type=module report.js   （或存成 report.mjs 用 node report.mjs）
const BASE_URL   = process.env.TOMATO_URL || "http://192.168.1.100:8000";
const TOKEN      = process.env.TOMATO_TOKEN || "在后台生成的设备令牌";
const DEVICE_KEY = process.env.TOMATO_DEVICE_KEY || "gh1";   // 可选

const payload = { temp: 25.3, humidity: 61.5, rssi: -61 };
if (DEVICE_KEY) payload.device_key = DEVICE_KEY;

const res = await fetch(BASE_URL.replace(/\/$/, "") + "/api/device/ingest", {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-Device-Token": TOKEN },
  body: JSON.stringify(payload),
});
console.log(res.status, await res.text());   // 200 成功；401 令牌错；403 归属不符
```

Node 16 及更早没有全局 `fetch`，用 `https.request` 或装 `undici`。

---

## 6. MQTT 部署与 ACL（重要）

MQTT 是**全局共享令牌**模式，部署不当会让多台设备互相顶替：

- `TOMATO_MQTT_TOKEN` 是**整个 broker 共用**的默认令牌。如果多台设备只发
  `{"temp":..}` 而不带自己的 `token`，它们全部会被识别成同一台设备，
  读数和在线状态互相覆盖。
- **建议每台设备在报文里带自己的 `token`**（现有 ESP32 固件已改成这样），
  `TOMATO_MQTT_TOKEN` 只作为单设备部署时的兜底。
- **broker 侧必须配 ACL**，限制每台设备只能发布自己的主题。否则任何能连上 broker
  的客户端都能往 `tomato/+/env` 发报文；虽然没令牌写不进库，但会刷日志、抢占主题。
  典型规则（Mosquitto）：

  ```conf
  # /etc/mosquitto/aclfile
  user gh1
  topic write tomato/gh1/env
  user gh2
  topic write tomato/gh2/env
  ```

  ```conf
  # /etc/mosquitto/mosquitto.conf
  allow_anonymous false
  password_file /etc/mosquitto/passwd
  acl_file /etc/mosquitto/aclfile
  ```

- 再打开 `TOMATO_MQTT_STRICT_TOPIC=1`，让主题名也参与归属校验（主题写成
  `tomato/<device_key>/env`）。
- 公网 broker 必须 TLS（8883）+ 用户名密码；不要用匿名 1883 暴露到公网。

---

## 7. 安全提醒

1. **公网必须 HTTPS / TLS**。明文 HTTP 会把令牌和读数暴露给链路上任何人。
   自签证书在部分板子上难烧，建议用正规 CA 证书（Let's Encrypt）。
2. **令牌只走请求头**。服务端**不接受** `?token=` 也不接受 body 里的 `token`
   （HTTP 通道），因为 URL 会进浏览器历史、代理日志和访问日志。
3. 令牌按设备发放、按设备轮换；怀疑泄露立刻「换令牌」。
4. 不要复用同一个令牌给多台设备——那就等于没有归属信息。
5. `extra` 只放排查信息，不要放密钥、坐标等敏感数据（它会随读数落库）。
6. 设备固件里不要把 Wi-Fi 密码和令牌提交进公开仓库。

---

## 8. 10 秒自检

新板子接上后先跑仓库里的自检脚本，确认「网络通 / 令牌对 / 字段对 / 能入库」：

```bash
./scripts/test-device-ingest.sh http://<服务器IP>:8000 <DEVICE_TOKEN> [DEVICE_KEY]
```

它会发一条完整测试报文，打印 HTTP 状态与响应体，并按状态码给出结论
（`200` 成功 / `401` 令牌错 / `403` 归属不符 / `400` 字段问题）。
退出码 0 表示通路正常，可直接接进刷机脚本。

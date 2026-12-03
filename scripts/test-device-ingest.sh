#!/usr/bin/env bash
# 设备上报通路自检：新板子接上后 10 秒确认「网络通、令牌对、字段对、能入库」。
#
# 用法：
#   ./scripts/test-device-ingest.sh <BASE_URL> <DEVICE_TOKEN> [DEVICE_KEY]
#
# 例：
#   ./scripts/test-device-ingest.sh http://127.0.0.1:8000 pJ0f... 
#   ./scripts/test-device-ingest.sh http://192.168.1.100:8000 pJ0f... gh1
#
# DEVICE_KEY 可选：填了就会带上 `device_key` 字段，服务端会校验「这个标识是不是
# 该令牌绑定的设备」（设备 device_key / 名称 / id 任一相符即可）。
#
# 退出码：0 = 上报成功，非 0 = 失败（方便后接 CI 或批量刷机脚本）。
set -u

BASE_URL="${1:-}"
TOKEN="${2:-}"
DEVICE_KEY="${3:-}"

if [ -z "$BASE_URL" ] || [ -z "$TOKEN" ]; then
  cat <<'EOF'
用法: ./scripts/test-device-ingest.sh <BASE_URL> <DEVICE_TOKEN> [DEVICE_KEY]

  BASE_URL      服务地址，如 http://127.0.0.1:8000（公网必须 https://）
  DEVICE_TOKEN  设备令牌（棚内环境 → 设备管理 → 添加设备，只显示一次）
  DEVICE_KEY    可选，设备的 device_key / 名称；填后服务端会校验归属
EOF
  exit 2
fi

BASE_URL="${BASE_URL%/}"
URL="$BASE_URL/api/device/ingest"

# 有 printf %b 做 JSON 转义就够用；device_key 只允许 ASCII（后端会同校验）
if [ -n "$DEVICE_KEY" ]; then
  BODY=$(printf '{"temp":25.3,"humidity":61.5,"lux":12000,"soil_moisture":38,"battery":88,"rssi":-61,"device_key":"%s","extra":{"probe":"test-device-ingest"}}' "$DEVICE_KEY")
else
  BODY='{"temp":25.3,"humidity":61.5,"lux":12000,"soil_moisture":38,"battery":88,"rssi":-61,"extra":{"probe":"test-device-ingest"}}'
fi

echo "→ POST $URL"
if [ -n "$DEVICE_KEY" ]; then
  echo "  头: X-Device-Token: ***(已隐藏)  device_key=$DEVICE_KEY"
else
  echo "  头: X-Device-Token: ***(已隐藏)"
fi
echo "  体: $BODY"

# --max-time 10：板子/网关半开连接时不要挂死；-s 静默进度条，-w 抓状态码
RESP_FILE=$(mktemp)
ERR_FILE="$RESP_FILE.err"
trap 'rm -f "$RESP_FILE" "$ERR_FILE"' EXIT
CODE=$(curl -sS --max-time 10 -o "$RESP_FILE" -w '%{http_code}' \
  -X POST "$URL" \
  -H 'Content-Type: application/json' \
  -H "X-Device-Token: $TOKEN" \
  --data-binary "$BODY" 2>"$RESP_FILE.err")
CURL_RC=$?
RESP=$(cat "$RESP_FILE" 2>/dev/null || true)

echo
echo "HTTP 状态: ${CODE:-<无>}"
echo "响应体: $RESP"

if [ "$CURL_RC" -ne 0 ]; then
  echo
  echo "❌ 失败：连不上服务器（curl 退出码 $CURL_RC）"
  echo "   排查：地址/端口对吗？服务在跑吗？防火墙放行了吗？公网是否用了 https？"
  sed 's/^/   curl: /' "$RESP_FILE.err" 2>/dev/null || true
  exit 3
fi

case "$CODE" in
  200|201)
    echo
    echo "✅ 成功：令牌有效、字段合法，已入库。"
    echo "   到「棚内环境」看设备在线状态与读数曲线（最多 60 秒内刷新）。"
    exit 0
    ;;
  401)
    echo
    echo "❌ 失败（401）：设备令牌无效或已停用。"
    echo "   排查：令牌复制多了空格/换行？是不是轮换过令牌？设备是否被停用？"
    exit 4
    ;;
  403)
    echo
    echo "❌ 失败（403）：device_key 与令牌不匹配。"
    echo "   排查：这个令牌属于另一台设备；device_key 应填该设备的 device_key / 名称 / id。"
    exit 5
    ;;
  400)
    echo
    echo "❌ 失败（400）：字段有问题（响应体的 detail 有具体原因）。"
    echo "   常见：数值超出范围（温度 -40~80℃、湿度 0~100%、光照 0~200000lx、"
    echo "        电量 0~100%）；rssi 非整数或超出 -200~10；extra 超过 2048 字节。"
    exit 6
    ;;
  404)
    echo
    echo "❌ 失败（404）：接口路径不存在——BASE_URL 可能少了端口或指向了别的服务。"
    exit 7
    ;;
  *)
    echo
    echo "❌ 失败（HTTP $CODE）：服务端返回了非预期状态，检查服务日志。"
    exit 8
    ;;
esac

# GCP 自动化建机与 Xray VLESS-REALITY 部署手册（Agent 可执行参考）

> **安全与可移植红线**：本文档全部使用 `<PROJECT_ID>`、`<BILLING_ACCOUNT_ID>`、`<VM_NAME>`、`<VM_EXTERNAL_IP>`、`<UUID>`、`<REALITY_SNI>`、`<REALITY_PUBLIC_KEY>`、`<REALITY_PRIVATE_KEY>`、`<REALITY_SHORT_ID>` 占位符。
> 严禁在文档、仓库、日志或公开频道消息中写入真实公网 IP、密钥、UUID 或结算账号 ID；严禁运行第三方来源的盲装脚本（如未知 `curl ... | bash`）。

---

## 一、Agent 自动化双轨策略与人机接力门禁

### 1. 双轨执行路线（先 CLI，后浏览器）
- **Track A（首选 / 零 UI 漂移）**：本机已登录 `gcloud` CLI 或直接使用 GCP Console 顶部 Cloud Shell，用官方命令行一键创建 VM、防火墙规则并提取公网 IP。
- **Track B（零本地依赖 / Web 自动化）**：本机未装 `gcloud` 时，使用浏览器自动化（如 Playwright 或桌面自动化，优先无图控件 / OCR 定位，仅在建机确认前与上线验收时截图）逐步操作 GCP Console 与 Browser SSH。

### 2. 四道强制人工接管门禁（严禁 Agent 代劳）
1. **Google 账号登录 / 2FA / Passkey 验证**：立即暂停交还用户本人登录。
2. **绑定外币银行卡 / Prepay 预付验证**：涉及支付凭据与扣费授权，必须由用户本人操作。
3. **人机验证（CAPTCHA / Turnstile）**：停下交还用户，绝不尝试绕过或代点。
4. **本机提权弹窗（Windows UAC / macOS 管理员密码）**：仅交付已核验 SHA256 与签名的官方安装包，由用户亲自完成授权。

### 3. Browser SSH 常见排坑
- 在 GCP Console `VM 实例 → SSH` 窗口点击右上角 **下载文件** 时，若浏览器拦截 `https://accounts.google.com` OAuth 弹窗报 `SSH authentication has failed`，先在地址栏弹窗拦截图标处选 **`始终允许来自 https://ssh.cloud.google.com 的弹出窗口和重定向`**，再点击 `重试` 重新下载。

---

## 二、Google 会员赠金领取、多结算账号排雷与原始预算告警

### 1. 核查福利页与币种口径
- 访问 `https://me.developers.google.com/benefits`：
  - 确认右上角登录的是持有 **Google AI Pro / Google Developer Program** 会员的主账号。
  - 勾选 **`始终使用此结算账号`**，记下绑定下拉框显示的结算账号名称。
  - **币种防误判**：不同账号地区可能按本地币种显示约合 `US$10/月` 的赠金，建预算告警时必须与结算账号币种保持一致，切勿跨币种误填。
  - 若下拉框置灰但已显示剩余月度赠金，说明当期赠金已绑定发放到账，直接去 Cloud Console 核对，不要强行换绑。

### 2. 多结算账号与项目关联排雷（必做）
- 前往 `Google Cloud Console → 结算 → 赠金`（`.../billing/<BILLING_ACCOUNT_ID>/credits/all`）与 `账号管理 / 项目管理`；若用 CLI 可直接只读核查：
  ```bash
  gcloud billing accounts list
  gcloud billing projects describe <PROJECT_ID>
  ```
- **铁律**：VM 所在 `<PROJECT_ID>` 与预算告警必须挂载到**同一个真正持有有效赠金的结算账号**下，避免多账号错位导致空账号直扣信用卡。
- **Trial 安全网检查**：
  - 若控制台顶部出现「激活 / 升级完整账号（Activate / Upgrade）」横幅，**禁止主动点击**，保留试用结束自动停机的防超额兜底。
  - 若 `Credits` 中存在 `FreeTrialUpgrade` 标识，说明该结算账号**已升级为付费状态**（赠金耗尽后会自动扣卡，务必向用户明确提示风险）。

### 3. 设置「原始消耗」月度预算预警
在目标结算账号下进入 **`费用控制 → 预算和上限 → 新建 → 仅提醒（适用于所有服务）`**：
- **名称**：`monthly-credit-<BUDGET><CURRENCY>`（例如 `monthly-credit-10usd`）
- **时间范围 / 服务范围**：`每月` ｜ `所有服务`（涵盖全部项目）
- **节省的费用（核心防漏坑）**：**取消勾选全部 4 项折扣/赠金抵扣**（`免费层级赠金`、`促销赠金`、`订阅赠金`、`其他`），确保按「没有使用赠金的真实原始消费」触发提醒，否则 `e2-micro` 与小额出站抵扣后永远不报警。
- **金额与阈值**：填月度赠金整数（按结算账号本地币种），阈值设为 **`50%`、`90%`、`100%`**（实际支出），勾选向结算管理员与用户发送邮件提醒。

---

## 三、Always Free `e2-micro` 建机与最小化防火墙（CLI + Console 对照）

按「迎新赠金到期后，仅靠每月 `$10` 开发者赠金也能长期稳跑」为目标配置（动手前先检查目标项目是否已有运行中的 VM，如有先停下向用户确认）。

### 1. 必守低成本参数红线
- **区域 / 可用区**：`us-west1`（推荐，俄勒冈）、`us-central1` 或 `us-east1`（享 `e2-micro` Always Free；其余区域通常无免费实例额度，主机+IP 易超 `$10/月`）。
- **机型**：`E2` 系列 → `e2-micro`（2 共享 vCPU / 1 GB 内存）。
- **系统与存储**：`Debian GNU/Linux 12 (bookworm)`（x86_64）+ `20 GB 标准永久性磁盘 (pd-standard)`（≤30 GB Always Free；**禁用**平衡/SSD 磁盘）。
- **关闭两项隐形扣费**：**数据保护 = 无备份**（关闭默认快照）；**可观测性 = 取消勾选安装 Ops Agent**。
- **网络层级红线**：`default` 网卡下的 **网络服务层级必须改为 `Standard`（标准）**（每区域每月含 `200 GiB` 免费公网出站，避开 `Premium` 高价流量）；外部 IPv4 保持 **`临时`**（避免闲置静态 IP 计费）；网络标记填入 `proxy-vpn`。

### 2. Track A：`gcloud` 一键建机与防火墙命令

```bash
# 0) 绑定目标项目
gcloud config set project <PROJECT_ID>

# 1) 创建 Always Free e2-micro + Standard 网络层级 VM
gcloud compute instances create <VM_NAME> \
  --zone=us-west1-a \
  --machine-type=e2-micro \
  --image-family=debian-12 \
  --image-project=debian-cloud \
  --boot-disk-size=20GB \
  --boot-disk-type=pd-standard \
  --network-interface=network-tier=STANDARD,subnet=default \
  --tags=proxy-vpn

# 2) 创建最小化入站防火墙（主推 Xray VLESS-REALITY TCP 443）
gcloud compute firewall-rules create allow-xray-443 \
  --direction=INGRESS \
  --action=ALLOW \
  --rules=tcp:443 \
  --source-ranges=0.0.0.0/0 \
  --target-tags=proxy-vpn

# 3) 获取分配到的临时外部 IPv4
gcloud compute instances describe <VM_NAME> --zone=us-west1-a \
  --format='get(networkInterfaces[0].accessConfigs[0].natIP)'
```

> **备选 WireGuard 防火墙**：若用户坚持启用备用裸 WireGuard，将协议端口改为 `--rules=udp:51820`（规则名 `allow-wg-51820`，命令见 [wireguard-setup-commands.md](./wireguard-setup-commands.md)）。

### 3. Track B：Web Console 核对要点
若无本地 `gcloud`，在 Console **`Compute Engine → VM 实例 → 创建实例`** 按上述规格逐项点选，点击底部的 **「等效代码（REST / 命令行）」** 再次核实确认包含 `"networkTier": "STANDARD"`、`e2-micro`、`pd-standard` 后再点创建；随后到 **`VPC 网络 → 防火墙 → 创建防火墙规则`**，仅对目标标记 `proxy-vpn` 放行入站 `tcp:443`（来源 `0.0.0.0/0`）。

---

## 四、Debian 12 部署 Xray-core（VLESS + REALITY + BBR）与热扩容

**为什么主推 Xray VLESS-REALITY**：走 `TCP 443` 伪装正常 TLS 1.3 握手，抗运营商对 UDP 51820 的 QoS 丢包限速，免买域名与自签证书，配合 Linux BBR 拥塞控制，实测跨洋延迟与稳定性通常优于裸 WireGuard；WireGuard 仍可保留作独立备用通道（参见 [wireguard-setup-commands.md](./wireguard-setup-commands.md)）。

### 1. 选定并验证伪装目标域名 `<REALITY_SNI>`
从 VM 内部测试候选大型官网域名（需支持 TLS 1.3 + HTTP/2、无强制地理拦截且非前置 CDN 拦截）：

```bash
openssl s_client -connect <REALITY_SNI>:443 -servername <REALITY_SNI> -tls1_3 -alpn h2 </dev/null 2>/dev/null |
  grep -E 'Protocol|ALPN|Verify return code'
```

- **合格标志**：输出同时包含 `TLSv1.3`、`ALPN protocol: h2` 与 `Verify return code: 0 (ok)`。

### 2. 官方 SHA256 校验安装 + BBR + systemd 一键初始化

在 VM SSH 终端执行前，将 `<REALITY_SNI>` 替换为已验证域名，并在无 GCE Metadata 时手动补充 `<VM_EXTERNAL_IP>`：

```bash
cat <<'EOF' | sudo tee /tmp/init-xray-reality.sh >/dev/null
#!/usr/bin/env bash
set -euo pipefail
umask 077

REALITY_SNI="<REALITY_SNI>"
INITIAL_TAG="main"
LOCAL_USER="${SUDO_USER:-$USER}"

# 1) 安装 Debian 官方工具包并启用 BBR
apt-get update && apt-get install -y curl unzip jq qrencode openssl ca-certificates
cat > /etc/sysctl.d/99-bbr.conf <<SYS
net.core.default_qdisc=fq
net.ipv4.tcp_congestion_control=bbr
SYS
sysctl --system >/dev/null

# 2) 拉取官方 GitHub Release Xray-linux-64.zip 与 .dgst 并强校验 SHA256
RELEASE_JSON=$(curl -fsSL https://api.github.com/repos/XTLS/Xray-core/releases/latest)
ZIP_URL=$(printf '%s' "$RELEASE_JSON" | jq -r '.assets[] | select(.name=="Xray-linux-64.zip") | .browser_download_url')
DGST_URL=$(printf '%s' "$RELEASE_JSON" | jq -r '.assets[] | select(.name=="Xray-linux-64.zip.dgst") | .browser_download_url')
[ -n "$ZIP_URL" ] && [ -n "$DGST_URL" ]

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT
curl -fsSL "$ZIP_URL" -o "$TMP_DIR/Xray-linux-64.zip"
curl -fsSL "$DGST_URL" -o "$TMP_DIR/Xray-linux-64.zip.dgst"

EXPECTED_SHA256=$(grep -iE 'SHA2?-?256' "$TMP_DIR/Xray-linux-64.zip.dgst" | grep -oE '[0-9a-fA-F]{64}' | head -n1 | tr '[:upper:]' '[:lower:]')
ACTUAL_SHA256=$(sha256sum "$TMP_DIR/Xray-linux-64.zip" | awk '{print $1}' | tr '[:upper:]' '[:lower:]')
[ -n "$EXPECTED_SHA256" ] && [ "$EXPECTED_SHA256" = "$ACTUAL_SHA256" ] || { echo "SHA256 mismatch!"; exit 1; }

unzip -q "$TMP_DIR/Xray-linux-64.zip" -d "$TMP_DIR/unpack"
install -m 755 "$TMP_DIR/unpack/xray" /usr/local/bin/xray
mkdir -p /usr/local/share/xray /usr/local/etc/xray
install -m 644 "$TMP_DIR/unpack/geoip.dat" /usr/local/share/xray/geoip.dat
install -m 644 "$TMP_DIR/unpack/geosite.dat" /usr/local/share/xray/geosite.dat

id -u xray >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin xray

# 3) 生成 UUID、x25519 密钥对（兼容新版 Password 与旧版 Public key）及 shortId
UUID_VAL=$(/usr/local/bin/xray uuid)
X25519_OUT=$(/usr/local/bin/xray x25519)
PRIV_KEY=$(printf '%s\n' "$X25519_OUT" | sed -nE 's/^Private[[:space:]]*[Kk]ey:[[:space:]]*([^[:space:]]+).*/\1/p' | head -n1)
PUB_KEY=$(printf '%s\n' "$X25519_OUT" | sed -nE 's/^(Password|Public[[:space:]]*[Kk]ey):[[:space:]]*([^[:space:]]+).*/\2/p' | head -n1)
SHORT_ID=$(openssl rand -hex 8)
[ -n "$PRIV_KEY" ] && [ -n "$PUB_KEY" ]

printf '%s\n' "$PUB_KEY" > /usr/local/etc/xray/public.key
chmod 640 /usr/local/etc/xray/public.key

jq -n \
  --arg uuid "$UUID_VAL" \
  --arg tag "$INITIAL_TAG" \
  --arg dest "${REALITY_SNI}:443" \
  --arg sni "$REALITY_SNI" \
  --arg priv "$PRIV_KEY" \
  --arg sid "$SHORT_ID" \
  '{
    log: { loglevel: "warning" },
    inbounds: [{
      listen: "0.0.0.0",
      port: 443,
      protocol: "vless",
      settings: {
        clients: [{ id: $uuid, flow: "xtls-rprx-vision", email: $tag }],
        decryption: "none"
      },
      streamSettings: {
        network: "tcp",
        security: "reality",
        realitySettings: {
          show: false,
          dest: $dest,
          xver: 0,
          serverNames: [$sni],
          privateKey: $priv,
          shortIds: [$sid]
        }
      },
      sniffing: {
        enabled: true,
        destOverride: ["http", "tls", "quic"],
        routeOnly: true
      }
    }],
    outbounds: [
      { protocol: "freedom", tag: "direct" },
      { protocol: "blackhole", tag: "block" }
    ]
  }' > /usr/local/etc/xray/config.json

chown root:xray /usr/local/etc/xray /usr/local/etc/xray/config.json /usr/local/etc/xray/public.key
chmod 750 /usr/local/etc/xray
chmod 640 /usr/local/etc/xray/config.json

# 4) 写入低权限 systemd 服务（以普通用户 xray + CAP_NET_BIND_SERVICE 监听 443）
cat > /etc/systemd/system/xray.service <<UNIT
[Unit]
Description=Xray VLESS-REALITY Service
After=network-online.target nss-lookup.target
Wants=network-online.target

[Service]
User=xray
Group=xray
Environment=XRAY_LOCATION_ASSET=/usr/local/share/xray
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
AmbientCapabilities=CAP_NET_BIND_SERVICE
NoNewPrivileges=true
ExecStart=/usr/local/bin/xray run -config /usr/local/etc/xray/config.json
Restart=on-failure
RestartSec=3s

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now xray

VM_IP=$(curl -fsSL -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/network-interfaces/0/access-configs/0/external-ip || echo "<VM_EXTERNAL_IP>")
VLESS_URI="vless://${UUID_VAL}@${VM_IP}:443?encryption=none&flow=xtls-rprx-vision&security=reality&sni=${REALITY_SNI}&fp=chrome&pbk=${PUB_KEY}&sid=${SHORT_ID}&type=tcp#${VM_IP}-${INITIAL_TAG}"
OUT_FILE="/home/${LOCAL_USER}/xray-${INITIAL_TAG}.txt"
printf '%s\n' "$VLESS_URI" > "$OUT_FILE"
chown "${LOCAL_USER}:${LOCAL_USER}" "$OUT_FILE"
chmod 600 "$OUT_FILE"
echo "XRAY_INIT_OK SHA256=${ACTUAL_SHA256} FILE=${OUT_FILE}"
EOF

sudo bash /tmp/init-xray-reality.sh && sudo rm -f /tmp/init-xray-reality.sh
```

> **重要兼容性提示**：新版 Xray-core 运行 `xray x25519` 会输出 `PrivateKey` / `Password` / `Hash32` 三行，其中 **`Password` 就是客户端填入的 `pbk` 公钥**，`Hash32` 为内部校验哈希，**客户端无需填写**。

### 3. `/usr/local/etc/xray/config.json` 标准结构参考（严格脱敏）

```json
{
  "log": {
    "loglevel": "warning"
  },
  "inbounds": [
    {
      "listen": "0.0.0.0",
      "port": 443,
      "protocol": "vless",
      "settings": {
        "clients": [
          {
            "id": "<UUID>",
            "flow": "xtls-rprx-vision",
            "email": "main"
          }
        ],
        "decryption": "none"
      },
      "streamSettings": {
        "network": "tcp",
        "security": "reality",
        "realitySettings": {
          "show": false,
          "dest": "<REALITY_SNI>:443",
          "xver": 0,
          "serverNames": [
            "<REALITY_SNI>"
          ],
          "privateKey": "<REALITY_PRIVATE_KEY>",
          "shortIds": [
            "<REALITY_SHORT_ID>"
          ]
        }
      },
      "sniffing": {
        "enabled": true,
        "destOverride": [
          "http",
          "tls",
          "quic"
        ],
        "routeOnly": true
      }
    }
  ],
  "outbounds": [
    {
      "protocol": "freedom",
      "tag": "direct"
    },
    {
      "protocol": "blackhole",
      "tag": "block"
    }
  ]
}
```

### 4. 服务端验收与多设备热扩容脚本（`/usr/local/sbin/add-xray-client.sh`）

1. **服务端验收命令**：
```bash
sudo systemctl is-active xray
sudo ss -lntp | grep :443
sysctl net.ipv4.tcp_congestion_control
```

2. **创建多设备独立凭据扩容脚本**（每新增一台电脑或手机执行 `sudo /usr/local/sbin/add-xray-client.sh <tag>`，如 `win` / `mac` / `ios`）：

```bash
cat <<'EOF' | sudo tee /usr/local/sbin/add-xray-client.sh >/dev/null
#!/usr/bin/env bash
set -euo pipefail
umask 077

TAG="${1:?Usage: add-xray-client.sh <tag>}"
CFG="/usr/local/etc/xray/config.json"
PUB_FILE="/usr/local/etc/xray/public.key"
LOCAL_USER="${SUDO_USER:-$USER}"

if jq -e --arg tag "$TAG" '.inbounds[0].settings.clients[] | select(.email == $tag)' "$CFG" >/dev/null; then
  echo "Client tag '${TAG}' already exists." >&2
  exit 1
fi

NEW_UUID=$(/usr/local/bin/xray uuid)
PUB_KEY=$(cat "$PUB_FILE")
SNI=$(jq -r '.inbounds[0].streamSettings.realitySettings.serverNames[0]' "$CFG")
SHORT_ID=$(jq -r '.inbounds[0].streamSettings.realitySettings.shortIds[0]' "$CFG")
VM_IP=$(curl -fsSL -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/network-interfaces/0/access-configs/0/external-ip || echo "<VM_EXTERNAL_IP>")

TMP_CFG=$(mktemp)
jq --arg uuid "$NEW_UUID" --arg tag "$TAG" \
  '.inbounds[0].settings.clients += [{id: $uuid, flow: "xtls-rprx-vision", email: $tag}]' \
  "$CFG" > "$TMP_CFG"
chown root:xray "$TMP_CFG"
chmod 640 "$TMP_CFG"
mv "$TMP_CFG" "$CFG"
systemctl restart xray

URI="vless://${NEW_UUID}@${VM_IP}:443?encryption=none&flow=xtls-rprx-vision&security=reality&sni=${SNI}&fp=chrome&pbk=${PUB_KEY}&sid=${SHORT_ID}&type=tcp#${TAG}"
TXT_OUT="/home/${LOCAL_USER}/xray-${TAG}.txt"
PNG_OUT="/home/${LOCAL_USER}/xray-${TAG}-qr.png"
printf '%s\n' "$URI" > "$TXT_OUT"
qrencode -t PNG -o "$PNG_OUT" "$URI"
chown "${LOCAL_USER}:${LOCAL_USER}" "$TXT_OUT" "$PNG_OUT"
chmod 600 "$TXT_OUT" "$PNG_OUT"
echo "ADDED_CLIENT=${TAG} QR=${PNG_OUT}"
qrencode -t ansiutf8 "$URI"
EOF
sudo chmod 755 /usr/local/sbin/add-xray-client.sh
```

> **安全清理提示**：用户手机扫码或通过 Browser SSH 下载完客户端链接/二维码后，建议及时删除云主机 `~/` 下的明文 `.txt` 与 `.png` 文件（`rm -f ~/xray-*.txt ~/xray-*-qr.png`）；配置参数仍保存在服务端受保护的 `/usr/local/etc/xray/config.json` 中。

### 5. 常见服务端迁移与临时 IP 轮换处理
- **从旧 WireGuard 迁移到 Xray**：先执行 `sudo systemctl disable --now wg-quick@wg0`（可保留 `/etc/wireguard/wg0.conf` 作应急回滚），再运行上方 Xray 初始化。
- **VM 重启导致临时公网 IP 变更**：只需要把新 IP 更新进各客户端的 `server` / 地址字段，服务端现有 UUID、`privateKey`、`public.key` 与 `shortId` 全部无需重新生成。

---

## 五、上线 24–48 小时 SKU 核账与常见误报排雷

进入 `Google Cloud Console → 结算 → 报告`（`.../billing/<BILLING_ACCOUNT_ID>/reports`），将 **分组依据** 设为 **`SKU`**，先看「不勾选赠金（原始费用）」，再切换「勾选赠金/折扣（净扣款）」核对：

| SKU 类别 | 健康状态（预算内） | 常见误报 / 异常红灯 |
| :--- | :--- | :--- |
| `E2 Instance`（`us-west1` 等） | 原始约 `US$6/月` 级，计入 Always Free 后净费接近 `$0` | 出现非指定免费区域或非 `e2-micro` 计费 → 立即核查实例区域与机型 |
| `Storage PD Capacity`（`20 GB`） | Always Free `30 GB` 内应为 `$0` | 出现 `Snapshot` 快照费或 `Balanced/SSD` 盘费 → 关闭快照计划并换回 `pd-standard` |
| `Network Egress` | **全部落在 `Standard Tier`**（`200 GiB/月` 内 `$0`） | 出现 **`Premium Tier`** 高价出站费用 → 立刻停改网卡层级或核查流量异常 |
| `External IP`（在用临时 IPv4） | 唯一常规硬支出，约 `US$3.65/月`（低于 `$10` 月赠金） | 出现多个未挂载的闲置静态 IP 计费 → 释放闲置静态 IP |
| `Network Intelligence Center` | 未启用相关 API 的无组织个人项目常见少量原始费用 | **非异常**：GCP 通常给予 **100% 平台折扣**，不消耗迎新赠金也不扣月度开发者赠金；切换「勾选赠金/折扣」确认净费为 `$0` 即可 |

# WireGuard 与 Windows 客户端标准命令手册（脱敏模板）

> 所有占位符（如 `<VM_EXTERNAL_IP>`、`<USER>`、`<SERVER_PUBLIC_KEY>`）使用前替换为真实值。严禁在日志或记忆库中保存明文 `PrivateKey`。

---

## 1. Debian 12 首次部署 WireGuard + Peer 1（`10.66.66.2/32`）

在 GCP Browser SSH 终端内分步执行（仅使用 Debian 官方软件源）：

```bash
# 1) 安装官方包
sudo apt-get update && sudo apt-get install -y wireguard iptables qrencode

# 2) 初始化内核转发、NAT 与 Peer 1 配置（默认 0 缩进写入，避免 heredoc 报错）
cat <<'EOF' | sudo tee /tmp/init-wg.sh >/dev/null
#!/usr/bin/env bash
set -euo pipefail
echo "net.ipv4.ip_forward=1" > /etc/sysctl.d/99-wireguard.conf
sysctl --system >/dev/null
IFACE=$(ip -o -4 route show to default | awk '{print $5; exit}')
VM_IP="<VM_EXTERNAL_IP>"
LOCAL_USER="${SUDO_USER:-$USER}"

umask 077
mkdir -p /etc/wireguard
wg genkey | tee /etc/wireguard/server_private.key | wg pubkey > /etc/wireguard/server_public.key
wg genkey | tee /etc/wireguard/client_private.key | wg pubkey > /etc/wireguard/client_public.key

S_PRIV=$(cat /etc/wireguard/server_private.key)
S_PUB=$(cat /etc/wireguard/server_public.key)
C_PRIV=$(cat /etc/wireguard/client_private.key)
C_PUB=$(cat /etc/wireguard/client_public.key)

cat > /etc/wireguard/wg0.conf <<WG
[Interface]
Address = 10.66.66.1/24
ListenPort = 51820
PrivateKey = ${S_PRIV}
PostUp = iptables -A FORWARD -i wg0 -j ACCEPT; iptables -A FORWARD -o wg0 -j ACCEPT; iptables -t nat -A POSTROUTING -o ${IFACE} -j MASQUERADE
PostDown = iptables -D FORWARD -i wg0 -j ACCEPT; iptables -D FORWARD -o wg0 -j ACCEPT; iptables -t nat -D POSTROUTING -o ${IFACE} -j MASQUERADE

[Peer]
PublicKey = ${C_PUB}
AllowedIPs = 10.66.66.2/32
WG
chmod 600 /etc/wireguard/wg0.conf
systemctl enable --now wg-quick@wg0

cat > "/home/${LOCAL_USER}/wg-client.conf" <<CFG
[Interface]
PrivateKey = ${C_PRIV}
Address = 10.66.66.2/32
DNS = 1.1.1.1, 8.8.8.8

[Peer]
PublicKey = ${S_PUB}
Endpoint = ${VM_IP}:51820
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
CFG
chown "${LOCAL_USER}:${LOCAL_USER}" "/home/${LOCAL_USER}/wg-client.conf"
chmod 600 "/home/${LOCAL_USER}/wg-client.conf"
echo "WG_SETUP_OK IFACE=${IFACE} PUB=${S_PUB}"
EOF

sudo bash /tmp/init-wg.sh && sudo rm -f /tmp/init-wg.sh

# 3) 验收并打印手机端二维码
sudo systemctl is-active wg-quick@wg0 && sudo wg show && cat /proc/sys/net/ipv4/ip_forward && qrencode -t ansiutf8 < ~/wg-client.conf
```

---

## 2. 在线热追加独立设备 Peer（如电脑端 `10.66.66.3/32`，不重启 `wg0`）

> 变更 `CLIENT_IP`（如 `10.66.66.3`、`10.66.66.4`）与文件前缀即可反复扩容，在线设备不断线。

```bash
cat <<'EOF' | sudo tee /tmp/add-peer.sh >/dev/null
#!/usr/bin/env bash
set -euo pipefail
umask 077
PEER_TAG="win"
CLIENT_IP="10.66.66.3/32"
VM_IP="<VM_EXTERNAL_IP>"
LOCAL_USER="${SUDO_USER:-$USER}"
OUT_CONF="/home/${LOCAL_USER}/wg-${PEER_TAG}.conf"

if [ ! -f "/etc/wireguard/${PEER_TAG}_private.key" ]; then
  wg genkey | tee "/etc/wireguard/${PEER_TAG}_private.key" | wg pubkey > "/etc/wireguard/${PEER_TAG}_public.key"
fi
S_PUB=$(cat /etc/wireguard/server_public.key)
P_PRIV=$(cat "/etc/wireguard/${PEER_TAG}_private.key")
P_PUB=$(cat "/etc/wireguard/${PEER_TAG}_public.key")

if ! grep -q "${CLIENT_IP}" /etc/wireguard/wg0.conf; then
  printf '\n[Peer]\nPublicKey = %s\nAllowedIPs = %s\n' "${P_PUB}" "${CLIENT_IP}" >> /etc/wireguard/wg0.conf
fi
wg set wg0 peer "${P_PUB}" allowed-ips "${CLIENT_IP}"

cat > "${OUT_CONF}" <<CFG
[Interface]
PrivateKey = ${P_PRIV}
Address = ${CLIENT_IP}
DNS = 1.1.1.1, 8.8.8.8

[Peer]
PublicKey = ${S_PUB}
Endpoint = ${VM_IP}:51820
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
CFG
chown "${LOCAL_USER}:${LOCAL_USER}" "${OUT_CONF}"
chmod 600 "${OUT_CONF}"
echo "PEER_OK TAG=${PEER_TAG} PUB=${P_PUB}"
EOF

sudo bash /tmp/add-peer.sh && sudo rm -f /tmp/add-peer.sh && sudo wg show && ls -l ~/wg-win.conf
```

---

## 3. Windows 前置冲突排查与官方安装包双校验（PowerShell）

```powershell
# 1) 只读排查已有虚拟网卡、系统代理与远控进程（防止双 TUN 冲突）
Get-NetAdapter | Select-Object Name, InterfaceDescription, Status | Format-Table -AutoSize
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' -ErrorAction SilentlyContinue |
  Select-Object ProxyEnable, ProxyServer
Get-Process -ErrorAction SilentlyContinue |
  Where-Object { $_.ProcessName -match 'clash|mihomo|v2ray|xray|sing|tailscale|wireguard' } |
  Select-Object ProcessName, Id

# 2) 从 winget 查最新官方 MSI 地址与 SHA256
& "$env:LOCALAPPDATA\Microsoft\WindowsApps\winget.exe" show WireGuard.WireGuard --accept-source-agreements

# 3) 下载官方 MSI 并校验 SHA256 + Authenticode 签名（不触发安装/UAC）
$url = '<OFFICIAL_WIREGUARD_MSI_URL>'
$expectedHash = '<OFFICIAL_SHA256_UPPERCASE>'
$target = Join-Path $env:USERPROFILE 'Downloads\wireguard-installer.msi'
Invoke-WebRequest -Uri $url -OutFile $target -UseBasicParsing
$hash = (Get-FileHash -Path $target -Algorithm SHA256).Hash
$sig = Get-AuthenticodeSignature -FilePath $target
[PSCustomObject]@{
  Path        = $target
  Bytes       = (Get-Item $target).Length
  Sha256Match = ($hash -eq $expectedHash)
  SigStatus   = $sig.Status
  Signer      = $sig.SignerCertificate.Subject
}
```

---

## 4. Windows 端 WireGuard 与 Tailscale 共存配置与验收

当需要让 Windows WireGuard 与 Tailscale（如 `Tailscale Serve` / `Funnel` / MagicDNS）同时在线时，**不要**使用 `AllowedIPs = 0.0.0.0/0`（会触发 Windows WireGuard WFP Kill Switch 截断 Tailscale 流量）。

### 4.1 替换 `[Peer]` 的 `AllowedIPs`（43 条严格校验 CIDR）

在 WireGuard 客户端选中隧道 → **停用** → **编辑** → 只替换 `[Peer]` 下的 `AllowedIPs` 这一行（已排除 `0.0.0.0/8`、`10.0.0.0/8`、`100.64.0.0/10`、`127.0.0.0/8`、`172.16.0.0/12`、`192.168.0.0/16`、`224.0.0.0/4`、`240.0.0.0/4`，并保留 WireGuard 内网 `10.66.66.0/24`；若服务端内网段不同可替换该段）：

> 严禁手敲或拆行转抄，请整行原样复制；WireGuard GUI 为高完整性进程（`UIPI=BLOCKED`），必须由用户亲自在 GUI 粘贴保存并重新激活。

```ini
AllowedIPs = 1.0.0.0/8, 2.0.0.0/7, 4.0.0.0/6, 8.0.0.0/7, 10.66.66.0/24, 11.0.0.0/8, 12.0.0.0/6, 16.0.0.0/4, 32.0.0.0/3, 64.0.0.0/3, 96.0.0.0/6, 100.0.0.0/10, 100.128.0.0/9, 101.0.0.0/8, 102.0.0.0/7, 104.0.0.0/5, 112.0.0.0/5, 120.0.0.0/6, 124.0.0.0/7, 126.0.0.0/8, 128.0.0.0/3, 160.0.0.0/5, 168.0.0.0/6, 172.0.0.0/12, 172.32.0.0/11, 172.64.0.0/10, 172.128.0.0/9, 173.0.0.0/8, 174.0.0.0/7, 176.0.0.0/4, 192.0.0.0/9, 192.128.0.0/11, 192.160.0.0/13, 192.169.0.0/16, 192.170.0.0/15, 192.172.0.0/14, 192.176.0.0/12, 192.192.0.0/10, 193.0.0.0/8, 194.0.0.0/7, 196.0.0.0/6, 200.0.0.0/5, 208.0.0.0/4
```

### 4.2 启动 Tailscale 与双隧道全套验收（PowerShell）

WireGuard 激活后运行以下只读验收命令（占位符 `<WG_IFACE>`、`<VM_EXTERNAL_IP>`、`<TS_HOSTNAME>` 替换为真实值）：

```powershell
# 1) 启动 Tailscale（不加覆盖标志）
tailscale up

# 2) 核查网卡、Serve 与路由归属（确认 <WG_IFACE> 上无 0.0.0.0/0，Tailscale 接管 /32 与 100.100.100.100/32）
Get-NetAdapter | Where-Object { $_.Name -match '<WG_IFACE>|Tailscale' } | Select-Object Name, Status, ifIndex | Format-Table -AutoSize
Get-NetRoute -AddressFamily IPv4 | Where-Object { $_.DestinationPrefix -in @('0.0.0.0/0','10.66.66.0/24') } | Select-Object InterfaceAlias, DestinationPrefix, NextHop, RouteMetric | Format-Table -AutoSize
Get-NetRoute -AddressFamily IPv4 -InterfaceAlias Tailscale | Select-Object InterfaceAlias, DestinationPrefix, NextHop, RouteMetric | Format-Table -AutoSize
tailscale status
tailscale serve status

# 3) 验证公网出口 IP 走 <VM_EXTERNAL_IP>、局域网网关可达、公网 DNS 与 MagicDNS 正常
curl.exe -s --max-time 10 https://api.ipify.org
Resolve-DnsName -Name google.com -Type A | Select-Object -First 3 Name, IPAddress
Resolve-DnsName -Name <TS_HOSTNAME>.ts.net -Type A | Select-Object -First 3 Name, IPAddress
```

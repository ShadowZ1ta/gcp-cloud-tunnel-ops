# 多端客户端配置与分流手册（Windows / macOS / iOS / Android 脱敏模板）

> **安全红线**：本文档全部使用 `<VM_EXTERNAL_IP>`、`<UUID>`、`<REALITY_PUBLIC_KEY>`、`<REALITY_SHORT_ID>`、`<REALITY_SNI>` 等占位符。
> 给用户交付真实配置时，节点敏感字段只能从用户本机受保护位置或密码管理器读取，**严禁**写入仓库、知识库、日志或公开频道消息。

---

## 一、多端客户端选型与通用边界

| 平台 | 推荐客户端（内核） | 接入方式 | 分流与特性 | 关键红线 / 限制 |
| :--- | :--- | :--- | :--- | :--- |
| **Windows PC** | Clash Verge Rev（Mihomo） | VLESS + REALITY + 服务/TUN 模式 | 规则 + Fake-IP + 国内按 IP DoH；支持与 Tailscale 共存 | 勿与其他全路由 TUN/WireGuard 双开；排查泄露 UDP 端口的第三方后台服务 |
| **macOS**（Apple Silicon / Intel） | Clash Verge Rev（Mihomo） | VLESS + REALITY + LaunchDaemon 服务/TUN | 复用同一份 YAML 模板；支持与 Tailscale 共存 | 初次开服务模式需输入管理员密码；如遇 `utun` 冲突可将 `tun.stack` 切到 `gvisor` |
| **iPhone / iPad**（iOS） | Streisand（Xray-core） | VLESS + REALITY + `{...}` 路由 JSON | 局域网与国内 IP/域名直连，其余流量走隧道 | **iOS 系统一次只能开 1 个 VPN**，开启 Streisand 时 Tailscale 会自动断开 |
| **Android 手机** | v2rayNG / ClashMetaForAndroid | VLESS + REALITY 链接或通用 YAML | 原生支持 `geosite:cn` / `geoip:cn` 绕过大陆与局域网分流 | **Android 系统一次只能开 1 个 VPN**，开启时 Tailscale 会自动断开 |
| **备用 WireGuard** | 官方 WireGuard 客户端 | UDP `51820`（独立设备 Peer） | 全量或排除私网/Tailscale CIDR 隧道 | **严禁**多设备共用同一份 `.conf`（同公钥互踢掉线） |

---

## 二、Windows & macOS 通用 Clash Verge Rev 脱敏 YAML 模板

> 适用于 Windows 与 macOS 上的 Clash Verge Rev（Mihomo 内核），支持与 Tailscale 共存，并采用国内按 IP DoH 与 `geolocation-!cn` 前置分流。使用前将 `proxies:` 段中的 `<...>` 替换为真实节点参数。

```yaml
mixed-port: 7897
allow-lan: false
mode: rule
log-level: warning
ipv6: false
unified-delay: true
tcp-concurrent: true

dns:
  enable: true
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  fake-ip-filter:
    - "*.lan"
    - "*.local"
    - "*.ts.net"
    - "+.tailscale.com"
    - "+.tailscale.io"
    - "+.msftconnecttest.com"
    - "+.msftncsi.com"
    - "+.ntp.org"
    - "time.*.com"
    # 可按需追加需走真实 IP 的国内银行、即时通讯或行情软件域名（如 "+.example.cn"）
  default-nameserver:
    - 223.5.5.5
    - 119.29.29.29
  proxy-server-nameserver:
    - https://223.5.5.5/dns-query
    - 223.5.5.5
    - 119.29.29.29
  nameserver:
    - https://dns.alidns.com/dns-query
    - https://doh.pub/dns-query
  nameserver-policy:
    "+.ts.net": 100.100.100.100
    "geosite:cn,private":
      - https://223.5.5.5/dns-query
      - https://1.12.12.12/dns-query
      - 223.5.5.5
      - 119.29.29.29
    "geosite:geolocation-!cn":
      - https://1.1.1.1/dns-query#Proxy
      - https://8.8.8.8/dns-query#Proxy
  fallback:
    - https://1.1.1.1/dns-query#Proxy
    - https://8.8.8.8/dns-query#Proxy
  fallback-filter:
    geoip: true
    geoip-code: CN

tun:
  enable: true
  stack: mixed  # 仅允许 mixed / system / gvisor；严禁误填 mips（静态校验能过但 TUN 必失效）
  auto-route: true
  auto-detect-interface: true
  strict-route: false
  dns-hijack:
    - any:53
    - tcp://any:53
  route-exclude-address:
    - 100.64.0.0/10
    - 192.168.0.0/16
    - 10.0.0.0/8
    - 172.16.0.0/12
    - fc00::/7
    - fd7a:115c:a1e0::/48
    - fe80::/10

proxies:
  - name: "My-GCP-REALITY"
    type: vless
    server: "<VM_EXTERNAL_IP>"
    port: 443
    uuid: "<UUID>"
    network: tcp
    tls: true
    udp: true
    flow: xtls-rprx-vision
    servername: "<REALITY_SNI>"
    client-fingerprint: chrome
    reality-opts:
      public-key: "<REALITY_PUBLIC_KEY>"
      short-id: "<REALITY_SHORT_ID>"

proxy-groups:
  - name: "Proxy"
    type: select
    proxies:
      - "My-GCP-REALITY"
      - DIRECT
  - name: "AI-Services"
    type: select
    proxies:
      - "My-GCP-REALITY"
      - "Proxy"

rules:
  # Tailscale 共存网段与域名最优先直连
  - IP-CIDR,100.64.0.0/10,DIRECT,no-resolve
  - IP-CIDR6,fd7a:115c:a1e0::/48,DIRECT,no-resolve
  - DOMAIN-SUFFIX,ts.net,DIRECT
  - DOMAIN-SUFFIX,tailscale.com,DIRECT
  - DOMAIN-SUFFIX,tailscale.io,DIRECT
  - GEOIP,PRIVATE,DIRECT,no-resolve
  # 如需为特定国内业务或特定海外服务分组，可在此追加 DOMAIN-SUFFIX 规则：
  # - DOMAIN-SUFFIX,example-cn.com,DIRECT
  # - DOMAIN-SUFFIX,github.com,Proxy
  # - DOMAIN-SUFFIX,githubusercontent.com,Proxy
  # 必须先匹配非国内域名，再匹配国内域名与 IP
  - GEOSITE,geolocation-!cn,Proxy
  - GEOSITE,cn,DIRECT
  - GEOIP,CN,DIRECT
  - MATCH,Proxy
```

---

## 三、Windows 新机配置 SOP（Clash Verge Rev）

### 1. 安装与基础模式
1. 从 GitHub 官方仓库 `clash-verge-rev/clash-verge-rev` 下载 Windows 安装包（x64 / arm64），核对 SHA256 后由用户双击安装。
2. 数据与配置目录：`%APPDATA%\io.github.clash-verge-rev.clash-verge-rev\`（含 `verge.yaml`、`config.yaml`、`profiles\`、`logs\`）。
3. 导入第二节 YAML 模板并激活 → 在 Clash Verge **设置** 中：
   - 安装并开启 **服务模式**（`clash_verge_service`）
   - 开启 **TUN 模式（虚拟网卡模式）**（`enable_tun_mode: true`）
   - 关闭 **系统代理**（`enable_system_proxy: false`，确认 `HKCU\...\Internet Settings\ProxyEnable = 0`）
4. **防冲突提示**：运行 Clash Verge TUN 时，不要同时启用其他虚拟网卡软件或全局 WireGuard 隧道。若发现本机某些第三方主板灯控或硬件监控后台服务泄露大量 UDP 动态端口（拖垮 WinSock `10055`），须将其设为 **`Manual` 手动启动**。

### 2. 开机自启关键坑点与原生注册方式
- **重要发现**：新版 Clash Verge Rev（v2.x）在 Windows 上**原生使用计划任务 `\Clash Verge`** 实现开机自启，而不是 `HKCU\...\Run` 或「启动」文件夹快捷方式；**仅手动修改 `verge.yaml` 里的 `enable_auto_launch: true` 不会在启动时自动建任务**。
- **首选姿势**：先在 Clash Verge 界面设置中点击打开 **「开机自启」**（如需登录后直接隐藏进托盘，同时打开 **「静默启动」** 即 `enable_silent_start: true`）。
- **CLI 补齐姿势（当 `verge.yaml` 为 `true` 但系统里缺失 `\Clash Verge` 任务时）**：
  1. 用 **UTF-16 LE with BOM** 编码写入 `%APPDATA%\io.github.clash-verge-rev.clash-verge-rev\tasks\clash-verge-task-user.xml`（不要同时写 `HKCU\...\Run` 造成重复）：

```xml
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
      <UserId><COMPUTERNAME>\<USERNAME></UserId>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId><COMPUTERNAME>\<USERNAME></UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>Parallel</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>false</AllowHardTerminate>
    <StartWhenAvailable>false</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>3</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command><CLASH_VERGE_EXE_PATH></Command>
    </Exec>
  </Actions>
</Task>
```

  2. 在 PowerShell 中创建任务（注意：若通过脚本重启 `clash-verge.exe`，要用 `Invoke-CimMethod Win32_Process Create` 脱离进程，不要用 `Start-Process` 否则随子壳退出而关闭）：

```powershell
& schtasks.exe /Create /TN "Clash Verge" /XML "$env:APPDATA\io.github.clash-verge-rev.clash-verge-rev\tasks\clash-verge-task-user.xml" /F
Get-ScheduledTask -TaskName 'Clash Verge' | Select-Object TaskName, State
```

### 3. Windows 验收命令（PowerShell）

```powershell
# 1) 网卡 Meta 为 Up、系统代理 ProxyEnable=0、7897 监听正常
Get-NetAdapter | Where-Object { $_.Name -match 'Meta|Tailscale' } | Select-Object Name, Status, ifIndex
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' | Select-Object ProxyEnable, ProxyServer
Get-NetTCPConnection -LocalPort 7897 -State Listen -ErrorAction SilentlyContinue

# 2) UDP 动态端口总数保持健康（< 2000，正常桌面约 50–300）
(Get-NetUDPEndpoint).Count

# 3) 双端分流探测（国内直连走本地出口，海外走云主机出口）
curl.exe -s --max-time 8 https://myip.ipip.net
curl.exe -s --max-time 8 https://api.ipify.org
```

---

## 四、macOS 新机配置 SOP（Clash Verge Rev）

### 1. 官方路径清单（macOS）
- 应用安装位置：`/Applications/Clash Verge.app`
- 用户配置目录：`~/Library/Application Support/io.github.clash-verge-rev.clash-verge-rev/`（内含 `verge.yaml`、`config.yaml`、`profiles/`）
- 服务模式守护文件：
  - `/Library/LaunchDaemons/io.github.clash-verge-rev.clash-verge-rev.service.plist`
  - `/Library/PrivilegedHelperTools/io.github.clash-verge-rev.clash-verge-rev.service.bundle/`

### 2. 配置步骤
1. 从官方 GitHub Releases 下载对应芯片的 `.dmg`（Apple Silicon 选 `aarch64`，Intel 选 `x64`），核对官方发布页 SHA256 后拖入 `/Applications`。
   - 若首次打开被 Gatekeeper 拦截，在确认安装包来自官方源并核对哈希后，由用户自行在「系统设置 → 隐私与安全性 → 仍要打开」放行（或确认无误后执行 `xattr -cr "/Applications/Clash Verge.app"`）。
2. 导入第二节同一份 YAML 模板并激活。
3. 在 Clash Verge **设置** 中：
   - 安装并开启 **Service Mode（服务模式）**（首次需输入 macOS 管理员密码授权安装 Helper）
   - 开启 **TUN Mode**，关闭 **System Proxy**（仅在极少数不走 TUN 的 CLI 需要时读 `127.0.0.1:7897`）
   - 开启 **Auto Launch（登录时打开）** 与按需开启 **Silent Start**
4. **Tailscale 共存注意**：`route-exclude-address` 与 `fake-ip-filter` 模板可直接复用；若在 macOS 上同时启用 Tailscale 与 Clash TUN 出现 `utun` 路由冲突或部分连接异常，把配置中的 `tun.stack` 从 `mixed` 改为 `gvisor` 并重启核心即可。

### 3. macOS 验收命令（Terminal）

```bash
# 1) 查看 Clash TUN 与 Tailscale utun 虚拟网卡及 7897 端口监听
ifconfig | grep -E '^(utun|flags=)' -A 2
lsof -nP -iTCP:7897 -sTCP:LISTEN

# 2) 验证国内直连 IP 与海外出口 IP
curl -s --max-time 8 https://myip.ipip.net
curl -s --max-time 8 https://api.ipify.org

# 3) 若开启 Tailscale，核对组网连通性
tailscale status
```

---

## 五、手机 iOS 配置 SOP（Streisand · Xray-core）

### 1. 节点导入与参数核对
- 从受保护的本地二维码（或本地加密备忘）导入 `vless://` 节点，节点编辑页保持以下关键参数，**不要在节点页找分流配置**：
  - 协议类型：`VLESS` ｜ 端口：`443` ｜ Flow：`xtls-rprx-vision` ｜ 加密：`none`
  - 传输协议：`TCP` ｜ 传输层安全：`REALITY` ｜ Fingerprint：`chrome`
  - **分片**、**Mux**：均保持 **关闭**

### 2. 路由分流五步操作（iOS 实测流程）
1. 点右下角 **⚙️ 设置 → 路由 → 资源文件** → 点 **「全部更新」**，等待 `geoip.dat` 与 `geosite.dat` 更新到最新日期，并打开顶部 **「自动更新」**。
2. 点 **`<`** 返回 **「路由」** 页面 → 点右侧 **`+`** 新建路由方案（注：没有任何路由方案时，顶部的「启用」开关会点不动）。
3. 点 **`{...} JSON 编辑器`**。
   - **关键坑点**：此处顶层直接就是路由对象 `{"domainStrategy": ..., "rules": [...]}`，**不要**在外面多套一层 `"routing": {...}`。
4. 点蓝色 **`粘贴`** 贴入下面第 3 小节的 JSON → 确认右上角显示 **`JSON 有效 ✅`** → 可选填写 `名称`（如 `CN-Bypass`）→ 点右上角 **`保存`**。
5. 返回 **「路由」** 页面打开 **`启用`** 并选中 `CN-Bypass` → 点左下角 🏠 回首页，**断开再重新连接一次** VPN（「重启隧道以应用更改」）。

### 3. Streisand 可直接粘贴的完整分流 JSON

> **踩坑警示**：`domainStrategy` 设为 `"IPIfNonMatch"` 时，Xray 会在第一轮域名未命中后解析 DNS 再走第二轮 IP 匹配（命中 `geoip:cn`）；**严禁**在 `rules` 末尾添加 `"network": "tcp,udp" -> "proxy"` 之类全量兜底规则，否则第一轮就会截断并跳过 `geoip:cn` 检查。Xray 对未命中流量本就默认走主节点出站。

```json
{
  "domainStrategy": "IPIfNonMatch",
  "rules": [
    {
      "type": "field",
      "ip": [
        "geoip:private"
      ],
      "outboundTag": "direct"
    },
    {
      "type": "field",
      "domain": [
        "geosite:geolocation-!cn"
      ],
      "outboundTag": "proxy"
    },
    {
      "type": "field",
      "domain": [
        "geosite:cn"
      ],
      "outboundTag": "direct"
    },
    {
      "type": "field",
      "ip": [
        "geoip:cn"
      ],
      "outboundTag": "direct"
    }
  ]
}
```

> 可按需在 `geosite:cn` 之前追加一组 `"outboundTag": "direct"` 规则显式直连特定国内 App 域名，或在 `geosite:geolocation-!cn` 中保留常用海外开发服务域名（写法：`"domain:github.com"`）。

### 4. iOS 验收与单 VPN 限制
- **国内直连验收**：手机浏览器访问国内 IP 查询页，应显示当前本地宽带/5G 运营商归属地 IP。
- **海外隧道验收**：访问 `https://api.ipify.org` 或常用海外开发站，应正常连通且显示云主机出口 IP。
- **多工具共存注意**：iOS 系统同时只允许激活 1 个 VPN 配置，切去 Tailscale 时 Streisand 会断开；若需要像桌面端一样做多节点策略组（例如多个地区出口分流），iOS 端可改用 Shadowrocket / Stash 导入 Clash 规则。

---

## 六、Android 手机端快速配置（v2rayNG / ClashMetaForAndroid）

### 路线 A：轻量首选 `v2rayNG`（推荐）
1. 从官方 GitHub Releases（`2dust/v2rayNG`）下载对应架构安装包（通常为 `arm64-v8a`）并核验 SHA256 后安装。
2. 扫描服务端生成的独立设备二维码，或从剪贴板导入 `vless://` 节点链接（确认已填入 `flow: xtls-rprx-vision`、`security: reality`、`fp: chrome`）。
3. 进入 `v2rayNG` **设置 → 路由设置 → 预定义规则**，选择 **`绕过局域网及中国大陆地址`**，并在 **Geo 资源文件** 中更新一次 `geoip.dat` 与 `geosite.dat`。
4. 回到主页连接并验证：国内 IP 查询显示本地运营商 IP、海外测试页显示云主机出口 IP。

### 路线 B：需要与桌面端规则完全一致 `ClashMetaForAndroid`
- 从官方 GitHub Releases（`MetaCubeX/ClashMetaForAndroid`）安装后，直接导入第二节的通用 Mihomo YAML 模板（将 `<...>` 替换为该设备独立节点参数即可），无需额外手写分流 JSON。
- **系统限制同 iOS**：Android 同为单 VPN 槽位，无法同时开启 `v2rayNG` / `ClashMetaForAndroid` 与 `Tailscale`。

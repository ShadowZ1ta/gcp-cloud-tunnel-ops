---
name: gcp-cloud-tunnel-ops
description: >-
  面向 Google AI Pro / Google Developer Program 会员的端到端自动化私密隧道与云主机控费 SOP：
  串联 GCP 月度赠金核查、原始消耗预算告警、Always Free e2-micro 建机（gcloud / 浏览器双轨）、
  Debian 12 部署 Xray-core（VLESS-REALITY + BBR）与备用 WireGuard、以及 Windows / macOS
  （Clash Verge Rev TUN 分流与自启）和手机（iOS Streisand / Android v2rayNG）多端配置、Tailscale
  共存与 SKU 排障。涉 Google 会员赠金建机、GCP 自动化配置、新设备配流或 Streisand/Clash 路由时使用。
---

# GCP 自动化建机、多端分流与额度监控 SOP

## 一、目标、适用对象与参考手册地图

持有 **Google AI Pro / Google Developer Program 会员**（含每月约 `US$10` 开发者赠金）的用户安装本 Skill 后，Agent 可按「建机前确认 → 赠金与预算守卫 → Always Free 建机 → Xray / WireGuard 部署 → 多端客户端分流 → SKU 核账」全流程自动化推进；遇到登录、绑卡、人机验证或系统提权时精准停下交还用户，过门禁后继续执行。

| 参考手册（按需加载） | 覆盖内容 | 什么时候读 |
| :--- | :--- | :--- |
| [gcp-automation-and-xray.md](./references/gcp-automation-and-xray.md) | `gcloud` / 浏览器双轨建机、人机门禁、Xray VLESS-REALITY + BBR SHA256 官方校验安装、多设备热扩容、SKU 误报排雷 | 从零领取会员赠金建机、部署服务端、核对账单时 |
| [multi-device-client-setup.md](./references/multi-device-client-setup.md) | Windows / macOS 通用 Clash Verge YAML、Win 计划任务自启、macOS 路径与验收、iOS Streisand 五步 + JSON、Android 配置 | 给新 Windows、新 Mac、新手机（iOS / Android）配客户端时 |
| [wireguard-setup-commands.md](./references/wireguard-setup-commands.md) | Debian 12 原生 WireGuard 部署、热加 Peer、Windows 安装包校验与 43-CIDR Tailscale 共存方案 | 用户明确指定用裸 WireGuard（替代或备用 Xray）时 |

---

## 二、动工前必问 4 项参数 + 安全红线与人机接力门禁

### 1. 动工前向用户确认 4 项基础信息
1. **账号与结算币种**：是否已登录持有 AI Pro / Developer Program 会员的 Google 账号、准备使用的结算账号名称及本地币种（如 `USD` / `HKD` / `EUR` / `JPY` 等）。
2. **自动化执行环境**：本机是否已安装并授权 `gcloud` CLI（决定走 `gcloud` 无头建机还是浏览器自动化 + Browser SSH）。
3. **隧道协议路线**：默认主推 **Xray VLESS-REALITY（TCP 443 + BBR）**；仅当用户明确要求时采用备用 **WireGuard（UDP 51820）**。
4. **目标客户端与组网**：需要接入哪些设备（Windows / macOS / iOS / Android），以及桌面端是否需要与 **Tailscale** 双隧道共存。

### 2. 合规与人机接力门禁
- **合法自用与防盲装铁律**：仅用于本人合法自用的私密加密隧道；**严禁**执行第三方未知 `curl ... | bash` 安装脚本（Xray 官方 Release 必须验证 `.dgst` SHA256；WireGuard 只装 Debian 官方源）；**严禁**搭建无认证开放代理（Open Proxy）。
- **凭据脱敏铁律**：文档、仓库、日志与公开消息中**只写占位符**（`<VM_EXTERNAL_IP>`、`<UUID>`、`<REALITY_PUBLIC_KEY>`、`<REALITY_SHORT_ID>`、`<REALITY_SNI>`、`<BILLING_ACCOUNT_ID>`、`<PROJECT_ID>`），严禁写入真实公网 IP、私钥或 UUID。
- **四道强制交还人工门禁（严禁 Agent 代劳）**：① Google 账号登录 / 2FA；② 绑定外币卡 / Prepay 验证；③ CAPTCHA / 人机验证；④ 本机 Windows UAC 或 macOS 管理员密码弹窗。
- **Trial 安全网保护**：若结算页顶部出现「激活 / 升级完整账号（Activate / Upgrade）」横幅，**禁止主动点击**，保留赠金耗尽自动停机兜底。
- **浏览器自动化降本**：网页端优先走无图 UIA 控件或 OCR 定位，截图仅留给建机参数复核与完成验收。

---

## 三、阶段一：Google 会员赠金核查、多结算账号排雷与原始预算守卫

> 详细操作与 CLI 核对命令见 [gcp-automation-and-xray.md](./references/gcp-automation-and-xray.md) 第 2 节。

1. **核查福利页与币种口径**：打开 `https://me.developers.google.com/benefits`，确认登录主号并勾选 **`始终使用此结算账号`**；页面按账号结算币种显示对应月度赠金（约合 `US$10/月`），建预算时必须与结算币种一致；若下拉框置灰但已显示余额，直接去 Cloud Console 核实，不强行改绑。
2. **多结算账号排雷**：进入 `Cloud Console → 结算 → 赠金` 核对**真正持有有效赠金的结算账号**与关联 `<PROJECT_ID>`，确保 VM 与预算挂在同一结算账号上；若见 `FreeTrialUpgrade`，向用户预警「已为付费状态，赠金耗尽会扣卡」。
3. **设置「原始消耗」月度预算告警**：在 `费用控制 → 预算和上限` 新建 `仅提醒（适用于所有服务）`，时间 `每月`、范围 `所有服务`，**务必取消勾选全部 4 项节省/赠金抵扣**（确保追踪真实原始月花费），阈值设为 **`50%` / `90%` / `100%`**（实际支出）发邮件给管理员与用户。

---

## 四、阶段二：Always Free `e2-micro` 建机与最小防火墙

> 详细 `gcloud` 自动化脚本与 Web Console 对照核对点见 [gcp-automation-and-xray.md](./references/gcp-automation-and-xray.md) 第 3 节（动手前先确认目标项目下无已有冲突 VM）。

- **区域与机型**：`us-west1`（推荐）/ `us-central1` / `us-east1` + **`e2-micro`**（享 Always Free；其余区域通常无免费实例额度，长期费用易超 `$10/月`）。
- **系统与存储**：**`Debian GNU/Linux 12 (bookworm)`** + **`20 GB pd-standard`**（≤30 GB Always Free；禁用平衡/SSD）。
- **关闭两项隐形扣费**：**数据保护 = 无备份**（禁用快照计划）、**取消勾选安装 Ops Agent**。
- **网络层级红线**：网卡的 **网络服务层级必须设为 `Standard`（标准）**（每区域每月含 `200 GiB` 免费公网出站，避开 `Premium` 高价流量）、外部 IPv4 保持 **`临时`**、网络标记填入 `proxy-vpn`。
- **最小入站防火墙**：主推 Xray 仅放行入站 `tcp:443`（`allow-xray-443`）；备选 WireGuard 仅放行 `udp:51820`（`allow-wg-51820`）。

---

## 五、阶段三：服务端隧道部署（主推 Xray VLESS-REALITY + BBR）

> 一键初始化脚本、严格校验 `config.json`、热扩容脚本与迁移注意见 [gcp-automation-and-xray.md](./references/gcp-automation-and-xray.md) 第 4 节；备选 WireGuard 见 [wireguard-setup-commands.md](./references/wireguard-setup-commands.md)。

1. **前置验证 `<REALITY_SNI>`**：挑靠近机房的大型支持 TLS 1.3 + H2 官网，用 `openssl s_client ... -tls1_3 -alpn h2` 验证返回 `TLSv1.3`、`ALPN protocol: h2` 与 `Verify return code: 0 (ok)`。
2. **安全安装与 BBR**：开启 `net.core.default_qdisc=fq` + `bbr`；从官方 `XTLS/Xray-core` GitHub Releases 下载 `Xray-linux-64.zip` 与 `.dgst` 并严格比对 SHA256 后安装至 `/usr/local/bin/xray`，以低权限用户 `xray` + `CAP_NET_BIND_SERVICE` 跑 `systemd`。
3. **`xray x25519` 新旧字段坑点**：新版 Xray-core 会输出 `PrivateKey` / `Password` / `Hash32`，其中 **`Password` 即为客户端填入的 `pbk` 公钥**（`Hash32` 无需填写）；初始化脚本已同时兼容新版 `Password:` 与旧版 `Public key:`。
4. **多设备独立凭据热扩容**：执行 `sudo /usr/local/sbin/add-xray-client.sh <tag>` 为每台新设备分配独立 UUID 并生成二维码/链接（下载到本机后及时清理云主机临时明文文件）；VM 关机重启若临时 IP 变化，只更新客户端地址字段即可，服务端密钥不变。

---

## 六、阶段四：多端客户端配置与稳态防踩坑（Windows / macOS / iOS / Android）

> 完整脱敏 YAML 模板、Windows 计划任务 XML、macOS 终端验收命令与手机图文 JSON 见 [multi-device-client-setup.md](./references/multi-device-client-setup.md)。

### 1. 多端速查表

| 平台 | 推荐客户端 | 核心配置要点 | 常见踩坑与共存 |
| :--- | :--- | :--- | :--- |
| **Windows** | Clash Verge Rev | 导入通用 YAML 模板 → 开服务模式 + TUN → 关系统代理 → 配 `\Clash Verge` 自启 | 勿与全局 WireGuard 或其他虚拟网卡工具双开；排查异常占满 UDP 端口的第三方后台服务 |
| **macOS** | Clash Verge Rev | 导入同一份 YAML 模板 → 授权 LaunchDaemon 服务模式 + TUN → 关系统代理 → 开登录自启 | 若与 Tailscale 产生 `utun` 冲突，将 `tun.stack` 切为 `gvisor` |
| **手机 iOS** | Streisand | 节点用 VLESS-REALITY（关分片与 Mux）→ 更新 `geoip`/`geosite` → 贴入顶层路由 JSON（不套 `"routing"`）→ 断连重连 | **单 VPN 限制**（无法与 Tailscale 并行）；JSON 禁加末尾 `tcp,udp -> proxy` 兜底以免跳过 `geoip:cn` |
| **手机 Android** | v2rayNG / ClashMetaForAndroid | 扫码导入 `vless://` → 选「绕过局域网及中国大陆地址」+ 更新 Geo 资源（或直接用通用 YAML） | **单 VPN 限制**（无法与 Tailscale 并行） |

### 2. Windows Clash Verge Rev (Mihomo TUN) 长期稳态 6 条铁律
1. **UDP 动态端口防耗尽（WinSock `10055`）**：Windows 动态 UDP 池仅 `16,384` 个（健康桌面 `50–300`）；若遇到某些主板灯控或硬件监控后台泄露大量 UDP 端口导致 DNS 与 TUN 失效，应设为 `Manual` 手动启动；建议巡检阈值：`>= 2,000` 预警、`>= 6,000` 查 `netstat -ano -p UDP`。
2. **`tun.stack` 合法值**：仅允许 `mixed` / `system` / `gvisor`（误填其他值可能通过静态校验但 TUN 必失效）；保持 `auto-route: true`、`auto-detect-interface: true`、`strict-route: false`、`dns-hijack: [any:53, tcp://any:53]`。
3. **国内按 IP DoH + 按需防 Fake-IP**：`nameserver-policy["geosite:cn,private"]` 与 `proxy-server-nameserver` 优先写按 IP 的 TCP DoH（`https://223.5.5.5/dns-query`、`https://1.12.12.12/dns-query`）加 `223.5.5.5` / `119.29.29.29`；将需要直连校验的国内服务域名放入 `fake-ip-filter`。
4. **海外 DoH 带 `#Proxy` 且 `geolocation-!cn` 前置**：`nameserver-policy["geosite:geolocation-!cn"]` 与 `fallback` 必须写 `#Proxy`；`rules` 中 `GEOSITE,geolocation-!cn,Proxy` 必须排在 `GEOSITE,cn,DIRECT` 之前。
5. **单TUN 与 Tailscale 共存**：勿双开多套全路由 TUN 工具；`tun.route-exclude-address` 与 `rules` 顶部对 `100.64.0.0/10`、`fd7a:115c:a1e0::/48`、`ts.net` 走 `DIRECT,no-resolve`。
6. **服务 + TUN 模式 + 原生计划任务自启**：后台定时 CLI 多不读 HKCU 系统代理，须走 **服务模式 + TUN** 并关闭系统代理（`ProxyEnable = 0`）；新版 Clash Verge Rev 在 Windows 上原生通过计划任务 `\Clash Verge`（`clash-verge-task-user.xml`）自启，**仅改 `verge.yaml` 的 `enable_auto_launch: true` 不会自动建任务**，不要混写 `HKCU\...\Run`；建议配一个只读周期巡检脚本，定期核对 UDP 总数、`Meta` 状态、`7897` 监听与 `ProxyEnable = 0`。

---

## 七、阶段五：上线后 24–48h SKU 核账与长期监控

进入 `结算 → 报告`（**分组依据 = `SKU`**），切换「不勾选赠金（看原始成本）」与「勾选赠金/折扣（看净扣款）」核对：

| SKU 类别 | 健康状态（预算内） | 异常红灯 / 常见误报 |
| :--- | :--- | :--- |
| `E2 Instance`（`us-west1` 等） | 原始约 `US$6/月` 级，计入 Always Free 后净费接近 `$0` | 出现非指定免费区域或非 `e2-micro` 计费 → 立即停机核查 |
| `Storage PD Capacity`（`20 GB`） | Always Free `30 GB` 内应为 `$0` | 出现 `Snapshot` 快照费或 `Balanced/SSD` 盘费 → 关快照换 `pd-standard` |
| `Network Egress` | 全部落在 **`Standard Tier`**（`200 GiB/月` 内 `$0`） | 出现 **`Premium Tier`** 高价出站 → 立刻检查网卡层级与大流量来源 |
| `External IP`（在用 IPv4） | 唯一常规硬支出，约 **`US$3.65/月`**（< `$10` 月赠金） | 出现未释放的闲置静态 IP 计费 → 释放闲置静态 IP |
| `Network Intelligence Center` | 未启用相关 API 的个人项目常见少量原始遥测费用 | **非异常误报**：GCP 给予 **100% 平台折扣**（不扣迎新与月度赠金）；切换勾选折扣确认净扣款 `$0` 即可 |

- **巡检节奏**：上线 **24–48 小时** 复查首份 SKU 报告；Welcome credit 到期前 7 天复查余额；收到 `50% / 90% / 100%` 预算邮件立即按 SKU 排查是否突破 `200 GiB` 免费出站线。

---

## 八、Agent 端到端执行检查表（新建环境一键对照）

- [ ] 确认 4 项前置参数（账号币种、`gcloud`/浏览器、协议路线、目标设备与 Tailscale 需求）
- [ ] 在 `me.developers.google.com/benefits` 确认赠金发放，并排查多结算账号使 VM 与预算落于同一有额账号（禁点 Trial 升级按钮）
- [ ] 创建不含 4 项赠金抵扣的月度原始消耗预算（`50% / 90% / 100%` 告警）
- [ ] 创建 Always Free `e2-micro` + `Debian 12` + `20 GB pd-standard` + **Standard 网络层级** + 无备份 + 禁用 Ops Agent，并只放行最小入站防火墙（`tcp:443` 或 `udp:51820`）
- [ ] 验证候选 `<REALITY_SNI>` 支持 TLS 1.3 + HTTP/2
- [ ] 校验官方 `Xray-core` SHA256 并开启 BBR，完成 `xray.service` 部署与多设备热扩容脚本安装（或按 `wireguard-setup-commands.md` 部署备选 WireGuard）
- [ ] 核实服务端 `systemctl is-active xray`、`ss -lntp | grep :443` 与 `tcp_congestion_control = bbr`
- [ ] 为每台桌面端（Windows / macOS）配好服务模式 + TUN + 分流 YAML + 开机自启（与 Tailscale 共存时验证互不抢路由）
- [ ] 为移动端（iOS Streisand / Android v2rayNG）配好独立凭据与绕过大陆分流，完成国内/海外双端 IP 实测
- [ ] 上线 24–48 小时后在 `结算 → 报告（SKU）` 复核 `Standard Tier` 与净费用归零，清理云端临时明文二维码/链接文件

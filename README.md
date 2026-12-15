# gcp-cloud-tunnel-ops

面向 **Google AI Pro / Google Developer Program** 会员的 AI Agent 自动化技能（Skill）：串联 GCP 月度赠金核查、原始消费预算告警、Always Free `e2-micro`（`Standard` 网络层级）建机、Debian 12 官方校验安装 **Xray-core（VLESS + REALITY + BBR）** 与备用 **WireGuard**，以及 **Windows / macOS / iOS / Android** 多端规则分流与 Tailscale 共存 SOP。

> **合规与隐私声明**：本仓库仅提供技术文档、脱敏占位符模板与部署脚本，**不包含任何服务器节点、密钥或订阅链接**；所有方案仅用于本人合法自用的私密加密隧道与云主机成本控制。

---

## 核心能力

1. **云端赠金与零超支护栏**：
   - 自动引导核查开发者福利页面与多结算账号归属，规避结算账号与项目错位；
   - 配置**取消全部赠金抵扣**的月度原始消耗预算预警（`50% / 90% / 100%`），并提供上线 24–48h SKU 核账清单（含 `Network Intelligence Center` 平台折扣误报辨析）。
2. **双轨自动化建机**：
   - **Track A（推荐）**：基于 `gcloud` CLI 无头创建 `e2-micro` + `Debian 12` + `20 GB pd-standard` + **`Standard` 网络层级**（含 `200 GiB/月` 免费出站）+ 最小化入站防火墙（`tcp:443` 或 `udp:51820`）。
   - **Track B**：无本地 CLI 时由 Agent 配合浏览器/桌面自动化在 Web Console 逐步完成，并在登录/2FA、绑卡、人机验证、系统提权 4 道门禁处暂停交还用户。
3. **安全可验证的服务端部署**：
   - 拒绝盲跑未知第三方 `curl | bash` 脚本：强制拉取 `XTLS/Xray-core` 官方 Release `.dgst` 并严格核对 SHA256；
   - 开启 TCP BBR，兼容 `xray x25519` 新旧版本公钥输出（`Password` / `Public key`），提供 `/usr/local/sbin/add-xray-client.sh <tag>` 多设备独立 UUID 热扩容。
4. **多端分流与高频踩坑汇总**：
   - **Windows / macOS**：Clash Verge Rev（Mihomo 内核）服务模式 + TUN + Fake-IP + 国内按 IP DoH + Tailscale 共存规则，涵盖 Windows 原生计划任务 `\Clash Verge` 自启与 WinSock `10055` UDP 端口池排查。
   - **iOS / Android**：Streisand（Xray `IPIfNonMatch` 五步图文 + 顶层 JSON 坑点避雷）与 `v2rayNG` / `ClashMetaForAndroid` 配置指南。

---

## 目录结构

```text
gcp-cloud-tunnel-ops/
├── README.md
├── LICENSE
├── .gitignore
├── scripts/
│   └── audit_privacy.py                       # 发布前 5 项隐私、合规与 JSON/链接自检门禁
└── skills/
    └── gcp-cloud-tunnel-ops/                  # 按渐进式披露组织的完整 Agent Skill
        ├── SKILL.md                           # 总控编排入口与验收 Checklist
        └── references/
            ├── gcp-automation-and-xray.md     # GCP 双轨建机、Xray-core + BBR 与 SKU 核账
            ├── multi-device-client-setup.md   # Win / Mac / iOS / Android 多端模板与排坑
            └── wireguard-setup-commands.md    # 备用 WireGuard 部署与 43-CIDR Tailscale 共存
```

---

## 安装到 AI Agent

将仓库内的 `skills/gcp-cloud-tunnel-ops` 目录复制到你使用的 AI 编码/命令行 Agent 的技能目录即可生效：

- **Antigravity**：复制到 `~/.gemini/config/skills/gcp-cloud-tunnel-ops/`
- **Claude Code**：复制到 `~/.claude/skills/gcp-cloud-tunnel-ops/`
- **其他支持 `SKILL.md` 规范的 Agent**：将 `skills/gcp-cloud-tunnel-ops/` 放入工作区 `.agents/skills/` 或对应全局 `skills/` 目录

---

## 快速上手示例 Prompt

- **从零自动建机并配置多端**：
  > 我是 Google AI Pro 会员，想用每月的开发者赠金在 GCP 建一台 Always Free `e2-micro`（Standard 网络层级），部署 Xray VLESS-REALITY + BBR，并给我的 Windows 电脑和 iPhone 配好分流，请按 `gcp-cloud-tunnel-ops` 技能带我一步步完成。
- **给新设备追加客户端配置**：
  > 我换了一台新 Mac（或新 Windows / 新手机），请按 `gcp-cloud-tunnel-ops` 技能在现有云主机上热追加一个独立客户端凭据，并指导我配好 Clash Verge Rev（或 Streisand / v2rayNG）的国内直连分流。

---

## 隐私与发布前自检

本仓库内置零依赖的 Python 检查脚本 `scripts/audit_privacy.py`，在提交 Git 或公开发布前运行：

```bash
python scripts/audit_privacy.py
```

脚本会逐项校验 5 道门禁：
1. 零真实秘密（UUID、公网 IPv4、公私钥、`short-id`、GCP 结算账号 ID）
2. 零本机绝对路径与主机/私密频道标识
3. 零个人环境指纹（特定个人金额口径、私人软件列表、特定私有分组名）
4. 零平台敏感违规词汇
5. `SKILL.md` Frontmatter、相对引用链接及全部 JSON 示例块语法有效

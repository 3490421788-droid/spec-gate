# 收料门 · SpecGate

**建站客户素材魔数校验、像素宽高比、SVG 安全与字数红线硬验收及工程包归档台。**

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React 18 + Vite](https://img.shields.io/badge/React_18_%2B_Vite-646CFF.svg)](https://vitejs.dev/)

**收料门 · SpecGate** 面向独立建站师与小型设计团队：按页面区块提前锁定分辨率、宽高比、文件格式魔数、SVG 安全策略与文案字数红线，生成带访问口令的客户交料门户——不合格素材在提交入口当场拦截，收齐后通过 HTTP 402 验签一键导出按区块目录归档、可直接接入代码的干净工程素材包（源自 PAYATHON 2026 D09 作品）。

---

## 核心能力

1. **文件头魔数防伪装校验**：直接校验 PNG / JPEG / WebP / GIF / SVG 真实文件头与解码结果，当场识破把 `.txt` / `.psd` 强行改名为 `.png` 的伪装文件，并检测重复素材 SHA-256 碰撞。
2. **SVG XSS 安全拦截**：解析 SVG XML `viewBox` 尺寸，阻断 `<script>`、`onload=` 等事件属性以及 `<!ENTITY` 外部实体注入风险。
3. **像素、宽高比与文案字数红线门禁**：按页面区块锁定最小宽高、宽高比容差（防止 16:9 横图传成竖图）以及文案最小/最大字数与占位词拦截（如 `TBD` / `待定`）。
4. **建站师 ⇄ 客户双视角门户与预设模板**：内置 `saas_landing`（SaaS 官网）、`ecommerce_brand`（电商品牌站）与 `minimal_portfolio`（极简作品集）三套区块预设；客户凭项目访问口令交料，建站师可随时微调区块规则并追溯历史拒收记录。
5. **结构化工程包交付（HTTP 402 闭环）**：基于 HTTP 402（支持本地沙箱闭环与支付宝 RSA2 验签）解锁导出 4 件套交付 ZIP：
   - `assets/{section_folder}/{canonical_name}.{ext}`：按页面区块分目录并规范重命名的合格素材
   - `00_项目文案与区块清单.json`：结构化区块规格与最终过审文案 JSON
   - `00_规格验收与缺项报告.md`：可读的整站素材验收摘要
   - `00_历史拒收拦截记录.xlsx`：完整的拒收原因与交料返工追溯表

---

## 仓库结构

```text
spec-gate/
├── backend/
│   ├── app/
│   │   ├── engine/          # 魔数与像素/SVG/文案校验器、建站预设模板、工程包打包器
│   │   ├── payment/         # HTTP 402 协议基类、本地沙箱与支付宝异步验签适配器
│   │   ├── config.py        # 环境变量与运行配置加载
│   │   ├── db.py            # SQLite 项目、交料记录与订单状态存储
│   │   ├── main.py          # FastAPI 服务入口与静态前端托管
│   │   └── models.py        # Pydantic 请求/响应模型
│   ├── tests/               # 规格校验单测与 SpecGate API / 402 端到端测试
│   └── requirements.txt
├── frontend/                # React 18 + TypeScript + Vite 双视角验收工作台
├── .env.example             # 环境变量模板（默认沙箱模式，无真实凭据）
└── start.ps1                # Windows PowerShell 一键启动脚本
```

---

## 快速上手

### 环境要求

- **Python** `>= 3.11`
- **Node.js** `>= 20` 与 **pnpm** `11.x`（仅构建或开发前端时需要）

### 1. 配置环境变量（可选）

默认即可以本地 `sandbox` 模式体验完整验收与 402 沙箱导出闭环；如需自定义端口、定价或接入正式支付宝 / LLM：

```bash
cp .env.example .env
```

> **安全提示**：正式环境部署前请务必修改 `GATEWAY_HMAC_SECRET`，切勿在公网生产环境保留 `PAYMENT_PROVIDER=sandbox` 或示例默认密钥。

### 2. 安装后端依赖并构建前端

**Windows (PowerShell)：**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

cd frontend
pnpm install --frozen-lockfile
pnpm build
cd ..
```

**macOS / Linux：**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt

cd frontend
pnpm install --frozen-lockfile
pnpm build
cd ..
```

### 3. 启动服务

**Windows (PowerShell)：**

```powershell
.\start.ps1
```

**跨平台手动启动：**

```bash
# macOS / Linux
PYTHONPATH=backend .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8020

# Windows PowerShell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8020
```

启动后访问 `http://127.0.0.1:8020`（OpenAPI 文档见 `http://127.0.0.1:8020/docs`）。前端热更新开发模式可在 `frontend/` 下运行 `pnpm dev`（自动代理 `/api` 与 `/pay` 至 `8020`）。

---

## 本地测试与验证

```bash
# 后端校验器单测与 HTTP 402 接口测试（macOS / Linux）
PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -v

# 前端类型检查与生产构建
cd frontend && pnpm build
```

Windows PowerShell 下将第一行替换为：

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m pytest backend\tests -v
```

---

## 核心 API 概览

| 端点 | 说明 |
| :--- | :--- |
| `GET /api/health` | 服务健康检查与当前支付模式 |
| `POST /api/projects` / `POST /api/projects/demo/{preset}` | 新建建站验收门户或加载预设演示门户 |
| `PUT /api/projects/{project_id}/slots` | 建站师自定义区块规格（尺寸、比例、格式、字数红线） |
| `POST /api/projects/{project_id}/slots/{slot_id}/image` | 客户凭口令提交图片并即时执行魔数/像素/SVG 安全校验 |
| `POST /api/projects/{project_id}/slots/{slot_id}/copy` | 客户凭口令提交文案并校验字数与占位词红线 |
| `POST /api/v1/machine/pack` | HTTP 402 工程包导出端点（无有效 `X-Payment-Proof` 返回 `402` + `Payment-Needed`） |
| `GET /api/projects/{project_id}/download` | 凭已解锁规格或有效 `X-Payment-Proof` 下载 4 件套交付 ZIP |
| `POST /api/payments/alipay/notify` | 支付宝异步通知验签回调 |

---

## 参与贡献、安全政策与许可协议

- 参与贡献请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。
- 发现安全漏洞请通过 [SECURITY.md](SECURITY.md) 说明的私密渠道报告。
- 本项目原创代码采用 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)（`LicenseRef-MITNC-1.0`）许可协议：向除 Anthropic, PBC 及其关联方外的所有人提供类 MIT 宽松授权。第三方依赖、模型与外部素材遵循各自原有许可协议。

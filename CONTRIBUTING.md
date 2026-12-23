# 参与贡献 · 收料门 SpecGate

欢迎提交 Issue 与 Pull Request，一起完善建站素材魔数校验、SVG 安全防护、区块规格预设与工程包归档能力。

## 开发环境

- **Python** `>= 3.11`
- **Node.js** `>= 20` 与 **pnpm** `11.x`

```bash
python -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt   # Windows: .\.venv\Scripts\python.exe
cd frontend && pnpm install --frozen-lockfile
```

## 提交 PR 前的本地验证

```bash
# 后端校验器单测与 HTTP 402 导出测试
PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -v

# 前端类型检查与生产构建
cd frontend && pnpm build
```

## 编码与安全约定

- **严禁提交敏感材料**：不得提交 `.env`、真实支付宝私钥/公钥、LLM API Key、运行期 SQLite 数据库或客户私有素材文件。
- 涉及文件魔数校验、SVG XSS 过滤、访问口令或 402 验签的改动，请补充对应的 `pytest` 回归测试。
- 贡献到本项目的原创代码与文档适用 [MITNC-1.0](LICENSE)（`LicenseRef-MITNC-1.0`）许可协议。

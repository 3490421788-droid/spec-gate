# 安全政策 · Security Policy

## 漏洞报告渠道

如发现安全漏洞（例如 SVG XSS 过滤绕过、魔数校验绕过、图片解压缩炸弹、路径穿越、客户口令绕过、HTTP 402 `Payment-Proof` 伪造或支付宝异步回调验签漏洞），**请勿**直接在公开 Issue 中披露利用细节。

请通过 GitHub Security Advisories 私密提交报告：

- `https://github.com/3490421788-droid/spec-gate/security/advisories/new`

请在报告中尽量包含受影响模块、最小复现步骤与预期风险说明，我们将尽快核实并协调修复。

## 部署安全注意事项

- **生产密钥**：生产部署时必须通过 `.env` 或运行环境变量设置高强度随机 `GATEWAY_HMAC_SECRET`，严禁使用 `.env.example` 中的开发默认密钥。
- **关闭沙箱模式**：`PAYMENT_PROVIDER=sandbox` 仅限本地开发与演示使用；正式环境应切换为 `alipay` 并配置真实 RSA2 验签公钥，禁止对外暴露沙箱模拟确认端点。
- **凭据与素材隔离**：`.env` 与 `backend/data/` 已被 `.gitignore` 忽略，请勿将私钥、商户凭据或客户私有文件提交至版本库。

# 收料门 · SpecGate（D09 · 建站客户素材收齐与规格验收）

> 对应方向：**D09 · 建站客户素材收齐与规格验收**（PAYATHON 2026 作品二，与 `01-a18-docbatch` 独立隔离）

## 核心价值（为什么微信群和网盘解决不了）

1. **文件头魔数防伪装校验**：自动验证 PNG / JPEG / WebP / GIF / SVG 真实字节头，拦截把 `.txt` / `.psd` 强行改名 `.png` 的伪装文件。
2. **SVG XSS 安全拦截**：解析 SVG XML 视图框并阻断 `<script>`、`onload=`、`<!ENTITY` 注入。
3. **像素、比例与字数红线门禁**：按页面区块锁定最小分辨率、宽高比容差（防止 16:9 横图传成竖图）及文案最大字数与占位词拦截（`TBD` / `待定`）。
4. **建站师 ⇄ 客户双视角门户**：支持带访问口令隔离的客户交料入口，一键切换建站控制台微调规则与查看历史拒收记录。
5. **结构化工程包交付**：通过 HTTP 402（Machine Pay / Vibe Pay）验签后导出按区块分目录并自动重命名的 4 件套 ZIP：
   - `assets/{section_folder}/{canonical_name}.{ext}`
   - `00_项目文案与区块清单.json`
   - `00_规格验收与缺项报告.md`
   - `00_历史拒收拦截记录.xlsx`

## 快速启动

```powershell
.\start.ps1   # 默认访问 http://127.0.0.1:8020
```

## 许可协议

本项目原创代码采用 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)（`LicenseRef-MITNC-1.0`）许可协议：向除 Anthropic, PBC 及其关联方外的所有人提供类 MIT 宽松授权。第三方依赖、模型与外部素材遵循各自原有许可协议。

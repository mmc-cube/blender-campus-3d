# Blender Campus 3D (`blender-campus-3d`)

> **用 AI + Blender Python 低 Token 从零构建 3D 校园 / 园区 / 建筑群的标准化 Agent Skill**，附带完整开源成品示例：**河北水利电力学院（沧州新校区）3D 智慧校园全景模型（`.blend` 原工程 + Three.js 网页交互沙盘 + 2D 正射平面导览图）**。

<p align="center">
  <img src="docs/preview_aerial.png" width="46%" alt="3D 沙盘鸟瞰效果" />
  <img src="docs/preview_gate.png" width="46%" alt="南门与图书馆透视效果" />
</p>

<p align="center">
  <img src="docs/campus_2d_map.png" width="93%" alt="2D 无畸变正射平面导览图" />
</p>

---

## 为什么做这个 Skill？

第一次用 AI 从零建整座校园时，我们踩了无数坑（盲猜坐标反复挪楼、单文件几千行脚本上下文滚雪球、地形下坡没对齐等），前后一共烧了近 **5 亿 Token**。

把所有踩坑经验复盘后，我们沉淀出这套 **100% 通用、零学校硬编码的 `blender-campus-3d` Agent Skill**，将整座校园的 AI 建模 Token 消耗直接压缩 **85%–90%**：

| 核心痛点 | 本 Skill 的标准化解法 |
| :--- | :--- |
| 靠肉眼截图反复挪楼对齐 | **Phase 1 蓝图冻结**：先用 2D 平面图/卫星图按真实尺度锚点生成 `campus_layout.json`，并用 `verify_layout_overlay.py` 叠图校验通过后再动 3D |
| 单文件巨型脚本上下文爆炸 | **Phase 3 分级模块化精修**：核心地标（3–5 栋）按单栋拆成独立 `.py`（`<=250` 行），配楼/宿舍用参数化模板批量生成，改哪栋只跑哪栋 |
| 地形坡度与建筑穿模 | **Phase 2 白模总装门禁**：`build_massing.py` 按每栋楼真实 `ground_z` 一键生成全校地形、路网与彩色白模，顶视验证无穿模再精修 |
| 网页与渲染分工混乱 | **Phase 4 双轨交付**：Blender 5.3 管 `Master.blend` 与 2D 无畸变正射图；导出 Draco `.glb` 给 Three.js 做纯网页交互 |

---

## 仓库结构

```text
blender-campus-3d/
├── skills/
│   └── blender-campus-3d/                # 100% 通用 AI Agent Skill（零硬编码）
│       ├── SKILL.md                      # 五阶段标准化建模协议与防烧 Token 铁律
│       └── scripts/
│           ├── campus_layout_schema.json # 通用蓝图数据结构模板
│           ├── verify_layout_overlay.py  # Phase 1：2D 地图叠框校验脚本
│           ├── build_massing.py          # Phase 2：地形路网 + 白模总装校验脚本
│           ├── building_templates.py     # Phase 3：通用参数化教学楼/宿舍/球场/树木库
│           └── render_ortho_2d_map.py    # Phase 4：2D 无畸变高亮正射平面图渲染脚本
├── examples/
│   └── hbwe-campus-3d/                   # 完整开源实景成品示例（河北水利电力学院）
│       ├── blender/
│       │   └── HBWE_V1_Hybrid_Master_v11_audited.blend  # Blender 5.3 原工程（33.8 MB）
│       └── web/
│           ├── index.html                # 离线单文件 Three.js 3D 交互沙盘
│           └── assets/                   # Draco 压缩 .glb 模型（22.9 MB）与前端依赖
└── docs/                                 # 实拍预览图与 2D 平面导览图
```

---

## 快速上手

### 1. 安装 `blender-campus-3d` Skill 到你的 AI 编程工具
将本仓库的 `skills/blender-campus-3d` 文件夹复制到你的全局 Skills 目录即可自动生效：
- **Antigravity**：`~/.gemini/config/skills/blender-campus-3d/`
- **Claude Code / Codex / Cursor**：复制到对应的 `.claude/skills/` 或 `.codex/skills/` 目录

然后在对话中提供：
1. 1 张你学校的 2D 平面图或高空卫星图；
2. 1 个已知尺度锚点（如 400m 标准操场长度约 `180m`）；
3. 3–5 栋核心地标的实拍照片。

直接对 AI 说：**「用 `blender-campus-3d` skill 从零建出我的学校 3D 模型」** 即可按五阶段门禁推进。

### 2. 打开开源的 Blender 原工程与网页沙盘
- **Blender 原工程**：推荐使用 **Blender 5.0+** 直接打开 `examples/hbwe-campus-3d/blender/HBWE_V1_Hybrid_Master_v11_audited.blend`（含 590 个建筑与环境网格，真实米制坐标）。
- **本地运行网页 3D 沙盘**：
  ```bash
  cd examples/hbwe-campus-3d/web
  python -m http.server 8080
  # 浏览器访问 http://localhost:8080
  ```

---

## License

本项目采用 [MIT License](LICENSE) 开源，欢迎 Star、Fork 并用来复刻你自己的母校！

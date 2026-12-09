# blender-campus-3d

一套面向 **AI Agent + Blender 5.x** 的低 Token **3D 校园 / 园区五步标准化建模 Skill**。  
只需输入学校名称并配合少量实拍照片，即可按 5 个阶段完成从 2D 卫星坐标锁定到 3D 校园建模、地标精修与四天气光影渲染的全流程。

> 本仓库仅包含通用 **Skill 规范与自动化脚本**，不包含任何特定学校的 3D 模型或隐私素材，直接可用于任意高校/园区复现。

---

## 五阶段工作流

| 阶段 | 核心动作 | 验收门禁 / 产物 |
| :--- | :--- | :--- |
| **Phase 1 · 锁定坐标** | AI 主动拉取高清正北卫星图 + 同尺度 2D 矢量路网图 + 导览图，生成 `campus_layout.json` | 输出 `verify_layout_phase1.png` 核验屋顶错位、校界与楼栋划分 |
| **Phase 2 · 分类找图** | 按已锁定的楼宇清单分组定向搜图，标记核心地标（`hero`）与常规模板楼（`standard`） | 输出实拍接触表与缺图清单，确认精修/简化方案 |
| **Phase 3 · 一键白模** | 生成地形路网与全校三维白模体块 | 输出正射顶视图 + 四向斜俯视三视图，核验位置与高度比例 |
| **Phase 4 · 地标精修** | 核心地标独立模块（`<=250` 行）1:1 对照实拍精修；常规楼群参数化模板批量生成 | 排查图片错分与缺角度补拍，输出四宫格精修验收图 |
| **Phase 5 · 渲染着色** | 总装 `Master.blend`，启用 `AgX` 与物理天空打光，一键切换四天气氛围（金色黄昏 / 清晨晴空 / 冬日雪景 / 灯火雨夜），并支持 Draco GLB 网页沙盘与 2D 正射导览图 | `build/renders/campus_*.png`、`Master.blend`、`campus_draco.glb`、`2d_map_labeled.png` |

---

## 目录结构

```text
skills/blender-campus-3d/
├── SKILL.md                          # 五阶段核心工作流与视觉门禁规范
└── scripts/
    ├── campus_layout_schema.json     # 2D/3D 统一米制蓝图数据结构模板
    ├── verify_layout_overlay.py      # Phase 1 卫星图叠画校验脚本
    ├── build_massing.py              # Phase 3 地形路网与白模总装脚本
    ├── building_templates.py         # Phase 4 参数化建筑/球场/绿化模板
    ├── render_weather_presets.py     # Phase 5 光影着色与四天气一键渲染脚本
    └── render_ortho_2d_map.py        # Phase 5 2D 无畸变正射高清底图渲染脚本
```

---

## 快速安装与使用

将 `skills/blender-campus-3d` 文件夹复制到你使用的 AI 编程工具的 Skills 目录即可触发：

- **Antigravity / Gemini**: `~/.gemini/config/skills/blender-campus-3d`
- **Codex**: `~/.codex/skills/blender-campus-3d`
- **Claude Code**: `~/.claude/skills/blender-campus-3d`

安装后直接对 AI 说：

```text
运行 blender-campus-3d，帮我把【你的学校名称】做成 3D 校园模型
```

---

## Phase 5 四天气一键渲染示例

完成 `build/Master.blend` 后，可直接运行：

```bash
blender --background build/Master.blend   --python skills/blender-campus-3d/scripts/render_weather_presets.py --   --out-dir build/renders   --presets sunset,morning,snow,rain_night   --width 1920 --height 1080
```

## License

MIT

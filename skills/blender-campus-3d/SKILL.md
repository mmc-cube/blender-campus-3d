---
name: blender-campus-3d
description: 从零用极少 Token 构建 3D 校园/园区/建筑群的标准化 Blender Python 建模工作流：2D 平面图尺度标定 → campus_layout.json 蓝图冻结 → 地形路网与白模总装验收 → 按楼宇拆分的分级模块化精修 → Master.blend + Draco GLB 交互沙盘 + 2D 无畸变俯瞰导览图双轨交付。用户说"从零建3D学校/建模整个校园/把学校做成3D模型/校园3D建模skill"时触发。
---

# Blender 3D 校园/园区低 Token 标准化建模工作流

本 Skill 沉淀自真实 5 亿 Token 踩坑复盘，核心目标是将整座校园/园区的 AI 3D 建模成本压缩 **85%–90%**，杜绝“盲猜坐标反复挪楼”和“单文件长上下文滚雪球”。

---

## 核心铁律（防烧 Token 必守）

1. **蓝图先行，坐标一次锁死**：未冻结 `campus_layout.json`（每栋楼精确 `XY` 中心、长宽、层高、地面高程 `ground_z`）之前，禁止编写精修建模代码。
2. **严格模块化拆分**：严禁把整座校园写进一个 2000+ 行单脚本。必须拆为 `01_terrain.py` + `02_massing.py` + `buildings/<id>.py`（单栋核心建筑 `<= 250` 行）+ `templates/building_templates.py`（配楼复用模板）+ `assemble.py`（总装脚本）。改哪栋楼只读、只跑那一栋的脚本。
3. **分级精修（80/20 原则）**：
   - `tier: "hero"`（3–5 栋核心地标，如南门、图书馆、体育场、主楼）：严格对照真实实拍照片 1:1 精修立面、书法校名牌、看台桁架与标志性细节。
   - `tier: "standard"`（教学楼群、宿舍楼、食堂）：使用参数化模板（开间、层数、屋顶形式、光伏/连廊开关）批量生成。
   - `tier: "prop"`（树木、路灯、球场、围栏）：按区域规则程序化散布。
4. **双轨资产分工**：Blender 5.3 负责母版 `.blend`、电影级宣传片渲染（衔接 `blender-cinema-showcase`）与 2D 正射平面图；Three.js 仅消费导出的 Draco 压缩 `.glb` 负责网页交互沙盘，不在 WebGL 中硬调电影光影。
5. **每阶段视觉门禁**：每个阶段结束必须输出 1 张 5 秒静帧/接触表给用户确认，通过后再进入下一阶段。

---

## 标准工程目录结构

```text
<project_root>/
├── refs/                        # 1张卫星/2D平面图 + 核心建筑实拍照片
├── campus_layout.json           # 单一事实源：坐标、高程、楼宇清单（参考 scripts/campus_layout_schema.json）
├── src/
│   ├── 01_terrain_roads.py      # 地形坡度、主干道、广场、草坪
│   ├── 02_massing_check.py      # 全校白模体块快速验收
│   ├── templates/
│   │   └── building_templates.py # 参数化教学楼/宿舍/球场/树木生成器
│   ├── buildings/               # 每栋核心地标独立模块（<= 250行）
│   │   ├── south_gate.py
│   │   ├── library.py
│   │   └── stadium.py
│   └── assemble.py              # 一键总装 -> build/Master.blend + build/campus_draco.glb
├── build/
│   ├── Master.blend             # 给 blender-cinema-showcase 拍片的母版
│   ├── campus_draco.glb         # 给网页沙盘的压缩模型
│   └── 2d_map_labeled.png       # 2D 无畸变正射俯瞰导览图
└── web/
    └── index.html               # 离线单文件 Three.js 交互沙盘
```

---

## 五阶段执行流程

### Phase 0：素材收集与尺度锚点门禁
向用户一次性收齐以下最小素材（缺项先补齐，不盲猜）：
1. **1 张完整校园 2D 平面图或高空卫星俯视图**（正北朝上）。
2. **1 个真实物理尺度锚点**（例如：400 米标准操场南北长约 `180m`、或主校门宽约 `16m`），用于把图片像素 `(px, py)` 换算为真实米制坐标 `[X, Y]`（`+X` 东、`+Y` 北、`+Z` 上）。
3. **3–5 栋核心地标的实拍照片**（正面/斜侧面，能看清外立面颜色、窗格比例、屋顶造型与校名牌字样）。
4. **地形高差与特殊点位说明**（如有坡地/下沉操场需标明大致高差 `ground_z`，如有特殊标注点如分区 `1A–4C`、打印机位置等一并登记）。

### Phase 1：蓝图冻结（`campus_layout.json`）
- 按 `scripts/campus_layout_schema.json` 生成完整的 `campus_layout.json`，涵盖：
  - `scale_anchor`（像素到米换算比例与原点 `[0, 0]`，推荐设在校园中轴中心或主广场中心）；
  - `buildings[]`：每栋楼的 `id`、`name`、`short_name`、`cat`（`land`/`teach`/`dorm`/`sport`）、`tier`（`hero`/`standard`）、`xy`、`size_wh`、`height`、`ground_z`、`rotation_deg`；
  - `roads[]` / `plazas[]`：主干道折线与广场矩形。
- **Phase 1 门禁**：用 Python + PIL 把 `campus_layout.json` 里的建筑框和编号半透明叠画在原卫星/平面图上输出校验图，确认无漏楼、无错位后锁定蓝图。

### Phase 2：地形路网 + 全校白模总装验收
- 编写 `01_terrain_roads.py` 与 `02_massing_check.py`，按 `ground_z` 铺好起伏地形（注意：若有东区/西区下坡地形，草坪与运动场必须贴合真实 `ground_z`，绝不强行全校压平 `Z=0`），按 `campus_layout.json` 批量生成白模盒子。
- 严格使用 Blender Collection 分组：`01_Terrain_Roads`、`02_Hero_Landmarks`、`03_Teaching_Zones`、`04_Dorms_Living`、`05_Sports_Grounds`、`06_Foliage_Props`。
- **Phase 2 门禁**：渲染 1 张正射 2D 顶视图 + 1 张四宫格斜俯视图，确认整体比例、路网连通性、建筑间距与地形高差 100% 准确。

### Phase 3：分级模块化精修（单栋单验）
- **核心地标（`hero`）**：逐栋编写 `src/buildings/<id>.py`，对照实拍照片还原立面砖墙/玻璃幕墙/柱廊/台阶/屋顶造型与校名牌；每写完 1 栋，只渲染该栋的 1 张近景静帧验收，通过即封板，**绝不把多栋未验收代码混在一起改**。
- **常规楼群（`standard`）**：用 `templates/building_templates.py` 根据每栋楼的参数（层数、开间、翼型 `I/L/U/C`、屋顶平/坡/光伏）批量生成。
- **运动场与绿化（`sport` / `prop`）**：操场 400m 跑道 + 足球场草坪条纹 + 看台桁架 + 硅 PU 球场，并沿路网与草坪程序化散布行道树与灌木。

### Phase 4：资产双轨交付 + 2D 无畸变导览图
1. 运行 `src/assemble.py` 生成最终 `build/Master.blend`（供 `blender-cinema-showcase` 拍片）与 Draco 压缩 `build/campus_draco.glb`。
2. 如需网页交互，生成自包含离线 `web/index.html`（Three.js Raycaster 点击选楼、右侧详情抽屉、楼宇搜索、多时段光照切换）。
3. 调用 `scripts/render_ortho_2d_map.py` 渲染 **2D 无畸变正射高清平面图（`2400×1600`）**：
   - 使用 `view_transform = 'Standard'`、`use_shadows = False`、纯白高亮环境光 + 深邃纯黑外框底色（避免 `AgX` 发暗和斜射长阴影盖楼）；
   - 通过线性正射坐标公式 + Playwright 叠加无重叠中文楼牌（支持 `1A–4C` 子分区、打印机/实用点位徽标与自定义水印）。

---

## 附带脚本与模板

- 蓝图数据结构模板（纯通用占位示例）：[campus_layout_schema.json](scripts/campus_layout_schema.json)
- Phase 1 2D 蓝图叠加校验脚本：[verify_layout_overlay.py](scripts/verify_layout_overlay.py)
- Phase 2 地形路网 + 白模总装脚本：[build_massing.py](scripts/build_massing.py)
- Phase 3 通用参数化楼宇/球场/树木模板：[building_templates.py](scripts/building_templates.py)
- Phase 4 2D 无畸变正射底图渲染脚本：[render_ortho_2d_map.py](scripts/render_ortho_2d_map.py)

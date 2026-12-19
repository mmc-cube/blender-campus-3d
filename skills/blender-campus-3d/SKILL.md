---
name: blender-campus-3d
description: 从零用极少 Token 构建 3D 校园/园区/建筑群的标准化 Blender Python 建模工作流：AI 主动拉取卫星图+2D矢量路网+官方楼名导览图 → campus_layout.json 蓝图叠画门禁（含楼栋/连廊/道路/广场）→ 按已确认楼宇清单定向搜实拍图+人机补齐 → 地形路网与白模验收 → 按楼宇拆分的分级模块化精修 → 渲染着色与多天气氛围一键切换（金色黄昏/清晨晴空/冬日雪景/灯火雨夜）+ Master.blend / Draco 交换模型 / 离线交互沙盘 / 2D 无畸变俯瞰导览图双轨交付。用户说"从零建3D学校/建模整个校园/把学校做成3D模型/校园3D建模skill"时触发。
---

# Blender 3D 校园/园区低 Token 标准化建模工作流

目标：让叠画、白模、精修、地图和网页共用一份可检查的蓝图。不要把楼层估算、简化立面、道路推演说成现场实测或 1:1 复刻。

## 无锡学院课堂演示

1. 完整仓库、Python 3.11+、Blender 4.5 LTS（含 glTF/Draco）、中文字体、Node.js 20+。在新虚拟环境执行 `python -m pip install "Pillow>=10.1" "shapely>=2" playwright`、`python -m playwright install chromium`、`npm ci --prefix web --ignore-scripts`，运行 `python -m unittest discover -s tests`。
2. 按 `examples/wuxi/classroom_prompt.txt` 和用户指定任务给出分镜，保存为 UTF-8 的 `shots.json`，不生成或执行模型提供的代码。不修改校园蓝图。
3. 先运行 `python examples/wuxi/classroom.py --plan shots.json --assignment axis --check-only`。题目为临湖组时用 `lake`，自定义分镜不传 `--assignment`。不通过时按报错修正分镜。
4. 校验通过后去掉 `--check-only`，指定空目录 `--out build/lesson`，需要高清作品加 `--final`，时间充裕的课前展映可改用 `--exhibit`（3840×2400，64 采样上限）。入口自动建模、渲染、导出、打包和回读；成功才会打印 `CLASSROOM_OK`。不需要外部底图。
5. 断网测试 `python tests/viewer_smoke.py build/lesson/index.html` 和 `python tests/viewer_fallback.py build/lesson/index.html`。打开输出目录的 `00_课堂演示.html` 检查顺序、画面和三维交互，再交付整个目录。不能运行工具的聊天模型只能出分镜，应由本地主机执行并验收。
6. 普通豆包聊天用仓库根目录 `双击_豆包复现.cmd` 手动交接，先保存原回答。没有模型访问权限时，`examples/wuxi/axis_example.json` 只能标作本机彩排。不得把预置题、其他模型结果或 GUI 启动成功作为豆包调用证明。
7. 要交付离线课堂包，用 `python examples/wuxi/portable.py build/lesson archive/课堂随身包.zip`。解压并打开 `00_点击上课.html`；另用 `python tests/portable_smoke.py archive/课堂随身包.zip` 检查禁用脚本的课件和断网三维。

## 先选入口

- **复现已有蓝图、调试脚本**：不需要重新搜图。在仓库根目录运行 `python skills/blender-campus-3d/scripts/build_campus.py --layout examples/wuxi/campus_layout.json`。使用 Python 3.11+、Pillow、Blender 4.5 LTS 或 5.x 和中文字体。Blender 不在 PATH 时用 `--blender` 指定。没有 `--map` 时产出的是平面示意图，不能称作卫星叠画。
- **制作新校园**：按以下五阶段采集与复核，不要把无锡学院的位置、层高和地标模板直接迁移给其他学校。记录来源、校区、比例、年代差异、尚未确认的区块。
- **只安装了 Skill 目录**：脚本位于本文件相邻的 `scripts/`，用实际路径调用并显式传入自己的蓝图。无锡学院示例、测试和网页打包工具位于完整仓库，不在独立 Skill 内。

---

## 核心铁律（防烧 Token 必守）

1. **AI 主动搜底图，先锁 2D 蓝图再收实拍图**：触发后严禁干坐着等用户发图！AI 必须第一时间主动拉取高清正北卫星图 + 同尺度 2D 矢量路网图 + 校园平面导览图/楼宇清单，画出 `verify_layout_phase1.png` 给用户确认；**只有 2D 布局图确认无误后，才按锁定后的楼宇清单定向收集各栋楼的实拍外观图**。
2. **坐标一次锁死，严禁脑补连廊与路网**：未冻结 `campus_layout.json`（每栋楼精确 `XY` 中心、长宽、层高、地面高程 `ground_z`）之前，禁止编写 3D 建模代码。路网必须对照 **2D 矢量路网图** 逐条描点；连体楼连廊必须对照 **1:1 放大卫星图** 核实屋面实体连接，不凭手绘卡通图脑补；用户发来的横躺/旋转导览图必须先用代码旋正至正北朝上再读图。
3. **严格模块化拆分**：优先复用 `scripts/layout.py`、`landscape.py`、`build_massing.py`、`building_templates.py`、`sports.py` 和 `assemble.py`。核心地标按独立函数或文件组织（单栋 <= 250 行），在 `campus.py` 注册模板。不要把整座校园写进一个脚本。
4. **分级精修（80/20 原则）**：
   - `tier: "hero"`（3–5 栋核心地标，如南门、图书馆、主食堂/会堂、运动场与独立弧形看台）：对照多角度实拍精修立面、校名牌、看台顶棚与标志性细节。没有实测或多视角证据时明确注明为简化模型。
   - `tier: "standard"`（教学楼群、宿舍楼、实训楼）：按建筑类型归类复用参数化模板（开间、层数、坡顶/平顶、砖墙配色与白线脚）批量生成。
   - `tier: "prop"`（树木、球场、旗杆、花坛）：按区域规则程序化散布。
5. **双轨资产分工**：Blender 负责母版、渲染和正射底图；保留 Draco 交换模型，Three.js 使用内嵌普通 GLB 或轻量体块。交付前要实际导入模型，确认建筑 ID、位置和材质可读。
6. **每阶段视觉门禁**：每个阶段结束必须输出静帧/接触表给用户确认，通过后再进入下一阶段。

---

## 新建独立校园工程时的参考目录（不是本仓库的脚本路径）

```text
<project_root>/
├── refs/                        # 卫星图(z18)、2D矢量路网图、官方导览图、去重后的分楼实拍图
├── campus_layout.json           # 单一事实源：坐标、高程、楼宇/连廊/道路/广场清单
├── src/
│   ├── generate_layout.py       # 像素框 -> 真实米制 campus_layout.json 生成器
│   ├── 01_terrain_roads.py      # 地形坡度、主干道、广场、草坪花坛
│   ├── 02_massing_check.py      # 全校白模体块快速验收
│   ├── templates/
│   │   └── building_templates.py # 参数化教学楼/宿舍/球场/树木生成器
│   ├── buildings/               # 每栋核心地标独立模块（<= 250行）
│   │   ├── south_gate.py
│   │   ├── library.py
│   │   └── stadium.py
│   ├── assemble.py              # 一键总装 -> build/models/
│   └── render_2d_labeled_map.py # 2D 无畸变正射图中文楼牌叠加脚本
├── build/
│   ├── proofs/                  # 叠画、体块与多机位校核
│   ├── models/                  # Master.blend、普通 GLB、Draco GLB 和轻量体块
│   ├── maps/                    # 中文正射图和投影参数
│   ├── index.html、lite.html    # 可选离线三维导览
│   └── renders/                 # Phase 5 渲染着色与四天气氛围成品图
│       ├── campus_sunset.png    # 金色黄昏
│       ├── campus_morning.png   # 清晨晴空
│       ├── campus_snow.png      # 冬日雪景
│       └── campus_rain_night.png # 灯火雨夜
└── web/
    └── build.mjs                # 打包离线页面到 build/
```

---

## 分阶段看图核验铁律（什么时候必须看哪张图、看什么）

历史踩坑证明：90% 的错位、漏楼、连廊连反、路偏、层高猜错，都是因为**只扫了一眼全校缩略图**或**在脑子里歪着看旋转图**。每个阶段动笔写代码前，必须严格按此表看图核验：

| 阶段与动作 | 必须读取的参考图 | 必须逐项核清的事实（禁止凭缩略图盲猜） |
| :--- | :--- | :--- |
| **Phase 1：框建筑与连廊** | **高清卫星图全图 + 分区 1:1 裁剪放大图**（如教学区、运动区、生活区分别裁剪放大） | ① 逐区扫全中小配楼、剔除校外建筑；<br>② **对照建筑阴影长度**判定真实相对高度（区分高层公寓/塔楼 vs 多层楼）；<br>③ **1:1 放大看清实体屋面连廊位置、广场花坛排布、看台外廓与球场实际片数**。 |
| **Phase 1：描全校路网** | **同尺度 2D 矢量路网图 + 像素坐标网格**（如高德 2D 矢量图） | 逐条描出环路真实弧度、公寓门前路、内部斜/纵连路与校门大道，**禁止只看卫星图凭感觉拉直线**。 |
| **Phase 1 / 2：校对楼名** | **官方平面/手绘导览图**（若图片横躺或倒置，**必须先用 PIL 旋正至正北朝上再读图**） | 提取每栋楼的正式楼名与雅称；手绘导览图只用来核对名称与功能，**真实几何尺寸、连廊接口、道路走向一律以 1:1 卫星图和 2D 矢量图为准**。 |
| **Phase 3：白模出图自检** | **白模正射顶视图 vs 高清卫星图（左右/逐区对照）** | **发给用户验收之前**，AI 必须先自己把白模顶视图和卫星图逐区核对一遍：连廊是否连对边、高层/多层高度是否合理、广场/道路是否与建筑穿模重叠，自检通过再交给用户。 |
| **Phase 4：单栋精修前** | **该栋楼 Phase 2 多方位实拍图 + 全校航拍图** | 写 `src/buildings/<id>.py` 前必须先看该栋真实照片，核对墙色、窗格、楼层线脚、屋顶形式、校名牌与入口台阶，禁止凭印象编造外观。 |

---

## 五阶段执行流程（升级版）

### Phase 1：AI 主动侦察底图 + 2D 蓝图冻结门禁（先锁全校布局，不急着找外观照）
触发后，AI **立即主动完成以下四步**，不要空手等用户发素材：
1. **定位校区与多源底图对比抓取**：
   - 查明学校唯一主体校区地址与精确经纬度（区分新旧校区）；
   - 自动下载高清正北卫星图（如高德 `z18` 卫星图 + 标注图，必要时比对多个图源/范围挑最清晰且完整包住校园的那张），用 Web Mercator 公式计算精确 `meters_per_px`，并用 400m 标准操场外径（约 `175–180m`）二次校验尺度；
   - **同步下载同尺度 2D 矢量路网图**（如高德 2D 矢量底图），作为校内全部主路/支路/弧形路的唯一描点依据；
   - 联网检索**官方校园平面导览图 / 带楼名的手绘导览图 / 文字楼宇清单**，摸清全校共有哪几类楼、正式名称与雅称、以及建筑高层/低层分布（结合卫星阴影长度验证层高）。
2. **精细化生成 `campus_layout.json`**：
   - 按 `scripts/campus_layout_schema.json` 生成完整蓝图，原点 `[0, 0]` 建议设在校园中轴中心；
   - **按实际情况拆解与核验（不套固定模板）**：一切以高清卫星图实况为准——若有独立看台/雨棚则与跑道场地分别建模，若有室外球场则放大数清实际排数与片数，若有连体建筑/连廊（`CONN_*`）则对照 **1:1 放大卫星图** 核实屋面实体连接，校外周边建筑不框入。
3. **输出 Phase 1 叠加校验图（`build/proofs/verify_layout_phase1.png`）**：
   - 调用 `scripts/verify_layout_overlay.py` 将 **所有建筑、实体连廊（独立高亮色）、全部道路、广场（半透明紫色块+中文名）** 叠画到高清卫星图上，**强制使用中文字体渲染标签**（杜绝方块乱码）。
4. **Phase 1 门禁**：
   - 将 `verify_layout_phase1.png` 交给用户确认：**有无漏楼、有无误框校外建筑、道路是否偏位/缺失、广场范围与连廊位置是否准确**。
   - 用户如有修改意见，首先在蓝图中更正。检查道路与非架空楼体的相交、跨路连廊净空、两端衔接、校界和比例，列清未确认项。
   - 对滨水建筑先区分广场、岸线、楼间拱廊和跨水桥。**步道穿水是校核警报，不是造桥的依据。** 先查底图配准和平台轮廓，再用实拍、现场反馈或图纸确认；没有证据的跨水段不建。删桥时同时检查桥面下的路径、护栏、白模、地图及离线模型。

### Phase 2：逐楼清点多图收集 + 简化设计方案确认（先攻地标，再问用户哪些能简化）
**仅在 Phase 1 蓝图确认通过后执行本阶段：**
1. **逐栋建表清点，先攻核心地标（图片越多越好、尽量多方位）**：
   - 严禁只凑 3–5 张图就草率开工！先集中把**核心地标**（校门、图书馆、主楼、体育场/看台等）尽可能多搜不同方位（正面/侧面/背面/航拍）的实拍图，再覆盖其余重点建筑；
   - 按学校全称过滤标题 + MD5 哈希去重，拼成接触表 `refs/photos_clean/contact_sheet.jpg`，并**一栋一栋列出实拍图清点表**（明确汇报：`南门：X 张`、`图书馆：X 张`、`XX楼：0 张（缺图）`……），把缺口清单直接交给用户帮忙补图。
2. **主动提出并询问「简化/模板化设计方案」（严禁擅自决定）**：
   - 不同学校楼群差异极大：有的校区教学楼/宿舍高度相似、重复度高，有的学校每栋风格各异。
   - AI 必须在 Phase 2 汇报时**逐类提出建议并向用户确认**：明确列出“哪些楼外观高度相似，**建议采用简化/参数化模板设计**；哪些楼造型独特，**建议独立精修**”，等待用户逐项点头或调整后再定案。
3. **Phase 2 硬门禁达标标准（不达标严禁强行往下跑精修）**：
   - 严禁用三五张残缺图片凑合开工！进入精修前必须满足以下**硬标准**，否则必须停在 Phase 2 等待用户补齐照片：
     - **每栋核心地标（`hero`）**：至少集齐 **正面 + 侧面/斜俯视** 多方位清晰实拍图（能看清墙色、窗格、屋顶与校名牌）；
     - **每类未选择简化的独立建筑/楼群**：至少具备 **清晰外观实拍图**；
     - **唯一豁免条件**：只有用户明确回复“某几栋暂无照片，同意按简化模板/卫星图推演”，才允许放行进入后续阶段。
   - 若用户补充官方导览图且存在旋转，先用 PIL 旋正至正北朝上再核对楼名与功能。

### Phase 3：地形路网 + 全校白模位置校准验收
- **核心目标**：核对楼体、校门、连廊、道路、广场的位置、间距和层高。尤其检查枢轴是否在设计基底、道路是否被校门堵住、内院是否误填为实心。
- 编写 `01_terrain_roads.py` 与 `02_massing_check.py`，按 `ground_z` 铺好地形（有坡地/下沉操场时贴合真实高差，平地校区保持 `Z=0`），严格使用 Blender 6 大标准 Collection 分组：`01_Terrain_Roads`、`02_Hero_Landmarks`、`03_Teaching_Zones`、`04_Dorms_Living`、`05_Sports_Grounds`、`06_Foliage_Props`。
- **Phase 3 门禁**：渲染 1 张正射 2D 顶视图 + 1 张四宫格斜俯视图（SW/SE/NE/NW），**AI 先自检再给用户验收**。各阶段产出的校验图/白模图必须完整保留；若后续修正了蓝图或连廊，必须同步刷新对应阶段留档图，保证从 Phase 1 到 Phase 5 所有展示素材前后完全一致。

### Phase 4：分级模块化精修（单栋可独立迭代）
- **核心地标（`hero`）**：逐栋编写 `src/buildings/<id>.py`（单文件 `<= 250` 行），严格对照 Phase 2 收集的实拍照片还原立面材质、窗格比例、屋顶造型、书法校名牌与看台弧形雨棚。
- **按相同机位校核外观**：记录原图来源、裁切、模型尺度假设、相机与画幅。在新旧模型上固定这些条件，分别对照主轮廓、开口及侧后方。射线或材质遮罩检查几何，完整画面检查遮挡，两者不能互相代替。区分参与调形的点和独立校验点，记录未改善的方向；不要靠移楼、拉伸照片或更换对照机位降低偏差。完整仓库中的 `tests/library_projection.py` 仅演示无锡图书馆的固定机位复核，不是通用校准参数。
- **常规楼群（`standard`）**：用 `scripts/building_templates.py` 根据每栋楼参数（层数、配色、坡顶/平顶、连廊标识）批量生成。
- **运动场与绿化（`sport` / `prop`）**：按蓝图尺寸生成田径场、球场和看台，不能把估计的跑道尺寸当作已核实的 400 m 标准。用 `grove.py` 和 `street_detail.py` 补足枝叶、花池与比例参照。
- **证据不足的对象**：总图只标用途、楼层或规划；影像标屋面投影；建成照片才标已见的立面。用 `basis` 说明依据和无法核定的部分。已有可靠轮廓、无立面证据时采用 `survey` 示意体量。连位置都未核实的对象不补猜测。不把预计交付、渲染效果或样例分镜称作实况。
- **Phase 4 门禁**：渲染四宫格精修验收图（南门近景、主楼/图书馆近景、运动场+看台斜俯视、全校无人机视角），确认还原度通过。

### Phase 5：渲染着色 + 多天气氛围切换 + 双轨交付
1. **光影渲染着色（告别简单平涂配色，打出真实材质与立体光影）**：
   - 完整保留相邻的 [assets/](assets/README.md)；`surfaces.py` 读取并内嵌材质。用 `scripts/assemble.py` 总装生成 `build/models/Master.blend`。通过 `scene_tools.py` 选择当前 Blender 可用的 EEVEE 引擎或 Cycles。使用 AgX、阴影与可用的天空节点（新版本 MULTIPLE_SCATTERING，旧版本 NISHITA）。
2. **同一套校园模型一键切换四种天气/氛围**：
   - 调用附带的 [`scripts/render_weather_presets.py`](scripts/render_weather_presets.py)，无需改动建模代码即可输出 4 套高清成品图到 `build/renders/`：
     - **金色黄昏（`sunset`）**：低角度暖金夕阳（`11°`）+ 冷蓝天空补光，拉出长投影与建筑大片质感；
     - **清晨晴空（`morning`）**：内嵌全景天空和独立太阳光。精修大图使用 `--engine cycles`，自动选择实体树木和灌木；EEVEE 及正射图使用代理树冠；
     - **冬日雪景（`snow`）**：程序化法线遮罩（`Geometry.Normal.Z`）自动给屋顶、地面、树冠覆雪（跳过玻璃窗与标牌）；
     - **灯火雨夜（`rain_night`）**：冷蓝深夜天光 + 路面低粗糙度（`Roughness = 0.14`）湿润反光 + 自动点亮教学楼/宿舍玻璃窗暖黄自发光（`Emission`）。
   - 示例命令：
     ```bash
     blender --background build/models/Master.blend --python skills/blender-campus-3d/scripts/render_weather_presets.py -- \
       --out-dir build/renders --presets sunset,morning,snow,rain_night --width 1920 --height 1080
     ```
3. **资产双轨交付 + 2D 无畸变高清导览图**：
   - 输出 `build/models/campus_draco.glb`、`campus.glb` 和 `massing.glb`；可选 `build/index.html` 与 `build/lite.html`。前者内嵌 gzip 压缩的普通模型，后者使用不需解压的体块；两者都不依赖 Draco Worker。在完整仓库先执行 `npm ci --prefix web --ignore-scripts`，构建命令加 `--web`；测试时浏览器断网直接打开文件。
   - 透视近景在蓝图 `views` 指定 `eye`、`target`、`lens_mm`；`level` 默认开，向下俯拍设为 false。用 `feature` 绑定已有楼宇 ID 后，页面可点选楼宇再打开对应近景。主入口与标志性立面不一定在同一侧；分别核对门扇、可达台阶和平台。可为同一 ID 配置多个视角及 `tab`，局部特写用 `focus_material` 校验门体入镜。先检查招牌遮挡与边缘裁切，并在修改前后用相同机位核对几何。
   - `scripts/render_ortho_2d_map.py` 写入正射底图及 `--projection` 指定的参数文件。`map_labels.py` 按该帧中心与米/像素叠加中文楼牌、图例和指北针，不能复用原始卫星图的像素原点。

---

## 附带脚本与模板

- 构建入口：[build_campus.py](scripts/build_campus.py)，生成物覆盖指定输出目录中的同名文件。
- 蓝图解析与坐标：[layout.py](scripts/layout.py)；总装和导出：[assemble.py](scripts/assemble.py)。
- 在输出目录依次检查 `proofs/verify_layout_phase1.png`、`proofs/massing_top.png`、`proofs/massing_corners.png`、`renders/details.png`（有特写时）、`renders/weather.png` 和 `maps/2d_map_labeled.png`。任何布局修改都要从同一版 JSON 重建，防止展示旧图。

- 蓝图数据结构模板：[campus_layout_schema.json](scripts/campus_layout_schema.json)
- Phase 1 2D 蓝图叠加校验脚本（支持中文字体、广场与连廊高亮）：[verify_layout_overlay.py](scripts/verify_layout_overlay.py)
- Phase 3 地形路网 + 白模总装脚本：[build_massing.py](scripts/build_massing.py)
- Phase 4 通用参数化楼宇/球场/树木模板：[building_templates.py](scripts/building_templates.py)
- Phase 5 光影渲染着色 & 四天气氛围一键渲染脚本：[render_weather_presets.py](scripts/render_weather_presets.py)
- Phase 5 2D 无畸变正射底图渲染脚本：[render_ortho_2d_map.py](scripts/render_ortho_2d_map.py)

# blender-campus-3d

从一份米制校园蓝图生成 Blender 场景、中文导览图、四天气渲染和离线 3D 沙盘。仓库含一套可直接运行的 [无锡学院示例](examples/wuxi/README.md)，也可以把 [建模 Skill](skills/blender-campus-3d/SKILL.md) 用在其他校园。

**先选入口：** 课堂随身包要完整解压，双击 `00_点击上课.html`。本机若有第六版对照成果，双击 `双击_查看作品.cmd`，会优先打开 `build/第六版/00_打开作品.html`。普通构建请在自己的输出文件夹打开 `00_作品导览.html`，三维版为 `index.html` 或 `lite.html`。豆包启动器另存的作品请从该窗口点“打开课件”，不在默认查找范围内。

源码不含上述生成文件和校方照片。不要直接打开 `web/viewer.html`（打包模板）或在 ZIP、云盘、聊天窗口中预览。

![无锡学院示意沙盘](examples/wuxi/preview.jpg)

**还原范围**：按公开总图、影像及校园照片绘制的建筑沙盘，不是扫描模型或测绘成果。楼高、立面、绿化等为估算。脚本读取已整理的蓝图，不会仅凭校名推断真实楼宇和道路。

## 安装与调用 Skill

- **完整示例**：下载仓库 ZIP 并解压，或克隆仓库。用编程助手打开仓库根目录，直接指定 [SKILL.md](skills/blender-campus-3d/SKILL.md)，不需要先安装到全局。先按下节准备环境。
- **已有 Skill 宿主**：也可把整个 `skills/blender-campus-3d/` 复制到宿主的 skills 目录，保留 `SKILL.md`、`scripts/`、`assets/` 的相对位置。常用目录有 `~/.codex/skills/`、`~/.claude/skills/`、`~/.gemini/config/skills/`，以实际客户端配置为准。**只复制 Skill 不包含示例蓝图、网页和测试**；演示时仍需让助手在完整仓库根目录工作。
- **课堂调用示例**：“请读取 `skills/blender-campus-3d/SKILL.md` 的无锡学院课堂演示段，按仓库中的中轴题生成分镜，先检查再构建到一个空目录。实际打开离线页面并报告测试结果，不要改动原蓝图。”如果宿主没有终端、文件或浏览器权限，改用下节的手动方式。
- **新校区**：按 Skill 的底图核对、建筑取证、全校白模、分级精修、渲染交付五个阶段推进。各阶段先看校核图，不直接把案例中的地标移植到其他学校。

## AI 应用与创新实践课

**Windows 快速入口：** 按[豆包复现说明](examples/wuxi/豆包复现.md)准备依赖，在解压后的仓库根目录双击 `双击_豆包复现.cmd`。复制题目到豆包，粘贴完整回答，另存、校验后再选 Blender 和输出位置。启动器不会登录豆包，也不会运行回答中的代码。

**只有聊天窗口也能参与。** 中轴题指定了地点、光照和顺序，豆包把自然语言转换成分镜数据，固定蓝图和本地 Blender 负责建模与渲染。[查看一次普通聊天实测和复核方法](examples/wuxi/课堂实测.md)。可以向豆包等聊天模型粘贴[课堂提示词](examples/wuxi/classroom_prompt.txt)，也可以让有工具权限的模型按 [Skill](skills/blender-campus-3d/SKILL.md) 操作。这不是从零自动测绘或让模型任意执行脚本。

1. 先准备下节的 Blender、中文字体、Python 和 Node.js 20+，在完整仓库根目录运行 `python -m pip install "Pillow>=10.1"`、`npm ci --prefix web --ignore-scripts`。
2. 将模型的**完整 JSON** 原样保存为 UTF-8 的 `shots.json`，允许单个 Markdown JSON 围栏。下面第一行只检查默认题的数量、顺序、地点及光照，不启动 Blender；错误时让模型修正，再运行第二行。

```bash
python examples/wuxi/classroom.py --plan shots.json --assignment axis --check-only
python examples/wuxi/classroom.py --plan shots.json --assignment axis --out build/lesson --final
```

3. 看到 `CLASSROOM_OK` 后打开 `build/lesson/00_课堂演示.html`。先看日间南门、黄昏礼堂和雪景主体育场，再通过“三维导览”搜索图书馆、切换主入口、临湖面和通往勤学楼的视角。静态页不用 JavaScript；**上课优先使用下方的随身包，提前在教室电脑断网试放**。完整工程与 Blender 原图可能记录本机路径，公开分享前请检查元数据。完整重建可能超过课时；去掉 `--final` 可先试做 1440×900 的版本。重复运行须换空目录，不覆盖已有演示。
4. 换题时将提示词最后一句改成“先看图书馆主入口的日间近景，再用黄昏的光线展示南门，最后拍一张图书馆临湖面的雪景”，两条命令均改为 `--assignment lake`。若自由编排 1～6 个镜头，省略 `--assignment`，此时只检查格式、可选项和重复，需自行核对题意。可改光照为“雨夜”，不可要求新增未核实的建筑。

### 课前离线彩排与随身包

暂时没有模型回答时，用[明确标为样例的中轴分镜](examples/wuxi/axis_example.json)检查本机环境。**它不是豆包回答**。换成真实模型原文时保留原文另存，不要用样例代替。第二行也可单独用于自己已生成的课堂目录。

```bash
python examples/wuxi/classroom.py --plan examples/wuxi/axis_example.json --assignment axis --out build/rehearsal
python examples/wuxi/portable.py build/rehearsal archive/课堂随身包.zip
```

- 彩排默认 1440×900 / 12 采样上限；`--final` 为 2880×1800 / 48；有充足时间和显存时可单独选择 `--exhibit` 为 3840×2400 / 64。后两者不能同时用。可用 `--blender "完整可执行文件路径"`。
- 将整个 ZIP 解压后双击 **00_点击上课.html**。课堂三幕（自选题为 1–6 幕）、提示词、分镜和全套作品图片均可离线查看，不要求 WebGL 或 JS。三维和地图需保留包内其他文件。打包前检查模型、页面、分镜与渲染，拒绝覆盖已有 ZIP；不复制聊天记录、校方照片或个人路径。随身包是播放件，重新建模需要完整源码。
- 不装 Python 也可以练习：在包内的 `01_核对豆包分镜.html` 复制题目，粘贴普通聊天的原回答，核对三幕并手动保存。该页需允许 JavaScript，不上传输入。只有包内分镜与中轴题一致时才链接到**已有图片**；不会触发 Blender，也不能鉴别模型来源。

## 运行无锡学院示例

在仓库根目录使用 Python 3.11+、Blender 4.5 LTS 或 5.x（含 glTF/Draco）和中文字体。Pillow 装在系统 Python 中，**不需要往 Blender 内装包**。

```bash
python -m pip install "Pillow>=10.1"
python skills/blender-campus-3d/scripts/build_campus.py
```

- Blender 不在 PATH 时加 `--blender "D:/path/to/blender.exe"`，或设置环境变量 `BLENDER`。中文字体找不到时设置 `CAMPUS_FONT` 为中文 TTF/TTC/OTF 的绝对路径。
- 默认 EEVEE；快速试渲可用 `--width 960 --height 600 --samples 8`。要复现上面的近景，请用 `--engine cycles --width 2880 --height 1800 --samples 48`，自动寻找 GPU，无支持的设备时用 CPU。
- 脚本依赖同级 [assets/](skills/blender-campus-3d/assets/README.md) 中的离线材质。母版已内嵌贴图；Cycles 渲染使用实体枝叶，编辑视口、EEVEE、导览图和独立 GLB 使用轻量树冠。
- 输出默认在 `build/`，重复构建会替换同名交付文件。手工修改母版前请另存为新文件，或指定 `--out build/revision2`。
- 未指定 `--map` 时输出纯矢量校核示意；传入与 `scale_anchor` 一致的本地正北底图才是影像叠画。不同底图不能直接复用像素原点与米/像素。

### 可选：双击打开的离线沙盘

第一次安装需要联网。使用 Node.js 20+，在仓库根目录执行：

```bash
npm ci --prefix web --ignore-scripts
python skills/blender-campus-3d/scripts/build_campus.py --web --engine cycles --width 2880 --height 1800 --samples 48
```

已经用这版脚本生成模型、地图和预览图后，改网页只需 `node web/build.mjs`，自定义项目用 `node web/build.mjs 输出目录 蓝图路径`。打包会校验两份模型里的蓝图 SHA-256（统一换行及 BOM）；改动蓝图，包括格式化后都需全量重建。

- **三维操作**：拖动旋转、滚轮或双指缩放、点选、按 `/` 搜索、切换日间/夕照/夜景。无锡学院案例可搜索“门卫”“西大门”“梅园餐厅入口”“东门新楼”“桃园操场”等地点查看近景。图书馆默认朝向主入口，可切换“主入口 / 临湖面 / 通往勤学楼”，视角和近景随之切换。点图片放大，按 Esc 返回。实时材质、树冠与 Blender 精渲有差异。
- **不再依赖 Draco 解码线程**：标准版嵌入 gzip 压缩的普通 GLB，使用浏览器解压或内置 fflate，不需要 Worker、WebAssembly 或服务器。旧版在后台解码被拦截时可能一直等待。新版按阶段显示状态，异步阶段等待超过 20 秒会提示重试。轻量版直接读取内嵌体块，无需解压、纹理或实时阴影，保留检索、点选和渲染近景。
- **如果仍无法进入**：关闭旧标签页，确认文件已在本地，用近期浏览器打开。两种三维模式都需要 WebGL 2；不可用时可点“查看导览图”再点图放大，或打开静态作品导览。静态版、平面图不要求浏览器运行脚本。

## 产物

| 文件（相对 build/） | 用途 |
| --- | --- |
| `00_作品导览.html` | 无锡学院示例的静态入口，需保留同级子目录 |
| `index.html`、`lite.html` | `--web` 生成的两份独立离线三维导览，任意一份均可单独复制 |
| `models/Master.blend` | 分组、内嵌贴图和相机的可编辑母版 |
| `models/campus_draco.glb`、`models/campus.glb`、`models/massing.glb` | 压缩交换、普通交换和轻量体块模型，保留建筑 ID |
| `renders/detail_*.png`、`renders/details.png` | 各机位原图和合图，无锡学院包含 19 个地点视角，以及明湖秋色与蓝调夜景 |
| `renders/campus_*.png`、`renders/weather.png` | 清晨、黄昏、雪景、湿路夜景原图及合图 |
| `renders/previews/` | 网页使用的 JPEG 封面、地图和各机位缩图 |
| `maps/2d_map_labeled.png`、`maps/2d_map.png`、`maps/map_projection.json` | 中文正射图、无标注底图及像素换算参数 |
| `proofs/verify_layout_phase1.png`、`proofs/massing*` | 蓝图叠画、体块工程、正射图及四方向检查 |

## 换校区或局部迭代

- 无锡学院的静态作品页绑定 21 个机位。改成其他校区或调整机位清单时，去掉蓝图的 `portfolio: "wuxi"`，两种三维导览仍可生成。

- 编辑 [无锡学院蓝图](examples/wuxi/campus_layout.json) 的副本，或从 [最小示例](skills/blender-campus-3d/scripts/campus_layout_schema.json) 开始。用 `--layout 路径` 指定。按校区分别保存输出。
- `xy` 为东、北方向的局部米制坐标，`size_wh` 为局部长宽，`rotation_deg` 从东向逆时针旋转。使用 `parts: [[dx,dy,w,d,层数可选], ...]` 表达庭院楼翼。地面为 Z=0，`ground_z` 为基底标高；支持局部下沉，不自动重建 DEM 坡地。
- `boundary_xy` 定义模型裁切边界，`waters[].points_xy` 为水面，`roads[].points_xy` 为路中心线，`kind: "walk"` 为步道。广场可用全局坐标 `outline_xy` 替代规则边界。独立连廊的 ID 用 `CONN_` 前缀，跨路时显式填写净空标高。跨水通道必须先从实拍或可靠图纸验证，不能仅因步道线与水面相交就造桥。
- 地标由 `template` 分派；普通楼默认 `slab`。可选 `facade` 取值见 [facades.py](skills/blender-campus-3d/scripts/facades.py)。道路 `crossings` 为 `[路段下标, 距该段起点的米数]`；步道 `bridges` 为相邻的两个节点下标，均从 0 起。详见 [campus.py](skills/blender-campus-3d/scripts/campus.py)、[landmarks.py](skills/blender-campus-3d/scripts/landmarks.py)、[sports.py](skills/blender-campus-3d/scripts/sports.py)。新增学校不应照搬无锡学院专有建筑外形。
- `views` 的正交相机使用 `azimuth`、`elevation`、`target`、`span`；透视相机使用 `eye`、`target`、`lens_mm`。后者默认用移轴保持建筑竖线平行，斜俯拍设 `level: false`。用 `feature` 绑定已有建筑 ID，生成对应的离线近景。多个机位可绑定同一 ID，`tab` 是切换按钮名。局部机位的 `focus_material` 指定应完整入镜的网格材质；如 `LibraryEntry` 检查门扇，而非整座楼。
- 已有母版可单独调光，不必重建模型。下面是无锡学院特写和全景的复渲命令；只复渲不会同步刷新合图、网页和 `renders/previews/`：

```bash
blender -b build/models/Master.blend --python-exit-code 1 -P skills/blender-campus-3d/scripts/render_weather_presets.py -- --out-dir build/renders --presets morning,sunset,snow,rain_night --views Library,LibraryEntry,South,SouthGuard,SouthGuardEast,WestGate,EastGate,LibraryNorth,Qinxue,Gym,Taoyuan,Meiyuan,MeiyuanEntry,Science,Athletics,Grandstand,Hall,Activity,Residence,Minghu,Dusk --engine cycles --width 2880 --height 1800 --samples 48
```

## 测试

无锡学院示例还提供[实拍投影复核](examples/wuxi/实景校核.md#如何对照图书馆照片)。`library_projection.py` 对已装配的图书馆网格发射射线，使用本地数值标记，不下载照片。只适用于这套蓝图的精模，不适用于其他校园或白模。

```bash
python -m pip install "shapely>=2" "Pillow>=10.1"
python -m unittest discover -s tests -v
# 完成无锡学院构建后：
blender -b --factory-startup --python-exit-code 1 -P tests/blender_smoke.py -- build
blender -b --factory-startup --python-exit-code 1 -P tests/library_projection.py -- build/models/Master.blend
# --web 构建后检查内容一致性，浏览器测试另外安装 Python Playwright 和 Chromium
python tests/check_delivery.py build
python -m pip install playwright
python -m playwright install chromium
python tests/viewer_smoke.py build/index.html
python tests/viewer_fallback.py build/index.html
# 已制作课堂 ZIP 时；可在文件名后加 msedge chrome 复查已安装的浏览器
python tests/portable_smoke.py archive/课堂随身包.zip
```

坐标与几何测试检查楼体/道路相交、图书馆平台与明湖水面、连廊端点和导览标注；Blender 测试检查落地标高、门扇可见性、机位裁切、网格、种树和 GLB 回读。测试通过不表示外观和尺寸已通过实测认证。

代码采用 MIT 许可。[纹理和天空的来源及授权](skills/blender-campus-3d/assets/README.md) 单列。网页打包保留 Three.js 和 fflate 的许可声明。参考影像与照片权利归各来源方，不作为仓库素材分发。

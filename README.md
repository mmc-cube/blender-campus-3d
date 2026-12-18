# blender-campus-3d

从一份米制校园蓝图生成 Blender 场景、中文导览图、四天气渲染和离线 3D 沙盘。仓库含一套可直接运行的 [无锡学院示例](examples/wuxi/README.md)，也可以把 [建模 Skill](skills/blender-campus-3d/SKILL.md) 用在其他校园。

**已有本地成品？** 从文件夹打开 `build/00_作品导览.html` 看作品；用 Edge 或 Chrome 打开 `build/index.html` 旋转校园。低配置电脑可直接开 `build/lite.html`。不要打开 `web/viewer.html`（打包模板）或在云盘、聊天窗口中预览。只有源码时，按下文构建。

![无锡学院示意沙盘](examples/wuxi/preview.jpg)

**还原范围**：按公开总图、影像及校园照片绘制的建筑沙盘，不是扫描模型或测绘成果。楼高、立面、绿化等为估算。脚本读取已整理的蓝图，不会仅凭校名推断真实楼宇和道路。

## 安装与调用 Skill

- **完整示例**：下载仓库 ZIP 并解压，或克隆仓库。用编程助手打开仓库根目录，直接指定 [SKILL.md](skills/blender-campus-3d/SKILL.md)，不需要先安装到全局。先按下节准备环境。
- **已有 Skill 宿主**：也可把整个 `skills/blender-campus-3d/` 复制到宿主的 skills 目录，保留 `SKILL.md`、`scripts/`、`assets/` 的相对位置。常用目录有 `~/.codex/skills/`、`~/.claude/skills/`、`~/.gemini/config/skills/`，以实际客户端配置为准。**只复制 Skill 不包含示例蓝图、网页和测试**；演示时仍需让助手在完整仓库根目录工作。
- **课堂调用示例**：“请读取 `skills/blender-campus-3d/SKILL.md` 的无锡学院课堂演示段，按仓库中的中轴题生成分镜，先检查再构建到一个空目录。实际打开离线页面并报告测试结果，不要改动原蓝图。”如果宿主没有终端、文件或浏览器权限，改用下节的手动方式。
- **新校区**：按 Skill 的底图核对、建筑取证、全校白模、分级精修、渲染交付五个阶段推进。各阶段先看校核图，不直接把案例中的地标移植到其他学校。

## AI 应用与创新实践课

**只有聊天窗口也能参与。** 模型负责分镜，固定蓝图和本地 Blender 负责建模与渲染。可以向豆包等聊天模型粘贴[课堂提示词](examples/wuxi/classroom_prompt.txt)，也可以让有工具权限的模型按 [Skill](skills/blender-campus-3d/SKILL.md) 操作。这不是从零自动测绘或让模型任意执行脚本。

1. 先准备下节的 Blender、中文字体、Python 和 Node.js 20+，在完整仓库根目录运行 `python -m pip install "Pillow>=10.1"`、`npm ci --prefix web --ignore-scripts`。
2. 将模型的**完整 JSON** 原样保存为 UTF-8 的 `shots.json`，允许单个 Markdown JSON 围栏。下面第一行只检查默认题的数量、顺序、地点及光照，不启动 Blender；错误时让模型修正，再运行第二行。

```bash
python examples/wuxi/classroom.py --plan shots.json --assignment axis --check-only
python examples/wuxi/classroom.py --plan shots.json --assignment axis --out build/lesson --final
```

3. 看到 `CLASSROOM_OK` 后打开 `build/lesson/00_课堂演示.html`。先看日间南门、黄昏礼堂和雪景主体育场，再通过“三维导览”搜索图书馆、切换两面。静态页不用 JavaScript；**上课请把整个输出目录提前复制到本地并在教室电脑断网试放**。完整重建可能超过课时；去掉 `--final` 可先试做 1440×900 的版本。重复运行须换空目录，不覆盖已有演示。
4. 换题时将提示词最后一句改成“先看图书馆主入口的日间近景，再用黄昏的光线展示南门，最后拍一张图书馆临湖面的雪景”，两条命令均改为 `--assignment lake`。若自由编排 1～6 个镜头，省略 `--assignment`，此时只检查格式、可选项和重复，需自行核对题意。可改光照为“雨夜”，不可要求新增未核实的建筑。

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

- **三维操作**：拖动旋转、滚轮或双指缩放、点选、按 `/` 搜索、切换日间/夕照/夜景。无锡学院示例的图书馆、南门、礼堂、体育场、活动中心及李园肆号可点“查看近景”。图书馆默认朝向主入口，可切换“主入口 / 临湖面”，视角和近景随之切换。点图片放大，按 Esc 返回。实时材质、树冠与 Blender 精渲有差异。
- **不再依赖 Draco 解码线程**：标准版嵌入 gzip 压缩的普通 GLB，使用浏览器解压或内置 fflate，不需要 Worker、WebAssembly 或服务器。旧版在后台解码被拦截时可能一直等待。新版按阶段显示状态，异步阶段等待超过 20 秒会提示重试。轻量版直接读取内嵌体块，无需解压、纹理或实时阴影，保留检索、点选和渲染近景。
- **如果仍无法进入**：关闭旧标签页，确认文件已在本地，用近期浏览器打开。两种三维模式都需要 WebGL 2；不可用时可点“查看导览图”再点图放大，或打开静态作品导览。静态版、平面图不要求浏览器运行脚本。

## 产物

| 文件（相对 build/） | 用途 |
| --- | --- |
| `00_作品导览.html` | 无锡学院示例的静态入口，需保留同级子目录 |
| `index.html`、`lite.html` | `--web` 生成的两份独立离线三维导览，任意一份均可单独复制 |
| `models/Master.blend` | 分组、内嵌贴图和相机的可编辑母版 |
| `models/campus_draco.glb`、`models/campus.glb`、`models/massing.glb` | 压缩交换、普通交换和轻量体块模型，保留建筑 ID |
| `renders/detail_*.png`、`renders/details.png` | 各机位原图和合图，无锡学院包含七个建筑场地机位（图书馆两面）、明湖秋色及蓝调夜景 |
| `renders/campus_*.png`、`renders/weather.png` | 清晨、黄昏、雪景、湿路夜景原图及合图 |
| `renders/previews/` | 网页使用的 JPEG 封面、地图和各机位缩图 |
| `maps/2d_map_labeled.png`、`maps/2d_map.png`、`maps/map_projection.json` | 中文正射图、无标注底图及像素换算参数 |
| `proofs/verify_layout_phase1.png`、`proofs/massing*` | 蓝图叠画、体块工程、正射图及四方向检查 |

## 换校区或局部迭代

- 无锡学院的静态作品页绑定九个机位。改成其他校区或调整机位清单时，去掉蓝图的 `portfolio: "wuxi"`，两种三维导览仍可生成。

- 编辑 [无锡学院蓝图](examples/wuxi/campus_layout.json) 的副本，或从 [最小示例](skills/blender-campus-3d/scripts/campus_layout_schema.json) 开始。用 `--layout 路径` 指定。按校区分别保存输出。
- `xy` 为东、北方向的局部米制坐标，`size_wh` 为局部长宽，`rotation_deg` 从东向逆时针旋转。使用 `parts: [[dx,dy,w,d,层数可选], ...]` 表达庭院楼翼。地面为 Z=0，`ground_z` 为基底标高；支持局部下沉，不自动重建 DEM 坡地。
- `boundary_xy` 定义模型裁切边界，`waters[].points_xy` 为水面，`roads[].points_xy` 为路中心线，`kind: "walk"` 为步道。广场可用全局坐标 `outline_xy` 替代规则边界。独立连廊的 ID 用 `CONN_` 前缀，跨路时显式填写净空标高。跨水通道必须先从实拍或可靠图纸验证，不能仅因步道线与水面相交就造桥。
- 地标由 `template` 分派；普通楼默认 `slab`。可选 `facade` 取值见 [facades.py](skills/blender-campus-3d/scripts/facades.py)。道路 `crossings` 为 `[路段下标, 距该段起点的米数]`；步道 `bridges` 为相邻的两个节点下标，均从 0 起。详见 [campus.py](skills/blender-campus-3d/scripts/campus.py)、[landmarks.py](skills/blender-campus-3d/scripts/landmarks.py)、[sports.py](skills/blender-campus-3d/scripts/sports.py)。新增学校不应照搬无锡学院专有建筑外形。
- `views` 的正交相机使用 `azimuth`、`elevation`、`target`、`span`；透视相机使用 `eye`、`target`、`lens_mm`。后者默认用移轴保持建筑竖线平行，斜俯拍设 `level: false`。用 `feature` 绑定已有建筑 ID，生成对应的离线近景。多个机位可绑定同一 ID，`tab` 是切换按钮名。局部机位的 `focus_material` 指定应完整入镜的网格材质；如 `LibraryEntry` 检查门扇，而非整座楼。
- 已有母版可单独调光，不必重建模型。下面是无锡学院特写和全景的复渲命令；只复渲不会同步刷新合图、网页和 `renders/previews/`：

```bash
blender -b build/models/Master.blend --python-exit-code 1 -P skills/blender-campus-3d/scripts/render_weather_presets.py -- --out-dir build/renders --presets morning,sunset,snow,rain_night --views Library,LibraryEntry,South,Athletics,Hall,Activity,Residence,Minghu,Dusk --engine cycles --width 2880 --height 1800 --samples 48
```

## 测试

```bash
python -m pip install "shapely>=2" "Pillow>=10.1"
python -m unittest discover -s tests -v
# 完成无锡学院构建后：
blender -b --factory-startup --python-exit-code 1 -P tests/blender_smoke.py -- build
# --web 构建后检查内容一致性，浏览器测试另外安装 Python Playwright 和 Chromium
python tests/check_delivery.py build
python -m pip install playwright
python -m playwright install chromium
python tests/viewer_smoke.py build/index.html
python tests/viewer_fallback.py build/index.html
```

坐标与几何测试检查楼体/道路相交、图书馆平台与明湖水面、连廊端点和导览标注；Blender 测试检查落地标高、门扇可见性、机位裁切、网格、种树和 GLB 回读。测试通过不表示外观和尺寸已通过实测认证。

代码采用 MIT 许可。[纹理和天空的来源及授权](skills/blender-campus-3d/assets/README.md) 单列。网页打包保留 Three.js 和 fflate 的许可声明。参考影像与照片权利归各来源方，不作为仓库素材分发。

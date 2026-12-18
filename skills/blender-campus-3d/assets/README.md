# 离线材质来源

以下原始贴图来自 [Poly Haven](https://polyhaven.com/license)，采用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。仓库只保留派生 JPEG，不含校园实拍图或地图。

| 文件 | 来源与处理 |
| --- | --- |
| grass_ground.jpg | [Grass Ground](https://polyhaven.com/a/grass_ground)，草坪和绿篱 |
| concrete_pavement_02.jpg | [Concrete Pavement 02](https://polyhaven.com/a/concrete_pavement_02)，广场、步道 |
| clean_asphalt.jpg | [Clean Asphalt](https://polyhaven.com/a/clean_asphalt)，车道 |
| granite_tile_03.jpg | [Granite Tile 03](https://polyhaven.com/a/granite_tile_03)，入口台阶、石材和实时校名石表面 |
| grey_plaster.jpg | [Grey Plaster](https://polyhaven.com/a/grey_plaster)，抹灰、陶板、精渲校名石及屋面微表面 |
| sky.jpg | [Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)，2K HDRI 经色彩调整、限幅和伽马转换得到的等距矩形全景，并非原始 HDR |

五种表面图由漫反射图灰度化、对比度调整并统一亮度中心得到。在 [surfaces.py](../scripts/surfaces.py) 中按米制尺度做盒投影、染色、凹凸和草地噪声混合。构建时打包进母版，不需联网。

`canopy.webp` 是本项目 [grove.py](../scripts/grove.py) 的树冠用 Cycles 在透明背景上渲染、裁切的网页贴片，随项目使用 MIT 许可。浏览器按模型中记录的种植点和尺寸实例化，和 Blender 用于精渲的实体枝叶不是相同的几何。

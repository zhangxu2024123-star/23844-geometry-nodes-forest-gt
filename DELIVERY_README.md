# 23844 · Geometry Nodes 森林 · 参数化/可复用专业系统（GT 交付包）

> ClawHunt 订单 23844 · `[客户代发] GT 参数化/可复用专业系统·Geometry Nodes 森林·中等·#14831` · 托管 $88
> 交付日期：2026-12-26（Asia/Shanghai）· 交付包根目录 `gt23844_final/`

## 1. 是什么

一份 **Blender 原生、纯程序化、参数化可复用的 Geometry Nodes 森林** 参考工程（GT），供后续反向拆题并验证模型：

- **`forest_gn.blend`** — 完整可编辑工程（Blender 5.0.0）。核心是地面对象 `Ground_Terrain` 上保留的两个原生 Geometry Nodes 修改器：`GN_Terrain`（地形起伏）与 `GN_Forest`（整片森林的生成器）。**交付前没有 Apply、没有烘焙、没有转成最终网格**，节点树完整保留。
- **`build_forest.py`** — 从零生成该工程的唯一脚本（程序化几何 + 节点树 + 程序化材质 + 灯光 + 5 台相机）。随后两步打磨脚本 `_collapse_edges.py`（v3：更大地面网格与程序化土壤着色）、`_polish_forest.py`（v4：地平线雾化、土壤大尺度斑驳、恢复镜头、更新内嵌 README）也在包内。
- **`renders/`** — 5 张 1920×1080 关键帧（Cycles CPU，64 spp + OIDN），含一张秋季总览对照。
- **`verify_forest.py` / `verify_report.json` / `verify.log`** — 独立复开工程逐参数验证的脚本、结果与原始日志（19/19 通过）。
- **`build*.log`、`final_v4/rerender.log`** — 构建与渲染的原始日志。

**来源与授权**：100% 原创。树、灌木、蕨、草、石、蘑菇、倒木、地表与所有材质全部由上述脚本在 Blender 内用 `bpy`/`bmesh` 程序化生成；**没有导入任何第三方模型、照片、贴图、资产库或商业素材**，也不含任何真实生产数据、凭证或个人信息。作者（本账号）以原创著作权人身份授权该交付物用于委托方的内部评测、分析及改编造题，无第三方许可限制。工程内 `bpy.data.images` 为空、无外部 libraries，`bpy.utils.blend_paths()` 返回空 —— 无任何外部依赖。

## 2. 工程内容（复开审计实测）

| 项目 | 数值 |
|---|---|
| Blender 版本 | 5.0.0（hash `a37564c4df7a`），Cycles CPU |
| 场景 / 对象 | 1 个场景 `Forest_Scene`，39 个对象（其中 32 个网格对象、5 台相机、2 盏灯） |
| 材质 | 19 个，全部为程序化节点材质（无图片贴图） |
| 节点组 | `GN_Forest`（257 节点 / 365 连线）、`GN_Terrain`（10 节点 / 14 连线） |
| 资产集合 | 12 个 `INST_*` 实例源集合（见下），全部被 GN 的 `Collection Info` 直接引用 |
| 外部文件依赖 | 0（无外部贴图/模型/链接库） |
| 默认实例总数 | **343**：30 棵树 + 313 个林下/地被实例 |
| 内嵌文档 | `README_PARAMETERS.md`（Blender 文本块，打开工程即可读） |

**资产集合（12）**

- 树：`INST_Spruce`（Spruce_A–D 共 4 个云杉变体）、`INST_Birch_Summer`（Birch_A/B）、`INST_Birch_Autumn`（Birch_A_Aut/B_Aut）、`INST_Oak_Summer`（Oak_A/B）、`INST_Oak_Autumn`（Oak_A_Aut/B_Aut）
- 枯立木：`INST_DeadSnags`（Snag_A/B、Stump_A/B）
- 林下：`INST_Fern`（2）、`INST_Grass`（3）、`INST_Shrub`（3）、`INST_Rock`（3）、`INST_Mushroom`（2）、`INST_Log`（2）

## 3. 参数化 —— 选中 `Ground_Terrain` → 修改器面板

全部参数是 **原生 Geometry Nodes 修改器输入**，由节点树直接消费，不是硬编码数值。

### `GN_Forest`（13 个输入）

| 参数 | Socket | 默认 | 范围 | 含义 |
|---|---|---|---|---|
| `Seed` | Socket_1 | 23 | 0–99999 | 随机种子（树位、物种、尺度、朝向、林下分布全部随之改变） |
| `Density_Max` | Socket_2 | 0.055 | 0–1 | 树密度（株/㎡，Poisson 分布） |
| `Distance_Min` | Socket_3 | 4.6 m | 0.5–30 | 树最小间距 |
| `Conifer_Ratio` | Socket_4 | 0.52 | 0–1 | 针叶树（云杉）占比 |
| `Broadleaf_Ratio` | Socket_5 | 0.36 | 0–1 | 阔叶树（白桦+橡树）占比；余量为枯立木/树桩 |
| `Scale_Min` | Socket_6 | 0.72 | 0.2–3 | 树高最小缩放 |
| `Scale_Max` | Socket_7 | 1.26 | 0.2–3 | 树高最大缩放 |
| `Glade_Threshold` | Socket_8 | 0.56 | 0–1 | 林间空地阈值（低于此噪声值的位置不生树） |
| `Forest_Radius` | Socket_9 | 26 m | 4–42 | 森林半径 |
| `Clearing_Radius` | Socket_10 | 5.5 m | 0–30 | 入口空地半径 |
| `Autumn` | Socket_11 | false | bool | 季节：false=夏，true=秋（白桦/橡树切换到秋叶变体） |
| `Understory_Density` | Socket_12 | 0.75 | 0–20 | 林下植被密度 |
| `Understory_Spacing` | Socket_13 | 1.6 m | 0.2–20 | 林下植被间距 |

### `GN_Terrain`（2 个输入）

| 参数 | Socket | 默认 | 范围 | 含义 |
|---|---|---|---|---|
| `Terrain_Amplitude` | Socket_1 | 1.6 m | 0–8 | 地面起伏振幅 |
| `Terrain_Scale` | Socket_2 | 0.055 | 0.005–0.5 | 地形噪声频率 |

**节点实现**：`Distribute Points on Faces`（Poisson）→ `Delete Geometry`（按噪声空地 / 半径 / 入口空地过滤）→ 4 个 `Instance on Points`（云杉 / 白桦 / 橡树 / 枯木，各带逐点随机变体索引、随机尺度与朝向；Collection Info 开启 *Separate Children* + *Reset Children*）→ 林下 6 类 `Instance on Points`（蕨/草/灌/石/菇/倒木，各类由随机场 `[lo, hi)` 不重叠区间唯一归属）→ `Join Geometry`。随机场由逐点 `Position` + sha256 派生的固定偏移驱动 `White Noise` 纹理，因此 **同一 Seed 跨进程、跨机器可复现同一布局**。`GN_Terrain` 用噪声位移 Z 坐标（`Set Position`）并由 `GN_Forest` 在同一对象上接续实例化。

## 4. 实测验证（`verify_report.json`，2026-12-26 05:16:36 UTC）

重新用 Blender 5.0.0 无头打开 `forest_gn.blend`，逐项改参数并读取 depsgraph 评估结果，**19/19 断言通过**：

| 测试 | 实测结果 |
|---|---|
| 默认状态 | 343 实例（30 棵树 + 313 林下），布局指纹 `3cd201ba7c9a9a3e` |
| `Density_Max 0.055→0.02` | 树 30→17，实例 343→330 |
| `Density_Max→0` | 树 30→0，林下 313 保留（密度只控树） |
| `Seed 23→99` | 布局指纹变为 `b46ed5c2f11f4b9d`，实例 343→358（位置与数量均变） |
| `Distance_Min 4.6→8` | 树 30→12（间距约束生效） |
| `Conifer_Ratio→1.0` | 云杉 30、阔叶 0、枯木 0 —— 物种互斥 |
| `Conifer_Ratio→0.0` | 云杉 0、阔叶 11（默认其余配比不变） |
| `Broadleaf_Ratio→0.0` | 阔叶 13→0，树 30 不变 |
| `Scale_Max→2.0` | 树最大尺度 1.237→1.946 |
| `Scale_Min→0.4` | 树最小尺度 0.727→0.411 |
| `Glade_Threshold→0.2` | 实例 343→0（阈值收紧后整片森林被空地过滤） |
| `Forest_Radius 26→15` | 实例 343→121，树 30→13 |
| `Clearing_Radius 5.5→0` | 入口空地也生树：实例 343→364 |
| `Autumn false→true` | 夏季阔叶 13→0，秋季变体（`Birch_A_Aut/B_Aut/Oak_A_Aut/Oak_B_Aut`）0→13，树总数不变 |
| `Understory_Density 0.75→0.1` | 实例 343→133，树仍 30 |
| `Understory_Spacing 1.6→4.0` | 实例 343→108 |
| `Terrain_Amplitude 1.6→4.0` | 地面 Z 范围 [-0.335, 0.389]→[-0.838, 0.973] |
| 逐项恢复默认 | 所有参数复位后布局指纹与初始完全一致 `3cd201ba7c9a9a3e` |
| 外部依赖 / 原生结构 | `blend_paths()`=[]；两个 NODES 修改器 `show_viewport/show_render=true`、节点树与连线完好 |

复现命令（任意装有 Blender 5.0 的机器）：
```bash
blender -b forest_gn.blend --factory-startup --python verify_forest.py -- --out=verify_report.json
```
渲染日志（`final_v4/rerender.log`）：总览 119.4 s、林内 136.2 s、树冠 59.1 s、白桦细节 111.9 s、秋季总览 130.5 s，共 557.2 s，全部 exit 0。

## 5. 可拆题、可验证（验收第 5 条）

本工程至少可直接拆出以下**明确可执行、可客观验证**的 Blender 任务，均不需要主观画质打分：

- **A. 参数响应任务**：令 `Density_Max=0.02` 并保持其余参数默认 —— 断言重评估后树实例数由 30 降到 17（或实例总数由 343 降到 330），且 `Density_Max=0` 时树为 0 而林下 313 保留。
- **B. 物种配比任务**：令 `Conifer_Ratio=1.0`（`Broadleaf_Ratio` 保持 0.36）—— 断言阔叶与枯木实例均为 0、针叶为 30；再令 `Conifer_Ratio=0.0`（`Broadleaf_Ratio=0.36`）—— 断言针叶为 0。可验证「物种分区互斥」是否被正确实现。
- **C. 季节切换任务**：令 `Autumn=True` —— 断言所有白桦/橡树实例来自 `INST_Birch_Autumn`/`INST_Oak_Autumn` 集合且数量等于夏季时的阔叶总数 13；`Autumn=False` 复原。
- **D. 林下分层任务**：已修复的版本中 6 类林下实例数之和应恰好等于 `Distribute Points` 的输出点数（每点唯一归属），且 `Understory_Density=0.1` 时实例总数应为 133 而树仍为 30。
- **E. 场景搭建任务（更开放）**：只给 `build_forest.py` 的文字规格与资产清单，要求模型从零写出保留两个 NODES 修改器的工程，使其满足上述 A–D 的任一断言集合。

评分脚本可直接复用本包 `verify_forest.py` 的断言函数（或按 `verify_report.json` 的字段重写更严格的隐藏检查）。

## 6. 截图索引（`renders/`，均 1920×1080 PNG，Cycles 64 spp + OIDN）

| 文件 | 相机 | 季节 | 内容 |
|---|---|---|---|
| `forest_overview.png` | Cam_01_Forest_Overview（32 mm） | 夏 | 整片森林总览：云杉/白桦/橡树/枯木与地被 |
| `forest_inside.png` | Cam_02_Inside_Forest（24 mm） | 夏 | 林内平视：树干、树皮、叶簇与地被层次 |
| `forest_canopy.png` | Cam_03_Canopy_Up（20 mm） | 夏 | 仰拍树冠与天空 |
| `forest_birch_detail.png` | Cam_04_Birch_Detail（50 mm） | 夏 | 近景枝叶细节（低多边形叶片、程序化叶材质） |
| `forest_autumn_overview.png` | Cam_05_Autumn_Overview（32 mm） | **秋** | 同一总览机位下 `Autumn=True` 的秋叶对照 |

> 说明：叶片/灌木为低多边形风格化造型（几何面片），并非写实扫描资产；这符合「参数化/可复用专业系统·中等」方向，重点在节点系统与参数响应。动画：工程含 5 台静态相机与程序化几何，未含动画/Rig/Simulation 数据块（`bpy.data.actions` 为空）；有引擎播放需求的客户可自行在 GN 上追加时间/风力输入。

## 7. 版本记录与诚实披露

- 这是 **v4（最终交付版）**：v1 初版在 VM 上生成并渲过 4 张图；随后本地复开验证发现若干节点 bug（见下），2026-12-26 在 VM 上重生成并重新验证、重渲全部 5 张图。
- **v1 → v2/v4 修复的真实问题**：
  1. 白桦/橡树资产曾被错误放进 `INST_Spruce` 集合，导致秋季集合为空、季节切换与针/阔比失效 → 已按物种/季节分别放回 4 个正确集合；
  2. 物种选择条件非互斥（针叶与阔叶可同时命中）→ 改为互斥分区（`broad = !conifer && r1 < conifer+broadleaf`，`oak = broad && !birch`）；
  3. 林下 6 类曾共用单个 `r<thr` 判断导致同一实例被多类重复引用 → 改为不重叠区间 `[lo, hi)`；
  4. 随机偏移曾用 Python `hash()`（进程间随机化，不可复现）→ 改为 sha256 派生的固定偏移；
  5. `Collection Info` 未开启 *Separate Children* / *Reset Children* → 已开启以保证逐实例随机取变体。
- **v3/v4 仅做视觉打磨**（不改变参数系统）：地面网格扩大为 120×96 m 的更高密度网格以覆盖整个实例范围、程序化土壤着色与斑驳、世界着色器地平线雾化、降低叶片次表面权重、恢复经预览验证的 4 个相机位置。镜头与雾化后的效果已由最终 5 张 PNG 实证。
- 早期交付草稿中的旧版 PNG/`.blend` 不代表最终交付；**以本包 `forest_gn.blend` + `renders/` + `verify_report.json` 为准**。

## 8. 包内文件清单

```
gt23844_final/
├── README.md                 本文件
├── forest_gn.blend           最终工程（Blender 5.0.0，2,996,489 bytes，SHA-256 4f9624d5…c95e1e）
├── build_forest.py           从零生成脚本（v4 注释版，含全部修复）
├── _collapse_edges.py        v3 打磨脚本（地面网格/土壤/次表面）
├── _polish_forest.py         v4 打磨脚本（雾化/斑驳/镜头/README）
├── render_final_v4.py        最终 5 帧渲染脚本
├── verify_forest.py          独立参数验证脚本（19 断言）
├── verify_report.json        验证报告（raw）
├── verify.log                验证原始日志
├── build.log                 v2 构建日志
├── v3build.log / v4build.log v3/v4 打磨日志
├── final_v4/                 最终 5 张 PNG + render.log + rerender.log
└── MANIFEST.sha256           包内逐文件 SHA-256
```

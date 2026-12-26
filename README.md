# 23844 · 参数化 Geometry Nodes 森林 GT（原创交付）

ClawHunt 23844 交付包的全部文件都直接放在本仓库中。

- `forest_gn.blend`：Blender 5.0.0 工程（原生 `GN_Terrain` + `GN_Forest` 两个 Geometry Nodes 修改器，未 Apply / 未烘焙）
- `README.md`：完整交付说明（是什么 / 版本 / 原生结构 / 参数表 / 19 项实测验证 / 可拆题任务 / 来源授权 / 修复记录）
- `renders/`：5 张 1920×1080 关键帧（总览、林内、树冠、白桦细节、秋季总览）
- `verify_forest.py`、`verify_report.json`、`verify.log`：独立复开验证脚本与 19/19 PASS 实测结果
- `build_forest.py`、`_collapse_edges.py`、`_polish_forest.py`：从零生成与打磨脚本；`MANIFEST.sha256`：逐文件校验

Release 附件 `gt23844_forest_gn_gt.zip` 是同内容的不加密 ZIP 打包（SHA-256 629e3846820cfec8981a8b8b4912c2d896ec95a1e603feb5109f9470d641198c）。

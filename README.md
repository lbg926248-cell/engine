# V8 发动机检修实验台

基于 Unity 和 Blender 的数字孪生课程项目。通过整机、内部机构和分系统视图观察 V8 发动机工作循环，在同一界面查看转速、油压、冷却液温度、曲轴角度和各缸工作状态。

![V8 发动机与实时仪表](Docs/Screenshots/1_整机.png)

## 快速体验

1. [下载 Windows 64 位演示包](https://github.com/lbg926248-cell/engine/raw/refs/heads/main/Builds/V8-Windows.zip)，完整解压后启动 `V8Lab.exe`。默认运行本机仿真。
2. 鼠标拖动旋转，滚轮缩放。按 **H** 切换视图，按**空格**暂停，按**右方向键**让曲轴前进 5°。
3. 按 **6** 定位到 B 列第 6 缸，再点「单缸失火」。观察 P0306、缸体高亮和转速变化，点击「定位系统」查看点火组件。按 **R** 重置。

![第六缸失火模拟](Docs/Screenshots/2_六缸失火.png)

## 项目文件

| 路径 | 用途 |
| --- | --- |
| [V8Lab](V8Lab/) | Unity 2022.3.62f3c1 工程，含场景、材质、模型数据和 C# 脚本 |
| [Blender/V8_检修分组.blend](Blender/V8_检修分组.blend) | Blender 5.3 检修分组版，含 11 个系统及一键隐藏外壳功能 |
| [Blender/V8_内部联动.blend](Blender/V8_内部联动.blend) | 曲轴、连杆、活塞、凸轮轴及气门动画源文件 |
| [Blender/V8_零件索引.csv](Blender/V8_零件索引.csv) | 2,572 个对象与 202 组 Unity 网格之间的对应关系 |
| [Tools](Tools/) | 建模、外壳整理、数据导出、零件映射和本地仿真数据源脚本 |
| [Docs](Docs/) | [内部机构动画](Docs/V8_motion.mp4)与[演示截图](Docs/Screenshots/) |

## 运行与开发

使用 Unity Hub 打开仓库内的 **V8Lab** 文件夹，打开 `Assets/V8Lab.unity`，点击 Play。工程已包含生成的模型资源。通过 Unity 菜单 **V8 Lab → Build Windows demo** 可以重新生成电脑演示程序。

在 Blender 的 03 场景中展开「V8 | 检修总成」，点击「发动机外壳」右侧的小眼睛隐藏外部组件。按空格播放动画。另有内部联动、单侧剖视及活塞特写场景。

详细操作及 JSON 字段见[演示说明](V8Lab/README.md)。如需模拟本地数据流，在 Windows 演示目录运行 `python demo_feed.py`，再在仪表上选择「本地流」。

当前版本用于 Windows 电脑预览。转速、温度、油压、健康分及故障状态均为教学仿真，尚未连接实车。PICO 真机交互、工具操作和逐件拆装尚未实现。

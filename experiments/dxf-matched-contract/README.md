# 工枢：DXF 同契约第一轮实测与阶段验收（2026-12-24）

**结论：本轮完成三次独立、可复现的合成 DXF 实验。固定文件路线与基于 FreeCAD 原生几何输出的混合路线均通过本轮指定验收；FreeCAD 无界面整图导入失败，不能作为可用固定路线。顺序状态冲突可以被观察、拒绝，并在目标前置条件仍成立时重新加载和重放。** 本轮是初步可行性及失败边界实验，不是通用 CAD 能力、真实并发、速度优势或创新性证明。

## 1. 研究依据与范围

- [前期研究地图](../../docs/research/landscape.zh-CN.md) 和 [预注册对照草案](../../docs/research/dxf-matched-contract-pilot.zh-CN.md) 已先做查重。
- EngiWorld 的开放/规定路线比较同时改变交付件，故本轮固定共同产物契约；MechCraft 已有版本化成果验证和保留字段约束，故本轮只把**跨执行后端顺序交接**作为具体实验假设，不宣称首创。
- 预注册的 QCAD CE 不在本轮环境中，未安装付费/试用组件，未实测 QCAD。实际改用已安装 FreeCAD 1.0.0 的公开 Python API，分别尝试整图路径和隔离几何输出 + 结构化文件回填。该变更在此明确，不把混合路径冒充整图原生编辑。
- 原创合成二维安装板：60×40 mm 矩形轮廓，四个圆孔（初始直径 6 mm），一个带属性的标题栏块，四个明确图层。目标中心 (10,10) mm，将直径改为 8 mm，其他指定语义保持。所有实验使用独立输出目录和文件副本。

## 2. 工具与实测路线

- Python 3.12.16 + ezdxf 1.4.5，结构化读取/写入 DXF R2000（AC1015）。
- FreeCAD 1.0.0，版本数组报告构建 2026/08/25；系统 Python 3.13.5，无界面（GuiUp=False）。以正式 Python 接口加载或独立创建几何并导出；不是 GUI、在线 MCP 或完整应用窗口。
- A：ezdxf 在指定层定位唯一圆，检查原半径 3 mm 后修改为 4 mm，输出新文件。
- B：FreeCAD `Import.readDXF` 尝试读入整个文档，再以 Part API 修改同一目标并导出。实际三次均在导入报 RuntimeError（import 返回异常状态），只出现两个局部层/层容器对象且未生成有效成果；没有绕过判为成功。早期无界面入口还出现过依赖路径错误、独立 freecadcmd 启动崩溃；本轮固定使用安装内模块路径，不把 environment defect 归因于全部 FreeCAD 或全部 DXF 格式。
- H：FreeCAD `Part.makeCircle` 原生内核生成指定圆，测得中心 (10,10,0) mm、半径 4 mm、周长 25.1327412287 mm；`Import.writeDXFShape` 输出隔离 DXF。通过 ezdxf 重新读取这个单一 CIRCLE，验证单位/中心/半径后，只回填原 DXF 中的目标圆；原有块、属性、其他图形与图层由结构化文件保留。该路线主动组合了两类手段，并不要求 FreeCAD 能完整读入原文档。

## 3. 验收结果（3 次独立临时工作区）

| 实验 | 运行 1 | 运行 2 | 运行 3 |
|---|---|---|---|
| 原始控制与预期正控制 | PASS | PASS | PASS |
| A：结构化 DXF | PASS | PASS | PASS |
| B：FreeCAD 整图导入 | ERROR | ERROR | ERROR |
| H：FreeCAD 单圆回填 | PASS | PASS | PASS |
| 错误孔、移动中心、删标题块、属性变化、单位变化、额外注释、不改目标 | 7/7 拒绝 | 7/7 拒绝 | 7/7 拒绝 |
| 盲目覆盖旧状态：其他路径注释丢失 | 检出 | 检出 | 检出 |
| 检查版本后拒绝旧状态：当前文件哈希不变 | PASS | PASS | PASS |
| 重新读取最新版本，重放指定编辑，保留注释 | PASS | PASS | PASS |
| 同一目标孔已被改为直径 10 mm：禁止重放 | PASS | PASS | PASS |
| 原始输入字节未变 | PASS | PASS | PASS |

脚本的10项预期断言每次均通过，包括7类负对照合并成一条断言；3次不是30种独立任务。B 的实际失败单独报告，**不包含在10项成功断言内**。H 的结果来自实际 FreeCAD 几何及导出；不是模拟的原生后端。

记录的 A（本次文件写入+验收）耗时为 0.046573/0.042978/0.036190 s；FreeCAD 单圆子进程为 0.536393/0.568949/0.411491 s，H 后续回填+验收为 0.038171/0.052393/0.040687 s。它们是本次冷启动小样例计时，不作性能排名或模型效率推断。未做真实 GUI 操作、完整 FreeCAD 重新打开验收、长时间或负载测试。

## 4. 证据与可复现方法

- [运行脚本](run_pilot.py)、[FreeCAD 后端脚本](native_backend.py)、[三轮结果及文件 SHA-256](results-summary.json)；不附第三方源码，测试件由脚本生成。
- 在有 ezdxf 1.4.5 的 Python 3.12 环境运行；若需要 H/B，确保系统上的 FreeCAD 1.0.0 Python 扩展、其匹配的 Python 解释器及资源目录可用。可以通过 `FREECAD_PYTHON`、`FREECAD_LIB`、`FREECAD_RESOURCES` 指定已安装且授权的路径。本轮默认是 Linux 系统路径，Windows 或不同版本未验证。
- 每次输出目录必须不存在，因此独立执行：
  `python run_pilot.py --out run1`、`python run_pilot.py --out run2`、`python run_pilot.py --out run3`。
- 脚本将所有实际 DXF、原生回执及完整 results.json 写入指定目录，检查失败返回非零。逐项核对哈希、验收字段、原生失败和不完整结果。没有安装脚本、真实生产设备控制或私有文件依赖。
- 验收 oracle 是预先指定的数值及实体记录；A/H 的读取和写入共享 ezdxf，**不能等同于独立解析器或完整 CAD 语义验证**。仅检查本试件中的模型空间实体、指定单位、指定图层的颜色、标题块几何/引用/属性等。未检查全部 DXF 对象、关联尺寸、字体、图纸空间、未知扩展、文件格式级完整语义与可编辑约束。正常序列化的非目标字节可能变化；原件和冲突拒绝后的当前文件则要求字节哈希不变。

## 5. 本轮决定

- 简单、已确切识别且可由结构化方式表达的半径修改，A 更直接。没有理由仅为了“混合”而绕行软件。H 可以作为以后独立几何运算、准确计算及输出证据的候选，但本轮没有证明它比 A 更正确或更快。
- B 失败时不自动改用不等价的整图转换，也不覆盖原文件；H 只回填明确允许的字段。若遇到未支持的语义，继续收窄方法或停止该路径，而不是降低结果质量。
- 旧状态风险用暂存副本上的盲写模拟测试；哈希检查 + 文件复制示范顺序拒绝，**不是原子 CAS；不声称共享文件上并发安全**。重放示例的前置条件仅为本试件唯一目标与指定半径，不是任意 CAD 对象的三方合并。
- 下一轮：在独立可用的 QCAD CE 或另一真正支持该 DXF 的原生编辑器中补 B 固定路线并做独立回读；然后将关联尺寸的实际更新、状态所有权与明确锁/事务加入试验。并行深入现有 MechCraft、EngiWorld、OS-Helix、KiCad Agentic MCP 和 FreeCAD 集成的真实机制，避免重复研究。当前没有足够的对照结果足以宣称动态选择策略优于已有工具。

参考：[FreeCAD DXF 官方文档](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Draft_DXF.md)、[EngiWorld 正文](https://arxiv.org/html/2609.37686v1)、[MechCraft 正文](https://arxiv.org/html/2612.10499v1)。


## 6. 专项失败处理复验（2026-12-24，第一轮之后）

按用户要求对 B 进行一次定向诊断，保留前面三次失败证据。原试件 run1/base.dxf 的 SHA-256 在诊断前后均为 `40733c239ef31560b75de7329d502cec6da83542f81850d882094b203ff26f1c`，所有试验输出独立保存。

FreeCAD 1.0.0 的 [原生 DXF 导入源码](https://github.com/FreeCAD/FreeCAD/blob/1.0.0/src/Mod/Import/App/dxf/ImpExpDxf.cpp) 公开了图层保留和几何分组参数；[Import.readDXF](https://github.com/FreeCAD/FreeCAD/blob/1.0.0/src/Mod/Import/App/AppImportPy.cpp) 支持指定独立参数组。对照脚本不改安装文件，用临时参数组和独立会话。实际观察 `GuiUp=0`，在另一个空文档中调用 Draft.make_layer 后，其 `ViewObject` 是 None。源码在构造图层时获取 ViewObject 并设置视图属性，这与异常现象相符；尚未通过带符号原生堆栈确定具体出错语句，因此只认定触发条件，不声称已定位全部上游根因。

| 对照条件 | 导入 | 实际结果 |
|---|---|---|
| 原始默认配置 | ERROR | RuntimeError，2 个部分图层对象 |
| 独立参数组，保留图层+合并几何 | ERROR | 同类型异常，2 个部分图层对象 |
| 同参数组，仅关闭原图层保留（dxfUseDraftVisGroups=False） | 成功 | 2 个复合几何，不能按现有单目标对象契约唯一修改 |
| 再关闭几何分组（groupLayers=False, dxfCreatePart=True） | 成功 | 9 个单对象，唯一目标圆；FreeCAD 原生修改并导出 |

用**原有、未改变的** gate 回读最后一份原生 DXF：目标中心仍为 (10,10,0) mm，半径 4 mm，其余三孔仍为 3 mm，轮廓位置保留，单位是 mm；然而 `model`、`block`、`layers` 三项不通过，原 TITLEBOX 只剩一条线，块引用和 NAME 属性消失，原指定图层被以对象名称替换。

**结论：导入执行层障碍已经可规避，完整工程交付仍 FAIL。** 不把丢失图层与块属性的导出用于替代原文档，也不降低验收标准。此案例应将 B 的能力进一步拆分为原生几何读取/修改与完整文档语义往返；下一阶段可用 B 的读取结果辅助几何验证，或补真正支持同等 DXF 语义的原生编辑器，保留 A/H 路线作为可用基线。

证据：[专项脚本](retry/probe_import.py) 与 [四组参数对照和原 gate 完整记录](retry/retry-results.json)。复现：先通过原研究脚本产生 run1/base.dxf，再从实验目录运行匹配 FreeCAD 的系统 Python，例如 `/usr/bin/python3 retry/probe_import.py single_shapes run1/base.dxf retry/single_shapes`（Linux 原生库与模块位于已安装 FreeCAD 默认路径；独立进程，建议为每个模式使用独立 HOME/XDG_CONFIG_HOME 和 QT_QPA_PLATFORM=offscreen）；其他模式依次为 original、layer_preserve、no_layers。原始失败与后续诊断结果均留存。

# EngiLoom（工枢）机械工程格式与既有研究地图

版本：v0.1 · 2026-12-24  
目的：在设计新功能或试验之前，先分辨哪些能力已有标准、成熟实现、论文或基准，哪些需要验证；优先复用，而不是重复实现。

这是一份**可持续维护的初步查重清单**，不是穷尽性的系统综述，也不是专利/商标检索或首创证明。下列论文以原文摘要或所注明的正文核查为依据；软件以官方文档或项目自身公开说明为依据，未运行的软件不标为已实测。每次进一步查重应记录检索日期、版本/提交、具体能力、证据、许可证、复用方式及未覆盖范围。

## 1. 研究边界与分类

工枢面向机械工程任务结果，不以某种软件或交互方式为唯一入口。可选择结构化文件编辑、原生软件 API、命令行、计算内核、脚本、GUI、格式转换、插件或其他合规手段。各种格式的语义边界不同：几何相同不等于参数、装配关系、工程图标注、制造语义相同。不能为了提高速度而降低交付质量。

本清单将“已有标准/工具”“已发表方法/预印本”“公开工程项目”“已经在本项目运行过的实验”分开。文中的避重复判断是研究建议，不是对现有工作的全面能力证明。

## 2. 格式与工具基础设施地图

| ID | 格式家族 | 已有能力与首要参考 | 易丢失的工程含义 / 研究重点 | 优先级 |
|---|---|---|---|---|
| F01 | DXF（ASCII/二进制）、DWG、SVG、PDF 工程图 | Autodesk [DXF 说明](https://help.autodesk.com/cloudhelp/2027/ENU/AutoCAD-DXF/files/GUID-235B22E0-A567-4CF6-92D3-38A2306D73F3.htm)；[ezdxf](https://github.com/mozman/ezdxf)；[QCAD ECMAScript API](https://qcad.org/en/tutorials/development/simple_api/)；[LibreCAD](https://github.com/LibreCAD/LibreCAD)；[ODA Drawings SDK](https://www.opendesign.com/products/drawings) | 图层、单位、块及属性、尺寸样式、关联标注、图纸空间；SVG/PDF 视觉一致不代表 CAD 对象可编辑。DWG SDK 授权单独核查。 | P0：先 DXF |
| F02 | 原生参数化 CAD：FCStd、CATPart/CATProduct/CATDrawing、SLDPRT/SLDASM/SLDDRW、IPT/IAM/IDW、PRT 等 | [FreeCAD FCStd 格式](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/File_Format_FCStd.md)；[FreeCAD 开发者入口](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Developer_hub.md)。其他厂商原生格式仅列入待调研，不据此推定可直接写入。 | 草图约束、特征树、重算、拓扑稳定引用、外部链接、原生工程图更新。ZIP/XML 可读不意味着原生文档可任意安全改写。 | P0：先 FCStd；闭源按许可 |
| F03 | STEP / STP（AP203、AP214、AP242）、IGES、BREP | [OCCT 数据交换](https://github.com/Open-Cascade-SAS/OCCT/blob/master/dox/introduction/introduction.md)；[CadQuery 导入导出](https://cadquery.readthedocs.io/en/latest/importexport.html)；[NIST STEP](https://www.nist.gov/ctl/smart-connected-systems-division/smart-connected-manufacturing-systems-group/step-nist)；[STEP File Analyzer](https://www.nist.gov/services-resources/software/step-file-analyzer-and-viewer)。 | 精确曲面/拓扑、装配实例变换、颜色、名称、单位、PMI。不能默认 STEP 往返保有原生建模历史。 | P0 |
| F04 | 参数化设计代码与模型配方：CadQuery、build123d、OpenSCAD、FreeCAD Python/Macro | [CadQuery 装配](https://cadquery.readthedocs.io/en/stable/assy.html)；[FreeCAD Developer Hub](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Developer_hub.md)；[text-to-cad](https://github.com/earthtojake/text-to-cad/)；DeepCAD、Text2CAD 与 BenchCAD（见下表）。 | 代码可执行只证明能构造对象；需检查参数可编辑性、约束和重算，不能把重新生成视为等价修改。 | P0 |
| F05 | 装配、产品结构、BOM：STEP AP242、FCStd 装配、CSV/JSON/XML/XLSX 清单 | [CadQuery 装配](https://cadquery.readthedocs.io/en/stable/assy.html)；[CADCLAW](https://github.com/sunnyday-technologies/CADCLAW)；[NIST STEP](https://www.nist.gov/ctl/smart-connected-systems-division/smart-connected-manufacturing-systems-group/step-nist)。BOM 表格不是统一工程语义标准；另列 PLMXML、JT 等待逐项调查。 | 零件定义和实例区分、层级、版本、装配关系、物料数量、单位与配置；不能以文件数代替实例数。 | P1 |
| F06 | MBD/PMI/GD&T、检测：AP242、QIF、DMIS、3D PDF、JT | [NIST PMI 验证项目](https://www.nist.gov/ctl/smart-connected-systems-division/smart-connected-manufacturing-systems-group/mbe-pmi-validation) 有测试用例；[QIF XML 标准](https://qifstandards.org/about-qif/)；[QIF/DMIS 协会](https://qifstandards.org/)。 | 语义 PMI 与图形标注分开、基准、尺寸公差、要求到测量结果的追踪；不能用显示文字等价替代语义。 | P1 |
| F07 | 三角网格/可视化/增材交付：STL、OBJ、PLY、3MF、glTF、USD、JT | [3MF 规范](https://3mf.io/spec/)；[OpenUSD 场景与分层](https://openusd.org/release/intro.html)；[Gmsh](https://gmsh.info/doc/texinfo/)；[JT 格式简介（美国国会图书馆）](https://wwws.loc.gov/preservation/digital/formats/fdd/fdd000562.shtml)。 | 网格误差、尺度、流形、法向、材料、实例；可视化文件不能自动恢复精确 BREP、配合关系或设计历史。 | P1 |
| F08 | CAE：MSH、VTK/VTU、INP、BDF、MED 等网格/求解器输入与结果 | [Gmsh 文档](https://gmsh.info/doc/texinfo/) 已支持 GUI、CLI、脚本和多语言 API，本身就是混合控制实例；[meshio](https://github.com/nschloe/meshio) 读写多种网格；[VTK 文件格式](https://docs.vtk.org/en/v9.6.1/vtk_file_formats/index.html)。 | 网格转换和完整分析模型转换不是一回事；材料、边界条件、载荷、单元类型、结果字段及坐标必须与求解配置相对应。 | P1 |
| F09 | CAM/制造：G-code/NC、STEP-NC AP238、工艺与刀路数据 | [FreeCAD CAM](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/CAM_Workbench.md)；[NIST STEP-NC CAD/CAPP/CAM/CNC](https://www.nist.gov/publications/step-compliant-nc-research-search-intelligent-cadcappcamcnc-integration)；[NIST AP238 可移植性](https://www.nist.gov/publications/validating-portability-step-nc-tool-center-programming)。 | 机床/控制器方言、工艺约束及坐标；文件合法不代表实际加工安全。先限离线格式/仿真验证，不控制真实生产设备。 | P2 |
| F10 | 系统/运动/联合仿真：Modelica、FMU/FMI、SSP、URDF/SDF | [FMI 规范](https://fmi-standard.org/docs/3.0.2/)；[OMSimulator](https://openmodelica.org/doc/OMSimulator/master/OMSimulator/UsersGuide/html/introduction.html)；URDF/SDF、SSP 需继续核对规范和开源实现。 | 参数、质量惯量、坐标系、关节与单位、求解器和时序；导入几何不等于运动模型有效。 | P2 |
| F11 | 机电与设备/建筑接口：IFC、KiCad、其他交叉领域格式 | [IFC 几何资源](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/ifcgeometricmodelresource/content.html)；[KiCad hybrid MCP](https://github.com/nevenfo/kicad-agentic-mcp)。只在涉及机械设备、机电协同或方法可迁移时纳入。 | 坐标/外部引用/实例、专业领域对象及约束，避免将不同领域的同名对象视为等价。 | P2 |
| F12 | 闭源或商业中间格式/内核：Parasolid X_T/X_B、ACIS SAT/SAB、厂商原生格式、商业 SDK | 逐项确认发布规范、软件厂商正式接口、SDK 权限及所需许可证；不把第三方宣传、扩展名和文本可读性当成完整支持证明。 | 厂商私有字段、特征、版本和协议；合法互操作必须依赖明确许可的途径，不采用未经授权的逆向或分发。 | 按条件 |

P0 = 先做可重复实验；P1 = 纳入研究地图并扩展评估；P2 = 保留候选，不立即开发适配器。优先级不等于格式重要性。

## 3. 已有研究、数据与产品：查重登记

证据标记：P = 论文/预印本原文；D = 官方资料；R = 公开仓库作者文档。以下为已阅读公开材料的范围，不代表本项目独立复现其指标。

| ID | 已有工作与证据 | 公开成果覆盖 | 工枢的决定 |
|---|---|---|---|
| R01 | [DeepCAD（2021）](https://arxiv.org/abs/2105.09492)、[源码](https://github.com/rundiwu/DeepCAD)（P/R） | 生成参数化建模操作序列及 STEP 导出 | 不重新发明通用 CAD 操作序列表示；作生成基线。 |
| R02 | [ABC 数据集（2018）](https://arxiv.org/abs/1812.06216)（P） | 大规模显式曲面和曲线数据，供几何学习与识别 | 可用于合法子集的几何案例筛选，不等同于设计意图数据。 |
| R03 | [Text2CAD（2024）](https://arxiv.org/abs/2409.17106)（P） | 自然语言到顺序参数化 CAD | 通用文本生成 CAD 已充分有研究，不作为核心首创。 |
| R04 | [Text2CAD-Bench（2026）](https://arxiv.org/abs/2605.18430)、[BenchCAD](https://github.com/BenchCAD/BenchCAD-main)（P/R） | 多难度 CAD 生成与可执行 CadQuery 测评 | 选择相同任务/固定工具基线，不重造大型生成数据集。 |
| R05 | [CADTestBench/CADTests（2026）](https://arxiv.org/abs/2605.07807)、[代码](https://github.com/dimitrismallis/CADTestBench)（P/R） | 可执行验收测试判断是否满足请求，不只计算形状相似度 | 借鉴需求级断言，检测多个合法解；单纯给 CAD 加单元测试不构成新贡献。 |
| R06 | [Parametric CAD Bench v3（2026）](https://arxiv.org/abs/2611.02659)（P） | 文本与工程图输入下的智能体参数化 CAD 作者能力 | 复用其评估思路，与路线选择实验区分。 |
| R07 | [DraftCAD-Bench（2026-12）](https://arxiv.org/abs/2612.18046)（P） | 多视图尺寸工程图、build123d 工程程序与 STEP 参考组成 9,512 组；评估执行、实体比较和程序维度 | 图纸转 3D 已有大规模评估；区分同一工程图的文件/API/其他操作路径，不另造同类基准。 |
| R08 | [IterCAD（2026）](https://arxiv.org/abs/2606.13368)（P） | 多模态反馈进行 CAD 生成与修改 | 迭代修正与视觉反馈非空白；先核对其修改机制。 |
| R09 | [JoinABLe（2021）](https://arxiv.org/abs/2111.12772)、[AutoMate（2021）](https://arxiv.org/abs/2105.12238)（P） | 从零件几何预测连接/装配配合 | 装配约束预测单独已有研究，优先复用而非训练新模型。 |
| R10 | [CADEngBench（2026-08）](https://arxiv.org/abs/2608.09296)（P） | 覆盖参数扰动、功能编辑、DFM、匹配的 CalculiX 线静态分析、配合实体和运动验证 | 工程行为验证非新；沿用它区分视觉与功能合格的原则。 |
| R11 | [CADCLAW](https://github.com/sunnyday-technologies/CADCLAW)、[MARB](https://github.com/sunnyday-technologies/MARB)（R） | STEP 装配检查、干涉、BOM 核验、可选往返测试；装配基准 | 优先查其 gate 实现与可用许可证，避免重复做“机械 pytest”。 |
| R12 | [draftwright](https://github.com/pzfreo/draftwright)（R） | 从实体或特征模型产生标注、多视图、剖面等工程图及 SVG/DXF/PDF 输出 | 不自造完整制图引擎；适合作验证路线与绘图输出的候选。 |
| R13 | [MechCraft（2026-12-03）](https://arxiv.org/abs/2612.10499)、[正文及实验](https://arxiv.org/html/2612.10499v1)（P） | 将测量、模型、运动/仿真证据绑定到设计版本；配对版本比较及局部编辑影响检查 | **高度相邻。** 版本证据和迭代回归不能当原创；须比较它的程序级编辑、保护/保留实验与跨执行后端交接。 |
| R14 | [EngiWorld（2026-09）](https://arxiv.org/abs/2609.37686)、[正文 §3、附录 B](https://arxiv.org/html/2609.37686v1)（P） | 1,301 工程任务、26 软件、六领域；含软件选择、跨软件、开放目标、GUI/CLI 与产物验收 | **高度相邻。** 选择软件、跨软件执行、产物评分都不是空白。它是优先对照基准，不再造通用工程 benchmark。 |
| R15 | [OS-Helix（2026-10）](https://arxiv.org/abs/2610.22234)（P） | 同一电脑智能体结合 GUI 操作和代码执行，学习协调 | **高度相邻。** 组合 GUI/代码、动态动作路由不是创新本身；寻找机械语义和文档状态转换的可测差别。 |
| R16 | [KiCad Agentic MCP](https://github.com/nevenfo/kicad-agentic-mcp)、[评估](https://github.com/nevenfo/kicad-agentic-mcp/blob/agentic/main/docs/benchmark.md)（R） | 文件与软件接口混合执行、版本与锁、计划、回读检查和回滚 | **跨域直接先例。** 不重复把文件/API 并存、事务或回读包装成创新；区分许可、实际实现与可迁移机制。 |
| R17 | [FreeCAD MCP](https://github.com/tamerkarakan/Freecad_MCP)、[mcpFreeCAD](https://github.com/tspspi/mcpFreeCAD)（R） | typed 工具、持久 headless 会话及 live GUI；第二项目还描述工程图和 FEM 工具 | 先通过已有实现做固定 API 与交互基线；避免大量重复 MCP 适配。 |
| R18 | [text-to-cad](https://github.com/earthtojake/text-to-cad/)、[cad-agent 工具手册](https://github.com/Valpatel/cad-agent/blob/dev/docs/toolkit.md)（R） | 工程代码/命令行等硬件设计工具链；设计、制造、分析、验证和查看等能力 | **高度相邻。** 查实际工作流、输出证据及工具选择，特别是后端切换和增量编辑，而非仅列功能数。 |
| R19 | [MakerBench-HWE 研究地图](https://github.com/tonykoop/makerbench-hwe/blob/main/docs/LANDSCAPE.md)、[结构化清单](https://github.com/tonykoop/makerbench-hwe/blob/main/docs/landscape.yaml)（R） | 已整理硬件/CAD 智能体与基准的覆盖面；其页面标明完整检索时间和后续补充 | 作为**发现工具和查重参考**，需回到各原始论文/仓库验证；不复制其清单或接受其自我定位为客观结论。 |
| R20 | [NIST PMI 测试](https://www.nist.gov/ctl/smart-connected-systems-division/smart-connected-manufacturing-systems-group/mbe-pmi-validation)、[样例及结果](https://www.nist.gov/ctl/smart-connected-systems-division/smart-connected-manufacturing-systems-group/mbe-pmi-0)（D） | 原生模型与 STEP/JT/3D PDF 的几何和 PMI 符合性验证 | 交付一致性已有长期研究；优先选已有标准试件，别把格式互转检测本身当新课题。 |
| R21 | [NIST STEP-NC](https://www.nist.gov/publications/step-compliant-nc-research-search-intelligent-cadcappcamcnc-integration)、[NIST 产品数据 UUID 报告](https://nvlpubs.nist.gov/nistpubs/ams/NIST.AMS.300-12.pdf)（D/P） | CAD/CAPP/CAM/CNC 集成、跨阶段持久标识以及制造语义 | 不造无必要的通用产品数据交换标准；参考已有身份与可追溯原则。 |

补查入口：CADFS/CADFit、CADIQ、SPADA、CADGenBench、商业 CAD 官方 AI 工具与 PDM/PLM/数字线程研究；本轮未找到足够明确的对应原始资料来给出具体能力结论，不据此认为不存在。后续应查 IEEE/ACM、ASME、Computer-Aided Design、Engineering with Computers 等索引，近邻工作按方法关键词及引用链双向查找。

## 4. 工枢可能的研究问题（候选，不是创新结论）

把目标限定为一个**可以由两个以上合法途径满足的确定性机械工程操作**。比较同一初始文档、相同任务、质量约束和预算下：
- 单一路线基线（格式编辑、原生接口或脚本等至少两条能完成任务的路线）；
- 现有通用/工程混合实现（最接近者实际运行或源码核查后选取）；
- 工枢的基于任务语义、能力和状态的选择与安全交接策略。

只比较满足相同工程要求的路线，必要时明确标记“不等价”“不可用”，不能把执行失败或缺失语义当作成功。核心观察量包括：通过硬性验收的任务比例、未声明变更数、原生文档重新打开/重算后的状态、恢复成功率、耗时与资源。不同路径的模型、工具和等待开销分别记账；保留失败样本。若已有工作覆盖同样机制和评估，应改为复现、扩展该工作或放弃候选，不以换文件格式或增加 MCP 工具包装作为创新。

最先检验的情形：
1. **DXF 同文档更新**：在独立合成零件工程图上，结构化文件修改与原生编辑器接口能够对同一意图产生等价对象；检验实体、图层、块、尺寸、单位及关联关系；增加旧版本/未保存状态冲突。QCAD CE 是否提供足够合规且自动化的操作需要实测，不能默认 Pro 功能可用。
2. **FCStd / STEP 双表示**：优先选保留原生设计意图的简单参数化几何或装配修改，比较原生 API、脚本、独立几何方式能保留哪些语义；不能把仅生成 STEP 的结果当作原生参数编辑成功。
3. **下游分析与图纸**：让原型处理已限定的普通机械样件；采用现有工具为验证基准，检验关键尺寸、几何、图纸和求解结果一致性，再决定是否扩展。

已经有邻域先导观察：在合成 KiCad 文件上，两种顺序操作的旧状态保存可能覆盖另一方修改；版本检查与重新加载可作正、负对照。该先导不证明真实并发安全、CAD 通用性或性能，也不是机械领域创新证明。需要独立锁/所有权或事务保证，避免只靠散列值检查造成竞争窗口。

## 5. 持续查重工作规则

1. 新功能先登记一条能力：工程意图、涉及文件对象、路线、输入输出契约及验收指标。
2. 检索至少两条线：相关学术论文（标题/摘要/正文/引用）和开源/商业实现（文档/源码/API/许可证）。记录检索词和日期。
3. 给近邻项目标记：完全覆盖、部分覆盖、待验证、不适用；说明具体差距，不能只凭宣传词判断。
4. 已成熟能力优先采用可兼容的实现；不兼容许可项目可以作为公开学术参考，不拷贝代码或数据。检查实际版本、依赖和数据使用授权。
5. 本项目自有测试材料默认使用独立合成件或明确许可的公开样例，不使用雇主、客户、私有项目资料；闭源软件仅使用符合授权的正式接口或 SDK。
6. 每次发布实验附可重跑的输入、版本/提交、操作记录、正负对照和指标。无法运行的路径清楚写明未验证；不把小规模样例提升为全局结论。

**下一步**：优先深入 R13–R18 的源代码/论文附录，先找完全覆盖的策略。对 F01/F02/F03 选定一项能独立复验的机械设计任务，完成固定与动态路线的最小实验设计后再实现。

### 2026-12-24 追加查重

[DXF 同契约最小对照实验及 R13/R14 深查](dxf-matched-contract-pilot.zh-CN.md)：EngiWorld 的开放/规定路线对照改变了交付件数量，不能独立归因于路线；MechCraft 已有保存成果的局部修改、保留字段及单独的会话终止验收。对照必须固定共同工程交付契约，先验证 DXF 文件库与 QCAD CE 的固定路线，后续再加入旧文档状态与混合切换。实际机械 CAD 实验尚未运行。

### 2026-12-24 第一次实际机械实验（已完成）

[DXF 同契约实测报告与复现代码](../../experiments/dxf-matched-contract/README.md)：三次独立合成件运行，A 结构化 DXF 与 H FreeCAD 原生单圆导出后回填均通过；B FreeCAD 整图导入三次失败，不能判定可用。七类错误控制全部拒绝，顺序旧状态覆盖风险检出、拒绝及重放通过；同一目标已变更则拒绝。完整原生应用重新打开、QCAD CE、实际并发未验证，未证明通用性/性能/创新性。下一轮补真正原生固定路线与独立回读，再研究关联标注和多方法选择。

### 2026-12-26 STEP 装配实例/BOM 同契约验证（已完成）

[研究报告、代码与产物](../../experiments/step-assembly-matched-contract/README.md)：AP214 同一初始合成装配，直接文件编辑与 CadQuery 装配 API 均完成同一局部修改；FreeCAD 独立进程几何读回（共同 OCCT 家族）和独立有界实体检查，两次 9/9 预期断言。几何完全保留的扁平化、共享定义分裂、B/C 实例互换仍不合格；错误世界坐标移动也被拒绝。参照 [Conway #353](https://github.com/bldrs-ai/conway/pull/353) 与 [CAx-IF GVP 4.6 §7](https://www.mbx-if.org/home/wp-content/uploads/2024/05/rec_prac_gvp_v46.pdf#page=33)，实例身份和验证属性已有先例；不宣称本轮首创。下一步：将这些适用前提、语义承诺、实测验收结果形成最小能力接口与选择机制；不把限定试件结果扩展为任意 STEP/参数模型能力。

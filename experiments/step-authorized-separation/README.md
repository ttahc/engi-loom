# STEP 共享子装配单实例变更：明确授权的分离路线

2026-12-26 · 第五轮局部研究 · 两次实际运行各 15/15

## 问题与固定契约

[上一轮能力契约](../capability-route-contract/README.md) 的共享 STEP 试件证明，唯一的 B 局部放置点会同时作用于 ROOT/S1/B 与 ROOT/S2/B。保持共享定义的操作不得只改一个根路径，原有拒绝门必须继续生效。

本轮只在同一个已交付的合成 AP214 原件（[shared.step](../capability-route-contract/evidence/shared.step)，SHA-256 `d7bb3b88a602a6fd655b3d2b5f0baec2da4c8442d6ba7e67572d163c8c5ce7f0`）上研究另一项独立操作：**明确授权分离 ROOT/S1 的子装配定义，并仅改变 S1/B 局部 X 10→13；ROOT/S2 不动，三个叶仍引用同一零件定义。** 这只是合成任务的显式授权，不是生产项目中任意克隆许可。

| 语义 | 源实例定义等价类 | 明确授权后的定义等价类 |
| --- | --- | --- |
| 根 | {ROOT} | {ROOT} |
| 子装配 | {ROOT/S1, ROOT/S2} | {ROOT/S1}、{ROOT/S2} |
| 叶部件 / BOM | {ROOT/A, ROOT/S1/B, ROOT/S2/B}，同一定义 qty=3 | 原样 |
| 用户可寻址根路径 | A、S1/B、S2/B | 原样 |

定义实体号只在同一文件内用于等价关系，不作跨版本持久身份。几何期望：A 质心 (5,2,1)，S1/B 从 (38,25,1) 移至 (38,28,1)，S2/B 保持 (82,35,1)，三个体积均 80 mm³。

## 原生 API 的实际反证

- CadQuery 2.7.0/OCP 7.8.1.1 真实 `Assembly.load` 就失败：`ValueError: Unique name is required. S is already in the assembly`。未发生编辑/导出；不据此泛化为 CadQuery 不支持所有共享装配，也不把它列作已证实可安全接管本文件的路线。
- FreeCAD 1.0.0/OCCT 7.8.1 无 GUI `Import.insert` 真实加载成功，但将原 S1/S2 导入为两个独立的 App::Part（S/S001），各内有 Part::Feature（A001/A002），原始作者 occurrence 路径未保留。为诊断才利用本固定试件的父位置 (40,10,0) 找到目标内部对象，设置其局部 Placement.Base= (13,0,0)，再实际 `Import.export`。
- FreeCAD 导出的三个有效实体，经独立进程再读回，**无序中心、包围盒和体积完全符合解析几何目标**，但路径成为 ROOT/S/A001、ROOT/S001/A002；子装配共享已被拆开，保留共享的合同与显式允许范围内拆分的合同均失败。其输出仍共享叶定义但作者路径变了，不说成叶复制。旧共同门中 geometry 字段依赖路径，因此另行报告独立无序几何通过，不把失去身份的文件认作合格。当前配置和固定试件的负证据，不是所有 FreeCAD 导入选项都不能保留身份的证明。

## 最小显式分离试验

`run_separation.py` 仅允许上述输入完整 SHA、before/after、目标路径、几何影响集合及完整指定分区的合同。先在有界文本实体图核对前置状态，直接从该同一源构造输出副本：分离目标子装配 Product/Definition/ShapeRepresentation、复制 B 的放置记录（X=13），保持原叶 ProductDefinition 与 ShapeRepresentation；仅重定向目标根 occurrence 的定义和表示关系。本次实际修改原 2 条实体记录并新增 14 条记录，未改其他原记录。独立图读取器重新验证所有引用、表示锚点、根及路径、全部定义等价类；FreeCAD 独立进程验证每个固体的体积、有效性、质心和包围盒；额外验证每个未授权节点的世界放置、叶 BOM 同一定义 qty=3。

| 控制 | 结果 |
| --- | --- |
| 保留共享旧合同请求单路径编辑 | 被原 scope guard 拒绝，无输出 |
| 明确只授权分离 ROOT/S1 子定义 | PASS；目标动、兄弟不动、叶定义共享 |
| 同一分离产物但没有分离授权 | 几何正确，原共享语义合同 FAIL |
| 未给明确授权/错误分区许可/原件摘要过时 | 拒绝，无输出 |
| 固定旧路线修改共享 B | 两根同时移动，FAIL |
| 分离并修改错误根实例 | 分区表相同但位置绑定错误，FAIL |
| 再复制目标叶定义（保留同一几何表示） | 物理几何、路径、放置全部通过，但叶 BOM 分成 qty=2+qty=1，FAIL |
| 原件 SHA | 不变 |

合格副本两次 SHA-256 相同 `c834f32a96efd1ee445eebe0fa2e7a0ffa67347d8337359dd0b82d7a02015c24`。固定源与固定语义修改得到字节一致结果，不宣称一般导出可重现相同字节。两次最终均 15/15，完整 JSON 记录原生错误、原生导入对象及几何诊断、前后分区和逐项 BOM/验收。第一最终轮分离正样、FreeCAD API 负样、叶定义复制负样、改错根负样保留实际 STEP；旧共享 B 负样与前轮 [shared-both.step](../capability-route-contract/evidence/shared-both.step) 原字节相同（仅合同不同），故不重复保存。此次未运行新 GitHub CI。

## 复现

安装先前 [固定 CAD 依赖](../step-assembly-matched-contract/requirements-step.txt)，需要与前轮一致的 /usr/bin/python3 可导入 FreeCAD Part/Import。在此目录运行：

```sh
python -m pip install -r ../step-assembly-matched-contract/requirements-step.txt
python -B run_separation.py \
  --source ../capability-route-contract/evidence/shared.step \
  --out new-run \
  --step-tools ../step-assembly-matched-contract \
  --capability-tools ../capability-route-contract
```

固定源 SHA 和前轮验证器/能力模块 Git blob，未知源直接拒绝；输出目录必为新目录。保留实际结果，不调用付费模型。

## 边界

这是有界合成 AP214 结构中手工授权的分离可行性，不是通用 STEP 深度克隆或参数历史/PMI/材料/外部引用保留证明。真实模型可能有任意其他依赖、标签、特征或业务规则，必须逐项验证。没有授权就不得改变定义等价类；在未知原生 API 导入语义时，不应用几何指纹代替作者路径。未作完整 EXPRESS/schema 验证、真实跨内核/并发/生产发布验证，不宣称创新首创。成熟 [OCCT XDE/STEP 支持](https://occt3d.com/dev/doc/overview/html/occt_user_guides__step.html) 提供装配翻译功能；本轮只证明何种可验收合同可以把“安全保持共享”和“授权修改共享关系”清楚分开。仅合成公开试件，无私有 CATIA 工具箱、用户 Work/Codex 或收费 API。

# 最小能力契约与影响范围驱动的路线选择 v0.1

2026-12-26 · 独立研究原型 · 两次实际运行各 15/15 预期断言通过

## 本轮确定的新问题

此前 AP214 直接编辑保护了目标 CARTESIAN_POINT（单一引用）及 placement（规定的两个引用）。但是 **一条局部放置记录独占其自身实体，不等于根装配中只有一个受影响实例**。如果一个子装配定义有多个根 occurrence，那么该定义下的同一个 B 放置会同时作用于每个 occurrence。

本轮用实际 CadQuery 2.7.0/OCP 7.8.1.1 导出长方体和装配，发现重复添加同一子装配对象时其导出实际形成两个定义 S1/S2。为避免误认共享，明确用这个真实导出构造一个受控共享定义试件：保留两根 occurrence 和各自变换，让两者引用同一 S 定义，删除重复 S 定义与相关关系，重新检查全部引用及表示锚点归属。**这一步是合成试件工程，而非商用原生 CAD 编辑、通用 STEP 合并器，亦非 CadQuery 自行生成共享定义的证据。**

根装配含 A、S1/B、S2/B，三叶共享同一个 10×4×2 mm 形状定义，S1 旋转 +90° 平移 (40,10,0)，S2 旋转 −90° 平移 (80,50,0)。两者共享 S 中的 B，B 局部 X=10。

| 实际 FreeCAD 回读质心 (mm) | A | S1/B | S2/B |
| --- | --- | --- | --- |
| 变更前 | (5,2,1) | (38,25,1) | (82,35,1) |
| 单实例契约要求 S1/B 的 X=13 | 不动 | (38,28,1) | **(82,35,1)** |
| 固定旧路线实际改唯一 B 坐标 | (5,2,1) | (38,28,1) | **(82,32,1)** |

旧 point/placement 引用计数 1/2 均满足，确实生成了有效 STEP、保持 240 mm³ 总体积、叶/层级和定义共享，但是违反单实例范围，几何检查和指定实例放置检查失败。必须先从根沿 occurrence 图展开目标 placement 对所有叶路径的影响；仅当计算出的影响集合和明确授权集合完全相等时，执行该有限操作。新选择器在单实例请求时拒绝，未生成输出；两路径均明确授权时才允许，并通过实际 FreeCAD 回读、独立文本图及所有 occurrence 定义等价关系核验。

同一次运行中，两路径授权的正确产物与旧路线违反单路径契约的产物 **字节完全相同**（第一最终轮 SHA-256 `39fd66aad5c02566bfc7cff4f78698c6d460a6f23eb5cdcb001dcda1714a520e`）。因此同一个文件究竟满足合同，不能脱离授权范围单独判断。

## 可执行能力契约（此处限定范围）

请求包含 schema、显式 operation/before/after、目标路径或作者实体、输入 SHA-256、逐项必须保留语义、精确允许影响路径集合。能力记录包含对应的操作和前置条件、实际验证的语义覆盖。先筛选匹配能力与实际源文件，只有随后经过输出独立验收才返回 `ACCEPTED_STAGED_ARTIFACT`；不是生产发布许可。未知格式/操作/语义、旧输入摘要、影响集合不符均拒绝，不放宽范围、不静默回退，也不把失真文件认证为正解。

| 能力/需求 | 实际结果 |
| --- | --- |
| DXF AC1015 目标圆半径 3→4；保持单位、图层、标题框、属性、版本、WCS 法向、块原点等 | 直接 ezdxf 路线通过 |
| 额外明确要求原生圆几何计算 | FreeCAD 原生 circle → 读回半径 → 回填原 DXF，完整共同门通过 |
| 固定采用 FreeCAD 整图无 GUI 路线 | 两次实际 Import.readDXF 失败；保留真实错误回执，不是“整个 FreeCAD 不支持 DXF” |
| STEP AP214 B 局部 X 10→13，唯一根路径 | 直接路线通过 |
| STEP 共享 S，仅允许 S1/B | 影响集合为 S1/B、S2/B，执行前拒绝，无输出 |
| STEP 共享 S，明确允许两路径 | 直接修改一行，完整共同门通过 |
| DXF/STEP 要求未验证参数历史，或未知操作参数 | 拒绝，不生成输出 |
| DXF/STEP 输入 revision 过时 | 拒绝，不生成输出 |
| 源文件 SHA-256 | 全部不变 |

两次最终运行各 15/15；真实工具版本 Python 3.12.16、CadQuery 2.7.0、OCP 7.8.1.1、ezdxf 1.4.5、FreeCAD 1.0.0/OCCT 7.8.1。CadQuery 和 FreeCAD 同属 OCCT 家族，不宣称双内核独立。第一轮合成共享 STEP 原件、共享后产物、两个独立结果 JSON 完整保留；错误固定路线产物与共享后产物同 hash，故仅保留一份 STEP，结果 JSON 分别记录两套契约及两种不同验收结果。两个最终 JSON 中含所有生成 STEP/DXF 文件实际 SHA-256 及原生 receipt。完整 DXF 样件可用如下命令重新生成；此前独立 DXF 实验的实际文件与历史结果仍在原目录。本轮未运行新的 GitHub CI。

## 复现

从本目录运行（研究分支已有此前独立实验）：

```sh
python -m pip install -r ../step-assembly-matched-contract/requirements-step.txt
python -m pip install ezdxf==1.4.5
python -B run_capability.py --out new-run \
  --step-tools ../step-assembly-matched-contract \
  --dxf-tools ../dxf-matched-contract \
  --dxf-gate ../dxf-gate-extension
```

还要求 /usr/bin/python3 能载入 FreeCAD 1.0 的 Part，参见 [原 STEP 实验](../step-assembly-matched-contract/README.md) 和 [DXF 组合验收](../dxf-gate-extension/README.md)。脚本核对这两次既有验收代码及原生后端、几何读回脚本的固定 Git blob，禁止用未证实的版本替代；输出目录必须不存在。每次运行都有新的导出时间戳，哈希不必跨轮相同。同一轮前后源 hash 不变、被拒绝请求无输出。

## 边界与下一阶段

本实验补足的是本例已发现的共享定域问题，不是通用转换器或首创的选择算法。既有 [CadQuery 装配](https://cadquery.readthedocs.io/en/stable/assy.html)、[OCCT STEP Translator](https://occt3d.com/dev/doc/overview/html/occt_user_guides__step.html)、[CAx-IF assembly validation properties](https://www.mbx-if.org/home/wp-content/uploads/2024/05/rec_prac_gvp_v46.pdf#page=33) 已有装配与验证能力。本轮证明将可证的能力声明、实际源对象图、操作范围和共同输出验收结合可以阻止一例真实失真。格式范围限合成 ASCII DXF 与有限单文件 OCCT AP214。能力声明只适用上述两个固定数值操作，非用户任意输入。未验证 CAD 参数历史、PMI、工艺信息、外部引用、跨 CAD 内核、任意 STEP schema、原生 API 在共享子装配中是否隔离/克隆、真实并发和发布原子性。现有原 STEP API 路线仅证实唯一 S/B，**本轮不声称共享实例能由 API 自动隔离**。单实例拆分/克隆可能改变定义语义，须另外有明确授权、真实读取和验收，不默认做。后续可验证可接受的分离实例方案与其他工程格式；先据现有失败边界进行研究，不新增插件大平台。

仅合成公开工程夹具；未访问或发布私有 CATIA 工具箱，未调用用户 Work/Codex 或付费 API。

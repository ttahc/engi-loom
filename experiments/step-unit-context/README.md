# STEP 表示上下文的类型与毫米单位：复用原生加载诊断

2026-12-26 · 固定合成 AP214 合同 · 本地原 FreeCAD 完整门与 OCP 模式均 13/13（含期待的负控制）

## 三个实际文件

固定源 shared.step、已经通过明确授权分离的 split.step 与上一轮的产品 ID 门。仅在 split.step 的实际目标子装配表示记录替换最后一个引用：

```text
#437 = SHAPE_REPRESENTATION('',(#11,#438),#394);
```

- 原件 #394：3D 几何上下文，分配 #395 毫米长度单位。
- [合法正控制](evidence/valid-alternate-context.step)：只换成 #27；同为有效 3D 几何上下文，分配 #28 毫米。允许真实等价上下文复用，不把实体序号误当合同值。
- [错误负控制](evidence/invalid-length-unit-as-context.step)：只换成 #395；实体存在但它本身是 LENGTH_UNIT，不是几何表示上下文。

三份源文件保持全部原作者路径与产品 ID、共享分区、放置和几何。错误文件没有悬空引用，而且旧全局谓词“所有 LENGTH_UNIT 都是 mm”也真，不足以证明表示引用了正确类型的上下文。

## 实测：旧完整门确实误接受

原来的 FreeCAD 1.0.0/OCCT 7.8.1 环境直接重跑旧 `run_separation.accept` 完整门，并执行最新 PRODUCT.id 验收。全部文件实际 Part.read 成功；三个有效固体仍是各 80 mm³，总 240 mm³，质心和包围盒与固定解析结果一致。**不是把文本探针误当端到端证据**。

| 文件 | 旧完整 FreeCAD 门 | 最新 PRODUCT.id 门 | 实际几何 | 新上下文门 | 新总判定 |
| --- | --- | --- | --- | --- | --- |
| 原 split | PASS | PASS | ✓ | PASS | PASS |
| 合法 #394→#27 | PASS | PASS | ✓ | PASS | PASS |
| 非法 #394→#395 | PASS | PASS | ✓ | FAIL | FAIL |
| 既有 leaf-copy 负样 | FAIL | FAIL | ✓ | PASS | FAIL（分区） |
| 既有 PRODUCT.id 负样 | PASS | FAIL | ✓ | PASS | FAIL（身份） |

这仍只是固定研究原型的实测，不声称生产系统存在该缺陷。

## 优先复用成熟 OCCT 诊断

实际 OCP 7.8.1.1 的 `STEPControl_Reader.ReadFile` 对错误样仍返回 `IFSelect_RetDone`，几何也正确；但调用其继承的现成 [XSControl_Reader.PrintCheckLoad（OCCT V7_8_1 源码）](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/XSControl/XSControl_Reader.hxx) 确实给出以下加载失败诊断：

```text
Check:1 -- Entity (n0:id) 420:#437   Type:SHAPE_REPRESENTATION
Parameter n0.3 (context_of_items) : Entity has illegal type
```

合法控制和原件的 fails-only 输出为空。读取完成状态与几何翻译成功均不能代替检查加载诊断。新门保留 native all/fails-only 原始文本，不重复造完整 schema 验证器。只对本固定 native 版本确认的表示上下文非法类型错误作 FAIL；其它 warning 保留，不笼统变成失败；未分类的 failure 证据标为未证实，交给后续领域判断，不宣称一定有害或无害。本次没有额外造无害 warning 对照，故不泛化所有诊断分类。

## 新增的透明上下文门

在最新原始路径/定义/PRODUCT.id 门之外，展开所有活动表示，按实际引用走：

```text
作者根路径 → PRODUCT_DEFINITION → SHAPE_DEFINITION_REPRESENTATION
→ SHAPE_REPRESENTATION / ADVANCED_BREP_SHAPE_REPRESENTATION.context_of_items
→ 3D GEOMETRIC_REPRESENTATION_CONTEXT → GLOBAL_UNIT_ASSIGNED_CONTEXT
→ 唯一 SI mm LENGTH_UNIT
```

对固定样例额外核对 plane-radian、solid-steradian 的已知单位组合。未知表示/复杂实体语法或单位组合标 INCOMPLETE，不默认换算；非3D或不具备正确上下文类型明确 FAIL。只检查本例所有活动3D表示，不把全文件随处出现的单位实体当作绑定证据，也不要求上下文实体号跨文件相等。另两个明确标为 **纯结构控制** 的分配列表（两个mm长度单位/缺失长度单位）均被唯一性门拒绝，不声称对其已做 native 几何验证。

保留并重跑既有 leaf-copy 与 PRODUCT.id 两个负控制，确认上下文正确仍不能抵消之前已发现的身份及共享错误。三份原件、旧正样和两份旧负样输入 SHA 均不变。两种实际模式各13/13：[本机原 FreeCAD 完整门](evidence/freecad-results.json)、[本机 OCP 模式](evidence/ocp-results.json)。后者实际旧结构判据与 OCP 几何、加载诊断，不冒充原完整 FreeCAD 门。

## 复现与 CI

Python3.12.16、已固定 CadQuery2.7.0/OCP7.8.1.1.post1，复用先前经过实际标准 runner 的官方 wheels。当前目录：

```sh
python -m pip install --only-binary=:all: -r ../../requirements-research.txt -r ../step-assembly-matched-contract/requirements-step.txt
python -B probe_units.py \
  --shared ../capability-route-contract/evidence/shared.step \
  --split ../step-authorized-separation/evidence/split.step \
  --leaf-copy ../step-authorized-separation/evidence/leaf-copy.step \
  --prior-id-negative ../leaf-product-identity/evidence/both-change.step \
  --step-tools ../step-assembly-matched-contract \
  --capability-tools ../capability-route-contract \
  --separation-tools ../step-authorized-separation \
  --product-tools ../leaf-product-identity \
  --out new-run --geometry ocp
```

有原 FreeCAD1.0.0 环境可改 `--geometry freecad` 重跑旧完整门。输入 SHA 与前轮验收器 Git blob 固定；生成副本，不写原件。GitHub CI 只该独立分支 push，标准 Ubuntu24.04、contents:read、5分钟上限、固定 Actions 版本，重生成实际两个字段控制并比对原字节，不安装 FreeCAD。**独立 GitHub CI 已实际成功**：[run #52022387826](https://github.com/ttahc/engi-loom/actions/runs/52022387826)（[job #160849510234](https://github.com/ttahc/engi-loom/actions/runs/52022387826/job/160849510234)，workflow commit `ffd83cdd853cf743a2bcd2d55649be702eac5001`）。标准 runner Ubuntu24.04、contents:read、pip check 无 broken requirements，全部实际步骤 completed/success。OCP 模式 13/13；合法与非法两个 STEP 副本均与已归档原字节 cmp 一致，完整新生 OCP JSON 与本地归档 cmp 一致（blob `eb77df7e8fe8506e0cc21777f93e46a2ae192b2b`）；日志再次给出非法 #437 的确切 context_of_items 非法类型诊断。CI 未重执行 FreeCAD 原完整门。

限定固定 ASCII AP214 与合成 3D mm 试件；不是完整 EXPRESS/schema 解析器、通用上下文/单位换算器、无害诊断鉴定工具、其他格式或生产验证。同一 OCCT 家族，不宣称跨内核独立。无私有 CATIA 或 Work/Codex/收费 API。

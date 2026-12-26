# 叶 PRODUCT.id 保持：同共享分区也可能换掉产品身份

2026-12-26 · 固定合成 AP214 验收门补强 · 本地原 FreeCAD 完整门与 OCP 复验均 13/13

## 实际反例，而非生产缺陷

在此前[明确授权的单实例子装配分离](../step-authorized-separation/README.md)和[XDE 引用同一性反例](../xde-reference-identity/README.md)基础上，使用原始 shared.step 作为合同源、已经通过授权分离的 split.step 作为正样。合同仍只明确授权分离 ROOT/S1 子装配定义及 ROOT/S1/B 的 X 10→13；ROOT/S2/B 不动，叶部件 A/B/B 的原始定义共享数量应为 3。

对 split.step 只修改一条 `#37 = PRODUCT('A','A','',(#38));`：
- both-change：第一字段 id 和第二字段 name 一起改为 `A-ALT`
- id-only：id 改为 `A-ALT`，name 保留 `A`
- name-only：id 保留 `A`，name 改为 `A-display`

作者实例路径、全部局部和世界放置、分区及叶数量不变。原 FreeCAD 1.0.0/OCCT 7.8.1 环境实际重跑旧 `run_separation.accept` 完整门（非仅源码推断），保留完整 [旧与新门结果](evidence/freecad-results.json)。**both-change 实际被旧门通过**；其路径、几何、实例放置、叶定义分组和数量全部符合原检查，但三个叶的原始 PRODUCT.id 均由 A 变 A-ALT。id-only/name-only 旧门则因旧解析器要求 id==name 而返回 INCOMPLETE（unsupported product name），绝不声称这两项也被旧门误接收。这只是固定研究原型缺口，不代表实际生产问题。

## 最小新增门

从每个已明确作者叶根路径，沿原始 PRODUCT_DEFINITION → PRODUCT_DEFINITION_FORMATION → PRODUCT 读取第一个 id 与第二个 name 字段。对每个 path 比较源与目标的 **leaf_product_id_preserved**；同时保存原分区、叶 BOM、全部几何和放置判据，不把标签相等、实体序号、显示名或几何相等当作跨文件产品 ID。不同路径引用同一个定义时，修改显示名的影响也必须明确覆盖全部相关路径。

旧文本图要求 PRODUCT.id==name；新局部门独立保存原始两个字段，仅在内存副本把第二字段规范为第一字段以复用原关系/变换解析器，再沿已核验的 definition/formation/product 引用读出实际字段；原文件、生成物和实际 CAD 输入均不被该规范化改写。仅固定 ASCII、简单 PRODUCT 字段和原作者路径可用；未知结构、非作者键或不同的 assembly/root name 等情况返回 INCOMPLETE，不扩大成通用解析器。

| 实际控制 | 原 FreeCAD 完整门 | 新 ID 门 | 新完整门（原默认授权） |
| --- | --- | --- | --- |
| 原 split 正样 | PASS | PASS | PASS |
| id/name 同改 A-ALT | PASS（误放行） | FAIL | FAIL |
| 仅 id 改 A-ALT | INCOMPLETE | FAIL | FAIL |
| 仅 name 改 A-display | INCOMPLETE | PASS | FAIL（未明确允许改显示名） |
| name-only + 三个受影响叶路径的显式显示名授权 | 不适用 | PASS | PASS |
| name-only + 仅授权目标 B 路径 | 不适用 | PASS | FAIL（作用域不完整） |
| 整体实体序号 +1000（产品id不变） | PASS | PASS | PASS |
| 之前额外复制叶定义负样（2+1） | FAIL | 不能替代分区门 | FAIL |

name-only 表示显示字段变更在这种固定合同下可以成为独立授权操作，不等于生产系统应默认允许重命名。这里仅合成测试授权。三个变更样的真实 FreeCAD 几何读取均符合解析中心 A (5,2,1)、S1/B (38,28,1)、S2/B (82,35,1)、每体 80 mm³ 和各自包围盒；所有 prior/source 原件 SHA 不变。OCP 几何模式亦真实复读相同变更，旧门仅重做原 Graph 及已有结构条件，**不把这个结构对照叫原完整 FreeCAD 门**；[本地 OCP 实跑记录](evidence/ocp-results.json)。

## 复现与独立 CI

在当前目录运行（此前研究脚本和原件 Git blob/SHA 已固定）：

```sh
python -m pip install --only-binary=:all: -r ../../requirements-research.txt -r ../step-assembly-matched-contract/requirements-step.txt
python -B probe_product_id.py \
  --shared ../capability-route-contract/evidence/shared.step \
  --split ../step-authorized-separation/evidence/split.step \
  --leaf-copy ../step-authorized-separation/evidence/leaf-copy.step \
  --step-tools ../step-assembly-matched-contract \
  --capability-tools ../capability-route-contract \
  --separation-tools ../step-authorized-separation \
  --out new-run --geometry ocp
```

原 FreeCAD1.0.0 环境可改 `--geometry freecad` 真实重跑旧完整门。两种模式独立报告，输出目录必须不存在。独立分支 GitHub Actions 只该分支 push 触发，标准免费 Ubuntu24.04、contents:read、5分钟上限、既有固定 Actions 版本；复用已实测的官方 CAD wheels，实际重生成三份字段控制和实体重编号正样、比较已发表原字节，重新核验 OCP 几何，不安装 FreeCAD 或运行用户 Work/Codex。**独立 GitHub CI 已实际成功**：[run #51987028955](https://github.com/ttahc/engi-loom/actions/runs/51987028955)（[job #160736346606](https://github.com/ttahc/engi-loom/actions/runs/51987028955/job/160736346606)，workflow commit `955d2e17a811d86fa7436bd692cd045a8bb7a76b`）。所有实际步骤 success，13/13，四个控制 STEP 的 cmp 原字节一致，完整新生成 OCP 结果 JSON 与已提交本地文件 cmp 一致（blob `d8e90e9019fa56ff1ecfe4889f02506832a08936`），pip check 无 broken requirements。此结果只对应新分支 OCP 模式，不把它当 FreeCAD 原完整门的独立 CI 重跑。

本轮 PRODUCT.id 指固定源 AP214 原始字段，仅在明确保存该字段的局部合同中视作必须保留的身份；**不宣称每个现实 CAD 系统的 PRODUCT.id 都是全局、唯一、永久的采购零件号**，材料、外部文档、业务标识映射、STEP 通用 schema、PMI、并发与生产均未验证。FreeCAD 与 OCP 同一 OCCT 家族，非独立内核。无私有 CATIA 或付费任务。

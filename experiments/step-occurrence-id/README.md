# STEP occurrence usage ID：可选合同及引号内引用边界

固定合成 AP214 样例，非生产缺陷报告。使用先前固定的 shared.step、授权分离 split.step、合法复用上下文样。所有原输入 SHA、原验收器 blob 固定。仅改变合法上下文样的一个字段：

```
#431 = NEXT_ASSEMBLY_USAGE_OCCURRENCE('8','S2','',#5,#384,$);
#431 = NEXT_ASSEMBLY_USAGE_OCCURRENCE('8-export-renumbered','S2','',#5,#384,$);
```

使用字节反替换核对只有该字段变化。旧原生 FreeCAD 1.0.0/OCCT7.8.1 完整门、PRODUCT.id、新上下文门实际均 PASS；OCP7.8.1.1 ReadFile 完成且无失败诊断，3个有效 80mm³ 固体、质心与边界符合固定解析预期。因此这不是几何、语法或已有合同的错误；仅当下游明确要求原 occurrence usage ID 不变时构成条件性验收盲点。

新增可选的原根作者路径→实际 NAUO 关系→第一字段 ID 核对。源中 ROOT/S1/B 与 ROOT/S2/B 引用同一 usage 记录 ID '5'，显式分离只允许 ROOT/S1/B 由 '5' 改 'split-local-B'。新字段变动 ROOT/S2 由 '8' 改 '8-export-renumbered'，仅在合同要求保留时拒绝；未启用此合同则保持原判定 PASS，明确授权该旧/新值映射则通过，错误映射拒绝。不是通用硬拒绝、跨文件/格式的持久身份、也不是推定导出器分配 ID 必须恒定。未匹配作者路径或未知语法 INCOMPLETE。保留既有 leaf-copy、PRODUCT.id、错误上下文负控制。

## 独立的真实解析边界

严格实体号/引用 +1000，**保留**三处字符串 'Context #1'，原生 FreeCAD 与 OCP 几何均 PASS，OCP 无失败诊断。但旧 Graph 把引号内 #1 误计作引用，旧完整/结构门 INCOMPLETE，旧上下文组合入口 ValueError: unresolved reference。此前全局替换也改变了展示字符串 'Context #1001'：该兼容对照 PASS，不能称只改实体号。两者均实际运行；字节反替换证明差别仅三个文本标签。

小型独立内存适配器仅遮蔽固定 'Context #n' 标签中的 #，调用既有 Graph 后恢复原记录字段；不改候选/原文件，不将调整文本用于 CAD。重新运行原 PRODUCT.id 与上下文门及可选 usage 门：严格实体号 +1000 PASS（原旧门仍 INCOMPLETE）。未知引号中 # 格式、哨兵冲突均不猜测，限定合成 ASCII 语法。没有重写旧解析器，也不宣称完整 Part21/EXPRESS。

## 复现

本机原 FreeCAD 模式 16/16、实际 OCP 模式 16/16（含预期负样）。归档 [FreeCAD](evidence/freecad-results.json) / [OCP](evidence/ocp-results.json) 原始 native diagnostics 与几何、旧/新状态、输入哈希及合同。OCP 模式仅旧结构 comparator 加实际独立调用 OCP 几何与诊断，不冒充原完整 FreeCAD 门。同 OCCT 家族，不宣称不同内核。Python3.12.16、CadQuery2.7.0/OCP7.8.1.1.post1。

在仓库根使用：
```sh
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
cd experiments/step-occurrence-id
python -B probe_occurrence.py --shared ../capability-route-contract/evidence/shared.step --split ../step-authorized-separation/evidence/split.step --leaf-copy ../step-authorized-separation/evidence/leaf-copy.step --product-negative ../leaf-product-identity/evidence/both-change.step --valid-context ../step-unit-context/evidence/valid-alternate-context.step --invalid-context ../step-unit-context/evidence/invalid-length-unit-as-context.step --step-tools ../step-assembly-matched-contract --capability-tools ../capability-route-contract --separation-tools ../step-authorized-separation --product-tools ../leaf-product-identity --unit-tools ../step-unit-context --geometry ocp --out new-run
```
对应原 FreeCAD 环境可用 `--geometry freecad`。仅该独立分支 push 的标准公开 Ubuntu CI 重新生成三个文件、比对原字节与 OCP 完整 JSON；是否通过以实际 run/log 为准。不安装 FreeCAD，不改变主分支、已有实验、私有 CATIA 或付费 Work/Codex。

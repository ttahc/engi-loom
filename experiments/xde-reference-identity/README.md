# STEP 原始产品定义与 OCCT XDE 引用身份：只读对照

2026-12-26 · 固定合成 AP214 文件 · 本地实测 27/27 预期断言

## 为什么再次核对

[此前研究](../step-authorized-separation/README.md) 记录 CadQuery 2.7.0 读取共享 STEP 时因 S 重名失败；[其 v2.7.0 _importDoc 实现](https://github.com/CadQuery/cadquery/blob/v2.7.0/cadquery/occ_impl/importers/assembly.py#L214-L247) 在读取 component label/name 与 referred label 后，对子装配使用 referred definition name 创建并加入子装配（而非采用 occurrence name）。因此应用层重名并不证明底层 XDE 已丢失 occurrence。

直接用 [OCCT 7.8 XCAFDoc_ShapeTool](https://dev.opencascade.org/doc/occt-7.8.0/refman/html/class_x_c_a_f_doc___shape_tool.html) 与 STEPCAFControl_Reader；采用 CadQuery 2.7.0 importStep 的 reader 配置（Color/Name/Layer/SHUO mode true，read.stepcaf.subshapes.name=1），不运行 CadQuery _importDoc，不替换原 STEP 文件，沿实际 component label 的 author name 展开路径，用 GetReferredShape_s 和 TDF_Label.IsEqual 比较同一个 XDE document 内的定义引用身份。记录 label entry 作辅助诊断（不是跨文件持久 ID），记录所有本地及世界 3×4 矩阵；父×子 TopLoc_Location 组成。与此前固定文本图独立比较原始 PRODUCT_DEFINITION 等价类，另核对固定解析世界坐标。

## 决定性实测

| 原始试件 | 原始 AP214 子装配分区 | XDE 子装配分区 | 原始叶部件 BOM | XDE 引用叶部件 BOM |
| --- | --- | --- | --- | --- |
| [shared](../capability-route-contract/evidence/shared.step) | S1/S2 同一定义 S | 同一 label S | 1 定义，qty3 | 1 label，qty3 |
| [split](../step-authorized-separation/evidence/split.step) | S1=S-local，S2=S，两个定义 | 两个 label | 1 定义，qty3 | 1 label，qty3 |
| [leaf-copy](../step-authorized-separation/evidence/leaf-copy.step)，额外复制叶定义负样 | 合法子装配拆分与 split 一致 | 与 split 一致 | **两定义，qty2+qty1** | **合并为 1 label，qty3** |

三份文件的 ROOT/A、ROOT/S1/B、ROOT/S2/B 和中间节点 ROOT/S1、ROOT/S2 的作者路径均被真实 XDE 保留，所有局部与世界矩阵匹配原始图；解析世界坐标亦吻合：S1/B 原点 (40,20,0)→(40,23,0)，S2/B 保持 (80,40,0)，ROOT、A 与两根子装配不变。

- **shared**：S1/S2 两个 occurrence label 分别 `0:1:1:1:2` / `0:1:1:1:3`，却通过 GetReferredShape_s 指向相同定义 label `0:1:1:3`（S），且两个 B 的组件局部 label 相同 `0:1:1:3:1`、展开路径及世界变换不同；三叶均引用 A 的 label `0:1:1:2`。这是 CadQuery 应改用实例身份的实际底层证据，不是修复它的代码或原生安全写入证明。
- **split**：S1/S2 各自指向 `0:1:1:3`（S-local）与 `0:1:1:4`（S），两个 B 的组件 label 不同，三叶仍指相同 A。
- **leaf-copy**：源文件 ROOT/S1/B 明确指向另外的 PRODUCT_DEFINITION #446（A-copy），而 ROOT/A 与 ROOT/S2/B 指 #35（A），两定义共享同一形状表示 #40。XDE 读取后，三叶都指向同一个 A definition label，与正样 split 相同，GetShapes 列出的顶层定义也没有 A-copy。这个有限负样证明 **原始产品定义等价类并不总能从 XDE label 等价类恢复**。两种叶定义复用同一形状表示的情况，当前读取行为合并了身份；不把此现象泛化为每个 XDE 版本、每种 STEP 模型都会合并。

如果仅按 XDE 叶引用分区并验收世界矩阵，leaf-copy 会像 split 一样通过；原始 PRODUCT_DEFINITION 分区门明确拒绝。必要分工：XDE 适宜验证已读取的装配路径、引用关系和变换，但不能单独作为该研究合同的原始产品/采购 BOM 保留证明。保留文本关系证据或其它能证明原始 PRODUCT_DEFINITION identity 的透明读法，不以几何相等或 XDE 相等推定业务同一性。若原始关系未知，必须返回未证实，不能假定通过。

27 项是观察断言，包括负样应暴露的 XDE 盲点；不是三份产物都通过完整工程合同。[results.json](results.json) 按真实节点列出原始实体、XDE label/名称、全本地/世界矩阵、分区、label.IsEqual 检查、顶层标签、源 SHA。没有修改输入。

## 复现

```sh
python -m pip install --only-binary=:all: cadquery-ocp==7.8.1.1.post1
python -B probe_xde.py \
  --shared ../capability-route-contract/evidence/shared.step \
  --split ../step-authorized-separation/evidence/split.step \
  --leaf-copy ../step-authorized-separation/evidence/leaf-copy.step \
  --graph ../step-assembly-matched-contract/step_graph.py \
  --out actual.json
```

Python 3.12.16、固定 OCP distribution 7.8.1.1.post1（运行时 OCP 7.8.1.1），输入 SHA 与原始有界解析器 Git blob 均固定。独立公开 GitHub CI 只此研究分支 push 触发，标准 Ubuntu 24.04、contents:read、5分钟上限、已固定 Actions 版本、无需 Secrets 或部署；采用先前已有的免费 runner/官方 OCP wheel，不启用付费 Work/Codex。**独立 GitHub Actions 实跑成功**：[run #51979245987](https://github.com/ttahc/engi-loom/actions/runs/51979245987)（[job #160711656039](https://github.com/ttahc/engi-loom/actions/runs/51979245987/job/160711656039)，workflow commit `47097596824f03a17e6611b930bdf05cde900ff4`）。实际标准 runner Ubuntu24.04.5(image 20261129.29.1)、Python3.12.16、cadquery-ocp==7.8.1.1.post1 安装成功且 pip check 无 broken requirements；所有步骤 completed/success，真正执行 XDE 27/27，通过日志重现负样 raw_gate=false/xde_gate=true。提取 CI 日志中新生成的 2032 行 JSON（去每行日志时间戳），与已提交本地 results.json 的对应全部行逐字核对一致；本地文件 blob `c42e301e32b4bff5197adec34a9c9b4bd06444b8`。顶层 OCP 固定但不声称所有传递依赖或 runner 镜像永久冻结。OCCT/XDE 与此前 FreeCAD/CadQuery 同属内核家族，不宣称独立内核、通用 AP214 解析、安全 CAD 写入、参数历史/PMI/外链证明，也不重跑无关旧实验。仅公开合成试件。

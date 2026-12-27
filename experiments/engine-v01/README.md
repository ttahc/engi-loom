# 工枢统一能力入口 v0.1（研究原型）

面向两个明确、公开、可复验的工程交付场景，将此前已实测的有限路线收敛到**同一入口**。不再要求使用者了解每个试验脚本内部结构；能力目录、合同、执行、验收及证据分开。旧程序及样件不改，核对固定源码 blob 与输入 SHA-256。仅两份合成输入，不宣称任意 DXF/STEP、商业软件或生产模型支持。

| 场景 | 选择的路线 | 固定工程要求 |
|---|---|---|
| 60×40 mm 安装板，指定孔直径6→8 mm | ezdxf 结构化文件编辑 | 四孔/轮廓、单位、图层、标题块/属性、版本、WCS 法向与块原点 |
| 三叶共享 10×4×2 mm 零件的 AP214 装配，S1/B 局部X=10→13 mm | 已授权的有限子装配定义分离/文件修改 | ROOT/S1 单独分离；S2不动；3叶仍共享，放置/数量/产品身份/3D单位上下文/原生诊断 |

此版本每项只有一条可执行登记路线，采用硬前提筛选，不做性能排名，不声称新颖选择算法。既有 FreeCAD DXF 混合能力、两路径共享 STEP 变更等成果保留在前轮实验，未接入本入口；没有可验证路线立即拒绝，显式不将 FreeCAD 整图失败路线作为回退。此前 STEP 引号内引用适配也尚未接入此执行入口；无法解析的外部候选为 INCOMPLETE。

## 入口与合同

```sh
# 从仓库根
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
cd experiments/engine-v01
python -B engine.py catalog
python -B engine.py execute --request evidence/dxf-request.json --source evidence/base.dxf --artifact output.dxf
python -B engine.py verify --request evidence/dxf-request.json --source evidence/base.dxf --artifact output.dxf
python -B engine.py execute --request evidence/step-request.json --source ../capability-route-contract/evidence/shared.step --artifact output.step
python -B engine.py verify --request evidence/step-request.json --source ../capability-route-contract/evidence/shared.step --artifact output.step
```

实际接口返回 capability_status (supported/unsupported/incomplete) 与最终 outcome (ACCEPTED/REJECTED/INCOMPLETE)，退出码0/2/3。supported 表示匹配已证实的有限能力，不等于交付已验收。要求包含固定格式/操作/作者目标、输入 SHA、明确影响路径/定义变化和必须保持语义。不能删减 baseline 合同；其它未证实语义、操作、来源、指定路线不支持。STEP occurrence usage ID 是可选要求，本例运行明确允许原路径ROOT/S1/B ID '5'→'split-local-B'，别的 ID 不得改变；不要求时不增加硬拒绝。授权由任务请求方确定，不声称软件自动评优、用户身份认证或生产发布。

执行写入独立临时副本，调用原有验收函数；仅 PASS 且输入/暂存字节仍匹配才在本地文件系统以排他硬链接形成新成果，不覆盖现有目标；独立 verify 入口重新读实物并出具同一合同结果。未知失败与缺证据返回 INCOMPLETE。不做真实并发/源文件 CAS、跨机器事务、自动发布；输入可被外部进程同时修改的情况未验证。原 CLI 完整 FreeCAD mode 可用 `--geometry freecad`；默认 OCP mode 是旧结构条件 + 实际 OCP 几何 + native load diagnostics，非原完整 FreeCAD 门。CAD 同属 OCCT 家族；DXF 读取/写入共享 ezdxf、额外 tag/解析检查独立；不宣称两个独立内核。

## 实际交付复现

```sh
python -B test_engine.py --out new-run --geometry ocp
# 在已授权相同 FreeCAD1.0.0 本地云环境亦可 --geometry freecad
```

17个CLI请求加能力目录，16个预期断言（不是17种任务）。两种真实执行成果及独立重新验收、实际错误孔径与叶定义复制拒绝；未知要求、无明示分离/usage范围、未验证路线、旧revision、弱约束、缺候选和未证实输入均拒绝或 INCOMPLETE，不生成目标；既有目标不覆盖，源文件不变。STEP输出与此前已授权正样固定SHA一致，DXF正常序列化含可变元数据，比较合同及实际当轮SHA，不要求不同运行字节恒定。保存了公开源与一份实际DXF成果（STEP成果与已存档的 `../step-authorized-separation/evidence/split.step` 相同，无需复制），两份真实请求与执行回执，以及本机两模式全部案例摘要。标准公开 GitHub runner 重新运行真实入口，验证旧STEP确切字节和本次 DXF 归档样件复验；是否通过以实际 job/log 为准。没有安装 FreeCAD 于 CI。

质量用合同谓词与负对照是否拒绝呈现，不虚构评分、产能和创新性。耗时为实际 monotonic wall、加载/执行/验收分段及父进程 CPU；子原生进程 CPU 未计入，最终两组本机复查共享云环境并行，非受控性能基准。CLI wall 包含启动；文件大小与SHA按实物记录。零付费 API 调用、未启动 Work/Codex，标准公开 runner；没有可靠云资源结算数据，成本估算留 null，不声称全部基础设施成本为零。

范围：公开合成机械交付、固定版本和源字节；不含私有 CATIA、用户机器、Qoder、生产部署、任意格式或通用选择器。

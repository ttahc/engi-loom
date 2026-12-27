# 工枢 v0.2：同一 DXF 交付的两条实际路线

固定 v0.1 合成安装板同一源字节、目标、授权、最终旧DXF强验收门：60×40mm板，(10,10,0)孔直径6→8mm，其他孔、轮廓、图层及标题块属性、AC1015、mm、WCS法向与块原点保持。直接/STEP依旧调用固定 v0.1。混合复用原 native_backend、apply_native 和 v0.1 check，不重写解析器。

- ezdxf-direct：结构化文件修改。
- freecad-circle-backfill：实际固定 FreeCAD1.0.0完整构建/OCCT7.8.1预检，Part.makeCircle→单圆DXF→读回中心、半径、单位→只回填原文档目标。最终同一强验收，非全DXF导入/导出；原整图失真路线不登记。
- auto：基线选择直接路线（不需额外原生依赖）；明确要求 native_circle_computation 或显式指定混合时实际 preflight。固定原生环境未证实或不可用：INCOMPLETE、NO_AVAILABLE_NATIVE_ROUTE、无产物、无静默降级。指定 direct 却要求 native，及未知语义/路线、范围不符均拒绝。

## 使用
在仓库根：
```sh
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
cd experiments/engine-v02
python -B engine.py catalog
python -B engine.py native-preflight
python -B engine.py execute --request evidence/direct-request.json --source ../engine-v01/evidence/base.dxf --artifact direct.dxf
python -B engine.py execute --request evidence/hybrid-request.json --source ../engine-v01/evidence/base.dxf --artifact hybrid.dxf > hybrid-receipt.json
python -B engine.py verify --request evidence/hybrid-request.json --source ../engine-v01/evidence/base.dxf --artifact hybrid.dxf --evidence hybrid-receipt.json
```
请求 route 可改 auto；若需原生计算，在 required 增 native_circle_computation。混合记录实际原生圆（半径4、中心10/10/0、长度8πmm）、载荷原字节/Base64/SHA256、回执、源与候选 hash。verify 检查绑定、载荷内容及完整工程成果；缺回执 INCOMPLETE、错配 REJECTED。回执未签名，能检出普通错配/篡改，非可信第三方证明，不防恶意完整伪造。原生暂存和用户目标名隔离，实际同名控制通过。最终排他创建，不改源/已有目标；非源CAS/分布式事务。

## 实测
执行 python -B test_routes.py --out new-run --expect-native available --runs 3 。本机固定构建、同一云机新进程顺序 D,H / H,D / D,H（本任务无并发、其他云负载不控制）；各3轮通过。实际24个CLI请求、18/18适用断言，另1项“native不可用”不适用而未计入。两条路线独立验收；同目标法向倾斜负样均被同一最终验收门拒绝（隔离合成混合负控重绑未签名回执，只为隔离成果合同失真；不是生产授权）。另有缺证据/错载荷摘要/成果绑定不符、明确native却指定direct、全DXF、未知语义、错误范围、旧摘要、输出存在、原生保留文件同名控制。STEP原有委托回归通过，未新增STEP路线。

| 路线 | 3轮 CLI wall秒 | 中位wall秒 | 3轮父+子CPU秒 | 中位CPU秒 | 共用验收 |
|---|---|---:|---|---:|---|
| 直接 | 0.568 / 0.779 / 0.698 | 0.698 | 1.366 / 1.505 / 1.446 | 1.446 | 3/3 |
| 混合 | 1.058 / 1.010 / 1.007 | 1.010 | 1.850 / 1.828 / 1.835 | 1.835 | 3/3 |

本机真实摘要、两个典型产物/请求/回执在 evidence。其余轮次保留实际hash/耗时摘要，不存所有输出副本。两个成果均16107B，DXF序列化元数据可变，不要求跨轮字节相同。CLI wall包括启动、依赖、预检、执行和验收；分段和父/子CPU秒见摘要，非计费。只观察单夹具3轮，不推广为普适速度/优势。用户投入：同一 execute 操作与合同结构；混合 extra 固定FreeCAD依赖、保留一份回执，verify多一个 evidence 参数，未测人时、维护成本或实际账单。付费API调用0，费用估算 null，非声称基础设施零成本。

公开标准Ubuntu CI不安装FreeCAD：实际 preflight 区分环境不可用、direct/auto-baseline 实际重跑、explicit/auto-native 无产物且不退化；独立回读本地真实混合产物/载荷及相同负对照，不冒充 CI 重执行原生生成。CI 也验证归档直接成果和已有 STEP 委托，结果以实际job/log为准。固定合成测试，不声称通用CAD、所有DXF语义或生产支持。仅Dot云和免费公开runner；不接触用户设备、私有CATIA、Qoder、Work/Codex、收费API，不改变历史分支。

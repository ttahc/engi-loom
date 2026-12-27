# Tanmatsu 三件精选引用交付：不转换失败的原始case

这是上一轮真实 [两件派生工程包](https://github.com/ttahc/engi-loom/tree/ffbbe76ffd9c7d4549617f00d8de29bc906af020/experiments/public-tanmatsu-subset) 的一次有界后续。目标是判断是否能以合法独立参考组合交接三件作者部件，而不是盲目重试同一内核 STEP 导出。严格区分 **reference_status=PASS** 与 **complete_three_single_step=INCOMPLETE**。用户若要求一个完整三件STEP文件，本阶段明确不满足。

## 官方原始 STEP 本身的读取对照

实际下载作者同一 [release-6/case.step](https://github.com/Nicolai-Electronics/tanmatsu-mechanical/releases/download/release-6/case.step)，SHA256 5efdf8292146aa8eaea10ac5a91289a21d3ba5f1f5cd8ddd4adb2a8e042a534f。原头部 FreeCAD/OCCT8.0、AP214，PRODUCT case；**原样读取，无本次转换或修改**。在现有两种读取调用实际结果：

| 证据 | 原作者 FCStd缓存BRep | 官方 case.step（平移至作者世界位置） |
| --- | ---: | ---: |
| OCP7.8.1.1 自适应体积 eps=1e-8，mm³ | 40659.548296938 | 40633.107134687 |
| OCP实际有效性 | true | false |
| 差值，mm³ | — | −26.441162251 |
| FreeCAD1.0.0/OCCT7.8.1 直接 Part.read（默认体积） | 前轮40659.610212 | 40633.096155821；invalid |

原官方STEP在实际 OCP Load 阶段完成，失败诊断为空且1个实体，不能据此判定有效。与上一轮自家STEP往返的异常相符，但不推断作者数据在所有版本都异常，也不把问题归咎于某一版本或已定位内核根因。此环境中官方STEP不能替代有效原作者缓存。版本只记录实际证据，入口不因版本号独立拒绝；实际功能不可用时不确认。未再导出case。

## 引用交接方案（**非自包含**）

[实际通过的引用清单](evidence/manifest.json) 不是合并STEP，也不是采购BOM。要求外部可获取下列确切文件及既有通过的派生包；不能获取或hash不符时INCOMPLETE。无原始文件重分发，读取原文件及ZIP缓存成员原字节，不打开FCStd执行宏/外部代码。

- [作者 FCStd 固定提交](https://github.com/Nicolai-Electronics/tanmatsu-mechanical/blob/09a81249c02787f4dc9183d4df942b4111e8dded/tanmatsu.FCStd)，SHA与上轮一致；解析 Body001 标签、作者放置 (0,0,-13.6) 和原成员 Body001.Shape.brp 的SHA。该缓存形状是**已处于作者世界坐标**，不二次施加 Placement，引用变换为(0,0,0)。原作者case几何保持、不重写。
- spacer 原官方release-6独立STEP（局部坐标，施加作者(0,0,0)）；与原作者缓存的实际几何指标吻合。
- speaker_adapter 前轮真正已验收工程包（固定提交和ZIP SHA、部件member SHA），研究局部变更件坐标，加作者 (29.6,-40.2,-5.8)；将其源与既有双件装配名/库存、实际截面DXF绑定且全部21项再验收。前轮图、库存仅两件范围，未臆造三件作者图/BOM；本清单另列精选3引用各1。

实际读取3个实体并应用清单变换后，在内存构造3个有效实体组成的 compound，核对各件世界坐标形状/有效性/体积/面积/包围盒/质心/面类型及作者frame。无整体输出序列化、无装配约束/碰撞/完整整机/BOM/电子设备或真实可制造判断。参考清单PASS仅表示此有限引用交接合同通过。真实负控重复施加原作者case平移 -13.6mm 导致实际位置失真，及用实际官方无效STEP替代缓存，均被拒绝；不是虚构坏模型。

原作者版权及许可（CERN-OHL-P-2.0）：Nicolai Electronics 2024–2025、Ytec Engineering 2024–2025、Jelle Haandrikman 2025。来源和变更日期（2026-12-27）及内容见清单；[原完整许可证](LICENSE-CERN-OHL-P-2.0)保留。派生清单/含作者工程数据证据仍遵循CERN-OHL-P，不混为 EngiLoom Apache 代码。无制造许可判断或保障。

## 复现

仓库根：
```sh
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
cd experiments/tanmatsu-reference-set
sh ../public-tanmatsu-subset/fetch_inputs.sh inputs
curl -fL --retry 2 --max-time 120 -o inputs/case.step https://github.com/Nicolai-Electronics/tanmatsu-mechanical/releases/download/release-6/case.step
python -B reference.py execute --inputs inputs --package ../public-tanmatsu-subset/evidence/package.zip --manifest new-reference.json
python -B reference.py verify --inputs inputs --package ../public-tanmatsu-subset/evidence/package.zip --manifest new-reference.json
python -B test_reference.py --inputs inputs --package ../public-tanmatsu-subset/evidence/package.zip --out validation --archive-manifest evidence/manifest.json
```
原生只读诊断可用 /usr/bin/python3 -B probe_release_freecad.py --case inputs/case.step（已有可用 native 环境，无导出）。本机实际执行43.003s、独立回读36.142s，各13/13参考合同门；4个CLI操作9/9集成断言。双变换和官方STEP替换负控均真实FAIL；非单一STEP成功。 [实际执行](evidence/execute.json)、[独立验证](evidence/verify.json)、[实际测试摘要](evidence/summary.json)、[官方STEP原生只读证据](evidence/official-freecad-read.json)。标准公开runner仅安装固定复现OCP轮子，从官方来源重新获取SHA、实际重新读取、verify归档manifest、负样；不运行FreeCAD（其本机证据另立）。不使用用户电脑/私有CATIA、Qoder、Work/Codex或收费API。记录真实墙钟/CPU，非性能基准、非实际云费估算（null）。

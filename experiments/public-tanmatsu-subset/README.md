# 工枢：公开真实 Tanmatsu 机械件局部变更与派生交付

从固定玩具样件转向真实项目，限定研究变更，不是上游任务、制造批准或整机可用性证明。筛选：

- [Tanmatsu mechanical](https://github.com/Nicolai-Electronics/tanmatsu-mechanical/tree/09a81249c02787f4dc9183d4df942b4111e8dded)，真实手持终端、作者原生 FCStd 集成 Case/Spacer/Speaker adapter，官方 [release-6](https://github.com/Nicolai-Electronics/tanmatsu-mechanical/releases/tag/release-6) 独立STEP。源文档明示CERN-OHL-P v2及3位权利人；[固定原许可证](https://github.com/Nicolai-Electronics/tanmatsu-mechanical/blob/09a81249c02787f4dc9183d4df942b4111e8dded/LICENSE) 3.1–3.4允许使用、改动和传递，须保留 notices、日期/变更说明及许可证。选此例。
- [RoboOrchardHardware](https://github.com/HorizonRobotics/RoboOrchardHardware/tree/92d4f134d3ae59d610ab044ff30d344188735e75)（CERN-OHL-P），公开 calibration board / camera mount 可以组合；未找到作者明确的装配位置或配套BOM/图纸，本轮不选。

只读取3份固定上游字节：FCStd原文档（提交09a81249...，SHA-256 0adaae78...，26MB）及对应 release-6 speaker_adapter.step、spacer.step（SHA aabf1f20... / a6577c1a...），不执行上游脚本或载入文档内Python。仅从ZIP的 Document.xml 提取明确 Body label/Placement 和缓存BRep；实际原生缓存BRep有效，作者Body002 speaker_adapter 实际世界放置(29.6,-40.2,-5.8)，Body spacer (0,0,0)，Body001 case (0,0,-13.6)，无上级 Group 引用。两份实际 release STEP 局部几何平移后与对应缓存BRep的有效性/体积/面积/质心/包围盒/面类型通过固定验收阈值。

## 真实任务设计合同

作者 speaker_adapter 有唯一局部 z=0.6mm 凹槽平面，实际面积214.482426mm²。假设研究目标是该凹槽底部增厚到0.8mm（不是作者的需求或真实声学、电子/扬声器适配、承载改进结论）。只在原底面轮廓内向+Z加0.2mm材料，不改源文件、不改作者外包络/其它部件/作者放置。解析预期加料42.896485mm³。实际基线1825.3958mm³，改后1868.2923mm³；独立STEP回读核对体积差、唯一新底面面积/位置、实体有效性、包围盒不变，差集对照及原料保持。新增料平移到作者位置，与源 case/spacer 缓存BRep 交叠体积均0。没有检验电子件、扬声器、载荷、声学或全装配碰撞。固定阈值见 contract.json（1e-5mm、1e-3mm³、2e-3mm²）。

### 三件路线未通过：保留实际失败，不放宽阈值

原意为 case+spacer+speaker_adapter。真实 CadQuery/OCP STEP三件导出回读 case，默认体积40659.610→40633.157mm³；自适应OCCT积分eps=1e-8仍约40659.548→40633.098mm³，差26.45mm³且回读实体无效。双向 BOP cut 却均返回0，不能据此放行。独立原生 FreeCAD1.0.0/OCCT7.8.1 单件缓存BRep→STEP→Part.read 实际同样无效，体积40659.610→40633.096mm³；不是宣称已定位底层根因或全部内核/版本行为。**三件交付 INCOMPLETE**，不发布异常三件作为通过成果，不放宽容差；case仅作为保持原样的原作者位置/新增料交叠参照，两个作者部件组合单独收窄并明示验收合同。

### 可实际交付的两件精选派生包

- speaker_adapter.step：实际修改件，XDE写明作者原 product label；
- assembly.step：只含实际 spacer 与 speaker_adapter 两个部件，保留作者放置，实际回读名/路径/数量/位置及几何；
- inventory.csv：**派生精选模型库存**，两件各1，源Body、作者位置、引用部件实际SHA及修订；不叫原作者整机采购BOM；
- section.dxf：从实际3D零件求 y=0 XZ截面生成精确线段及实际 DXF aligned dimension 0.8mm，回读验证截面和尺寸锚点/单位；**派生检验截面**，非作者原图或工程制图完整规范；
- LICENSE/NOTICE：CERN-OHL-P-2.0、原版权、修改日期/内容及来源。

同一 CLI execute 暂存、逐项验收、仅通过才形成新目录；verify 重新从真实文件回读并核对合同、标题/位置、零件与库存哈希、DXF派生对应关系。未知/不完整返回INCOMPLETE；已证实合同失真 FAIL；不覆盖源。原件不重分发、不替代原作者设计。原作者数据、派生设计及含其工程内容的证据遵循 CERN-OHL-P-2.0（含原始许可及修改通知），并未混为项目Apache-2.0；本试验自行编写的代码沿用 EngiLoom 项目许可。

## 复现（官方源、无上游代码执行）

从仓库根：
```sh
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
cd experiments/public-tanmatsu-subset
sh fetch_inputs.sh inputs
python -B engine.py execute --inputs inputs --out delivery
python -B engine.py verify --inputs inputs --out delivery
python -B test_case.py --inputs inputs --out validation --diagnose-three
sha256sum -c evidence/package.sha256
unzip -q evidence/package.zip -d archived
python -B engine.py verify --inputs inputs --out archived
```
原生FreeCAD诊断可在已有可用环境运行 /usr/bin/python3 -B probe_case_freecad.py --source inputs/upstream.FCStd（不加载原FCStd）；没有此环境则仅保留已实测证据。依赖版本在本机/CI记录，**不以具体版本号单独拒绝**；真实功能操作/读回失败为INCOMPLETE。CI固定已证实构建只为独立复现，其他版本不承诺兼容。三件诊断预期仅对应固定复现环境；若实际新版有改变，需要重新验收，不能沿用历史结论。

[实际两件派生交付压缩包](evidence/package.zip) 内含全部检查后文件、版权通知及原许可证；[本地执行](evidence/execute.json)、[本地独立回读](evidence/verify.json)、[全部实际正负样](evidence/summary.json)、[三件路线失败](evidence/three-incomplete.json)、[独立FreeCAD case失败](evidence/native-case.json)。真实负控：源原值0.6的实际截面配新版3D，BOM数量错配，实际STEP作者位置偏移+1mm（局部件仍正确），范围未授权；不得误接收。记录真实 wall/CPU，未调用付费API，真实成本不可知，估算null。不宣称普适性能或完整装配支持。标准公开Ubuntu CI实际获取固定官方源、验证所有SHA、重建派生件并读回实物、验证已归档交付和正负样；未安装FreeCAD，结果以实际日志为准。不使用用户电脑/私有CATIA/Qoder/Work/Codex、收费API；仅独立研究分支。

# DXF 派生检验截面的显示尺寸：实值、覆盖文字、存储文字

此为上一轮已公开的真实 Tanmatsu 两件派生交付中发现的**条件性验收盲点**，不是声称原工程包实际存在错误。原包 SHA-256 d781062ba513b54a08fff283b924d307d71da723c090a284df586cdf7f0eb2d8，完整历史 verifier 固定 blob 8336606bd622d4bf7d4a6bd525cc8a5f2ed249f4，不修改；原件及输入官方源不动。

原派生检验截面来自实际修改件的 y=0 截面，要求底厚0.8mm。原始 DIMENSION 的实际测量0.8、显式 dxf.text 为 <>，关联块 *D1 的 MTEXT 存储值为 0,8。原完整验收验证锚点/实际测量/线段，却没有检查显式值和关联块存储内容。

依据一手 [Autodesk DXF Common Dimension Group Codes](https://help.autodesk.com/cloudhelp/2023/ENU/AutoCAD-DXF/files/GUID-EDD54EAC-A339-4EBA-AEA6-EC8066505E2B.htm) 与 [ezdxf Get Content From DXF Entities](https://ezdxf.readthedocs.io/en/stable/tasks/get_entity_content.html#dimension-entity)，组1是显式尺寸文字，组2关联尺寸图形块；get_measurement 是锚点计算数值，不一定是实际显示文字。读取关联块内的 TEXT/MTEXT 可独立核对存储内容。此处不运行 AutoCAD/BricsCAD 或声称通用图纸渲染。

## 真实最小负控
在原派生包实际副本中仅修改 section.dxf；软件重新保存可能改变元数据，不宣称只改一个原字节。其余5个成员字节不变。
- explicit-wrong：dxf.text 由 <> 改为 '0.6'，调用 render 更新关联图形块；实际锚点/读数及线段不变，存储 MTEXT 为0.6。
- stored-wrong：只改当前关联块 MTEXT 为'0.6'，dxf.text仍<>，实际0.8。
两个实际完整副本**旧完整工程CLI均PASS，21项全部通过**（第一轮先实际执行历史CLI，而非源码判断）。因此只有加入明确“显示的底厚也必须等于0.8mm”的合同才构成真实反例。原正样没有改变、显示0,8本身正确。

新增独立 additive gate 在旧完整 CLI 验收之外，针对本固定1个INSPECTION线性/对齐 DIMENSION 检查实际关联组2块中唯一 TEXT/MTEXT 的原始文本；组1允许默认<>/空，或数值明确等于0.8。存储/显式数值均接受此例的纯十进制字面值0.8/0.80/0,8/0,80数值等价。错误纯数值明确FAIL，缺文字/关联块、多个文字、未知格式INCOMPLETE，明确抑制显示FAIL。未知格式例如带单位、表达式、堆叠、公差、可见性/比例/样式渲染等不作通用理解；原未验证语义不冒充PASS，不臆测其它绘图软件如何重画。所有旧工程验收仍有效，既有错误截面/库存/实际装配位置的负控不得因正确显示文本而接受。

## 复现
在仓库根：
```sh
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
cd experiments/tanmatsu-display-gate
sh ../public-tanmatsu-subset/fetch_inputs.sh inputs
python -B test_display.py --inputs inputs --package ../public-tanmatsu-subset/evidence/package.zip --out new-run
python -B dimension_gate.py verify --inputs inputs --package-dir new-run/original
```
真实旧CLI通过新的 additive verify 入口逐件执行，保留 old_status 和 display_gate 及组合PASS/FAIL/INCOMPLETE，退出码0/2/3。标准公开Ubuntu runner获取固定上游字节，验证源ZIP SHA，生成和实际重读正/负副本；是否通过以实际日志为准。不以具体版本单独拒绝，版本证据源自历史CLI。未安装FreeCAD或调用收费 API。原归档与源无更改。仅公开研究、非生产图纸认证。

本目录里 evidence 的两份负样DXF**仅为故障注入，严禁作为生产或合格交付**。原作者版权：Copyright 2024-2025 Nicolai Electronics；Copyright 2024-2025 Ytec Engineering；Copyright 2025 Jelle Haandrikman。来源 https://github.com/Nicolai-Electronics/tanmatsu-mechanical/tree/09a81249c02787f4dc9183d4df942b4111e8dded 及 [先前派生包](https://github.com/ttahc/engi-loom/tree/ffbbe76ffd9c7d4549617f00d8de29bc906af020/experiments/public-tanmatsu-subset)。2026-12-27 EngiLoom研究有意改显式尺寸文字/关联块存储文字作为错误对照，未改3D或原工程包；派生测试件和含其工程数据的证据遵循原 [CERN-OHL-P-2.0](LICENSE-CERN-OHL-P-2.0)，原版权/原许可/变更通知保留，不搅混项目Apache代码，非制造许可判断。

## 最终本机实测
[完整10包旧/新门摘要](evidence/summary.json)：11/11断言。原件PASS；显式和存储错误各由旧PASS变为新FAIL；0.80、0,80等价正控均PASS；0.8 mm（超出本次限定纯数字语法）及缺存储文字均INCOMPLETE；旧截面/库存/装配位置仍FAIL。三个完整实际回执及两个实际故障DXF见 evidence。原始ZIP/原提取成员/官方源哈希保持不变。CI另回读归档负样，检查旧PASS且新FAIL。

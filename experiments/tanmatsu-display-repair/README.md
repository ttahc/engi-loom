# Tanmatsu：从尺寸显示诊断到实际修复交付

这不是新增拒绝清单。针对上一轮**实际可复现的两个错误工程包**，执行诊断→最小合法修复→独立完整复验→输出新包；原原件及此前研究不改。固定真实公开 Tanmatsu 两件派生包（原ZIP SHA d781062b...）已有0.8mm正确几何和图纸合同；旧显示试验两个故障仅故意错误0.6显示值，并非已发布原工程包有错误。

## 三条有界处理路线

1. **display_text_only**：在固定旧完整工程验收21项全部通过、真实截面和锚点/measurement都是0.8mm后，依据成熟 ezdxf 读取实际DIMENSION及当前关联块，严格限定到被明确验出的数字错值。用ASCII DXF组记录、类型及唯一handle定位实际组1，仅替换这一字段的原字节值，原换行和所有非目标字节逐字保持。显式错0.6恢复原 <> 默认值、关联块实际错0.6恢复原0,8。没有修改几何、标注锚点、关联块引用、图层、视图、模型、库存CSV、许可或其他正确成员；没有全DXF再保存。原样及修复样独立调用历史完整CLI与新增显示验收，只有两个同时PASS、确切输出SHA绑定、候选源不变，才交付新目录。如果已经正确，ALREADY_VALID且无需复制改写。
2. **restore_reference_section**：必须是独立明确授权整个旧截面恢复；只有旧门错误限于实际截面/尺寸，非图纸5个成员逐字等于已验收固定原ZIP，才恢复原包中已验收0.8截面真实字节。实际旧0.6图配正确0.8模型不能仅改显示；该明确授权路线真实恢复并全验收，其他5成员原字节不变。不适用于任意图纸或含新作者注释的无授权替换。
3. **restore_reference_part**：仅另行授权、候选错误STEP恰为官方原0.6 release-6的精确SHA、实际几何读到0.6底面而没有0.8底面，其余5成员（新.8装配/CSV/图及许可）逐字等于已验收固定ZIP，才能恢复其中真实已验收0.8 STEP；绝不重算未知CAD或用标注掩盖模型错误。实际恢复后与全已验收包6文件逐字一致，并全验收；只换那一个错误成员。不是任意模型修复功能。

未知格式/缺证据不悄悄删文字；返回 PARTIAL_VERIFIED 可见历史完整工程检查、实际尺寸、存储文字（例如0.8 mm，超出上次限定纯数字语法），保持原样，指出未确认显示格式和下一合法路径。不强行把可用的部分认作整体失败，也不冒充完全通过。实际模型错误或旧截面未授权的显示修复请求返回INCOMPLETE，附实际几何证据、剩余问题和匹配参考成员（仅字节匹配，不代表当前整体一致）。只有显式授权的恢复另立入口。没有伪造功能、跨机器事务、通用CAD修复或生产发布承诺.

## 执行入口
从仓库根：
```sh
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
cd experiments/tanmatsu-display-repair
sh ../public-tanmatsu-subset/fetch_inputs.sh inputs
python -B test_repair.py --inputs inputs --package ../public-tanmatsu-subset/evidence/package.zip --out new-run
# 若有同合同候选目录，修复到新的空目标目录：
python -B repair.py --request display-request.json --inputs inputs --candidate candidate --out repaired --reference-package ../public-tanmatsu-subset/evidence/package.zip
```
另两个明确授权合同见 stale-section-request.json、wrong-model-request.json；不可静默退化或省略前提。实际旧验收/新显示门固定源码blob；环境版本只作为复现证据，不用版本号判断可用性。原输入未经修改，最终新目录排他（本研究无并发、非事务）。返回 REPAIRED 或 ALREADY_VALID 码0，PARTIAL_VERIFIED/INCOMPLETE码3并附具体证据，不发布未确认成果。

## 实际结果和证据
两真实负样分别只改2/1个组1目标记录；原图未授权部分所有字节保持；老工程验收、新显示门均PASS。明确授权的旧截面恢复及已知错误部件恢复均按接受原ZIP字节交付，其余5成员逐字不变。未知0.8 mm格式未删除原意，实际几何0.8、历史21项已通过，显示门未覆盖该格式。实际错模型未经授权的显示修复不交付；实际测到0.6面和体积1825.3958mm³，缺0.8面，并给出恢复合法方案。起始固定ZIP、官方输入及所有候选文件保留。

[实际修复包1](evidence/repaired-explicit.zip) 和 [实际修复包2](evidence/repaired-stored.zip) 包含六个真实验收成员及额外独立分发修复通知；两包完整旧+显示独立回读。授权恢复旧截面/错误部件的结果逐成员等于前轮已经通过的 [原派生包](https://github.com/ttahc/engi-loom/blob/ffbbe76ffd9c7d4549617f00d8de29bc906af020/experiments/public-tanmatsu-subset/evidence/package.zip)，无需复制第三份。各入口修复前后实际完整回执、输出SHA和测量耗时见 evidence。所有修复产物均为公开研究件，并非制造许可/图纸标准通用验收。

原作者版权及许可：Copyright 2024-2025 Nicolai Electronics；Copyright 2024-2025 Ytec Engineering；Copyright 2025 Jelle Haandrikman。来源固定 [Tanmatsu](https://github.com/Nicolai-Electronics/tanmatsu-mechanical/tree/09a81249c02787f4dc9183d4df942b4111e8dded) release-6；原CERN-OHL-P-2.0全文保留（本目录和各分发包），修改日期2026-12-27、真实显示修复/明确授权恢复内容见 [REPAIR-NOTICE.txt](REPAIR-NOTICE.txt)。派生文件与含源数据证据维持CERN-OHL-P，非项目Apache代码。仅云端、标准公开免费CI、不使用用户电脑/私有CATIA、Qoder、Work/Codex/收费API，无通用生产修复声明。

本机实测：原始7次入口运行10/10集成断言，独立追加明确授权模型恢复1/1（最终测试入口合并为11项）。显式显示修复前FAIL后PASS、实际诊断14.790s/修复0.356s/复验15.694s；仅图块修复前FAIL后PASS、17.854s/0.532s/14.911s。所有非目标DXF字节和其他5成员保持。旧截面授权恢复31.659s；已知模型授权恢复30.623s，均6成员精确对应已验收参考。未知格式保留PARTIAL_VERIFIED、无自动覆盖。此为单夹具实际墙钟，不是受控性能评价；费用估算null。CI按最终入口11项复验、还独立验收两个实际归档修复包及逐成员哈希，结果以实际日志为准。

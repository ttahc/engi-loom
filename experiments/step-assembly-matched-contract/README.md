# STEP AP214 装配实例与共享定义：同契约路线对照

2026-12-26 · 独立合成试件 · 实验原型（不是通用 STEP 编辑器）

## 1. 已经存在的能力与研究边界

- [CadQuery Assembly](https://cadquery.readthedocs.io/en/stable/assy.html) 支持装配与 STEP 导出；[OCCT STEP Translator](https://occt3d.com/dev/doc/overview/html/occt_user_guides__step.html) 已有装配转换能力。此次使用实际安装的 CadQuery 2.7.0、OCP 7.8.1.1、FreeCAD 1.0.0/OCCT 7.8.1，而不是将新版文档当成旧版测量。
- [Conway PR #353](https://github.com/bldrs-ai/conway/pull/353) 已处理 AP214 几何与装配树的 occurrence identity；[CAx-IF GVP 4.6 §7](https://www.mbx-if.org/home/wp-content/uploads/2024/05/rec_prac_gvp_v46.pdf#page=33) 已有装配验证属性及实例级定位校验。实例绑定及几何验收并非新发明，本次仅为工枢后续路线能力选择准备可复验证据。
- 只用普通长方体 10 × 4 × 2 mm；没有私有工程资料或商用原生文件。没有训练模型、发起用户 Work/Codex 任务或使用付费服务。

## 2. 固定工程契约

同一零件定义，A 放在 ROOT 原点，B 在 ROOT/S 内（S 绕 Z 旋转 +90°，再平移 (40,10,0) mm）。B 在 S 内的 X 从 10 改成 13 mm；A 不动、B 局部旋转不变、S 不变。

| 验收项 | 初始 | 修改后 |
|---|---:|---:|
| A 世界质心 / mm | (5,2,1) | (5,2,1) |
| B 世界质心 / mm | (38,25,1) | (38,28,1) |
| B 世界包围盒 / mm | X36..40 Y20..30 Z0..2 | X36..40 Y23..33 Z0..2 |
| 体积 / mm³ | 160 | 160 |
| 叶部件定义数 / 叶实例数 | 1 / 2 | 1 / 2 |

扩展件同一 S 内再有 C（局部 X=27），B 改为 13 后保留 C；预期 B/C 世界质心分别 (38,28,1)/(38,42,1)，定义数 1、实例 3、总体积 240 mm³。实例键指约定的本例根路径与作者叶名称，不宣称是任意 CAD 全局稳定 ID。

## 3. 实际执行和验收

- 路线 A：从同一 AP214 STEP 原文件直接结构化定位 B 的 NAUO → CDSR → placement → Cartesian point；要求 source anchor 为单位变换、点只被其 placement 引用、placement 只有规定的两个引用。只在输出副本改一个数，整份原文件 SHA-256 不变。禁止固定写入某个瞬时 STEP entity ID。
- 路线 B：CadQuery Assembly.load 原文件，按 S/B 路径操作 B 局部 Location，再以默认装配方式重新导出。不是从参数重新生成替代现有文件。
- 几何：单独启动 FreeCAD 1.0.0 的 Python/Part.read，实际读回每个实体的有效性、体积、质心、世界包围盒；无序匹配。CadQuery 与 FreeCAD 同属 OCCT 系列，**不是两种独立几何内核**。
- 装配：独立于 CAD 内核的有界文本实体读取器，关联 PRODUCT、PRODUCT_DEFINITION、SHAPE_DEFINITION_REPRESENTATION、NAUO、CDSR、表示关系与变换；验证引用与表示所属，沿根路径 parent × child 展开，不把共享定义去重成一个实例。实体编号仅用于单文件内定义同一性；不跨文件比较编号。未能证明名字/关系时保留 INCOMPLETE，而非拼猜一个 ID。
- 精度 1e-6（本例坐标和体积的绝对误差）；数量和关系严格比较。所有数字为从实际产物回读或独立固定契约计算；不读取 CAD GUI 画面。

## 4. 两次最终运行，结果一致（各 9/9 预期断言）

| 产物 | 几何指标 | 层级 | 共享定义 | BOM 数量 | 实例放置绑定 | 总判定 |
|---|---|---|---|---|---|---|
| base（初始控制） | ✓ | ✓ | ✓ | ✓ | ✓ | PASS |
| direct | ✓ | ✓ | ✓ | ✓ | ✓ | PASS |
| api | ✓ | ✓ | ✓ | ✓ | ✓ | PASS |
| flat（扁平化） | ✓ | × | × | ✓ | 未证实 | FAIL |
| split_definition（两份同形定义） | ✓ | ✓ | × | ✓ | ✓ | FAIL |
| wrong_world（错用世界 X+3） | × | ✓ | ✓ | ✓ | × | FAIL |
| extended（B、C 正对照） | ✓ | ✓ | ✓ | ✓ | ✓ | PASS |
| swapped_identity（只互换 B/C 放置） | ✓ | ✓ | ✓ | ✓ | × | FAIL |

实际观察：A 始终 (5,2,1)，正确 B 移到 (38,28,1)；误用世界 X 的 B 为 (41,25,1)。扁平化由 compound 输出，仍有两个 STEP 叶记录，但失去 S 层级、作者叶名和共享定义；保持形状并不保持装配。split 具有两个定义、两份几何，不能视为同一零件的两个实例。最容易误放行的是 swapped_identity：物理几何无序集合、总量和结构相同，而 B 与 C 的放置互换。几何/体积/BOM 数量不足以判断指定实例是否完成操作。

A 的实际运行产物相对 base 只改一条坐标记录（本次为 #387；编号不作为代码依据）；B 重新序列化时间和多个浮点文字表示，但通过共同的限定契约。不据这两次小样本时间选择性能王者。完整参数历史、曲面/拓扑同一性、PMI、材料、外部链接、AP242、真实工程文件、真正并发和跨内核一致性均未验证。

### 验收器调试的失败证据

早期第一次运行 flat 的几何读回成功，文本读取器无法识别默认生成产品名，结构返回 INCOMPLETE；只证明未验证。第二次加宽产品名语法但还未支持跨行逗号空白，预期明确拒绝 flat 的断言失败（8/9）。保留 preflight-failure.json，修复后基于真正读出的扁平层级和独立定义明确拒绝，仍不把缺失的作者名称伪作身份。最终代码再补关联表示中锚点归属检查，连续两次新试件均 9/9；旧 13 项 DXF 快速回归本地再次 13/13。该失败是本项目验收器开发过程，不是 FreeCAD 导入失败，也不是 CAD 软件缺陷。

## 5. 复现

Linux/Python 3.12.16；安装 CadQuery 依赖（测试版本见 requirements-step.txt），另需可由独立系统 Python 导入的 FreeCAD 1.0.0 + Part。脚本默认 Debian 系统路径 /usr/lib/freecad-python3/lib；其它安装路径需配置 PYTHONPATH，必要时指定 compatible FreeCAD Python。

    python -m pip install -r requirements-step.txt
    python -B run_pilot.py new-run --freecad-python /usr/bin/python3

输出目录必须不存在，8 个全新 STEP、results.json（含每个文件 hash、实际几何/结构、版本、运行耗时及断言）。两个最终运行结果归档见 evidence/final1/ 与 evidence/final2-results.json；以实际哈希核验，不要求新导出时间戳相同。旧 DXF smoke 不依赖 CAD，新的可选 CAD 验证不强加给 CI；未运行新的 GitHub CI。文件内的导出时间是执行环境当地时间。

## 6. 下一步

将实验变成能力接口与路线选择的最小输入：能力需要前置条件（格式/schema、可读的作者实例身份、变换语法、是否需要保留参数历史）、承诺的工程验收项，以及实际结果/不足。先用这种限定能力记录决定是否允许直接编辑或交给 CAD；不能把未知覆盖范围标为通过。后续再研究原生文件/互操作、外部引用与合法 API，不把此次组合宣称为创新或通用支持。

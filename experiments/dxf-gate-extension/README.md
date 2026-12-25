# DXF 验收契约补强：坐标语义、格式版本与块基点

2026-12-25 · EngiLoom 独立合成样件研究。保留[原始试验](../dxf-matched-contract/README.md)及其分支协议，**不追溯更改原报告、原 gate 或 Qoder 工作单**。这里检验的是原 gate 的范围，不是任何商用/开源 CAD 软件的质量评价。

## 问题与控制

固定原脚本 blob `fa8bef4844b54b6800818a278266c37fe979e1e0`（[固定版本](https://github.com/ttahc/engi-loom/blob/1296cfcf10aaa5578ea7cd8b9081fa709c954bbc/experiments/dxf-matched-contract/run_pilot.py)）。从已实际保存的三轮 base（Ø6）、direct（Ø8）、hybrid（Ø8）各取一份，共 9 个正对照。每轮另从已通过的 direct 副本构造三个单点变异，共 9 个负对照。

| 单点变异 | 原 gate | 独立 ASCII tag 补充检查 |
| --- | --- | --- |
| 圆的法向量 (0,0,1) → (0,1,0)，保留 raw OCS center/radius | 3/3 误放行 | 3/3 拒绝；目标 WCS 中心从 (10,10,0) 变成 (-10,0,10) mm |
| DXF R2000 (AC1015) → 实际重序列化 R2010 (AC1024) | 3/3 误放行 | 3/3 拒绝；版本不符合固定交付格式 |
| TITLEBOX BLOCK 基点 (0,0,0) → (5,0,0)，保留 INSERT 放置及局部 LINE | 3/3 误放行 | 3/3 拒绝；世界坐标线段从 (0,-10)→(15,-10) 变为 (-5,-10)→(10,-10) mm |

原 gate 在这批 9 个正对照中全通过，在 9 个单点变异中全误放行。新增检查与原 gate 一起使用时，**9/9 正对照通过，9/9 负对照拒绝**。每例都检查具体失败字段而非只看布尔；三轮 12 项断言全通过；原始九份 DXF 的 SHA-256 均未变。结果见 [results.json](results.json)。Python 3.12.16，ezdxf 1.4.5（实际版本以 JSON 为准）。

## 可复现方法

在本目录：
```sh
python -m pip install ezdxf==1.4.5
cp ../dxf-matched-contract/run_pilot.py pinned_run_pilot.py
python run_extension.py --prior /path/to/previous-evidence --out probe
```

previous-evidence 目录应含第一轮证据包的 run1、run2、run3，各含 base.dxf、direct.dxf、hybrid.dxf；亦可从原始实验脚本及对应 FreeCAD 环境分别复现三轮，保持同样契约。原试验运行产生的 DXF 文件由原脚本生成，不能把复制旧结果当成重新运行 FreeCAD。补充检查验证 ASCII tag 及固定试件的解析计算；ezdxf 用于制造变异和原 gate，但新增的组码读取、OCS→WCS（任意轴算法）、块坐标变换不调用 ezdxf 解析或几何函数。

## 研究判断

- 格式语义验收有层级：实体字段一致不保证世界坐标一致；形状正确也不保证目标文件版本或可编辑原生语义符合要求。
- 先使用当前约定的相同验收契约；逐步补足且保留历史数据。新增检查仅覆盖此样件的上述三个条件，不是完整 DXF parser，不证明所有关联标注、块嵌套或任意坐标转换可靠；对具有不同但等效参数化表示的文件也没有建立通用等价判定。
- 旧试验 A/H 样本仍通过新增检查；当前未增加通过验收的整图原生编辑器。Qoder 独立路线的远端分支仍只有任务文件，未证明其已启动或完成。其原始工作单不变。
- 工程设计评优应首先拒绝不满足固定交付契约的候选路线；然后在相同质量/能力的合格路线之间比较成本等指标，而非仅凭几何预览或软件成功退出。

## 依据

- [Autodesk DXF CIRCLE](https://help.autodesk.com/cloudhelp/2018/ENU/AutoCAD-DXF/files/GUID-8663262B-222C-414D-B133-4A8506A27C18.htm) — OCS 中心与 extrusion direction 组码。
- [ezdxf block management](https://ezdxf.readthedocs.io/en/stable/dxfinternals/block_management.html) — BLOCK 基点与 INSERT 的区别。
- [ezdxf v1.4.5 INSERT 实现](https://github.com/mozman/ezdxf/blob/v1.4.5/src/ezdxf/entities/insert.py) — 块变换参考；独立解析检查不调用它。

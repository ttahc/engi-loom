# 可复现研究基础 / Reproducibility

## 1. 快速验证

在 `research/initial-prototype` 工作树根目录运行。首次建议在独立 Python 3.12
虚拟环境中安装依赖（Windows 也可使用 Python 3.12 创建并激活 venv）：

```sh
python -m pip install -r requirements-research.txt
python -B scripts/check_research.py
```

测试使用 Python 标准库 unittest 和 ezdxf 1.4.5，不下载历史证据包、不需要
FreeCAD、不使用模型 API，不读取真实工程文件。测试过程中使用独立临时目录，
每例检查输入保持不变；有失败即退出非零。首次实测（2026-12-25）为 Python 3.12.16，
13/13 通过。ezdxf 版本已固定，但此 requirements 不是跨平台全依赖哈希锁文件。

GitHub Actions 首次独立 Linux runner 验证：[Research smoke #1](https://github.com/ttahc/engi-loom/actions/runs/51745528644)，13/13 通过，日志运行 0.376s。工作流只使用标准公开仓库 runner、只读内容权限、无密钥、5 分钟上限。两次验证的部分间接依赖版本不同；这里没有建立全依赖锁定或 Windows 实测结论。

## 2. 区分验收与研究证据

| 层级 | 入口 | 验证边界 |
| --- | --- | --- |
| 快速验证 | scripts/check_research.py | 新生成试件、历史 gate 固定 blob、追加字段检查、顺序冲突拒绝；非并发；不运行原生 CAD |
| 第一轮正式实验 | [DXF 同契约](../../experiments/dxf-matched-contract/README.md) | 直接编辑、隔离 FreeCAD 几何输出与回填、整图原生路线失败证据；需明确版本环境 |
| 第二轮专项 | [DXF 验收补强](../../experiments/dxf-gate-extension/README.md) | 历史 9 正 9 负、独立 ASCII tag 和坐标检查；不代表全格式验证 |

其中历史脚本固定 blob 是为了保留研究证据；如需改进 gate，另建版本并在新的
对照中比较。不要通过改测试预期来把失败路线变成通过路线。

## 3. 后续工程基础

- STEP：优先装配层级、共享零件定义、实例坐标、BOM 数量；对照正确几何但错误结构。
- FCStd：评估原生特征、参数、关联更新及保存重开。
- 建立格式能力表与统一任务/验收规范；只实现经过实测的适配器，不承诺任意软件兼容。
- 每个新的实验保存脚本、可复现合成输入、固定条件、工具版本、正负对照、实际输出和限制。
- 原生应用另行验证许可证、版本和可合法调用的接口。工枢原创项目内容使用 [Apache-2.0](../../LICENSE)；第三方组件、数据、厂商接口仍遵守各自授权，不接受来源不明或不兼容的外部代码。

# 工枢已发布能力证据的独立 CI 复验

本分支只验证研究分支 `1fb7d70bc6810ae2403fb772aedb4ffc9b13e4e8` 的公开合成产物，不修改 main 或原研究分支。工作流只响应该实验分支的限定 push，标准 Ubuntu 24.04 hosted runner，最多 10 分钟，contents:read、checkout 不保留凭证、无 Secrets、自托管、部署、模型/API 或付费 runner。

## 为什么不宣称 FreeCAD 原生复现

- [GitHub 标准 hosted runner 公共仓库计费](https://docs.github.com/en/actions/concepts/billing-and-usage)：公共仓库标准 runner 免费。本分支只使用标准 ubuntu-24.04。
- [actions/python-versions 官方 manifest](https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json) 有 Python 3.12.16 Linux 24.04 x64，[PyPI OCP 7.8.1.1.post1](https://pypi.org/project/cadquery-ocp/7.8.1.1.post1/) 提供 CPython3.12 Linux x64 wheel。复用已有 exact CadQuery/OCP 和 ezdxf requirements，限制 binary wheels，并打印实际安装版本及依赖清单；顶层固定版本不等于全部传递依赖已冻结。
- [Debian trixie FreeCAD](https://packages.debian.org/trixie/amd64/freecad-python3) 有 FreeCAD 1.0.0+dfsg-8+deb13u3，[Debian OCCT](https://packages.debian.org/trixie/libocct-ocaf-7.8) 有 7.8.1+dfsg1-3；但此前实验 FreeCAD Version() 显示 2026-08-25 构建信息，本机该二进制没有可核实的 dpkg 包溯源，不能仅凭上游 release 数字声称二进制/配置同一。故此小型 workflow 不安装重型 FreeCAD 或用另一版本冒充旧实验。此前 FreeCAD 原生 Import/edit/export 及 Part.read 证据仅保留历史结果，未被上述 CI 重执行。

## 本分支实际跑的范围

1. stdlib 结构检查 23 项：固定原始脚本及四份结果 blob、七份产物 SHA-256、固定输入、作者路径、完整定义分区/叶 BOM、目标范围、不授权时真调用拒绝且没有输出、旧错误路线及分离正/负产物从同源重新执行并核对字节。
2. 复用原 `scripts/check_research.py` 的 DXF portable smoke。
3. 固定 CadQuery 2.7.0、OCP 7.8.1.1、ezdxf 1.4.5，重新做上述结构检查并追加 9 项：版本、七份实际公开 STEP 的 `cadquery.importers.importStep` 几何回读（真实 solids validity、中心、bounds 和 volume，与独立解析固定几何对照）、先前重复子装配共享试件 `Assembly.load` 错误的真实重试。此不是 FreeCAD 第二次运行；CadQuery/OCP 和旧 FreeCAD 仍属同一 OCCT 内核家族。输出中明确 structural 23/23 与 native 32/32 的重叠，不相加为 55 个新独立检查，旧 receipt blob 摘要一致不是重跑历史测试。

在 Dot 自己已有的隔离电脑中先执行同一程序，structural 与 native 分别 23/23、32/32。**2026-12-26 GitHub Actions 独立实跑通过**：[run #51928033007](https://github.com/ttahc/engi-loom/actions/runs/51928033007)（workflow commit `0445de574658bd1e22776cdb18b21d6c781065b4`，[job #160550423412](https://github.com/ttahc/engi-loom/actions/runs/51928033007/job/160550423412)）。实际日志显示 Ubuntu 24.04.5 LTS image 20261129.29.1，Python 3.12.16，顶层固定 wheels 安装成功、pip check 无 broken requirements，完整传递依赖见日志；structural 23/23，原 portable DXF smoke 13/13，native 32/32，七份 STEP 的实际 OCP readback 全通过，且原 CadQuery `Unique name is required. S is already in the assembly` 错误被真实复现。运行日志约 25 秒（09:26:18–09:26:43 UTC），各步骤 completed/success。FreeCAD native 未重执行，历史证据的原字节校验与 OCP 实际读回不能替代 FreeCAD 原生复验。

```sh
python -B scripts/check_capability_evidence.py --mode structural
python -m pip install --only-binary=:all: -r requirements-research.txt -r experiments/step-assembly-matched-contract/requirements-step.txt
python -B scripts/check_research.py
python -B scripts/check_capability_evidence.py --mode native
```

全程限定既有合成夹具，无参数历史/PMI/外链/完整 schema/多平台生产验证，不代表通用 STEP 工程编辑器。

# EngiLoom（工枢）

**Adaptive AI Engineering Design Engine · 自适应 AI 工程设计引擎**

One Design, Many Paths.

EngiLoom is an early-stage research project exploring how AI can select and combine lawful, verifiable execution methods to deliver mechanical engineering artifacts. Methods may include structured file editing, native application APIs, command-line tools, scripts, geometry kernels, graphical interaction, and other suitable techniques. The priority is engineering correctness, preservation of design intent, and reproducibility rather than any particular interaction method.

工枢面向工程设计目标，研究多种合法、可验证的执行手段及其组合、状态交接、工程语义保持与结果验收。先查重、复用成熟方案，再设计可证伪的对照实验。当前处于研究和原型阶段，尚不宣称支持任意格式、跨软件可靠执行或已建立创新性。

## Reproduce / 快速验证

```sh
python -m pip install -r requirements-research.txt
python -B scripts/check_research.py
```

Python 3.12，合成 DXF 快速验证，不需要原生 CAD、模型 API 或历史证据包。
详情：[可复现基础](docs/research/reproducibility.md) · [协作规范](CONTRIBUTING.md)。

## Research / 研究

- [机械工程格式与既有研究地图（中文）](docs/research/landscape.zh-CN.md)：格式体系、论文、数据、标准、开源项目、重复风险、验证方向。
- [第一轮 DXF 多路线实验](experiments/dxf-matched-contract/README.md)：直接编辑、FreeCAD 原生/混合路线、语义丢失与状态交接。
- [第二轮 DXF 验收契约补强](experiments/dxf-gate-extension/README.md)：9 正、9 负对照，检查圆的世界坐标/法向、目标格式版本与块基点。

- [第三轮 STEP 装配同契约实验](experiments/step-assembly-matched-contract/README.md)：直接文件编辑与 CadQuery API 均通过；8 个真实 STEP 产物（4 正、4 负），两次 9/9 断言。

- [第四轮 最小能力契约与路线选择](experiments/capability-route-contract/README.md)：DXF/STEP 可执行路线选择，实测共享子装配会放大修改范围；新路径门拒绝越界，两次 15/15 断言。

- [第五轮 STEP 共享单实例授权分离](experiments/step-authorized-separation/README.md)：原生 API 实际失败或丢失路径；显式授权仅分离目标子装配，叶 BOM 仍 qty3，两次 15/15 断言。

The project uses synthetic or appropriately licensed public test artifacts. Closed-source vendor files and interfaces are considered only through authorized, documented access. No third-party code or data is incorporated merely because it is publicly viewable.

## License / 许可证

EngiLoom's original project materials are licensed under the [Apache License, Version 2.0](LICENSE), unless otherwise noted. Third-party components, data and vendor interfaces remain subject to their respective terms.

工枢原创项目内容采用 Apache-2.0（除另有说明外）；第三方组件、数据及厂商接口仍遵循各自的授权条款。

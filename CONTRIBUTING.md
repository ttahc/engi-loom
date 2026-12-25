# Research contribution / 研究协作

EngiLoom is an early-stage engineering research project. This is a contribution
quality guide, not an additional license or a general CAD compatibility claim.
Do not submit third-party or employer/client material. Original project materials
are licensed under [Apache-2.0](LICENSE), unless otherwise noted. Third-party
rights and dependency obligations remain separate.

## 工作约定

1. **先查重。** 从 [研究地图](docs/research/landscape.zh-CN.md) 出发，明确已有方法、来源版本、范围以及这次实验新增的问题。
2. **先定契约、再做实验。** 记录工程要求、目标格式/版本、正负对照，失败也保留。仅在合格路线间比较成本。
3. **隔离执行。** 生成独立合成输入；输出写入新的临时目录。不得写入真实客户、单位、生产或设备文件。
4. **按能力提供证据。** 实际未运行的接口或版本标记为未验证。几何、原生结构、关联关系与状态交接分别验收。
5. **最小可复现。** 运行 `python -B scripts/check_research.py`。已有历史实验不覆盖；新增检查另建目录。
6. **安全与权利。** 不上传凭据、私有样件、商用 SDK、授权文档或受限制数据；不逆向闭源格式。项目不控制生产设备。新的代码依赖、数据或授权条件须记录来源及适用版本。
7. **提交前核对。** 说明改动、运行命令和结果、未覆盖限制、潜在语义损失。未通过验收的实验可作为明确的负面记录，但不能描述为功能成功。

## Minimum reproducible baseline

See [reproducibility guide](docs/research/reproducibility.md).
The portable smoke tests run only against generated DXF fixtures. They do
not assert native CAD support or replace the versioned native experiments.

Submit contributions consistently with Apache-2.0 and only if you hold the
rights to do so. Clearly identify any separately licensed material and its
provenance before proposing inclusion; do not introduce incompatible material.

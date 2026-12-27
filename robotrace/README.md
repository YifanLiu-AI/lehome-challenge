# RoboTrace · 实验配置检查与结果对照

[![Offline](https://img.shields.io/badge/runtime-CPU%20only-087f73)](trace_plan.py) [![Dependencies](https://img.shields.io/badge/locked-PyYAML%206.0.3-306998)](uv.lock)

在启动仿真前确认观测、动作和文件路径。工具只读配置及结果文件，输出 JSON。它不运行仿真、不申请 GPU，也不把模拟结果当作竞赛成绩。

## 三步复现

在本目录使用 Python 3.11 或 3.12 和 uv。第一次同步需获取 PyYAML。

```bash
uv sync --locked
uv run --locked python trace_plan.py check
uv run --locked python trace_plan.py plan dp --episodes 5 --seed 42
uv run --locked python trace_plan.py compare examples/act.json examples/dp.json
```

- `check` 读取 [三份训练配置](../configs/)，核对三路 RGB、12 维状态、12 维动作、批量和训练步数。它不验证模型本身的质量。
- `plan` 支持 `act`、`dp` 和 `smolvla`。默认列出缺失路径，追加 `--require-files` 时缺文件会以 2 退出。输出的 `argv` 以仓库根目录为工作目录。检查路径存在不代表资源完整。使用 ZIP 源码时，若无对应 Git 提交，请另行记录版本。
- `compare` 以右侧成功率减左侧成功率，单位为百分点。示例的 `synthetic` 为 true，`right_minus_left_pp` 为 20.0。用 `uv run --locked python -m unittest -v` 重跑校验。

## 记录真实结果

[ACT 示例](examples/act.json) 展示了输出字段。真实报告应由评测脚本生成。每份文件表示同一评测集的一次汇总，回合数为实际执行的总量。

程序拒绝比较来源、数据、修订、衣物类别、种子、回合数、步数上限或仿真版本不同的记录。代码提交不一致会标记 `different_code_revisions`。输出是描述性差值，不能排除随机性和实现差异。

### 从仿真脚本生成结果

在仓库根目录的 GPU 环境中准备 `run.json`，把下列五个值替换成真实标识。只记录公开可分享的版本标识，不写本机路径或访问令牌。

```json
{
  "policy": "act",
  "dataset": "top_long_merged",
  "dataset_revision": "dataset revision or content digest",
  "checkpoint": "checkpoint revision or content digest",
  "simulator": "Isaac Sim version + Isaac Lab revision"
}
```

在根目录 [评测命令](../README.md) 的末尾追加 `--run_metadata run.json --result_json act-result.json`。使用带 Git 记录的检出目录、单环境、固定种子及标准衣物类别。两个参数均省略时保留原有控制台输出。

脚本从实际回合中统计结果，核对顺序和回合数，记录当前提交、任务、步频、动作空间和衣物列表的 SHA-256。已存在的结果文件不会被覆盖。使用干净工作树并另外记录运行环境，提交号不会涵盖未提交修改。上述五项由操作者声明，程序不能确认标识是否准确。

回到 `robotrace/`，用 `uv run --locked python trace_plan.py compare ../act-result.json ../dp-result.json` 比较两次完整运行。只有衣物列表、任务、指令、步频和动作空间也相同时才会计算差值。

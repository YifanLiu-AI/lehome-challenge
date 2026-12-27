# 复盘 LeHome Challenge 2026 · RoboTrace

**换了一种叠衣服的办法，机器人到底多成功了几次？** RoboTrace 把两份实验记录排在一张表里。衣服清单、数据版本或每次尝试的步数对不上，它就告诉你差在哪里。

[![Offline](https://img.shields.io/badge/runtime-CPU%20only-087f73)](trace_plan.py) [![Dependencies](https://img.shields.io/badge/locked-PyYAML%206.0.3-306998)](uv.lock)

## 先看一组例子

在 `robotrace/` 目录运行下面这行。只需 [uv](https://docs.astral.sh/uv/)，第一次会准备 Python 和 PyYAML。

```bash
uv run --locked python trace_plan.py demo
```

两份[示例](examples/)分别记录了 5 次尝试，第二种办法多成功了 1 次。下面是示例数据，用于演示如何读表。

| 策略 | 成功次数 | 成功率 |
|---|---:|---:|
| ACT | 2/5 | 40% |
| Diffusion Policy | 3/5 | 60% |

拿到自己的结果后，运行 `uv run --locked python trace_plan.py compare first.json second.json --format markdown`。去掉 `--format markdown` 就能得到 JSON。

## 总分提高了，哪件衣服反而更难叠？

![蓝衬衫少叠好一次，条纹衬衫多叠好三次](examples/shirts.svg)

这组样例每种策略各试了 10 次。总共多成功了两次，蓝衬衫却从 3 次降到 2 次。试试把对比图放进实验笔记。

```bash
uv run --locked python trace_plan.py compare examples/shirts-act.json examples/shirts-dp.json --format svg > folds.svg
```

新报告在 `garments` 中按衣物保留每次尝试的成功与否。程序会核对顺序、次数和总分。旧报告只有总分时，仍可比较总体结果。

## 开始一次评测前

```bash
uv sync --locked
uv run --locked python trace_plan.py check
uv run --locked python trace_plan.py plan dp --episodes 5 --seed 42
uv run --locked python trace_plan.py compare examples/act.json examples/dp.json
```

- `check` 读取 [三份训练配置](../configs/)，核对三路 RGB、12 维状态、12 维动作、批量和训练步数。它不验证模型本身的质量。
- `plan` 支持 `act`、`dp` 和 `smolvla`。默认列出缺失路径，追加 `--require-files` 时缺文件会以 2 退出。输出的 `argv` 以仓库根目录为工作目录。检查路径存在不代表资源完整。找到衣物清单后，`garment_count` 显示衣物件数，`total_episodes` 显示总尝试次数。例如 4 件衣服每件 5 次，共 20 次。没找到清单时这两项显示 `null`。
- `compare` 以右侧成功率减左侧成功率，单位为百分点。示例的 `synthetic` 为 true，`right_minus_left_pp` 为 20.0。用 `uv run --locked python -m unittest -v` 重跑校验。

## 记录真实结果

[ACT 示例](examples/act.json) 展示了输出字段。真实报告应由评测脚本生成。每份文件表示同一评测集的一次汇总，回合数为实际执行的总量。

如果数据版本、衣物、种子、步数、回合数或仿真环境不同，命令会指出不一致的字段。代码提交变化会标记 `different_code_revisions`，方便回头检查实现差异。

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

在根目录 [评测命令](../docs/policy_eval.md) 的末尾追加 `--run_metadata run.json --result_json act-result.json`。使用带 Git 记录的检出目录、单环境、固定种子及标准衣物类别。两个参数均省略时保留原有控制台输出。

脚本从实际回合中统计结果，核对顺序和回合数，记录当前提交、任务、步频、动作空间和衣物列表的 SHA-256。已存在的结果文件不会被覆盖。使用干净工作树并另外记录运行环境，提交号不会涵盖未提交修改。上述五项由操作者声明，程序不能确认标识是否准确。

回到 `robotrace/`，用 `uv run --locked python trace_plan.py compare ../act-result.json ../dp-result.json` 比较两次完整运行。只有衣物列表、任务、指令、步频和动作空间也相同时才会计算差值。

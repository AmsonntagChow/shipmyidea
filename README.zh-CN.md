# ShipMyIdea

[English](README.md) | 简体中文

你说想做什么，ShipMyIdea 把它写出来 —— 连你想不到要提的那部分一起写：请求失败了怎么办、有人手快点了两下提交怎么办、做到一半刷新了怎么办、这个用户会不会读到别人的数据。写完它会在你自己的机器上把主流程跑一遍，把结果给你看，然后才说做完了。

它跑在 Codex、Claude Code 和其他 Agent Skills 客户端里。从零开始做一个东西可以用，在已有的代码上加一个真功能也可以用。

[![MIT License](https://img.shields.io/badge/license-MIT-2f855a.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-5b5bd6.svg)](https://agentskills.io/)
[![skills.sh](https://skills.sh/b/AmsonntagChow/shipmyidea)](https://skills.sh/amsonntagchow/shipmyidea/shipmyidea)

## 它解决什么

普通 coding agent 盯的是你看得见的那部分：页面出来了、接口返回了、一切顺利那条路的测试绿了。ShipMyIdea 先想清楚这个功能要成立必须一直为真的是什么，再找出代码到底在哪些地方碰到了数据、钱、权限和外部系统，把这些地方该防的先写好，然后才写功能本身。

```text
想法 → 构建合同 → 副作用表面 → 必要 guards → 垂直实现
     → 当前本地证据 → 冻结候选版本 → 条件允许时独立复核
```

例如：

- 异步 Hook：cleanup、取消、旧请求覆盖、失败恢复；
- API 和数据：输入验证、ownership、幂等、并发和迁移；
- Agent Tool：可信授权、明确结果状态、超时歧义、重试身份和提示注入边界；
- 表单与浏览器状态：重复操作、刷新/导航、无障碍错误提示与恢复。

只带进用得上的那些。一个静态页面不会被拉去过一遍数据库事务或分布式系统的清单。

## 完成合同

ShipMyIdea 在实现前保存一份很轻的 Build Contract，并在每批代码后重新核对。建造者只能报告：

- `derived`：已经在写代码前推导；
- `implemented`：该防的都写进去了，但证据还没跑完；
- `locally-evidenced`：当前候选版本上的本地检查通过；
- `blocked`：缺少决定、环境或可运行证据。

它不能自己宣布“已经独立验证”或“可以直接上线”。证据绑定精确的候选版本，代码变化后，受影响的旧证据自动失效。

## 安装

### 通用 Agent Skills CLI

```bash
npx skills@latest add AmsonntagChow/shipmyidea
```

### Claude Code

先添加 marketplace：

```text
/plugin marketplace add AmsonntagChow/shipmyidea
```

然后打开 `/plugins`，选择并安装 `shipmyidea`。更新版本时从同一 marketplace 重新安装。

### Codex

```bash
codex plugin marketplace add AmsonntagChow/shipmyidea
codex plugin add shipmyidea@shipmyidea
```

### 手动安装 Skill

将 `skills/shipmyidea` 复制到你的 Agent Skills 目录。

## 怎么用

直接说：

```text
用 ShipMyIdea 做一个调用搜索 API 的页面。
```

```text
把这个订阅产品从想法做出来，出错、重复提交、权限这些该防的你自己补上。
```

```text
把这个功能完整做出来。主流程和它可能出错的地方没有真跑过之前，别跟我说做完了。
```

ShipMyIdea 只会询问真正改变产品行为、权限、数据、成本或不可逆副作用的选择。cleanup、验证、ownership、重试等常规工程责任不应推给用户。

## 和 RateMyCode 的关系

ShipMyIdea 是建造者，[RateMyCode](https://github.com/AmsonntagChow/ratemycode) 是独立裁判。前者生成并修复冻结候选版本，后者可以在新的上下文中给出发布判断，避免运动员给自己打分。

## 开发验证

```bash
python3 scripts/sync_codex_plugin.py --check
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
```

`evals/` 保存行为评估用例；[前向测试记录](evals/FORWARD_TESTS.md) 说明了新上下文真实执行以及因此修掉的问题。仓库校验只证明结构正确，不代表真实 Agent Skill 执行已经发生。

## 协议

MIT

# ShipMyIdea

[English](README.md) | 简体中文

你只管说想做什么。ShipMyIdea 负责写代码、补上你不知道要提的工程 guard，并在说“做完了”之前，用本地证据跑通关键路径。

它是面向 Codex、Claude Code 和兼容 Agent Skill 运行器的生成期 coding harness，既可以从一个想法开始，也可以在现有项目里完成一个端到端功能。

[![MIT License](https://img.shields.io/badge/license-MIT-2f855a.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-5b5bd6.svg)](https://agentskills.io/)
[![skills.sh](https://skills.sh/b/AmsonntagChow/shipmyidea)](https://skills.sh/amsonntagchow/shipmyidea/shipmyidea)

## 它解决什么

普通 coding agent 容易把“页面出现了”“接口返回了”“happy path 测试绿了”当成完成。ShipMyIdea 会先从产品目标推导必须成立的不变量，识别代码实际产生的副作用表面，再在生成对应代码之前建立必要 guard。

```text
想法 → 构建合同 → 副作用表面 → 必要 guards → 垂直实现
     → 当前本地证据 → 冻结候选版本 → 条件允许时独立复核
```

例如：

- 异步 Hook：cleanup、取消、旧请求覆盖、失败恢复；
- API 和数据：输入验证、ownership、幂等、并发和迁移；
- Agent Tool：可信授权、明确结果状态、超时歧义、重试身份和提示注入边界；
- 表单与浏览器状态：重复操作、刷新/导航、无障碍错误提示与恢复。

只加载实际适用的 guard。一个静态页面不会被强迫检查数据库事务或分布式系统。

## 完成合同

ShipMyIdea 在实现前保存一份很轻的 Build Contract，并在每批代码后重新核对。建造者只能报告：

- `derived`：已经在写代码前推导；
- `implemented`：guard 已经实现，但证据未完成；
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
把这个订阅产品从想法做出来，标准的工程 guard 你自己补齐。
```

```text
把这个功能完整实现，关键路径和适用的失败场景没跑通之前不要说完成。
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

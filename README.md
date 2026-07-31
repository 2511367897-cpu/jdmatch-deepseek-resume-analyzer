# JDMatch Lite｜规则匹配 + DeepSeek 简历岗位分析工具

[![CI](https://github.com/2511367897-cpu/jdmatch-deepseek-resume-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/2511367897-cpu/jdmatch-deepseek-resume-analyzer/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.8+-blue)
![DeepSeek](https://img.shields.io/badge/DeepSeek-API-4c6ef5)
![Privacy](https://img.shields.io/badge/Rule%20Mode-Local-success)

> 一个可解释的求职辅助学习项目：规则层计算技能关键词覆盖率，DeepSeek 层理解完整语义并生成不捏造经历的改进建议。

![JDMatch Lite 分析页面](docs/images/jdmatch-demo.png)

## 解决什么问题

招聘 JD 通常是非结构化文本，求职者很难快速判断“已经覆盖什么、缺少什么、应该先学什么”。JDMatch Lite 将流程拆成：

```text
招聘 JD + 简历文字
→ 中英文关键词与别名提取
→ 集合交集/差集计算覆盖率
→ DeepSeek 语义分析
→ 优势、差距、改写建议、学习计划和面试介绍
```

规则分只表示预设关键词覆盖率，不代表候选人的真实能力或录用概率。

## 已实现功能

- 从中文或英文 JD 中识别 Python、JSON、Git、评测、质检等技能；
- 计算已覆盖、待补充和简历独有关键词；
- 提供纯本地规则模式，不向外部 API 发送文本；
- 可选调用 DeepSeek 生成语义分析、简历建议和学习顺序；
- 使用 Prompt 约束模型不得捏造未提供的经历、数字或成果；
- 提供本地网页和命令行两种入口；
- 生成 Markdown 匹配报告；
- pytest 回归测试和 GitHub Actions CI。

## 快速运行

项目的规则模式只使用 Python 标准库，无需安装第三方依赖。

```bash
git clone https://github.com/2511367897-cpu/jdmatch-deepseek-resume-analyzer.git
cd jdmatch-deepseek-resume-analyzer
python3 run.py
```

浏览器会自动打开本地页面，默认从 `http://127.0.0.1:8001` 开始寻找可用端口。

### 纯本地规则模式

粘贴 JD 和简历后点击“只算关键词”。文本不会发送到 DeepSeek。

### 启用 DeepSeek 分析

```bash
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
export DEEPSEEK_MODEL="deepseek-v4-flash"
python3 run.py
```

然后点击“DeepSeek AI 深度分析”。不要把身份证号、银行卡号等敏感信息粘贴到页面。

macOS 本机也可把 Key 保存到钥匙串后双击 `start_macos.command`。

## 命令行用法

仅运行规则匹配：

```bash
python3 -m jdmatch.cli \
  --jd sample/jd.txt \
  --resume sample/resume.txt \
  --out output/report.md
```

增加 DeepSeek 分析：

```bash
python3 -m jdmatch.cli \
  --jd sample/jd.txt \
  --resume sample/resume.txt \
  --out output/report.md \
  --ai
```

## 项目结构

```text
jdmatch/
├── matcher.py                 # 关键词、别名、集合运算和规则分
├── deepseek_client.py         # DeepSeek API、Prompt、JSON和错误处理
├── webapp.py                  # 本地 HTTP 后端
└── cli.py                     # 命令行入口
web/index.html                 # 本地交互页面
sample/                        # 示例 JD 和简历文字
tests/                         # pytest 回归测试
run.py                         # 自动选端口并打开浏览器
```

## DeepSeek 输出结构

```text
summary          → 2—3 句话的匹配结论
strengths        → 有简历原文证据的优势
gaps             → 确实缺失或表述不足的内容
resume_rewrites  → 不捏造事实的改写建议
learning_plan    → 按优先级排列的学习任务
interview_pitch  → 针对岗位的面试介绍
```

## 测试

```bash
python3 -m pip install pytest
python3 -m pytest -q
```

当前测试覆盖中英文别名、匹配分数、Markdown 报告和 AI 结果规范化。测试不调用真实 API。

## 设计选择

- **规则层**：结果透明稳定，适合解释和测试；
- **DeepSeek 层**：补充复杂语义、上下文和可执行建议；
- **双模式**：没有 Key 或不希望发送文本时，规则模式仍可使用；
- **人工确认**：所有 AI 建议都需要核对，不能直接写进简历。

## 项目边界

- 关键词词典无法覆盖所有技术和同义表达；
- 关键词覆盖率不代表真实熟练程度或录用概率；
- DeepSeek 分析可能波动或产生不准确建议；
- 当前没有数据库、账号系统、职位抓取或自动投递功能。

## 面试时怎么讲

> 我先用可解释的关键词词典和集合运算计算 JD 覆盖率，再把 JD、简历和规则结果交给 DeepSeek 做语义分析。规则层稳定可测，模型层更擅长理解上下文；两层结果都展示给用户人工确认，并通过 Prompt 约束模型不得捏造经历。

完整学习顺序见 [LEARNING_GUIDE.md](LEARNING_GUIDE.md)。

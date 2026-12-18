# 英语学习台（English Learning Desk）

[English](README.md) | 中文

[![tests](https://github.com/JPZ-Brady/english-learning/actions/workflows/tests.yml/badge.svg)](https://github.com/JPZ-Brady/english-learning/actions/workflows/tests.yml)

一个离线运行的背词应用，面向在英国生活和学习的场景，结合间隔重复和 AI 生成的例句与小测验。用浏览器直接打开 `学习台.html` 即可使用，不需要服务器、账号或网络。界面和代码注释均为中文。

<p align="center"><img src="docs/study-card.png" width="480" alt="学习页里的一张新卡"></p>

*学习页里的一张新卡（直接用浏览器打开 `学习台.html`）。*

## 功能

- **词库：**2,366 个不同的单词和短语，分为 27 个主题词组（`deck-parts/`），涵盖租房和账单、NHS 就医、学术写作、AI/机器学习词汇等主题。
- **间隔重复：**用 FSRS 算法安排复习（`fsrs.js`）。学习进度保存在浏览器的本地存储中，支持导出和导入备份。
- **发音：**`生成发音.py`（edge-tts）生成的离线音频；没有音频时退回浏览器自带的语音合成。
- **AI 例句和小测验**（`gen_examples.py`、`ai_card.py`）：Claude（`claude-haiku-5-5`，结构化输出）为每个词生成 3 个带中文翻译的例句和 1 道四选一填空题。生成过程离线运行，结果保存为 `ai-examples.json` / `ai-examples.js`，因此 API Key 不会进入网页。

## AI 输出的校验

每张生成的卡片都由代码校验，不合格的卡片会重新生成（最多 3 次）：

- 每条例句都用到目标词；题目恰好有一个空格和 4 个不同的选项；
- 空格前后没有重复的词，正确选项与目标词相关；
- 模型同时返回填好空格的完整句子，代码自行把正确选项填入空格，再逐词比对。

`test_ai_card.py` 为每条规则各准备一张能通过和一张不能通过的卡片（包括下文提到的误判 `pull his weight` 和答非所问的 `turn`），并在每次 CI 运行时用同一套规则重新检查已保存的全部 2,366 张卡片。

**抽查：**随机抽取 20 个词（`抽查.csv`，由 Claude 判分，而非人工），例句词义错误 1/60，翻译错误 0/60，选择题有问题 7/20，主要是某个干扰项填入后同样成立。2,366 个词全部生成一遍，有记录的 API 费用约 $1.29；另有一次中断的运行没有打印费用（保存了 96 个词，按全量运行的单价约 $0.05）。

## 生成细节

- `--limit` 限定单次运行最多新生成多少个词。已有例句的词会被跳过，因此中断后重新运行同一条命令即可继续。
- `--workers` 设定同时处理的词数。账号的输出限额是每分钟 80,000 token，每个词约用 900 个输出 token，8 个并发不会超限。
- `--words 文件` 只生成文件中列出的词；`--out 前缀` 把结果写入另外的文件，不改动 `ai-examples.json`。
- 生成后会打乱正确选项的位置，被打回的原因记录在 `gen_rejects.log`。

2026-10-25 的运行记录（花费为 `gen_examples.py` 打印的估算，按每百万输入 / 输出 token $0.10 / $0.50 计算）：

| 运行 | 词数 | 输入 token | 输出 token | 花费（美元） |
|---|---|---|---|---|
| 小批量试跑 | 22 | 22,813 | 20,019 | 0.0123 |
| 第一次全量运行 | 提前停止，保存了 96 个（`PermissionError`：输出文件被占用） | – | – | 未打印 |
| 第二次全量运行（8 个并发，25.5 分钟） | 2,270 | 2,467,924 | 2,025,502 | 1.26 |
| 放宽检查后补跑 | 23 | 23,922 | 27,807 | 0.0163 |

补跑的 23 个词大多是检查过严造成的误拦（例如 `pull your weight` 的例句写成了 `pull his weight`）。另有 1 个（`Do you mind if I put the heating on?`）的正确选项是 turn，没有考到短语本身，是放宽后的检查发现的。这 23 个词重新生成后全部通过。

## 局限

- 抽查中有问题的 7 道选择题里，1 道填入后句子不通（`return to sender`），6 道还有别的选项同样成立（例如 `nil` 的 "3-____" 填 one 也对）。原因是题干上下文不足；代码无法发现这类问题，只能改进提示词，或者让模型再判一遍（需要额外费用）。
- 时态用错、词义用错同样无法由代码发现，只能靠抽查；例如 `Push / Pull` 有一句例句用的是 push in（插队）。

## 快速开始

```powershell
# 打开学习台
.\打开学习台-用Edge.bat          # 或者用任意浏览器打开 学习台.html

# 重新生成 AI 例句（环境变量里要有 ANTHROPIC_API_KEY）
python -m pip install -r requirements.txt
python gen_examples.py --deck all --limit 5000 --workers 8

# 重新生成音频
& '.\生成发音.ps1' --limit 20

# 测试（除语音跟踪外，CI 都会跑）
node _test_fsrs.js
node _test_persist.js
node _test_recap.js
node _test-bridge.js
node _check-all.js
python -m unittest -v test_ai_card     # AI 卡片校验规则，以及已保存的每张卡是否都能通过；不需要 API Key
node _test_voice.js 学习台.html        # 打印语音回退过程供人工查看，不判通过/失败
```

## 说明

- `notes-cards.js` 由配套的 [lecture-notes](https://github.com/JPZ-Brady/lecture-notes) 项目根据私有课堂材料生成，不包含在本仓库中。没有它，应用和测试同样可以运行。
- 不包含：ECDICT 词典数据和其他第三方原始数据，以及生成的音频文件。

## 许可证

采用 MIT 许可证（见 [LICENSE](LICENSE)）。

# 台账与记录检查

## 目录

- [项目文件](#项目文件)
- [初始化](#初始化)
- [逐页与元素记录](#逐页与元素记录)
- [轮次记录](#轮次记录)
- [问题与勘误](#问题与勘误)
- [执行检查器](#执行检查器)
- [恢复与版本变化](#恢复与版本变化)

## 项目文件

Skill 本身不存放用户的原书与译文。在用户指定的独立项目目录保留：

```text
project.md           本次确认的模式、引擎、模板来源/版本、七字体、字号、样张结论、构建命令
main.tex / main.typ  只保留所选引擎的入口
chapters/            可编辑章节源码
images/              实际采用的插图 PNG 及同名 JSON 元数据
glossary.md          全书术语表，由总负责人汇总各章提出的术语和修改建议
work/audit.json      机器可读覆盖与轮次记录
work/pages/          源页 PNG 与元数据；可按需重建
work/output-pages/   当前最终 PDF 全页图；可按需重建
work/reports/        逐页阅读、样张确认、各轮审校、重算和复验的实际证据
main.pdf             最终构建结果
```

`project.md` 的七字体分别为 `cn_serif`、`cn_sans`、`cn_kai`、`latin_serif`、`latin_sans`、`latin_mono`、`math`。记录确切家族、所需字重与来源，不只写“宋体”或“mono”。同时保存每次 `ask` 的选择和样张确认依据。行距固定 1.3 倍。

## 初始化

```bash
python "<skill>/scripts/audit.py" init "原书.pdf" --out work/audit.json
```

只读取页数与文件哈希，生成每页未读、三轮全部 `pending` 的骨架。初始化不代表读过原书。拒绝覆盖已有台账或源 PDF。

将 `<skill>` 替换为包含 `SKILL.md` 的技能根目录绝对路径，保留双引号。从用户的重排项目目录运行命令；输入 PDF、台账参数和 `--out` 的相对路径以运行目录为基准。只有台账内部的相对路径才以 `audit.json` 所在目录为基准；`source.path` 初始化为绝对路径，移动项目后可改路径，但哈希必须相同。脚本需要 Python 3.11+ 和 PyMuPDF 1.24.3+。

## 逐页与元素记录

### 顶层字段

| 字段 | 内容与填法 |
|---|---|
| `schema` | 新台账为 `3`，默认三轮，逐个对象核对适用职责。旧版 `1`（默认十轮）和 `2`（默认三轮）仍按原规则检查，无需补填字段 |
| `source` | 初始化时记录源 PDF 的 `path`、`sha256` 和 `page_count`。若文件内容改变，须重新盘点，不能只更新哈希 |
| `sample_approval` | 保存用户确认样张的记录文件路径；制作者的自检记录不能代替用户确认 |
| `inventory_confirmed` | 全部源页实际盘点后才置为 `true` |
| `pages` | 每个源物理页恰好一条 |
| `elements` | 源内容与目标内容的逐项映射 |
| `rounds` | 按实际执行顺序保存的各轮审校记录 |
| `issues` | 问题、勘误、修复与独立复验 |
| `output` | 最终 PDF 的 `path`、`sha256`、`page_count`；D10 前填入 |
| `round_plan_approval` | 仅修改本版台账的默认职责安排时填写用户确认记录路径 |

### 每页 `pages[]`

- `physical`：1-based 整数，连续覆盖源 PDF，无重页。
- `printed`：目视读出的页码字符串或 `null`；不推算固定偏移。
- `view_report`：实际打开该页并盘点的报告路径；同一报告可覆盖连续多页，但必须逐页说明。空白页明确记录为空白。
- `authors`：负责该页初稿内容的实际代理 ID 列表；多人参与不能只填一个方便通过的身份。空白页记录盘点者。

### 每个元素 `elements[]`

- `id`：项目内唯一稳定 ID，不含冒号，例如 `ch02-fig-003`；不随显示编号改变。
- `kind`：`heading`、`prose`、`footnote`、`formula`、`table`、`numeric`、`example`、`exercise`、`code`、`figure`、`caption`、`reference`、`bibliography` 或 `index`。
- `source_pages`：非空物理页整数列表，跨页元素列全相关页。
- `target`：源码文件和稳定标签/段落定位。仅行号容易漂移，建议同时记 label。
- `authors`：参与该元素制作的实际代理 ID 列表。
- 建议追加 `original_number`、`new_number`、`target_label`、`output_pages`；原编号重复时以物理页和元素 ID 消歧。

同一题及其内部公式可分别登记：题归 D5 重算，公式归 D3 逐符号核验，不属于重复充数。段落中的数值陈述用 `numeric` 关联原段落。代码逐块登记，记录内说明全部行已对照。

插图还应附 `image`、`sidecar`、`initial_check` 和 `placements`；初检记录包括初检者、图片哈希、四边观察，放置记录包括成品版本和页码。D7 的独立证据报告覆盖全部放置。

页码和编号映射按这些记录维护。原书的“见第 N 页”必须先视觉找到实际目标，再链接至目标 ID，不能直接将 N 写进新 PDF。书内索引定位也必须迁移。

## 轮次记录

`number` 是实际轮号，`domains` 是该轮负责的职责编号。默认 R1 为 `[1,2,3,4]`，R2 为 `[5,6,7,8,9]`，R3 为 `[10]`。各项职责见 [review.md](review.md)。

| 字段 | 内容 |
|---|---|
| `number` | 从 1 连续递增的实际轮号 |
| `title` | 本轮职责 |
| `domains` | 本轮覆盖的职责编号列表 |
| `status` | `pending`、`in_progress`、`passed` |
| `started_at` / `completed_at` | 实际 ISO 8601 时间，必须带时区；未开始为 `null` |
| `checks` | 本轮逐项核验记录 |
| `not_applicable` | 本轮没有任何适用对象才填写，否则为 `null` |
| `output_sha256` | 含 D10 的轮次记录实际受检最终 PDF 哈希；其他轮可为 `null` |

用户明确要求时，可拆分一轮、合并相邻职责，或连续安排两轮检查同一职责。按轮次列出职责编号后，顺序不得倒置，且须包含 D1–D10。每轮至少一项职责；重复检查也须覆盖该职责的全部适用对象。

每条 `checks[]` 包含：

- `unit`：源页用 `page:1`；内容元素用其稳定 ID；最终输出页用 `output:1`。
- `domains`（版本 `3` 必填）：该对象在本轮实际完成的全部适用职责编号，使用不重复的整数，顺序不限。按下表确定范围，不要照抄整轮的 `domains`。
- `reviewer`：实际独立校对者 ID。
- `result`：实际通过后才填 `pass`；未通过填 `fail` 并保持本轮进行中。
- `evidence`：该项真实审查报告路径。报告可以共用，但不能只写笼统结论。

检查器的全量集合：

| 职责 | 必须有检查记录的 unit |
|---|---|
| D1 | 所有源页 + 所有元素 |
| D2 | 所有源页 + `prose/heading/footnote/caption/bibliography/index` |
| D3 | 所有 `formula` |
| D4 | 所有 `table/numeric` |
| D5 | 所有 `example/exercise` |
| D6 | 所有 `code` |
| D7 | 所有 `figure` |
| D8 | 所有源页 + 所有元素 |
| D9 | 所有源页 + `heading/formula/table/figure/example/exercise/reference/footnote` |
| D10 | 当前成品 PDF 的所有输出物理页 |

每个应查 ID 在一轮中只登记一次。例如默认第二轮检查一道 `exercise` 时，记录 `"domains": [5, 8, 9]`，并在同一份报告中分别说明重算、一致性和编号引用的结果。漏记、多记或重复填写职责都不能通过。D5 须逐个核对习题子问，不能只记录题目总数。

若整轮都没有适用对象，仍保留该轮记录。在 `not_applicable` 中填写 `reason`（根据盘点结果说明原因）、`reviewer`（未参与任何内容制作的审校者）和 `evidence`（报告路径）。

通过后填实际结束时间，运行记录检查器，再启动下一轮。不要预填待开始轮的时间和 checks。最终视觉代理不能是全书任何内容的制作作者。

## 问题与勘误

每条 `issues[]` 至少包含：

- `id`、`found_round`、`status`（`open` 或 `resolved`）。
- 问题源页与元素 ID、类型、观察、原样转录、修正内容和依据。
- `fixer`、`reviewer`：修订者与复验者，必须不同。
- `evidence`：修复及复验证据路径。
- `revalidated_units`：受影响并已补做检查的非空 unit 列表；每个 ID 必须确实存在于源页、元素或当前检查范围内的成品页集合中，不得重复、留空或填写未知 ID。报告注明补做了哪些职责。

原书有数学错误时，另记正文译注或校注的位置、独立计算结果及其与原书的差异。若仍有歧义，即使已有校注，也应保持问题未解决；发现问题的这一轮不能通过，也不能开始下一轮。

## 执行检查器

```bash
python "<skill>/scripts/audit.py" check work/audit.json --round 1
python "<skill>/scripts/audit.py" check work/audit.json --round 2
python "<skill>/scripts/audit.py" check work/audit.json --final
```

`--round N` 检查前 N 轮的完整记录，以及所有轮次的启动顺序，不执行审校。`--final` 检查全部轮次的记录及最终 PDF 版本。退出码非零表示记录检查未通过：漏做的检查应补做，记错的内容应更正。不得通过删除待查项目或问题、改写审校者身份来使检查通过。

检查器核对源文件哈希和页数、盘点状态、证据文件是否存在、应查项目是否齐全、制作者与审校者 ID 是否不同、轮次是否依次进行、问题是否已解决，以及最终 PDF 的哈希。它不能判断报告是否属实、用户是否确认样张、审校者是否独立读过原页，也不能判断裁图、翻译或推导是否正确。“记录关卡通过”仅指记录检查通过。

## 恢复与版本变化

恢复任务时，先核对源 PDF 的哈希，再查看 `project.md`、术语表、台账和未解决的问题，从当前轮次继续。多人并行工作时，各自提交负责页段的报告，由总负责人统一更新 `audit.json`，避免互相覆盖记录。

源 PDF 的内容改变后，重新逐页盘点。发现遗漏的内容项时，补做此前各轮中适用的检查；修改成稿后，记录受影响的内容项并独立复验。最终 PDF 改变后，须对新版全部页面重做 D10，记录新哈希。旧报告可作为历史记录保留，不能用于验收新版。

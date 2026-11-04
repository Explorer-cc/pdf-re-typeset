# pdf-re-typeset

用于 PDF 逐页视觉识别、翻译与重新排版的 Agent Skill。默认译成中文，也支持原文重排；默认使用 XeLaTeX，可选择 Typst。

这不是一键转换器。模型负责看图、识别、翻译和独立审校；仓库中的 Python 脚本只负责页面渲染、插图裁切和台账检查，不会自动生成译稿。

## 目录结构

```text
.
├── SKILL.md                 # Agent 读取的技能入口
├── README.md                # 面向使用者的说明
├── package.json             # npm 包元数据与发布白名单
├── LICENSE                  # MIT 许可证
├── .gitignore
├── scripts/
│   ├── pdf_images.py        # PDF 元数据、页图渲染与插图裁切
│   └── audit.py             # 初始化台账、检查覆盖和轮次记录
└── references/
    ├── typesetting.md      # 模板、七类字体、行距与构建
    ├── image-tools.md      # 命令、坐标与输出元数据
    ├── records.md          # 台账字段和检查器规则
    ├── review.md           # 十项审校职责与独立复核
    └── lessons.md          # 历史案例与规则来源
```

入口文件名是大写的 `SKILL.md`，不是 `skill.md`，也不是 `.skill`。项目根目录直接包含技能入口，无需再套一层同名目录。

`pdf-re-typeset.skill` 是本项目的 ZIP 分发包，内部保留 `pdf-re-typeset/` 顶层目录。`.skill` 不是 Agent Skills 格式规范要求的入口，也不是所有宿主都能直接导入的通用安装格式。生成包由 `.gitignore` 排除；源码以本目录为准，发布时需重新打包，不能把包文件改名为 `SKILL.md`。

## 环境要求

- 支持 Agent Skills 的宿主，具备页面图像查看、用户交互和独立子代理调度能力。技能中的 `ask` 表示向用户提问，由宿主提供对应工具。
- Python 3.11 或更新版本，以及 `PyMuPDF`。脚本通过 `import fitz` 导入，**不要安装名为 `fitz` 的另一个包**。
- XeLaTeX 或 Typst。使用 XeLaTeX 时，参考构建命令还需要 `latexmk`；字体和模板依赖见[排版说明](references/typesetting.md)。
- 用户有权使用的源 PDF、字体和模板。仓库不附带原书、字体二进制或第三方模板。

建议在独立虚拟环境中安装 Python 依赖：

```bash
python -m venv .venv
```

Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -m pip install PyMuPDF
```

macOS / Linux：

```bash
.venv/bin/python -m pip install PyMuPDF
```

后续命令中的 `python` 应替换为这个虚拟环境的解释器路径，或在激活环境后执行。Agent 也必须使用同一解释器。

## 安装到 Agent

1. 在宿主文档指定的技能搜索目录下创建 `pdf-re-typeset/`。
2. 将本仓库的 `SKILL.md`、`LICENSE`、`scripts/` 和 `references/` 复制进去，保留相对层级。也可以将整个仓库放进该目录，但不要把虚拟环境或重排产物一并安装。
3. 按宿主要求重新加载技能，并确认可发现 `pdf-re-typeset`。

安装后的目录名应与 frontmatter 中的 `name: pdf-re-typeset` 一致，使用小写。开发仓库可以保留自己的名称；不要把名称不同的开发目录直接当成已符合规范的安装目录。仅将 `SKILL.md` 放在任意工作目录中，并不保证宿主会自动发现它。

若宿主支持 `.skill` 导入，可使用最新生成的分发包；否则将其作为 ZIP 解压，再按上述方式安装。

### 通过 npm 获取技能文件

npm 包发布后，可在已有 `package.json` 的独立目录中执行：

```bash
npm install --ignore-scripts pdf-re-typeset
```

技能文件位于 `node_modules/pdf-re-typeset/`。将其中的 `SKILL.md`、`LICENSE`、`scripts/` 和 `references/` 按上述步骤复制到宿主技能目录，再重新加载。npm 安装不会自动注册技能，也不会安装 Python、PyMuPDF 或排版引擎；本包不提供 `npx pdf-re-typeset` 命令。

## 使用

在仓库之外建立独立的重排项目目录，保存源 PDF 和所有输出，然后向 Agent 提出任务，例如：

> 使用 pdf-re-typeset，将 source.pdf 完整翻译成中文并重新排版。使用 XeLaTeX，输出到单独目录；先确认模板与七类字体，再制作样张。

主要流程：

1. 确认任务模式、模板和七类字体，保存项目配置。
2. 渲染并逐页查看源 PDF，建立内容清单和台账。
3. 制作样张，编译并目视检查，获得用户确认。
4. 逐章制作可编辑源码，插图裁切后立即独立复检。
5. 默认严格串行执行十轮校正，再对最终 PDF 全页验收。
6. 交付源码、PDF、实际插图、构建说明及审校记录。

完整执行要求以 [SKILL.md](SKILL.md) 为准。默认禁止 OCR 和源 PDF 文字层提取，正文基线间距按正文字号的 1.3 倍实现；正文、公式、表格和代码不能用截图代替。

### 单独运行辅助脚本

从重排项目目录执行。将 `<skill>` 替换为包含 `SKILL.md` 的实际绝对路径，不要原样复制占位符：

```bash
python "<skill>/scripts/pdf_images.py" info "source.pdf"
python "<skill>/scripts/pdf_images.py" render "source.pdf" --pages 1-3 --out work/pages --dpi 150
python "<skill>/scripts/pdf_images.py" crop "source.pdf" --page 1 --rect 60,48,500,308 --out images/fig-001.png --dpi 300
python "<skill>/scripts/audit.py" init "source.pdf" --out work/audit.json
```

裁切坐标只是语法示例，必须根据实际页面图像确定；单位为 PDF 点，原点在旋转后页面的左上角。PNG 旁会生成同名 JSON 元数据，记录源哈希、页号、裁切框、DPI 和图片哈希。同一输出路径仅在版本、参数与哈希匹配时允许复用，不支持强制覆盖。

初始化台账后，各页和轮次均未完成。按[台账说明](references/records.md)记录真实工作后再检查：

```bash
python "<skill>/scripts/audit.py" check work/audit.json --round 1
python "<skill>/scripts/audit.py" check work/audit.json --final
```

`--round 1` 检查前一轮记录，**不会执行审校**；`--final` 检查全部轮次及最终 PDF 版本。刚初始化的台账不能通过检查，这是预期行为。

## 能力边界

- 检查器核对的是台账声明、覆盖集合、身份字符串、时间次序、证据文件和部分文件哈希，不能证明模型真的看过图、审校者实际独立，或翻译和数学推导正确。
- 编译成功、文件生成、记录检查通过，都不等于整书质量验收通过。
- 缺少独立子代理、源图不可辨认、题目条件不完整或依赖不可用时，应报告阻塞项，不能伪造通过记录。
- 十轮全量校正及例题、习题全量重算是本技能的工作流要求，不是 Agent Skills 格式规范要求。轮数只能按用户明确要求调整，不能省略检查职责。
- 历史案例提及的其他项目不随仓库分发，也不是运行依赖。

## 许可与规范

本仓库的技能说明和脚本采用 [MIT License](LICENSE)。该许可不改变原书、字体、PyMuPDF、排版引擎或第三方模板的许可，也不授予用户无权分发的内容的使用权。

格式依据：[Agent Skills 官方规范](https://agentskills.io/specification)。规范要求 `SKILL.md` 含 YAML frontmatter，至少声明 `name` 和 `description`；`scripts/`、`references/` 等资源目录按需提供。README 是仓库使用说明，不替代技能入口。

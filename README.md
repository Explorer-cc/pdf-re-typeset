# pdf-re-typeset

用于 PDF 逐页视觉识别、翻译与重新排版的 Agent Skill。默认译成中文，也支持原文重排。排版可选 XeLaTeX 或 Typst；没有指定时，代理列出本机可用的引擎，请用户选择。

这不是一键转换器。代理逐页读图、翻译或转录原文，另由未参与对应初稿制作的代理独立审校。Python 脚本只负责渲染页面、裁切插图和检查台账记录，不会生成译稿。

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
    └── lessons.md          # 常见重排问题及检查方法
```

技能入口是 `SKILL.md`。源码仓库可以直接安装；如果使用 `pdf-re-typeset.skill` 分发包，请在支持该格式的宿主中导入，或按 ZIP 格式解压。解压后已有 `pdf-re-typeset/` 顶层目录。

## 环境要求

- 支持 Agent Skills 的宿主，具备页面图像查看、用户交互和独立子代理调度能力。技能中的 `ask` 表示向用户提问，由宿主提供对应工具。
- Python 3.11+ 和 PyMuPDF 1.24.3+。两个脚本都使用 `import pymupdf`，不需要名为 `fitz` 的包。
- 排版只需所选引擎。XeLaTeX 不限定 TeX 发行版；本文的 XeLaTeX 构建示例还使用 `latexmk`。Typst 不需要 TeX Live 或 `latexmk`。字体和模板依赖见[排版说明](references/typesetting.md)。
- 用户有权使用的源 PDF、字体和模板。仓库不附带原书、字体二进制或第三方模板。

Python 环境不要求 `uv`。若没有已装好 PyMuPDF 的解释器，可用标准库 `venv` 建立独立环境：

```bash
python -m venv .venv
```

Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -m pip install "PyMuPDF>=1.24.3"
```

macOS / Linux：

```bash
.venv/bin/python -m pip install "PyMuPDF>=1.24.3"
```

后续命令中的 `python` 应替换为这个虚拟环境的解释器路径，或在激活环境后执行。Agent 也必须使用同一解释器。

## 安装到 Agent

1. 找到宿主文档指定的技能搜索目录。
2. 将仓库复制为该目录下的 `pdf-re-typeset/`，或把分发包解压到搜索目录。手动复制时，保留 `SKILL.md`、`LICENSE`、`scripts/` 和 `references/`；虚拟环境和重排产物不必复制。
3. 确认入口路径为 `<技能搜索目录>/pdf-re-typeset/SKILL.md`，再按宿主要求重新加载，检查能否找到 `pdf-re-typeset`。

安装目录名须与 `SKILL.md` 中的 `name: pdf-re-typeset` 一致。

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

1. 确认引擎、任务模式、模板和七类字体；用户已指定的选择不重复问。
2. 从少量代表页制作样张，用所选环境编译、目视检查，并请用户确认。
3. 样张通过后，逐页查看全书，建立内容清单，在台账中记录样张确认和各页盘点结果。
4. 逐章制作可编辑源码，插图裁切后立即独立复检；遇到样张未涵盖的版式，单独验证。
5. 默认分三轮串行审校：第一轮核对结构、文字、公式与数据；第二轮重算题目，核查代码、插图、术语和引用；第三轮逐页验收最终 PDF。
6. 交付第三轮验收过的同一份 PDF，以及源码、实际插图、构建说明和审校记录。

只根据页面图像识别内容，不使用 OCR，也不提取源 PDF 的文字层。普通中文正文相邻两行的基线距离为正文字号的 1.3 倍。正文、公式、表格和代码不能用截图代替。完整要求见 [SKILL.md](SKILL.md)。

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

`--round N` 检查第 1 至 N 轮的记录，**不会执行审校**；`--final` 检查全部轮次及最终 PDF 版本。刚初始化的台账不能通过检查，这是预期行为。

## 能力边界

- 检查器核对台账中登记的页码、内容项、制作者与审校者 ID、轮次时间、证据文件和部分文件哈希。记录通过检查，不代表代理确实独立审过原页，也不代表翻译或数学推导正确。
- 编译成功只说明能生成 PDF。交付前仍须逐页检查最终版本。
- 如果没有独立审校者、原页无法辨认、题目条件不足或缺少必要工具，应列明受影响的页码或项目及原因，保留未完成状态。
- 三轮覆盖全部十项审校职责，例题、习题仍须全量重算。这是本技能的工作流要求，不是 Agent Skills 格式规范要求。只有用户在启动时明确要求，才调整轮次安排。

## 许可与规范

本仓库的技能说明和脚本采用 [MIT 许可证](LICENSE)。原书、字体、依赖软件（包括 PyMuPDF 和排版引擎）及第三方模板的使用与分发，仍须遵守各自的许可条件。

格式依据：[Agent Skills 官方规范](https://agentskills.io/specification)。规范要求 `SKILL.md` 含 YAML frontmatter，至少声明 `name` 和 `description`；`scripts/`、`references/` 等资源目录按需提供。README 是仓库使用说明，不替代技能入口。

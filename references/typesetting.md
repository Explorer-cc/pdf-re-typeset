# 模板、七类字体与 1.3 倍行距

## 目录

- [模板选择](#模板选择)
- [七类字体](#七类字体)
- [行距定义](#行距定义)
- [XeLaTeX 配置](#xelatex-配置)
- [Typst 配置](#typst-配置)
- [样张和构建](#样张和构建)

## 模板选择

每次启动都通过 `ask` 确认模板。默认引擎 XeLaTeX，可选 Typst；模板选 ElegantBook 或基础简洁版式。已有本次明确选择则不重复问。

| 引擎 | ElegantBook | 基础简洁版式 |
|---|---|---|
| XeLaTeX | [ElegantLaTeX/ElegantBook](https://github.com/ElegantLaTeX/ElegantBook)，[CTAN](https://ctan.org/pkg/elegantbook)；使用实际安装的 `elegantbook.cls`，记录版本和哈希 | 原生 `book` / `article` 配合 `ctex`、`fontspec`、`unicode-math`；不加彩色盒子等装饰 |
| Typst | [Iorest/ElegantBook-Typst](https://github.com/Iorest/ElegantBook-Typst)；已核实提交 `b5c1e4b646749de0f77d31abc5ca84106f7274ac`，入口文件是 **`elegantbook.typ`**，不是本地改造工程的 `book.typ` | 原生 `set page`、`set text`、`set par` 和标题规则，无第三方大模板 |

Typst 移植版用法见该提交的 [中文示例](https://github.com/Iorest/ElegantBook-Typst/blob/b5c1e4b646749de0f77d31abc5ca84106f7274ac/elegantbook-cn.typ)：

```typst
#import "elegantbook.typ": *
#show: elegantbook.with(title: [书名], lang: "cn", color: "cyan")
```

这不是 `@preview/elegantbook` 包。该提交依赖 `@preview/showybox:2.0.4`，内部包含字体和 raw 代码块设置；须按已确认的七类字体修改项目内模板副本或覆盖相应规则，不能只更改正文后留下代码块的旧字体。不要直接拿本地 `Portfolio-Cookbook/book.typ` 当成上游同名 API。

模板来源可随用户选择调整，但必须记录固定发行版或 commit、依赖版本、实际文件哈希和修改。仅记录“TeX Live 2026”不足以锁定第三方模板版本。保留第三方许可证，不在本 skill 中捆绑模板和字体二进制。

## 七类字体

每项都选择具体家族名，逐项询问，不只问“中文字体是什么”。

| 配置键 | 字体角色 | 默认用途 |
|---|---|---|
| `cn_serif` | 中文宋体 | 正文 |
| `cn_sans` | 中文黑体 | 标题、强调 |
| `cn_kai` | 中文楷体 | 引文等区别性文本 |
| `latin_serif` | 西文衬线体 | 西文正文与数字 |
| `latin_sans` | 西文无衬线体 | 标题和无衬线文字 |
| `latin_mono` | 西文等宽体 | 代码、命令 |
| `math` | 数学字体 | 公式和符号 |

通过 `ask` 每次一个问题，直接请用户输入该角色的具体字体名称，不先展示候选列表。不使用 FontTools、`fc-list`、`typst fonts`、扫描字体目录或读取字体元数据来生成字体列表。用户已给出的本次选择不重复询问。配置后通过样张编译诊断与视觉检查核验所需常规、粗体、斜体字重及数学字形；缺字体、缺字或缺字重时，请用户提供正确名称、安装所需字体或明确替代方案，不能静默回退或伪造字重。Typst 的已声明中西文配对回退属于有意按字符覆盖，不等于允许回退到未确认的系统字体。

楷体不是仿宋；不得拿朱雀仿宋冒充楷体。西文无衬线也须单独确认，不能未经选择就借用中文黑体覆盖。等宽区域中的中文若原书确有内容，使用已确认的中文字体映射并检查对齐，不擅自加第八种字体。

下方使用当前环境可用字体示范语法，不代表未来项目的默认选择。项目中用用户确认的七项替换，并核对真实字重；未获得本次选择前不能直接套用。

## 行距定义

本 skill 将普通中文正文的 1.3 倍行距落实为：**基线距离 = 正文字号 × 1.3**。例如 11pt 正文对应 14.3pt。这是本工作流的明确约定，不声称所有排版软件对“1.3 倍”的默认解释都相同。

- TeX 的 `\baselineskip` 是基线间距。`\linespread{1.3}` 会再乘原有基线值，不保证得到字号的 1.3 倍。
- Typst 的 `par.leading` 是上下文字框之间的间隙；必须同时指定 `text.top-edge` 和 `text.bottom-edge`。不能仅写 `leading: 0.3em` 后假定所有字体框都正好 1em。
- [Typst 官方说明](https://typst.app/docs/reference/model/par/#parameters-leading)明确：`top-edge: 0.8em`、`bottom-edge: -0.2em`、`leading: 1em` 得到 2em 基线距离；这里将 leading 改成 0.3em，得到普通文本的 1.3em。
- 标题、脚注、代码和公式块可有各自样式。超高行内对象不能为了锁死基线而发生碰撞；必要时局部增距并登记、检查，或在不改变数学意义的前提下单独展示。

TeX 的 `pt` 是 1/72.27 英寸，Typst/PDF 的 `pt` 是 1/72 英寸；两者内部的 1.3 倍比例相同，但不能直接拿导出 PDF 的坐标数字与 TeX pt 比较。11 TeX pt 对应的 14.3 TeX pt 基线在 PDF 中约为 14.2466 点。如要求两引擎物理尺寸也一致，XeLaTeX 用 `bp` 显式指定正文及其基线尺寸，并保持 1.3 比例。

## XeLaTeX 配置

基础样例；ElegantBook 使用其类及 `chinesefont=custom` 后，应用对应字体设置。不要把 `\documentclass` 重复插入已有工程。

```latex
\documentclass[11pt]{book}
\usepackage[UTF8,fontset=none,heading=true]{ctex}
\usepackage{unicode-math}
\setCJKmainfont{Source Han Serif SC}
\setCJKsansfont{Source Han Sans SC}
\setCJKmonofont{Source Han Sans SC}
\setCJKfamilyfont{projectkai}{LXGW WenKai}
\setmainfont{EB Garamond}
\setsansfont{Arial}
\setmonofont{Consolas}
\setmathfont{STIX Two Math}
\ctexset{chapter/format=\Huge\sffamily\bfseries,
         section/format=\Large\sffamily\bfseries}
\newcommand{\projectquote}[1]{{\CJKfamily{projectkai}#1}}
% 模板设置之后重定义正文 normalsize，避免标题结束恢复旧行距。
\makeatletter
\renewcommand{\normalsize}{\@setfontsize\normalsize{11pt}{14.3pt}}
\makeatother
\AtBeginDocument{\linespread{1}\normalsize}
\begin{document}
中文正文与 English text。\par
\projectquote{楷体引文。}\par
\texttt{print(1 + 2)}
\[\symbf{x}^{\mathsf T}\symbf{x}=\sum_{i=1}^{n}x_i^2\]
\end{document}
```

普通段落进入时恢复 `\normalsize`；若模板另有 `setspace`、字号 hook 或章内局部行距，必须统一其配置并检查真实结果。不要只在导言区调用一次 `\fontsize`，让正文开始或标题切换后覆盖掉它。为不同正文字号计算对应基线值，不写固定的经验倍率。

## Typst 配置

基础样例；使用 ElegantBook 时，先挂模板，再在实际正文作用域应用这些规则，并处理模板内部的局部字体规则。

```typst
#let fonts = (
  cn-serif: "Source Han Serif SC", cn-sans: "Source Han Sans SC",
  cn-kai: "LXGW WenKai", latin-serif: "EB Garamond",
  latin-sans: "Arial", latin-mono: "Consolas", math: "STIX Two Math",
)
#set page(paper: "a4", margin: 22mm, numbering: "1")
#set text(font: (fonts.latin-serif, fonts.cn-serif), size: 11pt,
  lang: "zh", top-edge: 0.8em, bottom-edge: -0.2em)
#set par(leading: 0.3em, justify: true, first-line-indent: 2em)
#set heading(numbering: "1.1")
#show heading: set text(font: (fonts.latin-sans, fonts.cn-sans))
#show raw: set text(font: (fonts.latin-mono, fonts.cn-sans))
#show math.equation: set text(font: fonts.math)
#let project-quote(body) = text(font: (fonts.latin-serif, fonts.cn-kai), body)
中文正文与 English text。

#project-quote[楷体引文。]

`print(1 + 2)`

$ bold(x)^T bold(x) = sum_(i=1)^n x_i^2 $
```

独立公式中的中文说明应使用明确的中文文本样式，不依赖数学字体覆盖汉字。配置普通正文固定文字框后，额外检查重音、上下伸字母、罕见汉字与较高行内公式，不能为了数字合规牺牲可读性。

## 样张和构建

样张应覆盖七字体角色、粗斜体、混排、连续普通正文、上下标、向量、矩阵、图表和代码中源书实际存在的元素。渲染后目视确认，无缺字、回退、碰撞、图注串图；普通行距可用编译器布局信息或专用基线标记量测，不读取源 PDF 的文字层。

XeLaTeX 示例构建：`latexmk -xelatex -interaction=nonstopmode -halt-on-error -file-line-error main.tex`。
Typst 示例构建：`typst compile --font-path fonts main.typ main.pdf`；若没有项目字体目录，按实际环境去掉该参数，不能凭空声称字体已随工程提供。

图表优先置于例题装饰盒外，避免 LaTeX 浮动体在可分页盒内失效。绿皮书 `assets/ch02/manifest.md` 的 Stage D 记录了盒内 `captionof` / 分页冲突；不要复制旧的版本专属钩子补丁，更不要把 `captionof` 当成任何盒内都安全的通用办法。

# SCI Paper · 科研写作插件

从一个科学问题出发，在 Codex 中检索文献、整理证据、起草或润色英文论文，再核对稿件和审稿回复。插件沿用 [sci-paper 写作技能](SKILL.md)，提供九个只读工具、七个研究方向、可独立使用的离线词句库和论文模板。

*A Codex plugin for evidence-based scientific writing, citation checks and revision. Includes an offline bilingual phrase bank, journal templates and optional Crossref lookups.*

[下载完整 ZIP](https://github.com/LupinnHuang/sci-paper/archive/refs/heads/main.zip) · [写作方法](references/writing.md) · [论文润色](references/language.md) · [证据检查](references/evidence.md) · [文献到返修](references/publication.md) · [离线词句库](assets/wording.html) · [Word 模板](assets/SCI论文写作模板.docx)

## 安装插件

使用支持 `codex plugin` 的 Codex CLI。运行 `python --version` 确认当前命令指向 Python 3.10 或更高版本。期刊概览和 Markdown 模板两个工具另需 Node.js 18 或更高版本。无需 pip、npm 包或 API 密钥。GitHub 安装方式需要 Git。

```sh
codex plugin marketplace add LupinnHuang/sci-paper --ref main
codex plugin add sci-paper@lupinn-research
codex plugin list --marketplace lupinn-research --json
```

已经下载 ZIP 时，保留解压目录，在含 `.agents` 和 `.codex-plugin` 的仓库根目录将第一条命令改为 `codex plugin marketplace add .`。两种来源任选一种。安装后新开对话，选择 **SCI 论文写作** 或明确指定 `$sci-paper:sci-paper`。在已有个人版 `$sci-paper` 的机器上，带前缀的名称指向插件。

```text
$sci-paper:sci-paper 只润色这一段，检查改动前后的数值、单位、否定和引用是否一致。
$sci-paper:sci-paper 用公开关键词 Raman spectroscopy 检索 3 条候选文献，区分期刊论文和章节。
$sci-paper:sci-paper 核对 DOI 10.1038/nature14539 与题名 Deep learning、年份 2015 是否一致。
$sci-paper:sci-paper 把这封审稿信分项编号，对照修订稿拟英文回复。尚未完成的工作单列。
```

运行 `codex mcp list` 可检查本地服务 `sci-writing`。若系统只有 `python3` 命令，可在本地解压版的 [.mcp.json](.mcp.json) 中将 `command` 改成可用的 Python 解释器，再从该目录安装。Git 来源更新时先运行 `codex plugin marketplace upgrade lupinn-research`，在插件管理界面检查已安装版本。卸载用 `codex plugin remove sci-paper@lupinn-research`。仓库提供的是 Codex 本地插件，不要求将稿件上传到公开服务。

## 九个工具如何配合

| 任务 | 工具 | 可核查的输出 |
|---|---|---|
| 起草和润色 | `writing_guide` | 按节读取写作、语言、证据、期刊和返修指南 |
| 选词和句型 | `lookup_wording` | 中文意图、英文搭配、词形、句架及使用条件 |
| 查找候选文献 | `search_literature` | Crossref 书目、文献类型、年份和 DOI 链接 |
| 核对单条引文 | `verify_doi` | 登记题名、出版年份与本地比对结果 |
| 期刊与方向 | `journal_brief` | 输入方向和可选期刊代码，查看图序、证据与模板说明。不传方向可列出代码 |
| 准备空白稿 | `paper_template` | 可选理论、模型和补充材料的 Markdown 模板 |
| 投稿前检查 | `audit_manuscript` | 词数估计、占位符、可识别的引文缺项和重复 DOI，含行号 |
| 改稿前后核对 | `compare_revision` | 数值、单位、方向、限定词和引文的增减 |
| 审稿回复 | `review_tracker` | 漏答、重复、未定位、缺依据和仍属计划的事项 |

本地工具不改文件。写作和返修由 Codex 结合材料完成，按用户授权范围另存或修改文稿。工具只接收文本，不会自动读取 Word、PDF 或目录。先让助手读取获准使用的材料，再传入需要比较的文本。

**哪些内容会联网**　九个工具中仅 `search_literature` 和 `verify_doi` 访问 [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)。前者发送检索词与条数，后者仅发送 DOI。勿把未公开资料当成检索词。比对标题与年份在本机完成。Codex 模型处理、另行浏览原文或打开外部链接仍遵循各自的数据设置。保密项目请按所在单位的要求操作。

**如何理解结果**　元数据一致不能证明论文支持具体主张。应回到原始文献、图表、更正和补充材料。稿件工具能识别常见方括号数字引用、编号文献表及部分 LaTeX 引用命令。作者年份制、外部文献库、公式、词序调换及上下文含义需人工复核。按目标刊最新作者指南确认字数、格式与声明。

也可在仓库根目录直接运行下列命令。后两条需要自行提供 UTF-8 纯文本、Markdown 或 TeX 稿件。

```sh
python -B -X utf8 scripts/literature.py search "Raman spectroscopy" --limit 3
python -B -X utf8 scripts/literature.py verify 10.1038/nature14539 --title "Deep learning" --year 2015
python -B -X utf8 scripts/manuscript.py audit paper.md
python -B -X utf8 scripts/manuscript.py compare before.txt after.txt
```

## 从一个问题开始

假设一项研究把同一块布里的多个区域随机分进了训练集和测试集。论文应该写“能区分这些区域”，还是“能识别从未见过的布样”？

```text
$sci-paper:sci-paper 请根据样品表和分类结果，只写一段英文摘要，限 150 词。
先核对数据按布样还是按 ROI 划分。把不能由现有实验支持的说法单独列出。
```

如果没有独立布样验证，摘要就应限定在实际测试的对象上。每种研究方向都有类似的检查点，帮助作者在写作时区分测到了什么、哪些解释仍需验证。

## 从数据到英文表达

[分节写法](references/writing.md) 和 [英文表达与改稿](references/language.md) 整合了 22 份学术写作资料的要点，覆盖引言的研究缺口、文献转述、时态与语气、图表说明和结论边界。

- **核对结果。** 假设两批样品分别识别正确 18/20 和 40/80。按样品合并为 58/100，两个批次的准确率等权平均为 70%。写作时先说明分母和聚合方式。
- **精简英文。** 将 “We conducted an analysis of the spectra before calibration.” 改为 “We analyzed the spectra before calibration.”，保留校准前这一条件。原文指定了分析方法时也要保留方法名。

## 查词与选句，无需 PDF

下载并解压项目，双击 [assets/wording.html](assets/wording.html) 即可使用。这个页面自带检索数据，可以单独保存。支持中英文搜索、按栏目筛选和复制，无需联网或安装 Python。GitHub 文件页显示源代码，请下载后打开。

内置库按研究场景原创编排，共 **623 个不同词头、3,108 个不同搭配、150 条句型**。同一词头在不同语境下可有两条记录。例如 `synthesize` 在文献综述中指综合研究，在化学实验中指合成物质。每条句型都标明用途和使用条件。也可以直接在 GitHub 阅读三张表。

| 想解决的问题 | 可以打开 | 试搜 |
|---|---|---|
| 选动词、核对英美拼写或词形 | [通用学术词汇](references/academic.md) | `analysis`、`conduct an analysis` |
| 查专业搭配、缩写及中文对应 | [专业词汇](references/technical.md) | `spectra`、`置信区间`、`PCA` |
| 组织一句有证据支持的英文 | [论文句型](references/frames.md) | `研究缺口`、`图注`、`审稿回复` |

例如，研究只测试了训练布样中留出的新区域，且这些区域没有参与训练。检索 `S110` 后可以这样写。

> We tested the classifier on held-out regions of the same fabric specimens used for training. Its performance on new specimens remains unknown.

在 Codex 中可以直接问 `$sci-paper 如何用英文说明结果未达显著，但不能据此判断等效？`。也可在仓库根目录用 Python 3 标准库查询。

```bash
python -B -X utf8 scripts/wording.py validate
python -B -X utf8 scripts/wording.py "研究缺口" --kind frames --limit 3
python -B -X utf8 scripts/wording.py --section 光谱
```

内置库和第三方原表的条目、编号各自独立。仅核对 Pearson 搭配表或 AWL 词族表的原文与页码时，按[原表核对说明](references/handbooks.md)提供两个指定版本的 PDF 及可选依赖。

## 单独使用 Skill 或模板

### 只安装 Skill

不需要 MCP 工具时，解压后只将根目录的 `SKILL.md`、`agents/`、`references/`、`assets/` 和 `scripts/` 放入个人技能目录的 `sci-paper` 文件夹。不要覆盖已有私人改动。独立使用时可调用查词、文献、文本和模板命令，插件服务及插件集成测试需要完整仓库。

打开新对话，输入 `$sci-paper` 和任务。最好同时指定目标期刊、要写的章节、可用数据和字数。以下请求也适用于插件，使用时将名称替换成 `$sci-paper:sci-paper`。

```text
$sci-paper 只修改引言第二段。按科学问题归纳两条研究路线，保留原文献编号。
$sci-paper 根据这组拉曼谱图写 Results，分开陈述峰位变化、拟合误差和可能归属。
$sci-paper 检查仿真与实测是否混写。请先列问题和原文位置，不改文件。
```

### 直接使用模板

下载并解压 ZIP 后，打开 [离线网页](assets/SCI模板库与写作指南.html)，选择研究方向、目标刊和需要的章节，下载 Word 或 LaTeX。也可以直接编辑 [Word 范本](assets/SCI论文写作模板.docx)。范本默认采用显微高光谱分类场景。

网页在本地生成文件，无需安装依赖。访问外部资料链接时会联网。若使用 AI 助手处理未发表稿件，请先按所在单位和项目的数据管理要求确认材料的使用范围。

## 七个方向

| 方向 | 命令行代号 | 写作时优先核对 |
| --- | --- | --- |
| 显微高光谱与纺织品分类 | `hsi` | 独立样本、训练折内拟合、基线和误分类 |
| 微塑料颗粒识别 | `particles` | 玻片与封片剂空白、检出与正确识别的分母 |
| 超透镜与光谱器件 | `optics` | 效率定义、空间与光谱分辨率、仿真和实测 |
| 拉曼与红外光谱 | `vibration` | 校准漂移、谱峰拟合、残差与竞争归属 |
| 分析化学与定量校准 | `quant` | 基体、溯源、偏差、精密度及工作范围 |
| 物理机制与模型判别 | `physics` | 竞争模型、可辨识性、误差与适用范围 |
| 合成与结构表征 | `chemistry` | 批次、结构、纯度和性能证据 |

写作框架包括七句摘要、三段引言、三段实验、五段模型和总分式结论。按证据选用，句数、篇幅和文献年份比例均为起草参考。模板中的过去时和示例操作不代表实验已完成。

## 可选的模板命令行工具

需要 Node.js 18 或以上，无需安装 npm 包。在仓库根目录运行下列命令。输出文件写到仓库外，已有文件不会被覆盖。

```bash
node scripts/sci.cjs list
node scripts/sci.cjs brief vibration --journal SA
node scripts/sci.cjs sources Raman
node scripts/sci.cjs template hsi --journal AC --no-theory --out ../textile.docx
node scripts/sci.cjs template optics --english --out ../optics.tex
node scripts/sci.cjs template chemistry --no-model --no-si --out ../chemistry.md
node --test scripts/test.cjs
```

[工具说明](references/templates.md) 列出期刊代号和开关。修改网页生成器时，请审阅变更后同步更新 `scripts/sci.cjs` 里的 HTML SHA-256 值，重新生成默认 Word 范本，再运行测试。

## 插件验收

[插件清单](.codex-plugin/plugin.json)、[仓库安装目录](.agents/plugins/marketplace.json)、[技能入口](skills/sci-paper/SKILL.md) 和 [工具服务](scripts/paper_mcp.py) 复用仓库根目录中的资源。在完整仓库根目录运行下列离线测试。文献测试使用模拟记录，联网实测可用前面的 DOI 命令。

```sh
python -B -S -X utf8 -m unittest discover -s scripts -p "test_*.py"
node --test scripts/test.cjs
```

安装后可用一个小例子验收。让插件只检查 `The signal may increase at 8 GPa [2].` 改为 `The signal increases at 18 GPa [3].` 的差异。应指出压力值、引用号和推测语气发生变化，不能据此擅自确定哪一版正确。

## 维护内置库

在 `references` 的三张词句表中修改条目，保持各表编号连续。运行 `python -B scripts/build_wording.py` 刷新离线页，再用 `python -B -S scripts/test_wording.py` 检查表格、检索和网页数据一致性。增删词条后同步核对上方数量。

## 资料与许可

离线模板库含 68 条索引，按来源条目计数。其中 35 条标有开放许可依据，12 条是其他公开模板入口，21 条是写作、测量和报告参考。期刊收录、稿件类型、格式与声明要求可能变化，请在投稿前核对目标刊官网。

另有 [22 份写作资料的查阅索引](references/handbooks.md)。仓库不包含这些第三方 PDF。

本仓库的原创代码、写作指导与模板采用 [MIT 许可证](LICENSE)。资料库收录的第三方链接、期刊名称、原始论文和外部模板仍适用各自的权利与许可条款。

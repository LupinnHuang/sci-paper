# sci-paper · SCI 论文写作助手

用中文梳理论证，用英文起草论文。这个 Codex Skill 面向物理、化学与光谱学研究，能从实验记录、图表和已有稿件出发，写一个段落、检查一项结论，或生成一份可编辑的论文模板。

*A Chinese-guided Codex skill for drafting scientific manuscripts in English. Includes seven research tracks, a searchable offline vocabulary and sentence bank, and a template workbook.*

[下载项目 ZIP](https://github.com/LupinnHuang/sci-paper/archive/refs/heads/main.zip) · [分节写法](references/writing.md) · [英文表达与改稿](references/language.md) · [证据检查](references/evidence.md) · [离线词句库](assets/wording.html) · [资料索引与查词](references/handbooks.md) · [Word 模板](assets/SCI论文写作模板.docx)

## 从一个问题开始

假设一项研究把同一块布里的多个区域随机分进了训练集和测试集。论文应该写“能区分这些区域”，还是“能识别从未见过的布样”？

```text
$sci-paper 请根据样品表和分类结果，只写一段英文摘要，限 150 词。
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

## 两种用法

### 在 Codex 中使用

将整个仓库放在个人技能目录的 `sci-paper` 文件夹下，确保 `SKILL.md` 直接位于该文件夹内。使用 Git 可执行下面的命令。已有同名目录时先检查已有版本，避免覆盖个人修改。

**Windows PowerShell**

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
git clone https://github.com/LupinnHuang/sci-paper.git (Join-Path $base 'skills/sci-paper')
```

**macOS / Linux**

```bash
git clone https://github.com/LupinnHuang/sci-paper.git "${CODEX_HOME:-$HOME/.codex}/skills/sci-paper"
```

打开新对话，输入 `$sci-paper` 和任务。最好同时指定目标期刊、要写的章节、可用数据和字数。以下请求都可以直接改用。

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

## 维护内置库

在 `references` 的三张词句表中修改条目，保持各表编号连续。运行 `python -B scripts/build_wording.py` 刷新离线页，再用 `python -B -S scripts/test_wording.py` 检查表格、检索和网页数据一致性。增删词条后同步核对上方数量。

## 资料与许可

离线模板库含 68 条索引，按来源条目计数。其中 35 条标有开放许可依据，12 条是其他公开模板入口，21 条是写作、测量和报告参考。期刊收录、稿件类型、格式与声明要求可能变化，请在投稿前核对目标刊官网。

另有 [22 份写作资料的查阅索引](references/handbooks.md)。仓库不包含这些第三方 PDF。

本仓库的原创代码、写作指导与模板采用 [MIT 许可证](LICENSE)。资料库收录的第三方链接、期刊名称、原始论文和外部模板仍适用各自的权利与许可条款。

# sci-paper · SCI 论文写作助手

用中文梳理论证，用英文起草论文。这个 Codex Skill 面向物理、化学与光谱学研究，能从实验记录、图表和已有稿件出发，写一个段落、检查一项结论，或生成一份可编辑的论文模板。

*A Chinese-guided Codex skill for drafting scientific manuscripts in English. Includes seven research tracks, an offline workbook and an optional Node.js CLI.*

[下载项目 ZIP](https://github.com/LupinnHuang/sci-paper/archive/refs/heads/main.zip) · [分节写法](references/writing.md) · [英文表达与改稿](references/language.md) · [证据检查](references/evidence.md) · [资料索引与查词](references/handbooks.md) · [Word 模板](assets/SCI论文写作模板.docx)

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
- **按需查词。** [可选的 Python 工具](references/handbooks.md) 可用两份本地 PDF 查询 2,469 个编号搭配和 570 个词族，并返回原页。日常写作和生成模板无需安装此工具。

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

## 资料与许可

离线模板库含 68 条索引，按来源条目计数。其中 35 条标有开放许可依据，12 条是其他公开模板入口，21 条是写作、测量和报告参考。期刊收录、稿件类型、格式与声明要求可能变化，请在投稿前核对目标刊官网。

另有 [22 份写作资料的查阅索引](references/handbooks.md)。仓库不包含这些第三方 PDF。

本仓库的原创代码、写作指导与模板采用 [MIT 许可证](LICENSE)。资料库收录的第三方链接、期刊名称、原始论文和外部模板仍适用各自的权利与许可条款。

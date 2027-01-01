# 直接使用模板

用户只要空白模板时，可交付按研究内容生成的文件。用户要求写论文时，在当前稿件或约定的新稿中写入项目内容并核对证据。模板里的实验步骤和指标都是备选写法。纯英文模板也含未替换的占位符。

## 调用内置资料

路径均相对本技能。保持工作目录在项目中，将下方脚本路径替换为仓库根目录下 scripts/sci.cjs 的实际路径。从插件的 skills/sci-paper/ 入口向上两级到达插件根目录。使用本机 Node.js 18 或以上，无需安装 npm 包。以下示例使用 Windows PowerShell 和默认安装目录。

```powershell
$paper = Join-Path $HOME '.codex\skills\sci-paper\scripts\sci.cjs'
node $paper list
node $paper brief vibration --journal SA
node $paper sources AC
node $paper sources "Raman"
node $paper template hsi --journal AC --no-theory --out '.\显微高光谱论文模板.docx'
node $paper template optics --english --out '.\器件论文模板.tex'
node $paper template chemistry --no-model --no-theory --no-si --out '.\合成与表征模板.md'
```

- 研究方向依次为 hsi、particles、optics、vibration、quant、physics、chemistry。brief 输出拟题、七句摘要、实验检查点、图表顺序和对应资料编号。具体正文按项目重写。
- 期刊代码由 list 列出。none 为通用稿，AC 为 Analytical Chemistry，JP 为 J. Phys. Chem. A，SA 为 Spectrochimica Acta A，VS 为 Vibrational Spectroscopy，AP 为 Applied Spectroscopy，AN 为 Analyst，JA 为 JAAS，JO 为 J. Org. Chem.，O 为 Optica 通用稿。其他刊可用通用稿再按官方稿约调整。
- template 默认包含中文提示、理论、独立模型章和 SI。按实际研究选用 --english、--no-theory、--no-model、--no-si。--no-model 仍保留必要的分析段。TeX 的中文提示只写入注释。省略 --out 则只向终端输出 Markdown。指定输出时只新建文件，父目录须已存在，避免覆盖原稿。
- sources 检索 68 条资料，精确编号优先，其余关键词可以空格组合。索引包含 35 条有明确许可依据的模板与代码包、12 条其他模板入口、21 条指南与报告资料。按实际文件核对许可和期刊要求，不能由此推断所有期刊均在 SCIE 或都接收某个格式。
- 如无 Node 可直接用 assets 下的离线网页，或以 Word 文件为起点。生成器仅读取技能自带并校验过的固定网页，不执行用户另传的 HTML。不要把稿件写入技能目录。

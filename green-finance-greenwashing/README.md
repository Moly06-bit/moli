# green-finance-greenwashing · 绿色金融试验区政策与企业漂绿

以 2017 年绿色金融改革创新试验区（浙江、江西、广东、贵州、新疆、甘肃）为准自然实验，
考察政策是否诱发企业「漂绿」。样本为 2009–2024 年 A 股上市公司，全样本 11,813 个公司—年
观测（非国有企业 5,355、国有企业 6,458）。

## 主要结论

| 结论 | 关键估计 |
|---|---|
| 全样本平均效应 | DID = 0.0616（p = 0.457），不显著 |
| 产权交互模型 | DID = 0.2093**（p = 0.036）；DID×SOE = −0.3016**（p = 0.032） |
| 非国企基准 | DID = 0.3155***（p = 0.007）；行业×年份 FE 下 0.2841** |
| 结构分解 | ESG 披露 0.0586（不显著）；真实 ESG 表现 −0.2569***（p = 0.005） |
| 主机制 | DID×ESGgap = 0.2852***（非国企）/ 0.2528***（全样本） |
| 融资约束 | SA/KZ/FC/WW 交互项一致为负，仅 WW 边际显著 → 「政策可及性」而非「资金压力」 |
| 空间溢出 | W_DIDp：企业 SDID 0.1824**、SAR-RE 0.2460**、SAR-FE 0.2184**；ρ 不显著（Wald p = 0.645） |
| 平行趋势 | 政策前联合 F = 0.2625（p = 0.9335），通过 |

## 文件清单

| 文件 | 说明 |
|---|---|
| `绿色金融政策与企业漂绿_实证报告.html` | 完整论文报告（10 张三线表、图 1、九节正文），浏览器打开或打印为 PDF |
| `绿色金融政策与企业漂绿_实证报告.docx` | Word 可提交版（原生三线表、内嵌图） |
| `绿色金融政策与企业漂绿_实证报告.md` | GitHub 可直接渲染的 Markdown 版 |
| `fig1_parallel_trend.png` / `.svg` | 平行趋势与动态效应图（位图 / 矢量） |
| `run_all.do` | 一键复现 4 个 Stata 脚本 |
| `00_progs.do` ~ `04_spatial.do` | 数据清洗、基准/机制/异质性、空间面板脚本 |
| `*.log` | Stata/SE 18.0 运行日志 |
| `desc.csv` / `results_*.csv` / `event_study.csv` / `hetero_tests.csv` | 描述统计与全部回归结果 |
| `build_report.py` | 由结果 CSV 重建 HTML / DOCX / MD / SVG（仅 Python 标准库） |

## 复现

1. Stata/SE 18.0 批处理运行 `run_all.do`（或依次运行 `01_prep.do` → `02_final.do` →
   `03_mech_hetero.do` → `04_spatial.do`）。
2. `python build_report.py` 由 CSV 结果重建报告与矢量图。

原始 `.dta` 数据因体积与许可原因未随仓库上传。命令约束：本机未安装
`reghdfe` / `esttab` / `xsmle`，双向固定效应使用 `areg absorb(stkcd)` + `i.year`，
空间面板使用官方 `spxtregress` + `spmatrix spfrommata`，结果经自定义 `postfile`
程序导出。环境：Stata/SE 18.0，Python 3.13。

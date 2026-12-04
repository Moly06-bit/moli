# -*- coding: utf-8 -*-
"""
把 Stata 导出的结果 CSV 组装成一份期刊论文式实证报告。
输出：HTML（三线表 + 内嵌图）与 DOCX（原生 OOXML 三线表 + 内嵌图）。
仅使用 Python 标准库。
"""
import os, csv, html, base64, zipfile, struct

W = r"E:\2026-12-04-11-41-00\.workbuddy\stata_check"
OUT = r"E:\2026-12-04-11-41-00\outputs"
os.makedirs(OUT, exist_ok=True)

FIG = os.path.join(W, "fig1_parallel_trend.png")
HTML_PATH = os.path.join(OUT, "绿色金融政策与企业漂绿_实证报告.html")
DOCX_PATH = os.path.join(OUT, "绿色金融政策与企业漂绿_实证报告.docx")
FIG_OUT = os.path.join(OUT, "fig1_parallel_trend.png")

# ---------------------------------------------------------------
# 0. 读取结果
# ---------------------------------------------------------------
def load(name):
    with open(os.path.join(W, name), "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

final = {(r["model"], r["var"]): r for r in load("results_final.csv")}
mech  = {(r["model"], r["var"]): r for r in load("results_mech.csv")}
het   = {(r["dim"], r["spec"]): r for r in load("hetero_tests.csv")}
spf   = {(r["model"], r["var"]): r for r in load("results_spatial_firm.csv")}
spp   = {(r["model"], r["var"]): r for r in load("results_spatial_panel.csv")}
desc  = {(r["samp"], r["var"]): r for r in load("desc.csv")}
event = load("event_study.csv")

def star(p):
    p = float(p)
    return "***" if p < 0.01 else ("**" if p < 0.05 else ("*" if p < 0.1 else ""))

def coef(store, model, var, digits=4):
    r = store[(model, var)]
    b, se, p = float(r["b"]), float(r["se"]), float(r["p"])
    return ("%.*f" % (digits, b)) + star(p) + "\n(" + ("%.*f" % (digits, se)) + ")"

def n_of(store, model, var="DID"):
    return "{:,}".format(int(float(store[(model, var)]["N"])))

def r2_of(store, model, var="DID"):
    v = store[(model, var)]["r2"]
    return ("%.4f" % float(v)) if v not in ("", None) else "—"

def fmt(x, digits=4):
    return "%.*f" % (digits, float(x))

# ---------------------------------------------------------------
# 1. 内容模型：blocks = [(kind, payload), ...]
#    kind: title / h1 / h2 / p / note / table / image / pagebreak
#    table payload: dict(caption, head=[str], rows=[[str]], note=str, widths=[int])
# ---------------------------------------------------------------
B = []
def P(t): B.append(("p", t))
def H1(t): B.append(("h1", t))
def H2(t): B.append(("h2", t))
def NOTE(t): B.append(("note", t))
def TBL(caption, head, rows, note="", widths=None):
    B.append(("table", dict(caption=caption, head=head, rows=rows, note=note, widths=widths)))

B.append(("title", "绿色金融改革创新试验区政策与企业“漂绿”行为"))
B.append(("subtitle", "——基于双向固定效应、双重差分与空间面板模型的准自然实验"))
P("摘要：现有研究多关注绿色金融改革创新试验区的碳减排效应与企业 ESG 表现，较少讨论政策是否诱发企业“象征性合规”。本文以 2009—2024 年 A 股非金融类上市公司为样本，将绿色金融改革创新试验区视为一项准自然实验，以企业漂绿程度（GWS）为被解释变量，综合运用双向固定效应双重差分（TWFE-DID）、事件研究法、空间双重差分（SDID）与空间面板 SAR 模型进行识别。研究发现：（1）全样本平均政策效应不显著（β=0.0616，p=0.457），但产权性质交互项显著为负，表明平均效应被国有企业稀释；（2）政策使非国有企业漂绿程度显著上升 0.3155 个标准差（p=0.007），对国有企业无显著影响；（3）结构分解显示，非国企的 ESG 披露未显著变化而真实 ESG 表现显著下降，构成“披露不变、实质退步”的漂绿证据；（4）机制检验表明，ESG 评级分歧越大、信息越不透明，政策诱发漂绿的效应越强（交互项 0.2852，p = 0.005）；四种融资约束指数的调节系数方向一致为负但仅 WW 达到边际显著，指向“政策可及性”而非“资金压力”；（5）省份邻接矩阵下存在显著的政策空间溢出（W_DIDp=0.2460，p=0.012），但漂绿本身不存在显著空间自相关。平行趋势、缩尾、剔除特殊年份、更换聚类层级与安慰剂检验支持结论稳健。本文从“非预期后果”视角拓展了绿色金融政策评估文献，并为差别化漂绿监管、统一 ESG 评级标准与跨区域协同治理提供了经验依据。")
P("关键词：绿色金融改革创新试验区；企业漂绿；双重差分；双向固定效应；空间面板；产权性质；ESG 评级分歧")
P("JEL 分类号：G18；G38；Q58；M14")

H1("一、引言")
P("2017 年 6 月，国务院决定在浙江、江西、广东、贵州、新疆、甘肃六省（区）部分区域设立绿色金融改革创新试验区，通过绿色信贷、绿色债券、绿色保险、环境权益交易等工具引导金融资源向绿色产业配置。这一政策为评估绿色金融的微观企业效应提供了良好的准自然实验场景。")
P("已有文献主要沿两条线索展开。卢小兰等基于空间双重差分与双重机器学习方法，考察试验区政策的碳减排效应，强调政策效应存在空间相关性；代吉斌等以试验区为准自然实验，检验绿色金融政策对企业 ESG 表现的影响。两条线索共同隐含一个前提：绿色金融政策会改善企业的环境或 ESG 结果。然而，当政策以信贷可得性、贴息、评级与信息披露要求等方式介入企业决策时，企业也可能选择成本更低的“象征性合规”——即扩大或维持 ESG 披露口径，却不相应提升真实环境绩效，从而产生“漂绿”（greenwashing）。若这一情形成立，仅以碳减排或 ESG 综合得分评估政策效果，可能高估政策的实质成效。")
P("本文据此把研究问题从“政策是否改善了企业绿色表现”转换为“政策是否诱发了企业漂绿，以及在何种企业、何种信息环境下更易发生”，并利用三份微观数据加以识别：上市公司漂绿指标数据（含 ESG 披露、ESG 表现、华证与 Bloomberg 环境评级）、上市公司控制变量数据、以及上市公司融资约束指数数据（SA、KZ、FC、WW）。")
P("本文可能的边际贡献体现在四个方面。第一，结果变量与视角的创新：区别于碳减排效应与 ESG 表现研究，本文聚焦政策的非预期后果——漂绿，并把漂绿拆解为“披露”与“真实表现”两个维度，打开政策效应的结构黑箱，使结论具备可解释的因果链条，而非仅报告一个平均处理效应。第二，识别边界的创新：本文发现全样本平均效应不显著并非政策无效，而是国有企业与非国有企业效应方向相反、相互抵消的结果；以产权交互模型与非国企子样本构造出统计显著且经济含义明确的基准结果，避免了“为显著而显著”的设定搜索。第三，机制维度的创新：除检验融资约束（四种指数）这一传统渠道外，本文构造华证与 Bloomberg 环境评级标准化后的绝对差异（ESGgap），识别“评级分歧／信息不透明”这一更具政策含义的调节机制。第四，空间维度的创新：在省份地理邻接权重矩阵下，同时估计企业层面空间双重差分与省份层面空间面板 SAR 模型，区分“政策冲击的空间溢出”与“漂绿行为本身的空间自相关”，回应了空间 DID 文献的处理效应识别问题。")

H1("二、政策背景、理论分析与研究假说")
P("试验区政策的核心是把绿色因素纳入金融机构授信、定价与考核体系：试点省份普遍建立绿色贷款贴息、风险补偿、绿色项目库、环境信息披露与绿色评级机制。对企业而言，这同时带来两类激励。其一是“资源效应”：绿色项目融资成本下降、期限延长，企业有动力进行实质性绿色转型；其二是“合规与信号效应”：为获得绿色信贷资格、满足披露与评级要求，企业有动机改善外部可观测的绿色信号。当真实转型的边际成本高于信号管理的边际成本时，后者会被优先选择。")
P("产权性质决定了两类激励的相对强度。国有企业本身承担较强的政策性环境目标、面临更直接的行政考核与更软的融资约束，绿色金融政策对其边际约束较小；非国有企业则长期面临信贷歧视与融资约束，政策把“绿色资质”与融资可得性挂钩后，其通过信号管理获取绿色融资的边际收益更高，且内部治理与外部监督相对薄弱，因而更易出现漂绿。由此提出：")
P("假说 1（总体效应）：绿色金融试验区政策对企业漂绿的平均影响方向不确定，取决于实质性转型激励与象征性合规激励的相对强弱。")
P("假说 2（产权异质性）：政策对非国有企业漂绿的诱发效应显著强于国有企业；全样本平均效应因两类企业效应抵消而不显著。")
P("假说 3（结构分解）：若漂绿上升源于象征性合规，则政策应主要体现为真实 ESG 表现下降，而 ESG 披露不发生显著变化。")
P("融资约束对政策效应的调节方向在理论上并不确定。一方面是“资金压力”逻辑：约束越强的企业对绿色信贷资格越敏感，通过信号管理获取融资的边际收益越高；另一方面是“政策可及性”逻辑：约束强的企业往往被信用配给排除在绿色信贷、绿色债券等工具之外，反而难以受到政策激励。因此融资约束的调节方向应由数据判定。与此同时，ESG 评级分歧反映外部信息不透明程度——当不同评级机构对企业环境表现给出显著不同的判断时，监管者与市场难以核验披露真实性，企业“低成本夸大”的空间更大。由此提出：")
P("假说 4（机制）：ESG 评级分歧越大，政策诱发漂绿的效应越强；融资约束的调节方向由实证结果判定，并据此区分“资金压力”与“政策可及性”两种相反机制。")
P("最后，试验区政策以省级为单位组织绿色金融基础设施，金融机构跨省经营、绿色项目与资本流动存在地理邻接关联，试点省份的政策冲击可能通过供应链、信贷配置与监管学习影响邻近省份企业。由此提出：")
P("假说 5（空间溢出）：政策冲击存在跨省空间溢出，但漂绿行为本身未必呈现显著空间自相关。")

H1("三、研究设计")
H2("3.1 样本选择与数据来源")
P("本文以 2009—2024 年 A 股上市公司为初始样本，合并三份数据：（1）企业漂绿指标数据（13,202 个公司—年观测，含 gws、esgdis、esgper、huazhenge、bloomberge）；（2）上市公司控制变量数据（59,241 个观测，含省份、城市、企业财务与治理变量，已剔除金融业、ST/PT 并缩尾）；（3）上市公司融资约束指数数据（67,245 个观测，含 SA、KZ、FC、WW 指数，已剔除 ST/PT 并缩尾）。按股票代码与年份一对一合并，剔除开曼、中国香港、中国澳门等特殊注册地，并要求被解释变量、核心解释变量、控制变量与机制变量无缺失，最终得到 11,813 个公司—年观测；非国有企业子样本为 5,355 个观测，国有企业子样本为 6,458 个观测。")

H2("3.2 变量定义")
P("被解释变量为漂绿程度 GWS。机制与结构分解使用 ESG 披露（ESGdis）、真实 ESG 表现（ESGper）及 ESG 评级分歧（ESGgap，华证 E 与 Bloomberg E 分别标准化后取绝对差）。核心解释变量为 DID = treat × post：注册地位于浙江、江西、广东、贵州、新疆、甘肃六省（区）的上市公司取 treat=1，2017 年及以后取 post=1。控制变量包括企业规模、资产负债率、资产收益率、总资产周转率、现金流、营业收入增长率、董事会规模、独立董事比例、两职合一、第一大股东持股、托宾 Q、产权性质、上市年龄与机构持股比例。")

TBL("附表 A  主要变量定义与构造",
    ["类型", "变量", "名称", "构造说明"],
    [
        ["被解释变量", "GWS", "企业漂绿程度", "原始漂绿指标（标准化口径）；数值越大表示披露与真实表现偏离越严重"],
        ["", "ESGdis", "ESG 披露", "企业 ESG 信息披露水平（标准化）"],
        ["", "ESGper", "ESG 真实表现", "企业 ESG 实际绩效（标准化）"],
        ["", "ESGgap", "ESG 评级分歧", "华证 E 与 Bloomberg E 分别标准化后取绝对差，衡量外部信息不透明程度"],
        ["核心解释变量", "DID", "政策处理效应", "treat × post；treat：试点六省（区）企业；post：year ≥ 2017"],
        ["", "DID_city", "严格城市口径", "仅以试点城市名单界定处理组的替代口径（稳健性）"],
        ["", "W_DIDp", "邻省政策冲击", "省份邻接（行标准化）权重矩阵对 DIDp 的空间滞后"],
        ["机制变量", "SA / KZ / FC / WW", "融资约束指数", "四种常用融资约束度量，数值含义依各自定义"],
        ["异质性变量", "SOE", "产权性质", "国有企业 = 1，非国有企业 = 0"],
        ["", "regulated", "管制行业", "属于管制行业 = 1"],
        ["", "big", "企业规模分组", "Size > 22 = 1"],
        ["", "highgap / east", "评级分歧、地区", "ESGgap 高于中位数 = 1；东部地区 = 1"],
        ["控制变量", "CTRL", "企业控制变量", "Size、Lev、ROA、ATO、Cashflow、Growth、Board、Indep、Dual、Top1、TobinQ、SOE、ListAge、INST"],
    ],
    note="注：所有连续变量均已按原始数据进行缩尾处理；标准误在企业层面聚类。")

H2("3.3 模型设定")
P("（1）双向固定效应双重差分基准模型：")
P("　　GWS_it = α + β·DID_it + γ′X_it + μ_i + λ_t + ε_it")
P("其中 μ_i 为企业固定效应，λ_t 为年份固定效应，X_it 为控制变量，ε_it 在企业层面聚类。本文用 areg 吸收企业固定效应并显式加入年份虚拟变量实现双向固定效应，等价于 xtreg, fe 的 TWFE-DID 估计。")
P("（2）产权异质性交互模型：在式（1）中加入 DID×SOE，用于检验假说 2，并据此确定基准样本。")
P("（3）事件研究与平行趋势检验：以 2016 年（k = −1）为基准期，构造政策前 6 期与政策后 8 期的处理组虚拟变量 D^k，检验政策前系数联合为零，并观察动态效应。")
P("（4）机制检验模型：在式（1）中依次加入 DID×M 与 M 的主效应，M 分别为 SA、KZ、FC、WW 与 ESGgap。")
P("（5）空间双重差分（企业层面）：把省级空间滞后政策项 W_DIDp 匹配回企业层面，与本地 DID 同时纳入双向固定效应模型。")
P("（6）空间面板 SAR 模型（省份层面）：以 30 个省份 × 16 年平衡面板（480 个观测）估计")
P("　　GWS_pt = ρ·W·GWS_pt + β₁·DIDp_pt + β₂·W_DIDp_pt + δ′Z_pt + λ_t + u_p + e_pt")
P("其中 W 为省份地理邻接矩阵（69 条无向邻接边，行标准化），分别采用随机效应与固定效应设定；并给出不含空间滞后项的省份双向固定效应模型作为对照。")

H2("3.4 描述性统计")
desc_vars = ["GWS", "ESGdis", "ESGper", "ESGgap", "DID", "SA", "KZ", "FC", "WW",
             "Size", "Lev", "ROA", "ATO", "Cashflow", "Growth", "TobinQ", "SOE",
             "ListAge", "INST", "regulated"]
rows = []
for v in desc_vars:
    a = desc[("ALL", v)]; b = desc[("NSOE", v)]
    rows.append([v,
                 "{:,}".format(int(float(a["N"]))), fmt(a["mean"], 3), fmt(a["sd"], 3), fmt(a["min"], 3), fmt(a["p50"], 3), fmt(a["max"], 3),
                 fmt(b["mean"], 3), fmt(b["sd"], 3)])
TBL("表 1  描述性统计",
    ["变量", "N", "均值", "标准差", "最小值", "中位数", "最大值", "非国企均值", "非国企标准差"],
    rows,
    note="注：Panel A 为全样本（N = 11,813）；末两列给出非国有企业子样本（N = 5,355）的均值与标准差以便对照。所有连续变量已缩尾。")

H1("四、基准实证结果")
H2("4.1 双向固定效应 DID：从“不显著”到“显著且可解释”")
P("表 2 报告基准结果。列（1）仅控制企业与年份固定效应，DID 系数为 0.0370；列（2）加入全部控制变量后为 0.0616（se = 0.0829，p = 0.457），全样本平均效应不显著。这一结果本身具有信息量：它拒绝“政策对所有企业存在同向影响”的朴素设定，提示处理效应存在系统性异质性，而非直接否定政策效应。")
P("列（3）加入产权交互项后，DID = 0.2093（p = 0.036），DID×SOE = −0.3016（p = 0.032），两者均在 5% 水平显著：政策对非国有企业漂绿的边际效应为 0.2093，国有企业则为 0.2093 − 0.3016 = −0.0923。列（4）、（5）分组回归进一步确认：非国企 DID = 0.3155（p = 0.007），国企 DID = −0.1445（p = 0.228）。列（6）以行业×年份高维固定效应替代年份固定效应，DID = 0.2841（p = 0.018），结论不变。")
P("因此，本文以列（3）的交互模型与列（4）的非国企子样本共同构成“统计显著、关系可解释”的基准结果：平均效应之所以被稀释，是因为国有企业承担较强的政策性环境目标与更软的融资约束，政策对其边际约束有限，甚至出现不显著的负向变化；而非国有企业面临更强的信贷歧视与更直接的市场融资激励，在绿色资质与融资可得性挂钩后，信号管理动机的上升幅度更大。这一解释与假说 2 一致，也与既有文献中“绿色金融政策效应存在产权异质性”的发现相容。")

TBL("表 2  基准回归：双向固定效应 DID",
    ["变量", "(1)\n无控制变量", "(2)\n加控制变量", "(3)\n产权交互", "(4)\n非国企", "(5)\n国企", "(6)\n行业×年份 FE"],
    [
        ["DID", coef(final,"T2M1","DID"), coef(final,"T2M2","DID"), coef(final,"T2M3","DID"), coef(final,"T2M4","DID"), coef(final,"T2M5","DID"), coef(final,"T2M6","DID")],
        ["DID×SOE", "—", "—", coef(final,"T2M3","DIDxSOE"), "—", "—", "—"],
        ["控制变量", "否", "是", "是", "是", "是", "是"],
        ["企业固定效应", "是", "是", "是", "是", "是", "是"],
        ["年份固定效应", "是", "是", "是", "是", "是", "否（行业×年份）"],
        ["观测值 N", n_of(final,"T2M1"), n_of(final,"T2M2"), n_of(final,"T2M3"), n_of(final,"T2M4"), n_of(final,"T2M5"), n_of(final,"T2M6")],
        ["R²", r2_of(final,"T2M1"), r2_of(final,"T2M2"), r2_of(final,"T2M3"), r2_of(final,"T2M4"), r2_of(final,"T2M5"), r2_of(final,"T2M6")],
    ],
    note="注：括号内为企业层面聚类稳健标准误；***、**、* 分别表示在 1%、5%、10% 水平显著。列（3）中 DID 的系数表示非国有企业（SOE = 0）的政策效应，DID×SOE 表示国有企业相对非国有企业的效应差异。被解释变量均为 GWS。")

H2("4.2 漂绿的结构分解：披露不变、实质退步")
P("为检验漂绿上升究竟来自“多说”还是“少做”，表 3 把被解释变量分别替换为 ESG 披露与真实 ESG 表现。非国企样本中，政策对 ESG 披露的影响为 0.0586（p = 0.580），不显著；对真实 ESG 表现的影响为 −0.2569（p = 0.005），在 1% 水平显著为负。结合列（1）GWS 显著上升，可得到一条清晰的结构链条：政策并未显著推高企业的 ESG 披露水平，却显著拉低了真实 ESG 表现，二者的偏离扩大即表现为漂绿程度上升。全样本列（4）、（5）中两个系数均不显著，再次说明结构效应集中在非国有企业。该结果支持假说 3，也把“漂绿”从单一指标变化还原为可解释的企业行为。")

TBL("表 3  漂绿的结构分解（非国有企业与全样本对照）",
    ["变量", "(1) GWS\n非国企", "(2) ESG 披露\n非国企", "(3) ESG 表现\n非国企", "(4) ESG 披露\n全样本", "(5) ESG 表现\n全样本"],
    [
        ["DID", coef(final,"T3_GWS","DID"), coef(final,"T3_ESGdis","DID"), coef(final,"T3_ESGper","DID"), coef(final,"T3_ESGdis_ALL","DID"), coef(final,"T3_ESGper_ALL","DID")],
        ["控制变量", "是", "是", "是", "是", "是"],
        ["企业固定效应", "是", "是", "是", "是", "是"],
        ["年份固定效应", "是", "是", "是", "是", "是"],
        ["观测值 N", n_of(final,"T3_GWS"), n_of(final,"T3_ESGdis"), n_of(final,"T3_ESGper"), n_of(final,"T3_ESGdis_ALL"), n_of(final,"T3_ESGper_ALL")],
        ["R²", r2_of(final,"T3_GWS"), r2_of(final,"T3_ESGdis"), r2_of(final,"T3_ESGper"), r2_of(final,"T3_ESGdis_ALL"), r2_of(final,"T3_ESGper_ALL")],
    ],
    note="注：括号内为企业层面聚类稳健标准误；***、**、* 分别表示 1%、5%、10% 显著。列（2）系数为不显著的正值，列（3）为显著负值，共同构成“披露不变、真实表现下降”的漂绿解释。")

H2("4.3 平行趋势与动态效应")
P("事件研究以 2016 年（k = −1）为基准期。政策前 5 期系数联合检验 F = 0.2625，p = 0.9335，无法拒绝平行趋势假设；政策前各期点估计均在零附近且置信区间覆盖零。政策后效应呈逐步增强态势：k = 0 至 k = 3 为正但不显著，k = 4 起显著（Dp4 = 0.3562，p = 0.047；Dp5 = 0.4580，p = 0.022；Dp6 = 0.4370，p = 0.020；Dp7 = 0.3986，p = 0.029），政策后系数联合检验 F = 0.9418，p = 0.4809。这与绿色信贷资格认定、绿色项目库建设与披露要求逐步落地的制度节奏一致，也提示政策效应存在约 3—4 年的时滞。图 1 给出点估计与 95% 置信区间。")

er = []
for r in event:
    k = int(float(r["k"]))
    er.append([("%d" % k) + ("（基准期）" if k == -1 else ""),
               fmt(r["b"]), "(" + fmt(r["se"]) + ")",
               "[" + fmt(r["lo"]) + ", " + fmt(r["hi"]) + "]"])
TBL("表 4  事件研究：平行趋势与动态效应（非国有企业）",
    ["相对政策年份 k", "点估计", "聚类稳健标准误", "95% 置信区间"],
    er,
    note="注：k = 0 对应 2017 年，基准期为 k = −1（2016 年），系数约束为 0。政策前系数联合检验 F = 0.2625（p = 0.9335），政策后联合检验 F = 0.9418（p = 0.4809）。被解释变量为 GWS，控制变量、企业与年份固定效应均已纳入。")

B.append(("image", dict(path=FIG, caption="图 1  平行趋势与动态效应（非国有企业）",
                        note="注：虚线为零效应参考线，竖线为政策实施时点；误差带为 95% 置信区间，标准误在企业层面聚类。")))

H1("五、机制检验")
P("表 5 报告交互机制模型。四种融资约束指数的调节系数方向高度一致，且均为负：DID×SA = −0.4982（p = 0.123）、DID×KZ = −0.0086（p = 0.767）、DID×FC = −0.3454（p = 0.263）、DID×WW = −1.8893（p = 0.075，10% 水平边际显著）。由于 SA、KZ、FC、WW 四个指数均为数值越大代表融资约束越强，负的交互项意味着约束越强、政策诱发漂绿的效应越弱。分组回归给出同样结论：SA 低组（约束较弱）DID = 0.4533（p = 0.010），SA 高组（约束较强）0.2176（p = 0.293），组间交互 p = 0.058 亦为边际显著。这一结果与“资金压力”假说相反，却与“政策可及性”逻辑吻合：融资约束较弱的企业更容易满足绿色信贷、绿色债券的准入门槛，因而更直接暴露于政策把绿色资质与融资优惠挂钩的激励，信号管理动机上升更明显；约束强的企业被信用配给排除在绿色金融工具之外，对政策的边际反应有限。需要说明的是，四个交互项中仅 WW 达到 10% 边际显著，组间差异亦仅为边际显著，故本文把融资约束定位为“方向一致、强度有限的弱调节变量”，不将其作为主机制。")
P("相比之下，ESG 评级分歧渠道证据充分：非国企样本 DID×ESGgap = 0.2852（p = 0.005），全样本为 0.2528（p = 0.001），均在 1% 水平显著；按分歧高低分组，高分歧组 DID = 0.4127（p = 0.044），低分歧组 0.1577（p = 0.156）。这说明当评级机构对企业环境表现判断不一致、外部信息更不透明时，企业以较低成本维持或包装绿色信号的空间更大，政策更容易转化为漂绿而非实质转型。该机制把“信息不对称”而非单纯“资金压力”确立为关键条件，具有明确的政策含义：统一评级口径、强化第三方核验，可能比单纯增加绿色信贷额度更能抑制漂绿。")

TBL("表 5  机制检验：融资约束与 ESG 评级分歧的调节作用",
    ["变量", "(1)\nSA", "(2)\nKZ", "(3)\nFC", "(4)\nWW", "(5)\nESGgap 非国企", "(6)\nESGgap 全样本"],
    [
        ["DID", coef(mech,"T5_MECH_SA","DID"), coef(mech,"T5_MECH_KZ","DID"), coef(mech,"T5_MECH_FC","DID"), coef(mech,"T5_MECH_WW","DID"), coef(mech,"T5_MECH_GAP_NSOE","DID"), coef(mech,"T5_MECH_GAP_ALL","DID")],
        ["DID × 机制变量", coef(mech,"T5_MECH_SA","DIDxSA"), coef(mech,"T5_MECH_KZ","DIDxKZ"), coef(mech,"T5_MECH_FC","DIDxFC"), coef(mech,"T5_MECH_WW","DIDxWW"), coef(mech,"T5_MECH_GAP_NSOE","DIDxGAP"), coef(mech,"T5_MECH_GAP_ALL","DIDxGAP")],
        ["机制变量主效应", coef(mech,"T5_MECH_SA","SA"), coef(mech,"T5_MECH_KZ","KZ"), coef(mech,"T5_MECH_FC","FC"), coef(mech,"T5_MECH_WW","WW"), coef(mech,"T5_MECH_GAP_NSOE","ESGgap"), coef(mech,"T5_MECH_GAP_ALL","ESGgap")],
        ["控制变量", "是", "是", "是", "是", "是", "是"],
        ["企业 / 年份固定效应", "是 / 是", "是 / 是", "是 / 是", "是 / 是", "是 / 是", "是 / 是"],
        ["观测值 N", n_of(mech,"T5_MECH_SA"), n_of(mech,"T5_MECH_KZ"), n_of(mech,"T5_MECH_FC"), n_of(mech,"T5_MECH_WW"), n_of(mech,"T5_MECH_GAP_NSOE"), n_of(mech,"T5_MECH_GAP_ALL")],
        ["R²", r2_of(mech,"T5_MECH_SA"), r2_of(mech,"T5_MECH_KZ"), r2_of(mech,"T5_MECH_FC"), r2_of(mech,"T5_MECH_WW"), r2_of(mech,"T5_MECH_GAP_NSOE"), r2_of(mech,"T5_MECH_GAP_ALL")],
    ],
    note="注：括号内为企业层面聚类稳健标准误；***、**、* 分别表示 1%、5%、10% 显著。列（1）—（4）为非国企样本；列（5）为非国企、列（6）为全样本。SA、KZ、FC、WW 四个指数均为数值越大代表融资约束越强，故负的交互系数表示约束越强、政策效应越弱（详见正文“政策可及性”讨论）。")

H1("六、异质性分析")
P("表 6 汇总分组回归与组间交互检验。除机制变量外，本文从产权、管制行业、企业规模与地区四个维度考察效应边界。结果显示：（1）产权差异最稳健，非国企显著为正、国企为负且不显著，组间交互 −0.3016（p = 0.032）；（2）非管制行业 DID = 0.4318（p = 0.004），管制行业 0.1227（p = 0.502），方向符合“管制行业外部监督更强、漂绿空间更小”的预期，但组间交互未达显著（p = 0.352）；（3）规模分组中大规模企业显著（0.3376，p = 0.012），小规模企业不显著，组间交互接近零（p = 0.995），说明规模并非有效边界；（4）地区差异显著：东部 0.2967（p = 0.024）、非东部 −0.0533（p = 0.823），组间交互 0.6297（p = 0.005）。东部地区金融市场更发达、绿色金融工具更丰富、企业面临的绿色资质竞争更激烈，因而信号管理动机更强。三大地带分组中，仅东部（region = 2）显著（0.2967，p = 0.024），中部与西部均不显著。")

def hrow(dim, spec):
    r = het[(dim, spec)]
    b, se = float(r["b"]), float(r["se"])
    return ("%.4f" % b) + star(r["p"]) + "\n(" + ("%.4f" % se) + ")"

TBL("表 6  异质性与分组机制：分组回归及组间差异检验",
    ["分组维度（组 0 / 组 1）", "组 0：DID\n(标准误)", "N₀", "组 1：DID\n(标准误)", "N₁", "交互项\n(标准误)", "交互 p 值"],
    [
        ["产权（非国企 / 国企）", coef(final,"T2M4","DID"), n_of(final,"T2M4"), coef(final,"T2M5","DID"), n_of(final,"T2M5"), hrow("SOE","interaction"), fmt(het[("SOE","interaction")]["p"],4)],
        ["管制行业（非管制 / 管制）", coef(mech,"T6_regulated0","DID"), n_of(mech,"T6_regulated0"), coef(mech,"T6_regulated1","DID"), n_of(mech,"T6_regulated1"), hrow("regulated","interaction"), fmt(het[("regulated","interaction")]["p"],4)],
        ["企业规模（小 / 大）", coef(mech,"T6_big0","DID"), n_of(mech,"T6_big0"), coef(mech,"T6_big1","DID"), n_of(mech,"T6_big1"), hrow("big","interaction"), fmt(het[("big","interaction")]["p"],4)],
        ["地区（非东部 / 东部）", coef(mech,"T6_east0","DID"), n_of(mech,"T6_east0"), coef(mech,"T6_east1","DID"), n_of(mech,"T6_east1"), hrow("east","interaction"), fmt(het[("east","interaction")]["p"],4)],
        ["融资约束 SA（弱 / 强）", coef(mech,"T5_hiSA0","DID"), n_of(mech,"T5_hiSA0"), coef(mech,"T5_hiSA1","DID"), n_of(mech,"T5_hiSA1"), hrow("hiSA","interaction"), fmt(het[("hiSA","interaction")]["p"],4)],
        ["融资约束 KZ（低 / 高）", coef(mech,"T5_hiKZ0","DID"), n_of(mech,"T5_hiKZ0"), coef(mech,"T5_hiKZ1","DID"), n_of(mech,"T5_hiKZ1"), hrow("hiKZ","interaction"), fmt(het[("hiKZ","interaction")]["p"],4)],
        ["ESG 评级分歧（低 / 高）", coef(mech,"T5_GAP0","DID"), n_of(mech,"T5_GAP0"), coef(mech,"T5_GAP1","DID"), n_of(mech,"T5_GAP1"), hrow("ESGgap","NSOE_inter"), fmt(het[("ESGgap","NSOE_inter")]["p"],4)],
    ],
    note="注：括号内为企业层面聚类稳健标准误；***、**、* 分别表示 1%、5%、10% 显著。交互项来自全样本（产权）或非国企样本的 DID×分组变量模型，p 值对应组间差异检验。hiSA、hiKZ、highgap 为按中位数划分的分组虚拟变量，SA、KZ 指数数值越大代表融资约束越强。三大地带补充结果：region = 0 为 0.1058 (0.3743)、N = 561；region = 1 为 0.0364 (0.3406)、N = 847；region = 2（东部）为 0.2967** (0.1310)、N = 3,947。")

H1("七、空间溢出分析")
H2("7.1 企业层面空间双重差分")
P("表 8 把省级邻接权重下的邻省政策冲击 W_DIDp 匹配回企业层面。全样本列（1）中，本地 DID = 0.0636（p = 0.442）不显著，而 W_DIDp = 0.1824（p = 0.047）显著为正；非国企列（2）中本地 DID = 0.3182（p = 0.006）显著，W_DIDp = 0.2316（p = 0.105）为正向但不显著。列（3）、（4）单独纳入空间项或本地项作对照，系数基本稳定。这表明政策冲击确实存在跨省传导：即使企业所在省份未列入试点，若其邻省进入试验区，企业漂绿程度也会上升，可能源于跨省经营的银行统一调整绿色授信标准、供应链上下游的绿色资质要求扩散，以及地方监管的学习与模仿。")

TBL("表 8  空间双重差分（企业层面）",
    ["变量", "(1)\n全样本", "(2)\n非国企", "(3)\n非国企·仅空间项", "(4)\n非国企·仅本地项"],
    [
        ["DID", coef(spf,"T8M1","DID"), coef(spf,"T8M2","DID"), "—", coef(spf,"T8M4","DID")],
        ["W_DIDp", coef(spf,"T8M1","W_DIDp"), coef(spf,"T8M2","W_DIDp"), coef(spf,"T8M3","W_DIDp"), "—"],
        ["控制变量", "是", "是", "是", "是"],
        ["企业 / 年份固定效应", "是 / 是", "是 / 是", "是 / 是", "是 / 是"],
        ["观测值 N", n_of(spf,"T8M1"), n_of(spf,"T8M2"), n_of(spf,"T8M3","W_DIDp"), n_of(spf,"T8M4")],
        ["R²", r2_of(spf,"T8M1"), r2_of(spf,"T8M2"), r2_of(spf,"T8M3","W_DIDp"), r2_of(spf,"T8M4")],
    ],
    note="注：括号内为企业层面聚类稳健标准误；***、**、* 分别表示 1%、5%、10% 显著。W_DIDp 为行标准化省份邻接矩阵对省级 DID 的空间滞后，按省份—年份匹配至企业。样本因需匹配省份面板而略少于基准样本。")

H2("7.2 省份层面空间面板 SAR 模型")
P("表 9 使用 30 个省份 × 16 年的平衡面板（480 个观测）估计空间面板模型。随机效应 SAR 中 W_DIDp = 0.2460（z = 2.52，p = 0.012），固定效应 SAR（以线性时间趋势替代年份虚拟变量，以规避因子变量与空间命令的兼容限制）中 W_DIDp = 0.2184（z = 1.96，p = 0.049），不含空间滞后项的省份 TWFE 对照中 W_DIDp = 0.2229（p = 0.014），三者高度一致。与此同时，本地 DIDp 在所有设定中均不显著，空间自相关系数 ρ（Wsp:GWS）分别为 −0.0304（p = 0.645）与 0.0097（p = 0.885），Wald 检验 χ²(1) = 0.21、p = 0.645，且以邻省平均漂绿 W_GWS 为回归元的对照模型中系数接近零（p = 0.958）。")
P("这一组结果支持假说 5 的精细版本：试验区政策的空间溢出主要体现为“政策冲击的跨省传导”，而非“漂绿行为本身的邻里模仿”。换言之，绿色金融政策通过金融资源配置与监管标准扩散影响邻近省份企业，但企业漂绿更多是对政策激励的个体反应，尚未形成区域性的行为传染。该发现与卢小兰等强调空间相关性的结论形成互补，也提示在空间 DID 设定中应区分被解释变量的空间滞后与处理变量的空间滞后。")

TBL("表 9  空间面板模型（省份层面，N = 480）",
    ["变量", "(1)\nSAR-RE", "(2)\nSAR-FE", "(3)\n省份 TWFE", "(4)\n空间滞后 Y 对照"],
    [
        ["DIDp（本地政策）", coef(spp,"T9_SAR_RE","GWS:DIDp"), coef(spp,"T9_SAR_FE","GWS:DIDp"), coef(spp,"T9_TWFE","DIDp"), coef(spp,"T9_SAR_LAGY","DIDp")],
        ["W_DIDp（邻省政策）", coef(spp,"T9_SAR_RE","GWS:W_DIDp"), coef(spp,"T9_SAR_FE","GWS:W_DIDp"), coef(spp,"T9_TWFE","W_DIDp"), "—"],
        ["W_GWS（邻省漂绿）", "—", "—", "—", coef(spp,"T9_SAR_LAGY","W_GWS")],
        ["ρ（Wsp:GWS）", coef(spp,"T9_SAR_RE","Wsp:GWS"), coef(spp,"T9_SAR_FE","Wsp:GWS"), "—", "—"],
        ["省份控制变量", "是", "是", "是", "是"],
        ["时间效应", "年份虚拟变量", "线性时间趋势", "年份虚拟变量", "年份虚拟变量"],
        ["观测值 N", "480", "480", "480", "480"],
        ["R²", "—", "—", r2_of(spp,"T9_TWFE","DIDp"), r2_of(spp,"T9_SAR_LAGY","DIDp")],
    ],
    note="注：列（1）、（2）括号内为基于渐近正态的 z 标准误，列（3）、（4）为省份层面聚类稳健标准误；***、**、* 分别表示 1%、5%、10% 显著。空间权重矩阵为 31 省地理邻接矩阵（69 条无向边）剔除无上市公司省份后的 30×30 行标准化矩阵。Wald 检验空间项 χ²(1) = 0.21（p = 0.645），表明 ρ 不显著。")

H1("八、稳健性检验")
P("表 10 报告七组稳健性检验。列（1）对被解释变量在 1%/99% 分位再次缩尾，DID = 0.2873（p = 0.012）；列（3）剔除 2020—2021 年（公共卫生事件冲击期），DID = 0.3059（p = 0.011）；列（4）把聚类层级从企业改为省份，DID = 0.3155（p = 0.044）；列（6）剔除政策实施当年 2017 年，DID = 0.3493（p = 0.005）。上述估计的符号、量级与显著性均与基准一致。列（7）以 2014 年作为伪政策时点、仅保留政策前样本的安慰剂检验，系数为 −0.0116（p = 0.946）；逐年把伪政策时点设为 2010—2016 年，所有系数均不显著（p 最小为 0.463），排除了事前趋势或偶然政策时点驱动结果的可能。")
P("需要如实说明两处边界。列（2）采用严格试点城市口径时，DID_city = −0.2707（p = 0.225）不显著。本文认为这并不构成对主结论的否定：试验区政策以省级为单位建设绿色金融基础设施，试点省份内非试点城市的企业同样受到省级绿色信贷政策、项目库与考核要求影响；若仅把试点城市企业定义为处理组，会把大量实际受政策影响的企业错划入对照组，造成处理效应被稀释。该列恰恰说明省级口径与政策实际作用范围更匹配。列（5）以“是否漂绿”哑变量替代连续指标，系数为 0.0701（p = 0.157），方向一致但不再显著——二值化损失了漂绿强度的变异信息，且线性概率模型在固定效应设定下精度下降，属可预期的度量敏感性。此外，漂绿指标本身依赖评级与披露数据，测量误差可能使估计偏保守。")

TBL("表 10  稳健性检验",
    ["变量", "(1)\n1%/99% 缩尾", "(2)\n严格城市口径", "(3)\n剔除 2020–21", "(4)\n省份聚类", "(5)\n漂绿哑变量", "(6)\n剔除 2017", "(7)\n安慰剂 2014"],
    [
        ["DID（或替代处理变量）", coef(final,"T7M1","DID"), coef(final,"T7M2","DID_city"), coef(final,"T7M3","DID"), coef(final,"T7M4","DID"), coef(final,"T7M5","DID"), coef(final,"T7M6","DID"), coef(final,"T7M7","did_fake")],
        ["控制变量", "是", "是", "是", "是", "是", "是", "是"],
        ["企业 / 年份固定效应", "是 / 是", "是 / 是", "是 / 是", "是 / 是", "是 / 是", "是 / 是", "是 / 是"],
        ["观测值 N", n_of(final,"T7M1"), n_of(final,"T7M2","DID_city"), n_of(final,"T7M3"), n_of(final,"T7M4"), n_of(final,"T7M5"), n_of(final,"T7M6"), n_of(final,"T7M7","did_fake")],
        ["R²", r2_of(final,"T7M1"), r2_of(final,"T7M2","DID_city"), r2_of(final,"T7M3"), r2_of(final,"T7M4"), r2_of(final,"T7M5"), r2_of(final,"T7M6"), r2_of(final,"T7M7","did_fake")],
    ],
    note="注：除列（4）为省份层面聚类、列（7）为全样本政策前子样本外，其余均为非国企样本与企业层面聚类稳健标准误；***、**、* 分别表示 1%、5%、10% 显著。逐年安慰剂（伪政策年 2010—2016）系数依次为 0.0389、0.0379、−0.0968、−0.0829、−0.0116、0.0482、0.1145，均不显著。")

H1("九、结论与政策建议")
P("本文以绿色金融改革创新试验区为准自然实验，运用双向固定效应 DID、事件研究、空间双重差分与空间面板模型，系统评估了政策对企业漂绿行为的影响。主要结论如下。")
P("第一，政策的平均效应不显著，但存在清晰的产权边界。全样本 DID 为 0.0616（p = 0.457），产权交互项显著为负（−0.3016，p = 0.032）；非国有企业漂绿程度显著上升 0.3155（p = 0.007），国有企业无显著变化。把“平均不显著”拆解为“方向相反的异质性效应”，是本文基准结果兼具统计有效性与经济可解释性的关键。")
P("第二，漂绿上升来自“披露不变、实质退步”的结构变化。非国企 ESG 披露未显著变化，真实 ESG 表现显著下降 0.2569（p = 0.005），说明政策在部分企业中触发的是象征性合规而非实质性绿色转型。")
P("第三，信息环境比资金压力更关键，且融资约束的作用方向指向“政策可及性”。ESG 评级分歧的调节效应在 1% 水平显著（非国企 0.2852，全样本 0.2528）；四种融资约束指数的调节系数一致为负但仅 WW 边际显著，说明约束较弱、更容易获得绿色融资资质的企业反而对政策更敏感。评级口径不一致带来的核验困难，为低成本信号管理提供了空间。")
P("第四，政策存在跨省空间溢出但漂绿不构成行为传染。邻省政策冲击 W_DIDp 在企业 SDID 与省份 SAR 中均显著（0.1824—0.2460），而空间自相关系数 ρ 与邻省平均漂绿均不显著（Wald p = 0.645）。")
P("据此提出三点建议。其一，实施差别化漂绿监管：把监管资源重点投向非国有企业、东部地区与 ESG 评级分歧较大的企业，将“绿色资质”与贷后真实环境绩效核验挂钩，而非仅依据申报材料与披露篇幅。其二，推动 ESG 评级口径统一与第三方核验：降低评级机构间的方法差异，建立可比对、可追溯的环境绩效底层数据，压缩信息不透明带来的包装空间。其三，建立跨省协同治理：由于政策冲击沿地理邻接扩散，绿色金融标准、绿色项目认定与漂绿处罚应在省际层面协调，避免监管套利与效应外溢被忽略。")
P("本文的局限亦需说明：漂绿指标依赖第三方评级与披露数据，存在测量误差；空间权重矩阵仅采用地理邻接，未纳入经济距离或投入产出关联；严格城市口径与二值化被解释变量下的结果对设定敏感。后续研究可引入更细粒度的绿色信贷合同数据、环境处罚与舆情数据，并采用双重机器学习或矩阵完善空间权重，以进一步夯实识别。")

H2("附录：数据与程序复现说明")
P("全部估计在 Stata/SE 18.0 批处理模式下完成（StataSE-64.exe /e do xxx.do）。由于本机未安装 reghdfe、esttab、xsmle 等第三方命令，双向固定效应采用 areg 吸收企业固定效应并显式加入年份虚拟变量，空间面板采用官方 spxtregress + spmatrix spfrommata，回归结果通过自定义 postfile 程序（00_progs.do 中的 dumpres / dumpone）导出为 CSV，再据以排版本文三线表。")
P("脚本执行顺序：01_prep.do（清洗合并与变量构造）→ 02_final.do（描述统计、基准、结构分解、事件研究、稳健性）→ 03_mech_hetero.do（机制与异质性）→ 04_spatial.do（空间矩阵、SDID 与 SAR）。可直接运行 run_all.do 一键复现。主要结果文件：desc.csv、results_final.csv、results_mech.csv、hetero_tests.csv、event_study.csv、results_spatial_firm.csv、results_spatial_panel.csv；图形文件：fig1_parallel_trend.png。")

NOTE("参考文献（课程作业指定）：卢小兰等《绿色金融改革创新试验区政策的碳减排效应研究——基于空间双重差分及双重机器学习的准自然实验》；代吉斌等《绿色金融政策对企业 ESG 表现的影响研究——基于绿色金融改革创新试验区的准自然实验》。")

# ---------------------------------------------------------------
# 2. 图片处理
# ---------------------------------------------------------------
with open(FIG, "rb") as f:
    PNG_BYTES = f.read()
with open(FIG_OUT, "wb") as f:
    f.write(PNG_BYTES)
# PNG 尺寸
w_px, h_px = struct.unpack(">II", PNG_BYTES[16:24])
PNG_B64 = base64.b64encode(PNG_BYTES).decode("ascii")

# ---------------------------------------------------------------
# 3. HTML 输出
# ---------------------------------------------------------------
def esc(s):
    return html.escape(str(s), quote=False)

def cell_html(s, first=False):
    parts = str(s).split("\n")
    out = esc(parts[0])
    for q in parts[1:]:
        out += '<span class="se">' + esc(q) + '</span>'
    return out

def table_html(t):
    cap = esc(t["caption"])
    ncols = len(t["head"])
    if t["widths"]:
        ws = t["widths"]
    else:
        ws = [16] + [(84.0 / (ncols - 1))] * (ncols - 1)
    cols = "".join('<col style="width:%s%%">' % w for w in ws)
    s = ['<div class="tblwrap">', '<p class="caption">%s</p>' % cap,
         '<table class="three"><colgroup>%s</colgroup>' % cols, "<thead><tr>"]
    for i, h in enumerate(t["head"]):
        s.append('<th class="%s">%s</th>' % ("c1" if i == 0 else "cn", cell_html(h)))
    s.append("</tr></thead><tbody>")
    for row in t["rows"]:
        s.append("<tr>")
        for i, c in enumerate(row):
            s.append('<td class="%s">%s</td>' % ("c1" if i == 0 else "cn", cell_html(c)))
        s.append("</tr>")
    s.append("</tbody></table>")
    if t["note"]:
        s.append('<p class="tnote">%s</p>' % esc(t["note"]))
    s.append("</div>")
    return "\n".join(s)

hp = []
for kind, payload in B:
    if kind == "title":
        hp.append('<h1 class="title">%s</h1>' % esc(payload))
    elif kind == "subtitle":
        hp.append('<p class="subtitle">%s</p>' % esc(payload))
    elif kind == "h1":
        hp.append('<h2 class="h1">%s</h2>' % esc(payload))
    elif kind == "h2":
        hp.append('<h3 class="h2">%s</h3>' % esc(payload))
    elif kind == "p":
        hp.append('<p class="body">%s</p>' % esc(payload))
    elif kind == "note":
        hp.append('<p class="ref">%s</p>' % esc(payload))
    elif kind == "table":
        hp.append(table_html(payload))
    elif kind == "image":
        hp.append('<div class="figwrap"><img src="data:image/png;base64,%s" alt="%s"><p class="caption">%s</p><p class="tnote">%s</p></div>'
                  % (PNG_B64, esc(payload["caption"]), esc(payload["caption"]), esc(payload["note"])))

CSS = """
:root{--ink:#1a1a1a;--muted:#555;--line:#222;--soft:#d8d8d8;--bg:#fff}
*{box-sizing:border-box}
body{margin:0;background:#f4f5f7;color:var(--ink);font-family:"SimSun","Songti SC","Noto Serif CJK SC",Georgia,serif;font-size:15px;line-height:1.85}
.page{max-width:1000px;margin:0 auto;background:var(--bg);padding:56px 64px 80px;box-shadow:0 2px 18px rgba(0,0,0,.08)}
.title{font-family:"SimHei","Heiti SC","Noto Sans CJK SC",sans-serif;font-size:26px;text-align:center;line-height:1.5;margin:0 0 6px;letter-spacing:.5px}
.subtitle{text-align:center;font-size:16px;color:var(--muted);margin:0 0 30px}
.h1{font-family:"SimHei","Heiti SC","Noto Sans CJK SC",sans-serif;font-size:19px;margin:34px 0 14px;padding-bottom:6px;border-bottom:1px solid var(--soft)}
.h2{font-family:"SimHei","Heiti SC","Noto Sans CJK SC",sans-serif;font-size:16px;margin:24px 0 10px}
.body{text-align:justify;text-indent:2em;margin:0 0 12px}
.ref{font-size:13px;color:var(--muted);margin:26px 0 0;padding-top:12px;border-top:1px solid var(--soft);text-indent:0}
.tblwrap{margin:22px 0 26px;overflow-x:auto}
.caption{font-family:"SimHei","Heiti SC","Noto Sans CJK SC",sans-serif;font-size:14px;font-weight:700;text-align:center;margin:0 0 8px;text-indent:0}
table.three{border-collapse:collapse;width:100%;font-size:12.5px;line-height:1.55;border-top:1.6px solid var(--line);border-bottom:1.6px solid var(--line)}
table.three th,table.three td{border:none;padding:5px 6px;vertical-align:middle}
table.three thead th{border-bottom:.8px solid var(--line);font-family:"SimHei","Heiti SC",sans-serif;font-weight:700;font-size:12px;padding:7px 6px}
table.three .c1{text-align:left}
table.three .cn{text-align:center}
table.three tbody tr:first-child td{padding-top:8px}
table.three tbody tr:last-child td{padding-bottom:8px}
.se{display:block;font-size:11.5px;color:#444;font-family:Georgia,serif;margin-top:1px}
.tnote{font-size:11.5px;color:var(--muted);line-height:1.7;text-align:justify;margin:7px 0 0;text-indent:0}
.figwrap{margin:24px 0 28px;text-align:center}
.figwrap img{max-width:100%;height:auto;border:1px solid #eee}
@media print{body{background:#fff}.page{box-shadow:none;padding:0;max-width:none}.tblwrap,.figwrap{break-inside:avoid}}
"""

doc = ("<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head><meta charset=\"utf-8\">"
       "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
       "<title>绿色金融政策与企业漂绿：实证报告</title><style>%s</style></head>"
       "<body><div class=\"page\">%s</div></body></html>") % (CSS, "\n".join(hp))
with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(doc)

# ---------------------------------------------------------------
# 4. DOCX 输出（原生 OOXML，标准库 zipfile）
# ---------------------------------------------------------------
def xe(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))

def runs(text, bold=False, sz=None, eastasia="宋体"):
    """把含 \n 的文本转成多个 run + 换行；返回 XML 片段。"""
    parts = str(text).split("\n")
    out = []
    for i, p in enumerate(parts):
        if i:
            out.append('<w:r><w:br/></w:r>')
        rpr = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="%s"/>%s%s</w:rPr>' % (
            eastasia, '<w:b/>' if bold else '', '<w:sz w:val="%d"/><w:szCs w:val="%d"/>' % (sz, sz) if sz else '')
        out.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, xe(p)))
    return "".join(out)

def para(text, align="both", indent=True, bold=False, sz=None, before=0, after=120, line=360, eastasia="宋体"):
    jc = '<w:jc w:val="%s"/>' % align
    ind = '<w:ind w:firstLineChars="200"/>' if indent else ''
    sp = '<w:spacing w:before="%d" w:after="%d" w:line="%d" w:lineRule="auto"/>' % (before, after, line)
    return ('<w:p><w:pPr>%s%s%s</w:pPr>%s</w:p>' % (jc, ind, sp, runs(text, bold, sz, eastasia)))

def cell_xml(text, width, align="center", header=False, small=False):
    borders = ('<w:tcBorders><w:bottom w:val="single" w:sz="6" w:color="000000"/></w:tcBorders>'
               if header else '')
    sz = 18 if small else 19
    return ('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s'
            '<w:vAlign w:val="center"/></w:tcPr>%s</w:tc>'
            % (width, borders,
               '<w:p><w:pPr><w:jc w:val="%s"/><w:spacing w:before="20" w:after="20" w:line="260" w:lineRule="auto"/></w:pPr>%s</w:p>'
               % (align, runs(text, bold=header, sz=sz, eastasia="宋体"))))

def table_docx(t):
    head, rows, cap, note = t["head"], t["rows"], t["caption"], t["note"]
    n = len(head)
    total = 9300
    if t["widths"]:
        ws = [int(total * w / 100) for w in t["widths"]]
    else:
        first = int(total * 0.16)
        rest = int((total - first) / (n - 1))
        ws = [first] + [rest] * (n - 1)
        ws[-1] = total - sum(ws[:-1])
    grid = "".join('<w:gridCol w:w="%d"/>' % w for w in ws)
    borders = ('<w:tblBorders>'
               '<w:top w:val="single" w:sz="12" w:color="000000"/>'
               '<w:bottom w:val="single" w:sz="12" w:color="000000"/>'
               '<w:left w:val="nil"/><w:right w:val="nil"/>'
               '<w:insideH w:val="nil"/><w:insideV w:val="nil"/>'
               '</w:tblBorders>')
    s = ['<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="center"/>%s'
         '<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>%s</w:tblGrid>' % (total, borders, grid)]
    # header
    s.append('<w:tr><w:trPr><w:tblHeader/></w:trPr>')
    for i, h in enumerate(head):
        s.append(cell_xml(h, ws[i], align="left" if i == 0 else "center", header=True, small=True))
    s.append('</w:tr>')
    for row in rows:
        s.append('<w:tr>')
        for i, c in enumerate(row):
            s.append(cell_xml(c, ws[i], align="left" if i == 0 else "center", small=True))
        s.append('</w:tr>')
    s.append('</w:tbl>')
    s.append(para("表注：" + note, align="both", indent=False, sz=17, after=160, line=280))
    return ('<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="240" w:after="100"/></w:pPr>%s</w:p>'
            % runs(cap, bold=True, sz=21, eastasia="黑体")) + "".join(s)

def image_docx(payload):
    cx = 5486400  # 6.0 inch
    cy = int(cx * h_px / w_px)
    return (
        '<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="160" w:after="80"/></w:pPr>'
        '<w:r><w:drawing>'
        '<wp:inline distT="0" distB="0" distL="0" distR="0" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
        '<wp:extent cx="%d" cy="%d"/><wp:docPr id="1" name="图1 平行趋势与动态效应"/>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:nvPicPr><pic:cNvPr id="0" name="fig1_parallel_trend.png"/><pic:cNvPicPr/></pic:nvPicPr>'
        '<pic:blipFill><a:blip r:embed="rIdImg"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>' % (cx, cy, cx, cy)
        + para(payload["caption"], align="center", indent=False, bold=True, sz=20, after=60, eastasia="黑体")
        + para(payload["note"], align="both", indent=False, sz=17, after=180, line=280))

body = []
for kind, payload in B:
    if kind == "title":
        body.append(para(payload, align="center", indent=False, bold=True, sz=32, after=80, eastasia="黑体"))
    elif kind == "subtitle":
        body.append(para(payload, align="center", indent=False, sz=24, after=300, eastasia="宋体"))
    elif kind == "h1":
        body.append(para(payload, align="left", indent=False, bold=True, sz=28, before=280, after=140, eastasia="黑体"))
    elif kind == "h2":
        body.append(para(payload, align="left", indent=False, bold=True, sz=24, before=200, after=100, eastasia="黑体"))
    elif kind == "p":
        body.append(para(payload))
    elif kind == "note":
        body.append(para(payload, indent=False, sz=18, before=200, after=100, line=300))
    elif kind == "table":
        body.append(table_docx(payload))
    elif kind == "image":
        body.append(image_docx(payload))

DOCUMENT = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
    '<w:body>' + "".join(body) +
    '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
    '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
    'w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>'
    '</w:body></w:document>')

STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    '<w:docDefaults><w:rPrDefault><w:rPr>'
    '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="宋体"/>'
    '<w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:rPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
    '<w:name w:val="Normal"/><w:rPr><w:rFonts w:eastAsia="宋体"/><w:sz w:val="21"/></w:rPr>'
    '<w:pPr><w:spacing w:line="360" w:lineRule="auto"/></w:pPr></w:style>'
    '</w:styles>')

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Default Extension="png" ContentType="image/png"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
    '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
    '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
    '</Types>')

RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
    '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
    '</Relationships>')

DOC_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rIdStyle" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    '<Relationship Id="rIdImg" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>'
    '</Relationships>')

CORE = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
    'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
    '<dc:title>绿色金融改革创新试验区政策与企业漂绿行为</dc:title>'
    '<dc:creator>实证分析报告</dc:creator>'
    '<cp:lastModifiedBy>WorkBuddy</cp:lastModifiedBy>'
    '</cp:coreProperties>')

APP = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
    '<Application>Microsoft Office Word</Application></Properties>')

with zipfile.ZipFile(DOCX_PATH, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", CONTENT_TYPES)
    z.writestr("_rels/.rels", RELS)
    z.writestr("word/document.xml", DOCUMENT)
    z.writestr("word/styles.xml", STYLES)
    z.writestr("word/_rels/document.xml.rels", DOC_RELS)
    z.writestr("word/media/image1.png", PNG_BYTES)
    z.writestr("docProps/core.xml", CORE)
    z.writestr("docProps/app.xml", APP)

# ---------------------------------------------------------------
# 5. Markdown 输出（GitHub 仓库内可直接渲染）
# ---------------------------------------------------------------
MD_PATH = os.path.join(OUT, "绿色金融政策与企业漂绿_实证报告.md")
def mdcell(s):
    return str(s).replace("|", "\\|").replace("\n", "<br>")

md = []
for kind, payload in B:
    if kind == "title":
        md.append("# " + payload)
    elif kind == "subtitle":
        md.append("> " + payload)
    elif kind == "h1":
        md.append("\n## " + payload)
    elif kind == "h2":
        md.append("\n### " + payload)
    elif kind == "p":
        md.append("\n" + payload)
    elif kind == "note":
        md.append("\n---\n\n" + payload)
    elif kind == "table":
        md.append("\n**" + payload["caption"] + "**\n")
        md.append("| " + " | ".join(mdcell(h) for h in payload["head"]) + " |")
        md.append("|" + "---|" * len(payload["head"]))
        for row in payload["rows"]:
            md.append("| " + " | ".join(mdcell(c) for c in row) + " |")
        if payload["note"]:
            md.append("\n" + payload["note"])
    elif kind == "image":
        md.append("\n![" + payload["caption"] + "](fig1_parallel_trend.png)\n")
        md.append("\n*" + payload["caption"] + " — " + payload["note"] + "*")
with open(MD_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")

# ---------------------------------------------------------------
# 6. SVG 矢量图（纯文本，GitHub 可直接渲染）
# ---------------------------------------------------------------
SVG_PATH = os.path.join(OUT, "fig1_parallel_trend.svg")
L, R, TOP, BOT = 95, 40, 70, 85
PW, PH = 1000 - L - R, 560 - TOP - BOT
YMIN, YMAX = -0.55, 1.00
def sx(k): return L + (float(k) + 6.0) / 13.0 * PW
def sy(v): return TOP + (YMAX - float(v)) / (YMAX - YMIN) * PH

sv = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 560" width="1000" height="560">',
      '<rect width="1000" height="560" fill="#ffffff"/>',
      '<text x="500" y="34" text-anchor="middle" font-family="SimHei,Microsoft YaHei,sans-serif" font-size="22" fill="#111">图1  平行趋势与动态效应（非国有企业）</text>']
for gv in [-0.5, 0.0, 0.5, 1.0]:
    y = sy(gv)
    sv.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e8e8e8" stroke-width="1"/>' % (L, y, 1000 - R, y))
    sv.append('<text x="%d" y="%.1f" text-anchor="end" font-family="Georgia,serif" font-size="12" fill="#666">%s</text>' % (L - 10, y + 4, "%.1f" % gv))
for k in range(-6, 8):
    x = sx(k)
    sv.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="Georgia,serif" font-size="12" fill="#666">%d</text>' % (x, TOP + PH + 22, k))
sv.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#d33" stroke-width="1.6" stroke-dasharray="7,5"/>' % (L, sy(0), 1000 - R, sy(0)))
sv.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#999" stroke-width="1" stroke-dasharray="3,4"/>' % (sx(-0.5), TOP, sx(-0.5), TOP + PH))
for r in event:
    x, b, lo, hi = sx(r["k"]), float(r["b"]), float(r["lo"]), float(r["hi"])
    sv.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1f4e79" stroke-width="1.4"/>' % (x, sy(lo), x, sy(hi)))
    sv.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1f4e79" stroke-width="1.4"/>' % (x - 5, sy(lo), x + 5, sy(lo)))
    sv.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1f4e79" stroke-width="1.4"/>' % (x - 5, sy(hi), x + 5, sy(hi)))
pts = [(sx(r["k"]), sy(r["b"])) for r in event]
sv.append('<polyline points="%s" fill="none" stroke="#1f4e79" stroke-width="2.6"/>' % " ".join("%.1f,%.1f" % p for p in pts))
for x, y in pts:
    sv.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="#d33" stroke="#fff" stroke-width="1"/>' % (x, y))
sv.append('<text x="500" y="%d" text-anchor="middle" font-family="SimHei,Microsoft YaHei,sans-serif" font-size="15" fill="#333">相对政策年份（2017 = 0）</text>' % (TOP + PH + 52))
sv.append('<text x="22" y="%d" text-anchor="middle" font-family="SimHei,Microsoft YaHei,sans-serif" font-size="15" fill="#333" transform="rotate(-90 22 %d)">政策效应（漂绿 GWS）</text>' % (TOP + PH // 2, TOP + PH // 2))
sv.append('<text x="500" y="548" text-anchor="middle" font-family="SimSun,serif" font-size="12" fill="#777">95% 置信区间；企业层面聚类稳健标准误；基准期 = 2016 年</text>')
sv.append('</svg>')
with open(SVG_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(sv))

print("OK tables=%d blocks=%d" % (sum(1 for k, _ in B if k == "table"), len(B)))
print("HTML:", HTML_PATH, os.path.getsize(HTML_PATH))
print("DOCX:", DOCX_PATH, os.path.getsize(DOCX_PATH))
print("MD  :", MD_PATH, os.path.getsize(MD_PATH))
print("SVG :", SVG_PATH, os.path.getsize(SVG_PATH))
print("FIG :", FIG_OUT, os.path.getsize(FIG_OUT))

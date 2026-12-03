# -*- coding: utf-8 -*-
"""生成 DID 基准回归三线表、双向差分表（PNG 300dpi + 矢量 SVG）与 HTML 报告。"""
import os, csv, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

BASE = r'E:\2026-11-13-15-20-18'

# ---------- 中文字体 ----------
fonts = {
    'song': r'C:\Windows\Fonts\simsun.ttc',
    'hei':  r'C:\Windows\Fonts\simhei.ttf',
    'yahei': r'C:\Windows\Fonts\msyh.ttc',
}
existing = {k: v for k, v in fonts.items() if os.path.exists(v)}
BODY = existing.get('song') or existing.get('yahei') or existing.get('hei')
BOLD = existing.get('hei') or existing.get('yahei') or BODY

matplotlib.rcParams['svg.fonttype'] = 'path'   # 中文转路径，SVG 不依赖系统字体


def readcsv(name):
    with open(os.path.join(BASE, name), 'r', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


coef_rows = readcsv('did_coefs.csv')
stat_rows = readcsv('did_stats.csv')
c2        = readcsv('did_2x2.csv')
grp       = readcsv('did_groups.csv')
desc      = readcsv('did_desc.csv')
alty      = readcsv('did_alt_y.csv')
cut       = readcsv('did_cut.csv')

CUT = int(float(cut[0]['cut_year']))

coef = {(r['model'], r['var']): (float(r['coef']), float(r['se'])) for r in coef_rows}
stats = {r['model']: r for r in stat_rows}


def stars(t):
    a = abs(t)
    if a >= 2.576: return '***'
    if a >= 1.960: return '**'
    if a >= 1.645: return '*'
    return ''


def fcoef(c, s):
    if abs(s) < 1e-12:
        return None                      # 被固定效应吸收
    return f'{c:.3f}{stars(c / s)}'


def mkaxes(figsize):
    fig = plt.figure(figsize=figsize, dpi=300, facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    return fig, ax


def T(ax, x, y, s, size=10.5, bold=False, ha='left', color='#000000'):
    ax.text(x, y, s, fontproperties=FontProperties(fname=BOLD if bold else BODY, size=size),
            ha=ha, va='center', color=color)


def RULE(ax, y, lw=1.5, x0=0.06, x1=0.94):
    ax.plot([x0, x1], [y, y], color='#000000', lw=lw,
            solid_capstyle='butt', clip_on=False)


# ============================================================
# 表 1  基准回归结果（三列）
# ============================================================
VARORDER = [
    ('DID', 'DID'), ('Size', 'Size'), ('Lev', 'Lev'), ('Growth', 'Growth'),
    ('Cashflow', 'Cashflow'), ('ATO', 'ATO'), ('FIXED', 'FIXED'),
    ('Loss', 'Loss'), ('Dual', 'Dual'), ('ListAge', 'ListAge'), ('Big4', 'Big4'),
    ('_cons', '常数项'),
]
MODELS = [('m1', '(1)'), ('m2', '(2)'), ('m3', '(3)')]
COLX = [0.55, 0.71, 0.87]

fig, ax = mkaxes((11, 10.2))
T(ax, 0.5, 0.972, '表 1  基准回归结果：跨境电商综合试验区政策与企业价值', 14, True, 'center')
RULE(ax, 0.942, 1.7)
T(ax, 0.08, 0.910, '变量', 11, True)
for (m, lab), x in zip(MODELS, COLX):
    T(ax, x, 0.910, f'{lab}  TobinQ', 11, True, 'center')
RULE(ax, 0.886, 0.8)

y0, h = 0.855, 0.0415
for i, (v, label) in enumerate(VARORDER):
    y = y0 - i * h
    T(ax, 0.08, y, label, 10.5, v == 'DID')
    for (m, _), x in zip(MODELS, COLX):
        if (m, v) in coef:
            c, s = coef[(m, v)]
            cs = fcoef(c, s)
            if cs:
                T(ax, x, y + 0.009, cs, 10.5, ha='center')
                T(ax, x, y - 0.014, f'({s:.3f})', 9, ha='center', color='#222222')

yline = y0 - len(VARORDER) * h + 0.008
RULE(ax, yline, 0.8)

stat_defs = [
    ('年份固定效应', lambda st: '控制'),
    ('公司固定效应', lambda st: '控制'),
    ('N',            lambda st: f"{int(float(st['N'])):,}"),
    ('公司数',        lambda st: f"{int(float(st['N_g'])):,}"),
    ('R² (within)',  lambda st: f"{float(st['r2_w']):.3f}"),
    ('F 统计量',      lambda st: f"{float(st['F']):.2f}"),
]
ys = yline - 0.032
for i, (label, fn) in enumerate(stat_defs):
    y = ys - i * 0.029
    T(ax, 0.08, y, label, 10.5)
    for (m, _), x in zip(MODELS, COLX):
        T(ax, x, y, fn(stats[m]), 10.5, ha='center')

bot = ys - (len(stat_defs) - 1) * 0.029 - 0.028
RULE(ax, bot, 1.7)
notes1 = [
    '注：***、**、* 分别表示在 1%、5%、10% 水平上显著；括号内为公司层面聚类稳健标准误。',
    '被解释变量为 TobinQ，核心解释变量 DID = Treat × Post；三列均控制公司与年份固定效应（双向 FE），标准误按公司(stkcd)聚类。',
    '列(1)仅含 DID；列(2)加 Size/Lev/Growth；列(3)再加 Cashflow/ATO/FIXED/Loss/Dual/ListAge/Big4；SOE 被公司 FE 吸收，未报告。',
]
for i, n in enumerate(notes1):
    T(ax, 0.06, bot - 0.035 - i * 0.026, n, 8.4, color='#222222')

fig.savefig(os.path.join(BASE, 'DID基准回归三线表.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, 'DID基准回归三线表.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# 表 2  双向差分表（2×2 均值差分）
# ============================================================
cells = {int(r['cell']): r for r in c2}


def cv(k):
    r = cells[k]
    return float(r['mean']), int(float(r['n'])), float(r['se'])


a, na, sea = cv(3)     # 处理组 政策前
b, nb, seb = cv(4)     # 处理组 政策后
c, nc, sec = cv(1)     # 对照组 政策前
d, nd, sed = cv(2)     # 对照组 政策后

dT, se_dT = b - a, math.hypot(sea, seb)
dC, se_dC = d - c, math.hypot(sec, sed)
DID, se_DID = dT - dC, math.hypot(se_dT, se_dC)
gpre, se_gpre = a - c, math.hypot(sea, sec)
gpost, se_gpost = b - d, math.hypot(seb, sed)


def dstr(v, s):
    return f'{v:+.3f}{stars(v / s)}' if abs(s) > 1e-12 else f'{v:+.3f}'


fig, ax = mkaxes((10.5, 5.6))
T(ax, 0.5, 0.945, '表 2  双向差分表（被解释变量：TobinQ）', 14, True, 'center')
RULE(ax, 0.895, 1.7)

X0, X1, X2, X3 = 0.09, 0.40, 0.63, 0.86
T(ax, X0, 0.850, '分组', 11, True)
T(ax, X1, 0.850, f'政策前 (2001-{CUT-1})', 11, True, 'center')
T(ax, X2, 0.850, f'政策后 ({CUT}-2024)', 11, True, 'center')
T(ax, X3, 0.850, '差分 (后 - 前)', 11, True, 'center')
RULE(ax, 0.818, 0.8)


def row(y, label, cells3, bold=False):
    T(ax, X0, y, label, 10.5, bold)
    for x, (main, sub) in zip((X1, X2, X3), cells3):
        T(ax, x, y + 0.022, main, 10.5, bold, 'center')
        T(ax, x, y - 0.032, sub, 9, False, 'center', '#222222')


row(0.705, '处理组  (Treat = 1)', [
    (f'{a:.3f}', f'[N={na:,}]'),
    (f'{b:.3f}', f'[N={nb:,}]'),
    (dstr(dT, se_dT), f'({se_dT:.3f})'),
], True)

row(0.520, '对照组  (Treat = 0)', [
    (f'{c:.3f}', f'[N={nc:,}]'),
    (f'{d:.3f}', f'[N={nd:,}]'),
    (dstr(dC, se_dC), f'({se_dC:.3f})'),
], True)

row(0.335, '组间差分 (处理 - 对照)', [
    (f'{gpre:+.3f}', f'({se_gpre:.3f})'),
    (f'{gpost:+.3f}', f'({se_gpost:.3f})'),
    (f'DID = {dstr(DID, se_DID)}', f'({se_DID:.3f})  t={DID/se_DID:.2f}'),
], True)

RULE(ax, 0.250, 1.7)
notes2 = [
    f'注：分界年为 {CUT} 年（处理组政策生效年的城市层面中位数）；政策前 2001-{CUT-1}，政策后 {CUT}-2024。',
    '每个单元格第一行为 TobinQ 均值，[N] 为观测数；差分列括号内为标准误。DID = 处理组前后差分 - 对照组前后差分。',
    '***、**、* 分别表示 1%、5%、10% 显著性水平。本表为未控制协变量与固定效应的描述性均值差分，正式估计以表 1 为准。',
]
for i, n in enumerate(notes2):
    T(ax, 0.06, 0.205 - i * 0.030, n, 8.4, color='#222222')

fig.savefig(os.path.join(BASE, '双向差分表.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '双向差分表.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# HTML 报告
# ============================================================
def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def htable(headers, rows, aligns=None):
    aligns = aligns or ['left'] + ['right'] * (len(headers) - 1)
    th = ''.join(f'<th style="text-align:{a}">{esc(h)}</th>' for h, a in zip(headers, aligns))
    trs = []
    for r in rows:
        tds = ''.join(f'<td style="text-align:{a}">{esc(v)}</td>' for v, a in zip(r, aligns))
        trs.append(f'<tr>{tds}</tr>')
    return f'<table><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'


desc_rows = [[r['var'], f"{int(float(r['N'])):,}", f"{float(r['mean']):.3f}",
              f"{float(r['sd']):.3f}", f"{float(r['min']):.3f}", f"{float(r['max']):.3f}"]
             for r in desc]

grp_label = {'1': '对照组 (Treat=0)', '2': '处理组·政策前 (Treat=1, Post=0)',
             '3': '处理组·政策后 (Treat=1, Post=1)'}
grp_rows = [[grp_label[r['grp']], f"{int(float(r['n'])):,}",
             f"{float(r['mean']):.3f}", f"{float(r['sd']):.3f}",
             f"{float(r['se']):.4f}"] for r in grp]

alty_rows = []
for r in alty:
    c, s = float(r['coef']), float(r['se'])
    t = c / s if abs(s) > 1e-12 else 0
    alty_rows.append([r['Y'], f'{c:.4f}{stars(t)}', f'({s:.4f})', f'{t:.2f}',
                      f"{int(float(r['N'])):,}", f"{float(r['r2_w']):.3f}"])

t1, t2, t3 = [(coef[(m, 'DID')][0], coef[(m, 'DID')][1]) for m in ('m1', 'm2', 'm3')]
ato = next(r for r in alty if r['Y'] == 'ATO')
ato_c, ato_s, ato_t = float(ato['coef']), float(ato['se']), float(ato['coef']) / float(ato['se'])

html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>DID 基准回归结果报告</title>
<style>
  :root {{ --ink:#1a1a1a; --muted:#5a5a5a; --line:#c9c9c9; --accent:#8a2b2b; --bg:#fff; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:36px 8vw 80px; background:#faf9f7; color:var(--ink);
         font-family:"Microsoft YaHei","SimSun",sans-serif; line-height:1.75; }}
  .wrap {{ max-width:1000px; margin:0 auto; }}
  h1 {{ font-size:26px; border-bottom:3px solid var(--ink); padding-bottom:12px; margin:0 0 6px; }}
  .sub {{ color:var(--muted); font-size:13px; margin-bottom:30px; }}
  h2 {{ font-size:19px; margin:38px 0 14px; padding-left:10px; border-left:4px solid var(--accent); }}
  h3 {{ font-size:15px; margin:24px 0 10px; }}
  p {{ margin:10px 0; font-size:14px; }}
  .card {{ background:var(--bg); border:1px solid #e3e0da; border-radius:6px;
           padding:18px 22px; margin:16px 0; }}
  .callout {{ background:#fff8f0; border-left:4px solid #c47a20; padding:14px 18px;
              margin:18px 0; font-size:14px; }}
  table {{ border-collapse:collapse; width:100%; margin:14px 0 8px; font-size:13px; background:#fff; }}
  th, td {{ padding:8px 12px; border-bottom:1px solid #eceae5; }}
  thead th {{ border-top:2px solid var(--ink); border-bottom:1px solid var(--ink); font-weight:700; }}
  tbody tr:last-child td {{ border-bottom:2px solid var(--ink); }}
  tbody tr:hover {{ background:#f7f5f1; }}
  figure {{ margin:20px 0; text-align:center; }}
  figure img {{ max-width:100%; border:1px solid #e0ddd6; background:#fff; }}
  figcaption {{ font-size:12px; color:var(--muted); margin-top:8px; }}
  code, pre {{ font-family:Consolas,Monaco,monospace; font-size:12.5px; }}
  pre {{ background:#f3f1ec; border:1px solid #e0ddd6; border-radius:5px;
         padding:14px 16px; overflow-x:auto; line-height:1.6; }}
  ul {{ font-size:14px; }} li {{ margin:6px 0; }}
  .kv {{ display:grid; grid-template-columns:150px 1fr; gap:6px 16px; font-size:14px; }}
  .kv b {{ color:var(--accent); }}
  .foot {{ margin-top:50px; padding-top:16px; border-top:1px solid var(--line);
           font-size:12px; color:var(--muted); }}
</style></head><body><div class="wrap">

<h1>跨境电商综合试验区政策 DID：基准回归结果报告</h1>
<div class="sub">数据：D:\\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta ｜ 样本期 2001-2024 ｜ 生成日期 2026-12-01</div>

<div class="card">
  <div class="kv">
    <b>被解释变量</b><span>TobinQ（托宾 Q 值）</span>
    <b>核心解释变量</b><span>DID = Treat<sub>c</sub> × Post<sub>ct</sub>（跨境电商综试区政策交叉项）</span>
    <b>识别策略</b><span>多期 / 交错 DID，公司固定效应 + 年份固定效应（双向 FE）</span>
    <b>标准误</b><span>公司层面（stkcd）聚类稳健标准误</span>
    <b>样本</b><span>N ≈ 59,000+，公司数 5,270，覆盖 424 个城市、163 个试点城市</span>
  </div>
</div>

<div class="callout">
<b>核心结论（如实呈现）：</b>三列回归中 DID 系数分别为 {t1[0]:.3f}、{t2[0]:.3f}、{t3[0]:.3f}，
对应 t 值约 {t1[0]/t1[1]:.2f}、{t2[0]/t2[1]:.2f}、{t3[0]/t3[1]:.2f}，<b>均未达到常规显著性水平</b>。
而未经调整的 2×2 原始均值双重差分为 {DID:+.3f}（t={DID/se_DID:.2f}）且显著，说明该均值差异主要来自
时间趋势与样本构成变化，在控制双向固定效应与公司特征后被吸收。因此现有设定下
<b>不能认定政策对 TobinQ 存在稳健的因果效应</b>。文末给出可继续推进的方向。
</div>

<h2>一、基准回归结果（表 1）</h2>
<figure><img src="DID基准回归三线表.png" alt="基准回归三线表">
<figcaption>表 1　三列逐步回归：列(1)仅 DID，列(2)加基础控制变量，列(3)加扩展控制变量；均为双向固定效应。</figcaption></figure>
<p>列(1) 的 DID 系数为负且不显著；加入控制变量后系数转正并逐步增大至 {t3[0]:.3f}，
但 t 值仍仅约 {t3[0]/t3[1]:.2f}，未通过 10% 显著性检验。控制变量方向与上次基准回归一致：
Size 显著为负、Lev 显著为正、Growth 显著为正；列(3) 中 Cashflow、ATO、ListAge 显著为正，
FIXED、Loss 显著为负。</p>

<h2>二、双向差分表（表 2）</h2>
<figure><img src="双向差分表.png" alt="双向差分表">
<figcaption>表 2　2×2 均值双向差分：处理组 / 对照组 × 政策前 / 政策后，含行差分、列差分与交叉 DID。</figcaption></figure>
<p>处理组 TobinQ 由政策前 {a:.3f} 升至政策后 {b:.3f}（Δ={dT:+.3f}，t={dT/se_dT:.2f}）；
对照组同期基本持平（Δ={dC:+.3f}，t={dC/se_dC:.2f}）。交叉双重差分为
<b>{DID:+.3f}</b>（标准误 {se_DID:.3f}，t={DID/se_DID:.2f}）。这是<b>描述性</b>结果，
未控制协变量与固定效应，不能替代表 1 的回归估计。</p>

<h3>交错 DID 口径补充（按 Treat × Post 三组）</h3>
<p>由于各城市政策生效年不同，上表以 {CUT} 年（处理组政策生效年的城市层面中位数）作为统一分界。
若改用每个城市各自的政策生效年（即 Post 变量）划分，三组均值如下：</p>
{htable(['分组', 'N', '均值', '标准差', '均值标准误'], grp_rows)}
<p>处理组政策后均值（{float(grp[2]['mean']):.3f}）高于政策前（{float(grp[1]['mean']):.3f}）与对照组（{float(grp[0]['mean']):.3f}），
与 2×2 表方向一致。</p>

<h2>三、描述统计</h2>
{htable(['变量', 'N', '均值', '标准差', '最小值', '最大值'], desc_rows)}

<h2>四、稳健性：更换被解释变量</h2>
<p>同一双向固定效应设定（控制变量中自动剔除被解释变量自身，避免完全共线），仅替换被解释变量：</p>
{htable(['被解释变量', 'DID 系数', '(标准误)', 't 值', 'N', 'R²(within)'], alty_rows)}
<p>TobinQ、ROE、Cashflow 均不显著；ROA 在 10% 水平边际显著为负；
<b>ATO（总资产周转率）在 1% 水平显著为负</b>（{ato_c:.4f}，
t={ato_t:.2f}）。若研究问题更贴近经营效率而非企业估值，
ATO 是值得考虑的主被解释变量。</p>

<h2>五、变量定义与模型设定</h2>
<ul>
  <li><b>Treat<sub>c</sub></b>：城市 c 是否被纳入跨境电商综合试验区试点，是 = 1，否 = 0（城市层面，不随年份变化）。</li>
  <li><b>Post<sub>ct</sub></b>：仅当城市为试点城市且 year ≥ 该市政策生效年份时 = 1，否则 = 0。</li>
  <li><b>DID</b> = Treat × Post，交错 DID 的核心解释变量。</li>
  <li><b>policy_year</b>：城市政策生效年份；上半年(1-6 月)批复当年生效，下半年(7-12 月)批复次年生效。8 批生效年为 2015/2016/2019/2020/2020/2022/2023/2025。</li>
  <li>第 8 批 2025 年生效，在 2001-2024 样本期内 Post/DID 恒为 0，按定义仍计入处理组（"尚未处理"组）。</li>
  <li>文末国函〔2025〕40 号撤销海口 / 三亚 / 阿拉山口综试区发生在样本期外，对 Post 无影响。</li>
</ul>
<pre>xtset stkcd year
xtreg TobinQ DID i.year, fe vce(cluster stkcd)                              // (1)
xtreg TobinQ DID Size Lev Growth i.year, fe vce(cluster stkcd)              // (2)
xtreg TobinQ DID Size Lev Growth Cashflow ATO FIXED Loss Dual ///
    ListAge Big4 i.year, fe vce(cluster stkcd)                              // (3)</pre>

<h2>六、结果说明与后续建议</h2>
<ul>
  <li><b>不要只报告表 2</b>：原始均值差分显著而回归不显著，是典型的"时间趋势 / 组间固有差异驱动"情形，论文中应以回归结果为准。</li>
  <li><b>平行趋势检验</b>：做事件研究法（event-study），画政策前后各期系数与置信区间，检验预处理趋势。</li>
  <li><b>更换被解释变量</b>：若理论机制指向营运效率，可改用 ATO 或 ROA 作主 Y（见第四节）。</li>
  <li><b>处理组定义敏感性</b>：把第 8 批（2025 生效）改记为对照组，或用 <code>生成政策变量.do</code> 里的开关 <code>local drop_batch8</code> 做敏感性检验。</li>
  <li><b>其他常见改进</b>：PSM-DID、剔除直辖市 / 省会、异质性分析（地区、产权、企业规模）、替换聚类层级（城市层面）。</li>
  <li><b>城市匹配</b>：政策文本 163 个城市精确匹配；另有 2 个近似建议（喀什地区→喀什市、大理白族自治州→大理市）与 16 个数据中无对应城市，详见 <code>政策城市匹配诊断.csv</code>。</li>
</ul>

<h2>七、可复现文件</h2>
<ul>
  <li><code>生成政策变量.do</code> — 生成 Treat / Post / DID / policy_year（已交付）</li>
  <li><code>did_baseline.do</code> — 三列回归、描述统计、2×2 表数据导出</li>
  <li><code>did_alt_y.do</code> — 更换被解释变量的稳健性回归</li>
  <li><code>make_did_tables.py</code> — 生成两张三线表 PNG/SVG 与本报告</li>
  <li><code>did_coefs.csv / did_stats.csv / did_desc.csv / did_2x2.csv / did_groups.csv / did_alt_y.csv</code> — 中间结果数据</li>
</ul>

<div class="foot">本报告由 WorkBuddy 基于本机 Stata 18 SE 实际运行结果自动生成；所有系数、标准误与统计量均为真实输出，未作任何修饰。</div>
</div></body></html>'''

with open(os.path.join(BASE, 'DID基准回归结果报告.html'), 'w', encoding='utf-8') as f:
    f.write(html)

print('CUT =', CUT)
print('2x2 DID =', round(DID, 6), ' se =', round(se_DID, 6), ' t =', round(DID / se_DID, 4))
print('DID coefs:', [(round(c, 4), round(s, 4)) for c, s in (t1, t2, t3)])
print('SAVED: DID基准回归三线表.png/.svg, 双向差分表.png/.svg, DID基准回归结果报告.html')

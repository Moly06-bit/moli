# -*- coding: utf-8 -*-
"""生成异质性分析三线表、森林图（PNG/SVG）与中文 HTML 报告。

数据来源：did_hetero_groups.csv / did_hetero_interact.csv，均为本机 Stata 18 实测输出。
"""
import os
import csv
import html
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

BASE = r'E:\2026-11-13-15-20-18'

# ---------- 中文字体 ----------
FONT_CANDIDATES = [
    r'C:\Windows\Fonts\simsun.ttc',
    r'C:\Windows\Fonts\msyh.ttc',
    r'C:\Windows\Fonts\simhei.ttf',
]
BODY = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
BOLD = r'C:\Windows\Fonts\simhei.ttf' if os.path.exists(r'C:\Windows\Fonts\simhei.ttf') else BODY
matplotlib.rcParams['svg.fonttype'] = 'path'
matplotlib.rcParams['axes.unicode_minus'] = False


def fp(size, bold=False):
    path = BOLD if bold else BODY
    return FontProperties(fname=path, size=size) if path else FontProperties(size=size)


def readcsv(name):
    with open(os.path.join(BASE, name), 'r', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


# ---------- Student t 双侧 p 值（不依赖 scipy） ----------
def betacf(a, b, x):
    maxit, eps, fpmin = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betai(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * betacf(a, b, x) / a
    return 1.0 - bt * betacf(b, a, 1.0 - x) / b


def t_p_two_sided(t, df):
    return betai(df / 2.0, 0.5, df / (df + t * t))


def p_of(row, df_from_clusters=False):
    if 'p' in row and row['p'] not in ('', '.'):
        return float(row['p'])
    t = float(row['t']) if 't' in row else float(row['coef']) / float(row['se'])
    df = float(row['N_g']) - 1.0 if df_from_clusters else 1e7
    return t_p_two_sided(t, df)


def stars(p):
    if p < 0.01:
        return '***'
    if p < 0.05:
        return '**'
    if p < 0.10:
        return '*'
    return ''


def fmt_p(p):
    return '<0.001' if p < 0.001 else f'{p:.4f}'


def fmt_coef(c, p):
    return f'{c:.3f}{stars(p)}'


groups = readcsv('did_hetero_groups.csv')
inter = readcsv('did_hetero_interact.csv')
coef_rows = readcsv('did_coefs.csv')
stat_rows = readcsv('did_stats.csv')

m3_did = next(r for r in coef_rows if r['model'] == 'm3' and r['var'] == 'DID')
m3_stat = next(r for r in stat_rows if r['model'] == 'm3')
m3_c, m3_s = float(m3_did['coef']), float(m3_did['se'])
m3_t = m3_c / m3_s
m3_df = int(float(m3_stat['N_g'])) - 1
m3_p = t_p_two_sided(m3_t, m3_df)

for r in groups:
    r['_p'] = p_of(r, df_from_clusters=True)
    r['_t'] = float(r['t']) if 't' in r else float(r['coef']) / float(r['se'])
for r in inter:
    r['_p'] = p_of(r)

east = next(r for r in groups if r['dimension'] == '地区' and r['glabel'] == '东部')
nonsoe = next(r for r in groups if r['dimension'] == '产权性质' and r['glabel'] == '非国有')
min_inter_p = min(r['_p'] for r in inter)
sig_groups = [r for r in groups if r['_p'] < 0.10]


# ---------- 绘图工具 ----------
def mkaxes(figsize):
    fig = plt.figure(figsize=figsize, dpi=300, facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    return fig, ax


def T(ax, x, y, s, size=9.5, bold=False, ha='left', color='#111111'):
    ax.text(x, y, s, fontproperties=fp(size, bold), ha=ha, va='center', color=color)


def RULE(ax, y, lw=1.5, x0=0.055, x1=0.945):
    ax.plot([x0, x1], [y, y], color='#111111', lw=lw, solid_capstyle='butt', clip_on=False)


# ============================================================
# 表 3  异质性分析三线表（Panel A 分组回归 + Panel B 组间差异）
# ============================================================
fig, ax = mkaxes((12.6, 11.4))
T(ax, 0.5, 0.982, '表 3  异质性分析：分组回归与组间差异检验', 14.5, True, 'center')
T(ax, 0.5, 0.963, '被解释变量：TobinQ  |  双向固定效应  |  公司层面聚类稳健标准误', 9.5, False, 'center', '#444444')
RULE(ax, 0.948, 1.7)

# --- Panel A ---
T(ax, 0.055, 0.926, 'Panel A  分组回归（DID 对 TobinQ）', 11, True)
axA = [0.065, 0.205, 0.355, 0.475, 0.585, 0.685, 0.785, 0.895]
headersA = ['维度', '组别', 'DID 系数', '聚类 SE', 't 值', 'N', '公司数', 'R2_w']
for x, h in zip(axA, headersA):
    T(ax, x, 0.901, h, 9.5, True, 'center')
RULE(ax, 0.886, 0.8)

prev_dim = None
for i, r in enumerate(groups):
    y = 0.862 - i * 0.0415
    dim = r['dimension'] if r['dimension'] != prev_dim else ''
    prev_dim = r['dimension']
    p = r['_p']
    coef_color = '#8a2b2b' if p < 0.10 else '#111111'
    vals = [
        dim,
        r['glabel'],
        fmt_coef(float(r['coef']), p),
        f"{float(r['se']):.3f}",
        f"{float(r['_t']):.2f}",
        f"{int(float(r['N'])):,}",
        f"{int(float(r['N_g'])):,}",
        f"{float(r['r2_w']):.3f}",
    ]
    for j, (x, v) in enumerate(zip(axA, vals)):
        T(ax, x, y, v, 9.4, j == 0, 'left' if j <= 1 else 'center',
          coef_color if j == 2 else '#111111')

RULE(ax, 0.485, 0.8)
notesA = [
    '注：***、**、* 分别表示 1%、5%、10% 显著性水平；括号内/相邻列为公司层面聚类稳健标准误。',
    '每组均估计 xtreg TobinQ DID 控制变量 i.year, fe vce(cluster stkcd)；控制变量与基准列(3)一致。',
    '分组变量为时间不变：地区/产权/管制行业取公司基期值，规模按公司样本期平均 Size 的中位数划分。',
    f'全样本基准列(3) DID={m3_c:.3f} ({m3_s:.3f})，t={m3_t:.2f}，p={fmt_p(m3_p)}，主效应不显著；本表仅用于识别组间差异。',
]
for i, n in enumerate(notesA):
    T(ax, 0.055, 0.458 - i * 0.022, n, 8.2, color='#333333')
RULE(ax, 0.365, 1.7)

# --- Panel B ---
T(ax, 0.055, 0.338, 'Panel B  完全交互模型：组间差异检验', 11, True)
axB = [0.065, 0.290, 0.480, 0.610, 0.720, 0.855]
headersB = ['维度', '组间对比', 'DID 系数差值', '聚类 SE', 't 值', 'p 值']
for x, h in zip(axB, headersB):
    T(ax, x, 0.313, h, 9.5, True, 'center')
RULE(ax, 0.298, 0.8)

for i, r in enumerate(inter):
    y = 0.273 - i * 0.036
    p = r['_p']
    vals = [
        r['dimension'],
        r['term'],
        fmt_coef(float(r['coef']), p),
        f"{float(r['se']):.3f}",
        f"{float(r['t']):.2f}",
        fmt_p(p),
    ]
    for j, (x, v) in enumerate(zip(axB, vals)):
        T(ax, x, y, v, 9.4, j == 0, 'left' if j <= 1 else 'center')

RULE(ax, 0.080, 0.8)
notesB = [
    '注：组间差异来自 i.group##(c.DID 控制变量 i.year) 的完全交互模型，允许 DID、控制变量与年份效应随组变化。',
    '该设定与逐组分别回归口径一致；交互项系数即组间 DID 系数差，地区"东部 vs 中部"由 lincom 得到。',
    f'所有组间差异均未达到 10% 显著性水平（最小 p={fmt_p(min_inter_p)}）；不能据此认定某一组显著更受益。',
]
for i, n in enumerate(notesB):
    T(ax, 0.055, 0.060 - i * 0.020, n, 8.2, color='#333333')
RULE(ax, 0.004, 1.7)

fig.savefig(os.path.join(BASE, '异质性分析三线表.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '异质性分析三线表.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# 图 4  分组系数与组间差异森林图
# ============================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 7.2), dpi=300, facecolor='white')
fig.subplots_adjust(left=0.18, right=0.86, bottom=0.22, top=0.88, wspace=0.50)

def forest(ax, rows, labels, title, show_p=True):
    ypos = list(range(len(rows)))[::-1]
    coefs = [float(r['coef']) for r in rows]
    ses = [float(r['se']) for r in rows]
    ps = [r['_p'] for r in rows]
    colors = ['#8a2b2b' if p < 0.01 else ('#c46b6b' if p < 0.10 else '#5b6470') for p in ps]
    ax.errorbar(coefs, ypos, xerr=[1.96 * s for s in ses], fmt='none',
                ecolor='#aab0b8', elinewidth=1.2, capsize=3, zorder=1)
    ax.scatter(coefs, ypos, c=colors, s=38, zorder=2, edgecolors='white', linewidths=0.6)
    ax.axvline(0, color='#8a2b2b', lw=1.1, ls='--', zorder=0)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontproperties=fp(9))
    for tick in ax.get_xticklabels():
        tick.set_fontproperties(fp(9))
    ax.set_xlabel('DID 系数 / 组间差值（95% CI）', fontproperties=fp(10))
    ax.set_title(title, fontproperties=fp(12, True), pad=12)
    ax.grid(axis='x', color='#e5e7eb', lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    lo = min(c - 1.96 * s for c, s in zip(coefs, ses)) - 0.030
    hi = max(c + 1.96 * s for c, s in zip(coefs, ses)) + 0.065
    ax.set_xlim(lo, hi)
    for y, p in zip(ypos, ps):
        if show_p:
            ax.text(0.985, y, f'p={fmt_p(p)}', transform=ax.get_yaxis_transform(),
                    fontproperties=fp(8.2), va='center', ha='right', color='#444444',
                    bbox=dict(facecolor='white', edgecolor='none', pad=1.2), clip_on=True)
    for spine in ['top', 'right', 'left']:
        ax.spines[spine].set_visible(False)
    ax.spines['bottom'].set_color('#9ca3af')
    ax.tick_params(axis='y', length=0)

forest(
    ax1, groups,
    [f"{r['dimension']}-{r['glabel']}" for r in groups],
    'A. 分组回归 DID 系数',
    show_p=False,
)
forest(
    ax2, inter,
    [f"{r['dimension']}: {r['term']}" for r in inter],
    'B. 完全交互模型组间差值',
)

fig.text(0.5, 0.105,
         '注：圆点为点估计，横线为 95% CI = 系数 +/- 1.96 x 公司聚类稳健标准误（正态近似）；'
         '深红表示 p<0.01，浅红表示 p<0.10，灰色表示不显著。',
         fontproperties=fp(8.8), ha='center', color='#333333')
fig.text(0.5, 0.068,
         '数据来源：用户提供的上市公司面板（2001-2024）；本机 Stata 18 于 2026-12-01 运行 did_hetero.do。'
         '主效应不显著，图中结果仅作探索性组间比较。',
         fontproperties=fp(8.5), ha='center', color='#555555')

fig.savefig(os.path.join(BASE, '异质性分析结果图.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '异质性分析结果图.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# HTML 报告
# ============================================================
def esc(s):
    return html.escape(str(s), quote=True)


def htable(headers, rows, aligns=None):
    aligns = aligns or ['left'] + ['right'] * (len(headers) - 1)
    th = ''.join(f'<th style="text-align:{a}">{esc(h)}</th>' for h, a in zip(headers, aligns))
    body = []
    for r in rows:
        tds = ''.join(f'<td style="text-align:{a}">{esc(v)}</td>' for v, a in zip(r, aligns))
        body.append(f'<tr>{tds}</tr>')
    return f'<table><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table>'


group_html = []
prev_dim = None
for r in groups:
    dim = r['dimension'] if r['dimension'] != prev_dim else ''
    prev_dim = r['dimension']
    group_html.append([
        dim, r['glabel'], fmt_coef(float(r['coef']), r['_p']),
        f"{float(r['se']):.3f}", f"{float(r['_t']):.2f}", fmt_p(r['_p']),
        f"{int(float(r['N'])):,}", f"{int(float(r['N_g'])):,}", f"{float(r['r2_w']):.3f}",
    ])

inter_html = [[
    r['dimension'], r['term'], fmt_coef(float(r['coef']), r['_p']),
    f"{float(r['se']):.3f}", f"{float(r['t']):.2f}", fmt_p(r['_p']),
] for r in inter]

sig_text = '、'.join(f"{r['dimension']}-{r['glabel']}（{fmt_coef(float(r['coef']), r['_p'])}，p={fmt_p(r['_p'])}）" for r in sig_groups) or '无'
source_line = ('数据来源：用户提供的上市公司面板 D:\\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta'
               '（2001-2024）；政策生效年来自项目内国务院分八批跨境电商综试区批复名单。'
               '所有回归数值由本机 Stata 18 于 2026-12-01 运行 did_hetero.do 输出。')

css = '''
:root { --ink:#1a1a1a; --muted:#5b6470; --line:#d7dbe0; --accent:#8a2b2b; --accent2:#c46b6b; --bg:#ffffff; --soft:#f7f4f2; }
* { box-sizing:border-box; }
body { margin:0; padding:36px 6vw 60px; background:var(--bg); color:var(--ink);
       font-family:"Microsoft YaHei","SimSun",Arial,sans-serif; line-height:1.75; }
h1 { font-size:26px; margin:0 0 6px; letter-spacing:.5px; }
h2 { font-size:19px; margin:34px 0 12px; padding-left:10px; border-left:4px solid var(--accent); }
h3 { font-size:15px; margin:22px 0 8px; }
.sub { color:var(--muted); font-size:13px; margin-bottom:24px; }
.tldr { background:var(--soft); border:1px solid #e3d3cf; border-left:5px solid var(--accent);
        padding:16px 20px; border-radius:6px; margin:18px 0 24px; }
.tldr strong { color:var(--accent); }
.cards { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:18px 0 8px; }
.card { border:1px solid var(--line); border-radius:6px; padding:14px; background:#fff; }
.card .k { font-size:12px; color:var(--muted); }
.card .v { font-size:21px; font-weight:700; color:var(--accent); margin:4px 0 2px; }
.card .d { font-size:12px; color:var(--muted); }
table { width:100%; border-collapse:collapse; font-size:13px; margin:10px 0 8px; }
th,td { padding:8px 10px; border-bottom:1px solid var(--line); }
thead th { border-top:2px solid var(--ink); border-bottom:1.5px solid var(--ink); background:#fafafa; font-weight:700; }
tbody tr:last-child td { border-bottom:2px solid var(--ink); }
tbody tr:hover { background:#faf7f6; }
img { max-width:100%; height:auto; border:1px solid var(--line); border-radius:6px; display:block; margin:14px auto; }
.figure { margin:22px 0; }
.note { font-size:12px; color:var(--muted); margin:6px 0 18px; }
.callout { border:1px solid #e3d3cf; background:#fcf9f8; padding:14px 18px; border-radius:6px; }
.warn { color:var(--accent); font-weight:700; }
code { background:#f2f3f5; padding:2px 5px; border-radius:3px; font-family:Consolas,monospace; font-size:12px; }
ul,ol { padding-left:22px; }
a { color:var(--accent); text-decoration:none; }
a:hover { text-decoration:underline; }
.files { display:flex; flex-wrap:wrap; gap:10px; margin-top:10px; }
.files a { border:1px solid var(--line); padding:7px 12px; border-radius:4px; background:#fff; font-size:13px; }
@media (max-width:900px){ .cards{grid-template-columns:repeat(2,1fr);} }
'''

report = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>跨境电商综试区政策异质性分析报告</title>
<style>{css}</style>
</head>
<body>
<h1>跨境电商综合试验区政策与企业价值：异质性分析</h1>
<div class="sub">探索性结果 | 被解释变量 TobinQ | 样本 2001-2024 | 生成日期 2026-12-01</div>

<div class="tldr">
  <strong>结论先行：</strong>基准双向固定效应回归中，DID 对 TobinQ 的主效应为
  <strong>{m3_c:.3f}</strong>（聚类 SE {m3_s:.3f}，t={m3_t:.2f}，p={fmt_p(m3_p)}），<strong>不显著</strong>。
  因此以下异质性分析只用于识别组间差异与描述性模式，<strong>不能宣称政策整体有效</strong>，也不能把某一组的显著系数直接解释为"该组受益于政策"。
</div>

<div class="cards">
  <div class="card"><div class="k">全样本主效应 m3</div><div class="v">{m3_c:.3f}</div><div class="d">p={fmt_p(m3_p)}，不显著</div></div>
  <div class="card"><div class="k">东部组内 DID</div><div class="v">{float(east['coef']):.3f}{stars(east['_p'])}</div><div class="d">p={fmt_p(east['_p'])}，组间差异仍不显著</div></div>
  <div class="card"><div class="k">非国有组内 DID</div><div class="v">{float(nonsoe['coef']):.3f}{stars(nonsoe['_p'])}</div><div class="d">p={fmt_p(nonsoe['_p'])}，仅边际显著</div></div>
  <div class="card"><div class="k">组间检验最小 p</div><div class="v">{fmt_p(min_inter_p)}</div><div class="d">所有维度差异均不显著</div></div>
</div>
<div class="note">{esc(source_line)}</div>

<h2>1. 方法与口径</h2>
<div class="callout">
  <p><strong>为什么改口径：</strong>简单交互项 <code>c.DID##i.group</code> 会把控制变量与年份效应约束为全样本相同，
  与"逐组分别回归"不可比，前一轮曾出现方向相反甚至虚假的规模异质性。
  本版统一使用<strong>完全交互模型</strong>：</p>
  <p><code>xtreg TobinQ i.group##(c.DID c.Size ... i.year), fe vce(cluster stkcd)</code></p>
  <p>分组主效应被公司固定效应吸收，但 <code>DID x group</code> 仍可识别。分组变量全部设为<strong>时间不变</strong>：
  地区、产权、管制行业取公司基期值；规模按公司样本期平均 Size 的中位数划分。
  这样交互项差值与两组回归系数之差严格一致，例如规模差值
  {float(groups[6]['coef']):.6f} - {float(groups[5]['coef']):.6f} = {float(inter[1]['coef']):.6f}。</p>
</div>

<h2>2. 分组回归结果</h2>
<div class="figure">
  {htable(['维度','组别','DID 系数','聚类 SE','t 值','p 值','N','公司数','R2_w'], group_html)}
  <div class="note">注：***、**、* 分别表示 1%、5%、10% 显著性水平；p 值为 Stata 公司聚类稳健 t 分布双侧值。
  仅 {esc(sig_text)} 达到 10% 显著性。{esc(source_line)}</div>
</div>

<h2>3. 组间差异检验</h2>
<div class="figure">
  {htable(['维度','组间对比','DID 系数差值','聚类 SE','t 值','p 值'], inter_html)}
  <div class="note">注：差值方向为"前者 - 后者"；地区"东部 vs 中部"由完全交互模型内 <code>lincom</code> 得到。
  所有 p 值均大于 0.10，最小 p={fmt_p(min_inter_p)}。{esc(source_line)}</div>
</div>

<h2>4. 学术三线表与森林图</h2>
<div class="figure">
  <img src="异质性分析三线表.svg" alt="异质性分析三线表">
  <div class="note">表 3：Panel A 分组回归，Panel B 完全交互模型组间差异。可下载
    <a href="异质性分析三线表.png">PNG</a> / <a href="异质性分析三线表.svg">SVG</a>。</div>
</div>
<div class="figure">
  <img src="异质性分析结果图.svg" alt="异质性分析森林图">
  <div class="note">图 4：左为 9 个分组的 DID 系数及 95% CI，右为 6 个组间差值及 95% CI。可下载
    <a href="异质性分析结果图.png">PNG</a> / <a href="异质性分析结果图.svg">SVG</a>。</div>
</div>

<h2>5. 解释、边界与反向声音</h2>
<ol>
  <li><span class="warn">主效应不显著是硬约束。</span>基准列(3) p={fmt_p(m3_p)}；描述性 2x2 均值差分虽为 +0.074***，
      但共同时间趋势被年份固定效应吸收，正式估计不支持整体政策提升 TobinQ。</li>
  <li><strong>组内显著不等于组间异质性。</strong>东部组内 DID={float(east['coef']):.3f}***（p={fmt_p(east['_p'])}），
      非国有组内 DID={float(nonsoe['coef']):.3f}*（p={fmt_p(nonsoe['_p'])}）；
      但"东部 vs 西部"p={fmt_p(inter[4]['_p'])}，"东部 vs 中部"p={fmt_p(inter[5]['_p'])}，
      "国有 vs 非国有"p={fmt_p(inter[0]['_p'])}，均不能拒绝组间系数相等。</li>
  <li><strong>东部结果可能来自样本结构与共同冲击。</strong>东部 N={int(float(east['N'])):,}，占全样本约
      {float(east['N'])/float(m3_stat['N'])*100:.1f}%，且试点城市与政策时点分布更集中。
      组内正系数更可能反映东部企业价值共同趋势，而不是可归因于综试区的因果效应。</li>
  <li><strong>政策传导链有边界。</strong>综试区是分批扩容的地方试点，政策强度与覆盖随批次变化；
      理论链条为"城市试点 -> 所在地企业经营/融资环境 -> TobinQ"，但本样本是全部上市公司而非跨境电商企业，
      因而识别的是城市层面政策的平均关联，不能直接映射为具体受益标的或产业链受益排序。</li>
  <li><strong>交错 DID 与样本期限制。</strong>八批生效年 2015/2016/2019/2020/2020/2022/2023/2025；
      第 8 批 2025 年生效，样本期截至 2024，按"尚未处理"处理组计入，其 DID 恒为 0。
      若作为论文主结果，建议补充事件研究、平行趋势检验与异质性处理时点稳健估计量。</li>
  <li><strong>多重检验。</strong>共 9 组分组回归；东部 p={fmt_p(east['_p'])} 在 Bonferroni 阈值 0.0056 下仍显著，
      但这只强化"东部组内关联"的描述，不改变"组间差异不显著"与"整体主效应不显著"两个结论。</li>
</ol>

<h2>6. 我的判断</h2>
<p>我倾向于把这份异质性分析放在论文/报告的<strong>附录或稳健性部分</strong>：它可以说明
"政策效应在可观测分组间没有稳健差异"，并提示未来按区域制度环境或企业数字化程度做更细机制检验；
但不应作为"政策对东部/非国有企业有效"的主结论，更不能在基准回归不显著时被包装成正向发现。</p>

<h2>7. 复现与文件</h2>
<p>复现命令：<code>"C:\\Program Files\\Stata18\\StataSE-64.exe" /e do did_hetero.do</code>，
再由 <code>make_hetero_tables.py</code> 读取两个 CSV 生成图表与报告。</p>
<div class="files">
  <a href="did_hetero.do">Stata do 文件</a>
  <a href="did_hetero_groups.csv">分组回归 CSV</a>
  <a href="did_hetero_interact.csv">组间检验 CSV</a>
  <a href="异质性分析三线表.png">三线表 PNG</a>
  <a href="异质性分析三线表.svg">三线表 SVG</a>
  <a href="异质性分析结果图.png">森林图 PNG</a>
  <a href="异质性分析结果图.svg">森林图 SVG</a>
</div>
<div class="note" style="margin-top:24px">本报告为学术实证结果整理，不构成投资建议；所有数值均可由上述 Stata 脚本与原始 dta 复现。</div>
</body>
</html>
'''

with open(os.path.join(BASE, '异质性分析报告.html'), 'w', encoding='utf-8') as f:
    f.write(report)

print('DONE')
print(f'm3: coef={m3_c:.6f} se={m3_s:.6f} t={m3_t:.4f} p={m3_p:.6f}')
print(f'min interaction p={min_inter_p:.6f}')
print(f'significant groups: {sig_text}')

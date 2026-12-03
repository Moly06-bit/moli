# -*- coding: utf-8 -*-
"""生成机制分析三线表、间接效应森林图、传导链图与中文 HTML 报告。

数据来源：did_mech_results.csv / did_coefs.csv / did_stats.csv，均为本机 Stata 18 实测输出。
"""
import os
import csv
import html
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch

BASE = r'E:\2026-11-13-15-20-18'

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


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float('nan')


def is_missing(x):
    try:
        return math.isnan(float(x))
    except (TypeError, ValueError):
        return True


def fmt_p(p):
    p = fnum(p)
    if math.isnan(p):
        return '-'
    return '<0.001' if p < 0.001 else f'{p:.4f}'


def stars(p):
    p = fnum(p)
    if math.isnan(p):
        return ''
    if p < 0.01:
        return '***'
    if p < 0.05:
        return '**'
    if p < 0.10:
        return '*'
    return ''


def cf(c, p):
    c = fnum(c)
    if math.isnan(c):
        return '-'
    return f'{c:.4f}{stars(p)}'


def cse(c, s, p):
    return f'{cf(c,p)} ({fnum(s):.4f})'


# ---------- Student t 双侧 p（基准主效应） ----------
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


rows = readcsv('did_mech_results.csv')
coef_rows = readcsv('did_coefs.csv')
stat_rows = readcsv('did_stats.csv')
m3_did = next(r for r in coef_rows if r['model'] == 'm3' and r['var'] == 'DID')
m3_stat = next(r for r in stat_rows if r['model'] == 'm3')
m3_c, m3_s = fnum(m3_did['coef']), fnum(m3_did['se'])
m3_t = m3_c / m3_s
m3_p = t_p_two_sided(m3_t, fnum(m3_stat['N_g']) - 1)

for r in rows:
    for k in list(r):
        r[k + '_n'] = fnum(r[k])

DEF = {
    'ATO': ('总资产周转率', '经营效率'),
    'Cashflow': ('现金流比率', '内源资金/现金流'),
    'Growth': ('营业收入增长率', '市场扩张与成长'),
    'AgC1_2': ('经营费用率', '制度性交易成本（间接代理）'),
    'ROA': ('总资产净利润率', '盈利能力/经营效益'),
    'Lev': ('资产负债率', '融资结构与杠杆'),
}
REPS = int(fnum(rows[0]['reps'])) if rows else 200

a_sig = [r for r in rows if not is_missing(r['a_p']) and fnum(r['a_p']) < 0.05]
b_sig = [r for r in rows if not is_missing(r['b_p']) and fnum(r['b_p']) < 0.05]
boot_sig = [r for r in rows if not is_missing(r['boot_p']) and fnum(r['boot_p']) < 0.05]
sobel_sig = [r for r in rows if not is_missing(r['sobel_p']) and fnum(r['sobel_p']) < 0.05]


def channel_conclusion(r):
    a = fnum(r['a_p'])
    b = fnum(r['b_p'])
    ib = fnum(r['boot_p'])
    if not math.isnan(ib) and ib < 0.05:
        return '间接效应显著'
    if not math.isnan(a) and a < 0.05 and (math.isnan(b) or b >= 0.05):
        return '仅政策影响渠道'
    if not math.isnan(b) and b < 0.05 and (math.isnan(a) or a >= 0.05):
        return '仅渠道关联Y'
    if not math.isnan(a) and a < 0.10 and not math.isnan(b) and b < 0.10:
        return '弱关联（10%）'
    return '无显著关联'


# ---------- 通用绘图工具 ----------
def mkaxes(figsize):
    fig = plt.figure(figsize=figsize, dpi=300, facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    return fig, ax


def T(ax, x, y, s, size=9.0, bold=False, ha='left', color='#111111'):
    ax.text(x, y, s, fontproperties=fp(size, bold), ha=ha, va='center', color=color)


def RULE(ax, y, lw=1.5, x0=0.045, x1=0.955):
    ax.plot([x0, x1], [y, y], color='#111111', lw=lw, solid_capstyle='butt', clip_on=False)


# ============================================================
# 表 4  机制分析三线表
# ============================================================
fig, ax = mkaxes((13.8, 12.0))
T(ax, 0.5, 0.986, '表 4  机制分析：政策、渠道变量与企业价值', 14.5, True, 'center')
T(ax, 0.5, 0.968, '被解释变量 TobinQ | 公司FE + 年份FE | 公司层面聚类稳健标准误 | 主效应不显著前提下仅作渠道关联检验', 9.2, False, 'center', '#444444')
RULE(ax, 0.950, 1.7)

# --- Panel A ---
T(ax, 0.045, 0.929, 'Panel A  三步回归系数', 11, True)
XA = [0.052, 0.155, 0.285, 0.420, 0.555, 0.680, 0.790, 0.895]
HA = ['渠道', '中介变量', 'a: 政策 -> M', 'b: M -> TobinQ', "c': 直接效应", 'c: 总效应', 'N', 'R2(1)/(2)']
for x, h in zip(XA, HA):
    T(ax, x, 0.904, h, 9.0, True, 'center')
RULE(ax, 0.887, 0.8)

for i, r in enumerate(rows):
    y = 0.859 - i * 0.048
    vals = [
        r['channel'],
        r['mediator'],
        cse(r['a_coef'], r['a_se'], r['a_p']),
        cse(r['b_coef'], r['b_se'], r['b_p']),
        cse(r['direct_coef'], r['direct_se'], r['direct_p']),
        cse(r['total_coef'], r['total_se'], r['total_p']),
        f"{int(fnum(r['N'])):,}",
        f"{fnum(r['r2_a']):.3f}/{fnum(r['r2_b']):.3f}",
    ]
    for j, (x, v) in enumerate(zip(XA, vals)):
        col = '#8a2b2b' if j in (2, 3, 4, 5) and not is_missing(r[['a_p', 'b_p', 'direct_p', 'total_p'][j - 2]]) and fnum(r[['a_p', 'b_p', 'direct_p', 'total_p'][j - 2]]) < 0.10 else '#111111'
        T(ax, x, y, v, 8.4 if j >= 2 else 9.0, j == 0, 'left' if j <= 1 else 'center', col)

RULE(ax, 0.590, 0.8)
notesA = [
    '注：***、**、* 分别表示 1%、5%、10% 显著性水平；括号内为公司层面聚类稳健标准误，p 值来自 Stata t 分布。',
    '三步回归使用同一样本：a 来自 M = DID + 控制变量 + FE；b 与 c-prime 来自 TobinQ = DID + M + 控制变量 + FE；c 为同一样本不含 M 的总效应。',
    '控制变量动态剔除中介变量自身；中介变量为 ATO、Cashflow、Growth、AgC1_2、ROA、Lev；SOE 被公司 FE 吸收，未列入控制集。',
]
for i, n in enumerate(notesA):
    T(ax, 0.045, 0.565 - i * 0.022, n, 8.0, color='#333333')
RULE(ax, 0.495, 1.7)

# --- Panel B ---
T(ax, 0.045, 0.470, 'Panel B  间接效应检验（Sobel 与公司层面聚类 Bootstrap）', 11, True)
XB = [0.052, 0.185, 0.340, 0.495, 0.635, 0.765, 0.895]
HB = ['渠道', 'Sobel 间接效应', 'Sobel z / p', 'Bootstrap 间接效应', 'Bootstrap z / p', '95% CI', '关联判断']
for x, h in zip(XB, HB):
    T(ax, x, 0.445, h, 9.0, True, 'center')
RULE(ax, 0.428, 0.8)

for i, r in enumerate(rows):
    y = 0.400 - i * 0.040
    ib, ibse = fnum(r['ind_boot']), fnum(r['boot_se'])
    lo, hi = ib - 1.96 * ibse, ib + 1.96 * ibse
    vals = [
        r['channel'],
        cse(r['ind_sobel'], r['sobel_se'], r['sobel_p']),
        f"{fnum(r['sobel_z']):.2f} / {fmt_p(r['sobel_p'])}",
        cse(r['ind_boot'], r['boot_se'], r['boot_p']),
        f"{fnum(r['boot_z']):.2f} / {fmt_p(r['boot_p'])}",
        f"[{lo:.4f}, {hi:.4f}]",
        channel_conclusion(r),
    ]
    for j, (x, v) in enumerate(zip(XB, vals)):
        col = '#8a2b2b' if j in (1, 3) and not is_missing(r[['sobel_p', 'boot_p'][(j - 1) // 2]]) and fnum(r[['sobel_p', 'boot_p'][(j - 1) // 2]]) < 0.05 else '#111111'
        T(ax, x, y, v, 8.4 if j >= 1 else 9.0, j == 0, 'left' if j <= 1 else 'center', col)

RULE(ax, 0.170, 0.8)
notesB = [
    f'注：间接效应 = a x b；Sobel SE 按 sqrt(b^2 x SE(a)^2 + a^2 x SE(b)^2) 计算，假定 a 与 b 独立。',
    f'Bootstrap 为 {REPS} 次公司层面整群重抽样（cluster stkcd，idcluster newid，seed 20261201），p 值采用正态近似；95% CI = 点估计 +/- 1.96 x Bootstrap SE。',
    f'基准全样本列(3) DID={m3_c:.3f} ({m3_s:.3f})，t={m3_t:.2f}，p={fmt_p(m3_p)}，主效应不显著；间接效应不能替代总效应成为政策有效证据。',
    '本数据无 SA/KZ、研发、专利、数字化文本、TFP 等直接机制变量；以上均为财务代理，创新与数字化转型渠道属于数据缺口。',
]
for i, n in enumerate(notesB):
    T(ax, 0.045, 0.145 - i * 0.022, n, 8.0, color='#333333')
RULE(ax, 0.050, 1.7)

fig.savefig(os.path.join(BASE, '机制分析三线表.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '机制分析三线表.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# 图 5  政策 -> 渠道 与 间接效应森林图
# ============================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 7.0), dpi=300, facecolor='white')
fig.subplots_adjust(left=0.19, right=0.86, bottom=0.23, top=0.88, wspace=0.52)

def forest(ax, vals, ses, labels, title, ps=None, show_p=False):
    ypos = list(range(len(vals)))[::-1]
    ps = ps or [float('nan')] * len(vals)
    colors = ['#8a2b2b' if (not math.isnan(p) and p < 0.01) else ('#c46b6b' if (not math.isnan(p) and p < 0.10) else '#5b6470') for p in ps]
    ax.errorbar(vals, ypos, xerr=[1.96 * s for s in ses], fmt='none',
                ecolor='#aab0b8', elinewidth=1.2, capsize=3, zorder=1)
    ax.scatter(vals, ypos, c=colors, s=38, zorder=2, edgecolors='white', linewidths=0.6)
    ax.axvline(0, color='#8a2b2b', lw=1.1, ls='--', zorder=0)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontproperties=fp(9))
    for tick in ax.get_xticklabels():
        tick.set_fontproperties(fp(9))
    ax.set_xlabel('系数 / 间接效应（95% CI）', fontproperties=fp(10))
    ax.set_title(title, fontproperties=fp(12, True), pad=12)
    ax.grid(axis='x', color='#e5e7eb', lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    lo = min(v - 1.96 * s for v, s in zip(vals, ses)) - 0.02
    hi = max(v + 1.96 * s for v, s in zip(vals, ses)) + 0.02
    ax.set_xlim(lo, hi)
    if show_p:
        for y, p in zip(ypos, ps):
            ax.text(0.985, y, 'p=' + fmt_p(p), transform=ax.get_yaxis_transform(),
                    fontproperties=fp(8.2), va='center', ha='right', color='#444444',
                    bbox=dict(facecolor='white', edgecolor='none', pad=1.2), clip_on=True)
    for spine in ['top', 'right', 'left']:
        ax.spines[spine].set_visible(False)
    ax.spines['bottom'].set_color('#9ca3af')
    ax.tick_params(axis='y', length=0)

forest(
    ax1,
    [fnum(r['a_coef']) for r in rows],
    [fnum(r['a_se']) for r in rows],
    [f"{r['channel']} ({r['mediator']})" for r in rows],
    'A. 政策对渠道变量的影响 (a)',
    ps=[fnum(r['a_p']) for r in rows],
)
forest(
    ax2,
    [fnum(r['ind_boot']) for r in rows],
    [fnum(r['boot_se']) for r in rows],
    [r['channel'] for r in rows],
    'B. Bootstrap 间接效应 (a x b)',
    ps=[fnum(r['boot_p']) for r in rows],
    show_p=True,
)
fig.text(0.5, 0.110,
         '注：圆点为点估计，横线为 95% CI = 估计值 +/- 1.96 x 标准误；深红 p<0.01，浅红 p<0.10，灰色不显著。',
         fontproperties=fp(8.8), ha='center', color='#333333')
fig.text(0.5, 0.073,
         '数据来源：用户提供的上市公司面板（2001-2024）；本机 Stata 18 于 2026-12-01 运行 did_mechanism.do。'
         '基准主效应不显著，本图仅作探索性渠道比较。',
         fontproperties=fp(8.5), ha='center', color='#555555')
fig.savefig(os.path.join(BASE, '机制分析间接效应图.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '机制分析间接效应图.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# 图 6  机制传导链（静态 SVG/PNG）
# ============================================================
fig, ax = mkaxes((13.6, 4.6))
T(ax, 0.5, 0.940, '图 6  跨境电商综试区政策 -> 可观测渠道 -> 企业价值（传导链与数据边界）', 13, True, 'center')
RULE(ax, 0.895, 1.4, 0.04, 0.96)

def box(x, y, w, h, text, fc, ec, size=10, bold=False):
    p = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.01,rounding_size=0.012',
                       linewidth=1.2, edgecolor=ec, facecolor=fc, transform=ax.transAxes)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, fontproperties=fp(size, bold),
            ha='center', va='center', color='#111111', transform=ax.transAxes)

box(0.035, 0.40, 0.185, 0.20, '政策冲击\n跨境电商综试区 DID', '#f7e9e6', '#8a2b2b', 10.5, True)
box(0.305, 0.58, 0.390, 0.14, '制度成本 / 经营费用率 (AgC1_2)', '#f3f5f7', '#7b8794')
box(0.305, 0.41, 0.390, 0.14, '现金流 / 融资结构 (Cashflow, Lev)', '#f3f5f7', '#7b8794')
box(0.305, 0.24, 0.390, 0.14, '经营效率 / 成长 / 盈利 (ATO, Growth, ROA)', '#f3f5f7', '#7b8794')
box(0.775, 0.40, 0.185, 0.20, '企业价值\nTobinQ', '#eef3f8', '#3f5f80', 10.5, True)

ax.annotate('', xy=(0.305, 0.65), xytext=(0.220, 0.50),
            arrowprops=dict(arrowstyle='->', lw=1.4, color='#8a2b2b'))
ax.annotate('', xy=(0.305, 0.48), xytext=(0.220, 0.50),
            arrowprops=dict(arrowstyle='->', lw=1.4, color='#8a2b2b'))
ax.annotate('', xy=(0.305, 0.31), xytext=(0.220, 0.50),
            arrowprops=dict(arrowstyle='->', lw=1.4, color='#8a2b2b'))
ax.annotate('', xy=(0.775, 0.50), xytext=(0.695, 0.65),
            arrowprops=dict(arrowstyle='->', lw=1.4, color='#3f5f80'))
ax.annotate('', xy=(0.775, 0.50), xytext=(0.695, 0.48),
            arrowprops=dict(arrowstyle='->', lw=1.4, color='#3f5f80'))
ax.annotate('', xy=(0.775, 0.50), xytext=(0.695, 0.31),
            arrowprops=dict(arrowstyle='->', lw=1.4, color='#3f5f80'))

T(ax, 0.5, 0.135, '本数据可检验：财务代理渠道；数据缺口：SA/KZ 融资约束、研发投入、专利、数字化文本、TFP、海外仓/平台接入数据。', 9.2, False, 'center', '#555555')
T(ax, 0.5, 0.075, f'硬约束：基准 DID -> TobinQ 主效应 {m3_c:.3f} (p={fmt_p(m3_p)}) 不显著，链条任何一环显著都不能单独证明政策有效。', 9.5, True, 'center', '#8a2b2b')
RULE(ax, 0.030, 1.4, 0.04, 0.96)

fig.savefig(os.path.join(BASE, '机制分析传导链图.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '机制分析传导链图.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# HTML 报告
# ============================================================
def esc(s):
    return html.escape(str(s), quote=True)


def htable(headers, rows_, aligns=None):
    aligns = aligns or ['left'] + ['right'] * (len(headers) - 1)
    th = ''.join(f'<th style="text-align:{a}">{esc(h)}</th>' for h, a in zip(headers, aligns))
    body = []
    for r in rows_:
        tds = ''.join(f'<td style="text-align:{a}">{esc(v)}</td>' for v, a in zip(r, aligns))
        body.append(f'<tr>{tds}</tr>')
    return f'<table><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def sig_list(items):
    return '、'.join(f"{r['channel']}（{r['mediator']}）" for r in items) if items else '无'

panelA_html = [[
    r['channel'], r['mediator'],
    cse(r['a_coef'], r['a_se'], r['a_p']),
    cse(r['b_coef'], r['b_se'], r['b_p']),
    cse(r['direct_coef'], r['direct_se'], r['direct_p']),
    cse(r['total_coef'], r['total_se'], r['total_p']),
    f"{int(fnum(r['N'])):,}",
    f"{fnum(r['r2_a']):.3f}/{fnum(r['r2_b']):.3f}",
] for r in rows]

panelB_html = [[
    r['channel'],
    cse(r['ind_sobel'], r['sobel_se'], r['sobel_p']),
    f"{fnum(r['sobel_z']):.2f} / {fmt_p(r['sobel_p'])}",
    cse(r['ind_boot'], r['boot_se'], r['boot_p']),
    f"{fnum(r['boot_z']):.2f} / {fmt_p(r['boot_p'])}",
    channel_conclusion(r),
] for r in rows]

def_html = [[k, v[0], v[1]] for k, v in DEF.items()]
gap_html = [
    ['制度性交易成本', 'AgC1_2 经营费用率', '间接代理，可检验'],
    ['融资约束缓解', 'Cashflow、Lev', '间接代理，可检验；无 SA/KZ'],
    ['创新投入 / 数字技术创新', '无', '数据缺口，需补研发/专利/数字专利'],
    ['数字化转型', '无', '数据缺口，需补文本词频或平台接入'],
    ['全要素生产率 / 经营效率', 'ATO、ROA', '部分可检验'],
    ['市场扩张 / 出口规模', 'Growth', '间接代理；无出口额/海外收入'],
]

source_line = ('数据来源：用户提供的上市公司面板 D:\\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta'
               '（2001-2024）；政策生效年来自项目内国务院分八批跨境电商综试区批复名单。'
               f'所有回归由本机 Stata 18 于 2026-12-01 运行 did_mechanism.do 输出；'
               f'Bootstrap {REPS} 次、按 stkcd 整群重抽样、seed=20261201。')
lit_line = ('文献机制线索来自 2026-12-01 在线检索的学位论文/期刊摘要等二次来源，'
            '具体系数、样本期与稳健性细节需核实原文；不得据此覆盖本地 Stata 结果。')
refs = [
    ('跨境电商综试区政策对企业价值的影响--基于中国上市公司的实证研究', 'https://search.napstic.cn/literature/degree/0620250300299459'),
    ('跨境电商综试区设立对企业绩效的影响研究', 'https://search.napstic.cn/literature/degree/0620250100386812'),
    ('跨境电商综试区政策如何影响企业高质量发展?', 'https://sxzs.cbpt.cnki.net/portal/journal/portal/client/paper/4d72839e4ee76352d70998a0f35ab18c'),
    ('以"制"促"质":跨境电商综试区如何提升企业出口韧性', 'https://tngl.cbpt.cnki.net/portal/journal/portal/client/paper/451c2aa009083875a3fe962fd5203057'),
    ('跨境电商综合试验区对中国制造业企业出口二元边际的影响研究', 'https://a.xueshu.baidu.com/usercenter/paper/show?paperid=1y730x00tc7k0m90fc4f02m07m061812'),
    ('浙江大学中国数字贸易研究院：制度创新如何影响我国跨境电商出口?', 'http://cace.zju.edu.cn/newsinfo.aspx?id=127443'),
]

css = '''
:root { --ink:#1a1a1a; --muted:#5b6470; --line:#d7dbe0; --accent:#8a2b2b; --accent2:#c46b6b; --bg:#ffffff; --soft:#f7f4f2; --blue:#3f5f80; }
* { box-sizing:border-box; }
body { margin:0; padding:36px 6vw 60px; background:var(--bg); color:var(--ink);
       font-family:"Microsoft YaHei","SimSun",Arial,sans-serif; line-height:1.75; }
h1 { font-size:26px; margin:0 0 6px; }
h2 { font-size:19px; margin:34px 0 12px; padding-left:10px; border-left:4px solid var(--accent); }
h3 { font-size:15px; margin:22px 0 8px; }
.sub { color:var(--muted); font-size:13px; margin-bottom:22px; }
.tldr { background:var(--soft); border:1px solid #e3d3cf; border-left:5px solid var(--accent);
        padding:16px 20px; border-radius:6px; margin:18px 0 22px; }
.tldr strong { color:var(--accent); }
.cards { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:18px 0 8px; }
.card { border:1px solid var(--line); border-radius:6px; padding:14px; background:#fff; }
.card .k { font-size:12px; color:var(--muted); }
.card .v { font-size:20px; font-weight:700; color:var(--accent); margin:4px 0 2px; }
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
.chain { display:flex; align-items:center; justify-content:center; gap:14px; flex-wrap:wrap; margin:18px 0; }
.node { border:1px solid var(--line); border-radius:8px; padding:12px 16px; background:#fff; min-width:150px; text-align:center; }
.node.policy { border-color:var(--accent); background:#f7e9e6; }
.node.out { border-color:var(--blue); background:#eef3f8; }
.node.mid { border-color:#9ca3af; background:#f7f8fa; }
.arrow { color:var(--muted); font-size:20px; }
.refs { font-size:12px; color:var(--muted); }
@media (max-width:900px){ .cards{grid-template-columns:repeat(2,1fr);} .chain{flex-direction:column;} .arrow{transform:rotate(90deg);} }
'''

if boot_sig:
    boot_text = f"Bootstrap 显示 {len(boot_sig)} 个渠道间接效应显著：" + sig_list(boot_sig) + "。"
else:
    boot_text = 'Bootstrap 未发现任何渠道的间接效应在 5% 水平显著。'

report = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>跨境电商综试区政策机制分析报告</title>
<style>{css}</style>
</head>
<body>
<h1>跨境电商综合试验区政策与企业价值：机制分析</h1>
<div class="sub">探索性渠道检验 | 被解释变量 TobinQ | 样本 2001-2024 | 生成日期 2026-12-01</div>

<div class="tldr">
  <strong>结论先行：</strong>基准双向固定效应回归中，DID 对 TobinQ 的主效应为
  <strong>{m3_c:.3f}</strong>（聚类 SE {m3_s:.3f}，t={m3_t:.2f}，p={fmt_p(m3_p)}），<strong>不显著</strong>。
  本机制分析检验的是"政策是否与渠道变量相关"以及"渠道变量是否与企业价值相关"，
  <strong>不构成已验证的因果传导机制</strong>，也不能用某个渠道显著来反推政策整体有效。
</div>

<div class="cards">
  <div class="card"><div class="k">基准主效应 m3</div><div class="v">{m3_c:.3f}</div><div class="d">p={fmt_p(m3_p)}，不显著</div></div>
  <div class="card"><div class="k">政策影响渠道 (a, 5%)</div><div class="v">{len(a_sig)}</div><div class="d">{esc(sig_list(a_sig))}</div></div>
  <div class="card"><div class="k">渠道关联 Y (b, 5%)</div><div class="v">{len(b_sig)}</div><div class="d">{esc(sig_list(b_sig))}</div></div>
  <div class="card"><div class="k">Bootstrap 间接效应 (5%)</div><div class="v">{len(boot_sig)}</div><div class="d">{esc(boot_text)}</div></div>
</div>
<div class="note">{esc(source_line)} {esc(lit_line)}</div>

<h2>1. 机制框架与数据边界</h2>
<div class="chain">
  <div class="node policy"><strong>政策冲击</strong><br>综试区 DID</div>
  <div class="arrow">-&gt;</div>
  <div class="node mid"><strong>可观测财务代理</strong><br>成本 / 现金流 / 效率 / 成长 / 盈利 / 杠杆</div>
  <div class="arrow">-&gt;</div>
  <div class="node out"><strong>企业价值</strong><br>TobinQ</div>
</div>
<div class="callout">
  <p>公开文献（二次来源，需核实原文）常把机制归纳为"制度性交易成本下降 -> 融资约束缓解 -> 创新与数字化转型 -> 经营效率/市场扩张 -> 企业价值"。
  但本项目 dta 只有 46 个变量，<strong>没有 SA/KZ、研发投入、专利、数字化文本、TFP、出口额或海外仓接入数据</strong>，
  因此创新与数字化转型渠道无法直接检验，只能用财务代理做探索性关联。</p>
</div>
<div class="figure">
  {htable(['变量','含义','本分析中的渠道定位'], def_html)}
  <div class="note">注：AgC1_2 为经营费用率，是制度性交易成本的间接代理；Cashflow/Lev 是内源资金与融资结构的间接代理，不能等同 SA/KZ 融资约束指数。</div>
</div>
<div class="figure">
  {htable(['文献机制渠道','本地数据代理','可检验性'], gap_html)}
  <div class="note">{esc(lit_line)}</div>
</div>

<h2>2. 计量设定</h2>
<div class="callout">
  <p><strong>三步回归（同一样本、公司 FE + 年份 FE、公司聚类 SE）：</strong></p>
  <p>(0) <code>TobinQ = c + DID + controls</code><br>
     (1) <code>M = a + DID + controls(M 不作为控制)</code><br>
     (2) <code>TobinQ = c' + DID + b*M + controls(M 不作为控制)</code></p>
  <p>间接效应 = <code>a x b</code>。报告 Sobel z（假定 a、b 独立）与
     <strong>{REPS} 次公司层面聚类 Bootstrap</strong> z；后者不依赖 Sobel 的独立性假设，解释优先。</p>
  <p>关键修正：中介变量若原本在基准控制集中（ATO、Cashflow、Growth、Lev），必须在该渠道的控制集中动态剔除，
     否则与 M 完全共线；ROA、AgC1_2 不在基准控制集中，无需剔除。SOE 被公司 FE 吸收，未列入控制集。</p>
</div>

<h2>3. 三步回归结果</h2>
<div class="figure">
  {htable(['渠道','中介变量','a: 政策 -> M','b: M -> TobinQ',"c': 直接效应",'c: 总效应','N','R2(1)/(2)'], panelA_html)}
  <div class="note">注：单元格为系数（公司聚类稳健标准误）及显著性星号；***/**/* = 1%/5%/10%。{esc(source_line)}</div>
</div>

<h2>4. 间接效应检验</h2>
<div class="figure">
  {htable(['渠道','Sobel 间接效应','Sobel z / p','Bootstrap 间接效应','Bootstrap z / p','关联判断'], panelB_html)}
  <div class="note">注：Sobel 与 Bootstrap p 值均为双侧；95% CI 与森林图以 Bootstrap SE 计算。{esc(source_line)}</div>
</div>

<h2>5. 学术三线表、森林图与传导链图</h2>
<div class="figure">
  <img src="机制分析三线表.svg" alt="机制分析三线表">
  <div class="note">表 4：Panel A 三步回归，Panel B 间接效应检验。下载
    <a href="机制分析三线表.png">PNG</a> / <a href="机制分析三线表.svg">SVG</a>。</div>
</div>
<div class="figure">
  <img src="机制分析间接效应图.svg" alt="机制分析森林图">
  <div class="note">图 5：左为政策对 6 个渠道变量的影响 a，右为 Bootstrap 间接效应及 95% CI。下载
    <a href="机制分析间接效应图.png">PNG</a> / <a href="机制分析间接效应图.svg">SVG</a>。</div>
</div>
<div class="figure">
  <img src="机制分析传导链图.svg" alt="机制分析传导链图">
  <div class="note">图 6：政策 -> 可观测渠道 -> TobinQ 的传导链与数据边界。下载
    <a href="机制分析传导链图.png">PNG</a> / <a href="机制分析传导链图.svg">SVG</a>。</div>
</div>

<h2>6. 解释、反向声音与研究建议</h2>
<ol>
  <li><span class="warn">主效应不显著是硬约束。</span>文献综述中多数研究得到"政策显著提升企业价值/绩效"，
      但本样本为全部上市公司（2001-2024）而非"含跨境电商业务公司"，且政策批次与生效年规则更完整。
      文献结论属二次来源，不能覆盖本地 Stata 实测结果。</li>
  <li><strong>渠道显著不等于机制成立。</strong>即便 a 或 b 显著，也可能只是政策与企业特征、或企业特征与估值的条件相关；
      中介效应法近年受方法论批评，尤其多重中介与序列中介，不能把 a x b 显著等同于"政策通过 M 提升 Y"。</li>
  <li><strong>间接效应与主效应方向可能冲突。</strong>当总效应 c 不显著而某个间接效应显著时，
      更可能是抑制/抵消、样本选择或共同时间趋势，而非稳健中介；报告保留直接效应 c-prime 与总效应 c 供对照。</li>
  <li><strong>财务代理有测量误差。</strong>经营费用率不是制度性交易成本，现金流/杠杆不是融资约束指数，
      营业收入增长率不是出口/海外市场扩张；结论应写"渠道关联"，不写"融资约束缓解/数字化转型已验证"。</li>
  <li><strong>若要升级为论文级机制检验：</strong>补充 SA/KZ 指数、研发费用与专利、年报数字化词频、LP 法 TFP、
      海外收入/出口额、平台与海外仓接入变量；再做平行趋势、安慰剂、PSM-DID、排除自贸区等同期政策，
      并使用异质性处理时点稳健 DID 估计量。</li>
  <li><strong>我的判断：</strong>这份机制分析适合作为"渠道探索与数据缺口说明"放在附录；
      在基准主效应不显著的前提下，不宜把任何单一渠道写成政策有效性的主结论。</li>
</ol>

<h2>7. 复现与文件</h2>
<p>复现命令：<code>"C:\\Program Files\\Stata18\\StataSE-64.exe" /e do did_mechanism.do</code>，
再由 <code>make_mech_tables.py</code> 读取 <code>did_mech_results.csv</code> 生成图表与报告。</p>
<div class="files">
  <a href="did_mechanism.do">Stata do 文件</a>
  <a href="did_mech_results.csv">结果 CSV</a>
  <a href="did_mech_probe.do">变量检查 do</a>
  <a href="机制分析三线表.png">三线表 PNG</a>
  <a href="机制分析三线表.svg">三线表 SVG</a>
  <a href="机制分析间接效应图.png">森林图 PNG</a>
  <a href="机制分析间接效应图.svg">森林图 SVG</a>
  <a href="机制分析传导链图.png">传导链图 PNG</a>
  <a href="机制分析传导链图.svg">传导链图 SVG</a>
</div>
<div class="refs" style="margin-top:24px">
  <h3>文献机制线索（二次来源，需核实原文）</h3>
  <ol>
    {''.join(f'<li><a href="{esc(u)}" target="_blank">{esc(t)}</a></li>' for t, u in refs)}
  </ol>
  <div class="note">检索日期：2026-12-01；来源为学位论文平台、期刊摘要页与高校讲座报道，非一手公告/年报。</div>
</div>
<div class="note" style="margin-top:18px">本报告为学术实证结果整理，不构成投资建议；所有数值可由上述 Stata 脚本与原始 dta 复现。</div>
</body>
</html>
'''

with open(os.path.join(BASE, '机制分析报告.html'), 'w', encoding='utf-8') as f:
    f.write(report)

print('DONE')
print(f'm3 p={m3_p:.6f}')
print(f'a_sig={sig_list(a_sig)}')
print(f'b_sig={sig_list(b_sig)}')
print(f'boot_sig={sig_list(boot_sig)}')
print(f'sobel_sig={sig_list(sobel_sig)}')

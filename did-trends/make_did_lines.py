# -*- coding: utf-8 -*-
"""把双向差分表画成折线图：图1 = 2x2 前后折线；图2 = 逐年趋势 + 组间差值。"""
import os, csv, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

BASE = r'E:\2026-11-13-15-20-18'
matplotlib.rcParams['svg.fonttype'] = 'path'      # 中文转路径，SVG 不依赖系统字体
matplotlib.rcParams['axes.unicode_minus'] = False  # 用 ASCII 减号

FONTS = [r'C:\Windows\Fonts\simsun.ttc', r'C:\Windows\Fonts\simhei.ttf',
         r'C:\Windows\Fonts\msyh.ttc']
EXIST = [p for p in FONTS if os.path.exists(p)]
BODY = EXIST[0] if EXIST else None
BOLD = next((p for p in EXIST if 'simhei' in p.lower() or 'msyh' in p.lower()), BODY)

RED = '#b8342b'      # 处理组
BLUE = '#2b5d8a'     # 对照组
GREY = '#777777'


def fp(size, bold=False):
    return FontProperties(fname=(BOLD if bold else BODY), size=size)


def readcsv(name):
    with open(os.path.join(BASE, name), 'r', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


cells = {int(r['cell']): r for r in readcsv('did_2x2.csv')}
trend = readcsv('did_trend.csv')
CUT = int(float(readcsv('did_cut.csv')[0]['cut_year']))


def cv(k):
    r = cells[k]
    return float(r['mean']), int(float(r['n'])), float(r['se'])


a, na, sea = cv(3)    # 处理组 政策前
b, nb, seb = cv(4)    # 处理组 政策后
c, nc, sec = cv(1)    # 对照组 政策前
d, nd, sed = cv(2)    # 对照组 政策后

dT, se_dT = b - a, math.hypot(sea, seb)
dC, se_dC = d - c, math.hypot(sec, sed)
DID, se_DID = dT - dC, math.hypot(se_dT, se_dC)
t_did = DID / se_DID


def stars(t):
    x = abs(t)
    return '***' if x >= 2.576 else ('**' if x >= 1.96 else ('*' if x >= 1.645 else ''))


def style(ax):
    ax.set_facecolor('white')
    for s in ax.spines.values():
        s.set_color('#333333'); s.set_linewidth(1.0)
    ax.grid(axis='y', color='#e9e9e9', lw=0.8)
    ax.set_axisbelow(True)
    for l in ax.get_xticklabels() + ax.get_yticklabels():
        l.set_fontproperties(fp(9.5))


# ============================================================
# 图 1  双向差分折线图（2×2 表直接可视化）
# ============================================================
fig, ax = plt.subplots(figsize=(9.6, 6.8), dpi=300)
fig.patch.set_facecolor('white')
style(ax)

x = [0, 1]
ax.errorbar(x, [a, b], yerr=[1.96 * sea, 1.96 * seb], fmt='-o', color=RED,
            lw=2.6, markersize=9, capsize=5, capthick=1.4, ecolor=RED,
            label='处理组 (Treat = 1)', zorder=3)
ax.errorbar(x, [c, d], yerr=[1.96 * sec, 1.96 * sed], fmt='-s', color=BLUE,
            lw=2.6, markersize=8, capsize=5, capthick=1.4, ecolor=BLUE,
            label='对照组 (Treat = 0)', zorder=3)

# 数据点标签（上下错开，避免重叠）
ann = dict(textcoords='offset points', fontproperties=fp(9.5))
ax.annotate(f'{a:.3f}  [N={na:,}]', (0, a), xytext=(-10, 20), ha='right', color=RED, **ann)
ax.annotate(f'{c:.3f}  [N={nc:,}]', (0, c), xytext=(-10, -24), ha='right', color=BLUE, **ann)
ax.annotate(f'{b:.3f}  [N={nb:,}]', (1, b), xytext=(10, 18), ha='left', color=RED, **ann)
ax.annotate(f'{d:.3f}  [N={nd:,}]', (1, d), xytext=(10, -24), ha='left', color=BLUE, **ann)

# 线段中点的差分标注
ax.annotate(f'处理组前后差分 {dT:+.3f}{stars(dT / se_dT)}',
            (0.5, (a + b) / 2), xytext=(0, 26), ha='center', color=RED, **ann)
ax.annotate(f'对照组前后差分 {dC:+.3f}{stars(dC / se_dC)}',
            (0.5, (c + d) / 2), xytext=(0, -30), ha='center', color=BLUE, **ann)

# 右侧 DID 说明框
ax.text(1.20, 1.935,
        f'双重差分 DID\n= {DID:+.3f}{stars(t_did)}\n'
        f'(标准误 {se_DID:.3f})\n t = {t_did:.2f}',
        fontproperties=fp(10.5, True), color='#1a1a1a', ha='left', va='center',
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#faf6f0',
                  edgecolor='#b9a68c', linewidth=1.1))

ax.set_xlim(-0.42, 1.82)
ax.set_ylim(1.835, 2.010)
ax.set_xticks([0, 1])
ax.set_xticklabels([f'政策前\n2001-{CUT-1}', f'政策后\n{CUT}-2024'], fontproperties=fp(11))
ax.set_ylabel('TobinQ 均值', fontproperties=fp(11.5))
ax.set_title('图 1  双向差分折线图：处理组与对照组的政策前后均值',
             fontproperties=fp(14, True), pad=16)
ax.legend(prop=fp(10), loc='upper left', frameon=True, framealpha=1,
          facecolor='white', edgecolor='#cccccc')

fig.text(0.5, 0.095,
         f'注：分界年为 {CUT} 年（处理组政策生效年的城市层面中位数）；误差棒为均值 95% 置信区间。',
         fontproperties=fp(8.8), color='#333333', ha='center')
fig.text(0.5, 0.065,
         '纵轴为截断刻度（非零起点），仅用于呈现变化方向与组间斜率差；精确数值与显著性见表 2。',
         fontproperties=fp(8.8), color='#333333', ha='center')
fig.text(0.5, 0.035,
         'DID = 处理组前后差分 - 对照组前后差分；该图为描述性结果，正式估计以双向固定效应回归为准。',
         fontproperties=fp(8.8), color='#333333', ha='center')

fig.subplots_adjust(left=0.10, right=0.97, top=0.88, bottom=0.22)
fig.savefig(os.path.join(BASE, '双向差分折线图.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '双向差分折线图.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# 图 2  逐年趋势 + 组间差值（双面板）
# ============================================================
years = [int(r['year']) for r in trend]
mt = [float(r['mean_treat']) for r in trend]
mc = [float(r['mean_ctrl']) for r in trend]
gap = [t - c0 for t, c0 in zip(mt, mc)]

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8.4), dpi=300,
                               sharex=True, gridspec_kw={'height_ratios': [2.2, 1]})
fig.patch.set_facecolor('white')

# --- 上：两组逐年均值 ---
style(ax1)
ax1.plot(years, mt, '-o', color=RED, lw=2.0, markersize=4.5, label='处理组 (Treat = 1)', zorder=3)
ax1.plot(years, mc, '-s', color=BLUE, lw=2.0, markersize=4.0, label='对照组 (Treat = 0)', zorder=3)
ax1.axvline(CUT, color=GREY, ls='--', lw=1.6, zorder=2)
ax1.text(CUT + 0.15, 3.28, f'政策分界年 {CUT}', fontproperties=fp(9.5),
         color='#444444', ha='left', va='top')
ax1.set_ylim(0, 3.6)
ax1.set_ylabel('TobinQ 均值', fontproperties=fp(11))
ax1.set_title('图 2  两组 TobinQ 逐年均值与组间差值（2001-2024）',
              fontproperties=fp(14, True), pad=14)
ax1.legend(prop=fp(10), loc='upper left', ncol=2, frameon=True,
           framealpha=1, facecolor='white', edgecolor='#cccccc')

# --- 下：处理组 - 对照组 ---
style(ax2)
ax2.axhline(0, color='#999999', lw=1.0)
ax2.plot(years, gap, '-o', color='#5a3d7a', lw=2.0, markersize=4.2,
         label='处理组 - 对照组', zorder=3)
ax2.fill_between(years, gap, 0, where=[g >= 0 for g in gap],
                 color='#5a3d7a', alpha=0.13, interpolate=True)
ax2.fill_between(years, gap, 0, where=[g < 0 for g in gap],
                 color='#888888', alpha=0.13, interpolate=True)
ax2.axvline(CUT, color=GREY, ls='--', lw=1.6, zorder=2)
ax2.set_ylabel('组间均值差', fontproperties=fp(10.5))
ax2.set_xlabel('年份', fontproperties=fp(11))
ax2.set_xlim(2000.4, 2024.6)
ax2.set_xticks(range(2002, 2025, 2))
ax2.set_xticklabels([str(y) for y in range(2002, 2025, 2)], fontproperties=fp(9))
ax2.legend(prop=fp(9.5), loc='upper left', frameon=True,
           framealpha=1, facecolor='white', edgecolor='#cccccc')

fig.text(0.5, 0.018,
         '注：两组均值走势高度同步（共同时间趋势），这正是加入年份固定效应后 DID 系数不显著的原因；'
         '下图显示组间差值多数年份围绕 0 波动，2018 年后持续为正。',
         fontproperties=fp(8.8), color='#333333', ha='center')
fig.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.10, hspace=0.13)
fig.savefig(os.path.join(BASE, '政策前后趋势折线图.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '政策前后趋势折线图.svg'), format='svg', facecolor='white')
plt.close(fig)


# ============================================================
# HTML 预览页
# ============================================================
html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>双向差分折线图</title><style>
 body{{margin:0;padding:34px 8vw 70px;background:#faf9f7;color:#1a1a1a;
      font-family:"Microsoft YaHei","SimSun",sans-serif;line-height:1.75}}
 .w{{max-width:1020px;margin:0 auto}}
 h1{{font-size:25px;border-bottom:3px solid #1a1a1a;padding-bottom:12px;margin:0 0 6px}}
 .sub{{color:#666;font-size:13px;margin-bottom:26px}}
 h2{{font-size:18px;margin:34px 0 10px;padding-left:10px;border-left:4px solid #b8342b}}
 p{{font-size:14px;margin:10px 0}}
 figure{{margin:16px 0;text-align:center}}
 img{{max-width:100%;border:1px solid #e0ddd6;background:#fff}}
 figcaption{{font-size:12px;color:#666;margin-top:8px}}
 .card{{background:#fff;border:1px solid #e3e0da;border-radius:6px;padding:16px 20px;margin:16px 0;font-size:14px}}
 .callout{{background:#fff8f0;border-left:4px solid #c47a20;padding:13px 18px;margin:16px 0;font-size:14px}}
 a.btn{{display:inline-block;margin:6px 8px 6px 0;padding:8px 15px;border:1px solid #b9a68c;
       border-radius:4px;color:#1a1a1a;text-decoration:none;font-size:13px;background:#fff}}
 a.btn:hover{{background:#f5f0e6}}
 .foot{{margin-top:44px;padding-top:14px;border-top:1px solid #ccc;font-size:12px;color:#777}}
</style></head><body><div class="w">
<h1>双向差分折线图</h1>
<div class="sub">由表 2（2×2 均值差分表）生成 ｜ 数据：2001-2024 上市公司面板 ｜ 分界年 {CUT}</div>

<div class="card">
两组 TobinQ 均值：<b>处理组</b> {a:.3f}（政策前）→ {b:.3f}（政策后），
差分 <b>{dT:+.3f}{stars(dT/se_dT)}</b>；<b>对照组</b> {c:.3f} → {d:.3f}，
差分 {dC:+.3f}{stars(dC/se_dC)}。
交叉双重差分 <b>DID = {DID:+.3f}{stars(t_did)}</b>（标准误 {se_DID:.3f}，t = {t_did:.2f}）。
在折线图上，DID 就是<b>两条线的斜率之差</b>。
</div>

<h2>图 1　2×2 双向差分折线图</h2>
<figure><img src="双向差分折线图.png" alt="双向差分折线图">
<figcaption>表 2 的直接可视化；误差棒为 95% 置信区间，纵轴为截断刻度（非零起点），仅用于展示方向。</figcaption></figure>
<div style="margin:8px 0">
 <a class="btn" href="双向差分折线图.png" download>下载 PNG（300 dpi）</a>
 <a class="btn" href="双向差分折线图.svg" download>下载 SVG（矢量）</a>
</div>

<h2>图 2　逐年趋势 + 组间差值</h2>
<figure><img src="政策前后趋势折线图.png" alt="逐年趋势折线图">
<figcaption>上：两组逐年 TobinQ 均值；下：处理组减对照组的逐年差值，{CUT} 年竖虚线为政策分界年。</figcaption></figure>
<div style="margin:8px 0">
 <a class="btn" href="政策前后趋势折线图.png" download>下载 PNG（300 dpi）</a>
 <a class="btn" href="政策前后趋势折线图.svg" download>下载 SVG（矢量）</a>
</div>

<div class="callout">
<b>读图要点：</b>两组均值在 2007、2009-2010、2015 出现同步尖峰，走势高度一致 —— 这是典型的
<b>共同时间趋势</b>。因此表 2 中未经调整的均值差分（+{DID:.3f}，显著）主要反映宏观/市场共同冲击；
一旦加入年份固定效应与公司控制变量，这部分被吸收，DID 回归系数便不再显著（见表 1）。
论文中应以回归结果为准，本组折线图适合用于直观展示与汇报。
</div>

<h2>复现文件</h2>
<p><code>did_trend.do</code>（导出逐年均值）｜ <code>make_did_lines.py</code>（绘图）｜
<code>did_2x2.csv</code>、<code>did_trend.csv</code>（数据）｜
表 2 原始结果见 <code>双向差分表.png</code> 与 <code>DID基准回归结果报告.html</code>。</p>

<div class="foot">WorkBuddy 基于本机 Stata 18 SE 实际运行结果生成；所有数值均为真实输出。</div>
</div></body></html>'''

with open(os.path.join(BASE, '双向差分折线图.html'), 'w', encoding='utf-8') as f:
    f.write(html)

print('CUT =', CUT, '| DID =', round(DID, 6), '| t =', round(t_did, 3))
print('SAVED: 双向差分折线图.png/.svg, 政策前后趋势折线图.png/.svg, 双向差分折线图.html')

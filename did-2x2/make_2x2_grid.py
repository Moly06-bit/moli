# -*- coding: utf-8 -*-
"""严格 2x2 四格图：表 2 的矩阵式呈现（四格均值 + 行/列差分 + 交叉 DID）。"""
import os, csv, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.font_manager import FontProperties

BASE = r'E:\2026-11-13-15-20-18'
matplotlib.rcParams['svg.fonttype'] = 'path'
matplotlib.rcParams['axes.unicode_minus'] = False

FONTS = [r'C:\Windows\Fonts\simsun.ttc', r'C:\Windows\Fonts\simhei.ttf',
         r'C:\Windows\Fonts\msyh.ttc']
EXIST = [p for p in FONTS if os.path.exists(p)]
BODY = EXIST[0] if EXIST else None
BOLD = next((p for p in EXIST if 'simhei' in p.lower() or 'msyh' in p.lower()), BODY)
RED, BLUE = '#b8342b', '#2b5d8a'


def fp(size, bold=False):
    return FontProperties(fname=(BOLD if bold else BODY), size=size)


def readcsv(name):
    with open(os.path.join(BASE, name), 'r', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


cells = {int(r['cell']): r for r in readcsv('did_2x2.csv')}
CUT = int(float(readcsv('did_cut.csv')[0]['cut_year']))


def cv(k):
    r = cells[k]
    return float(r['mean']), int(float(r['n'])), float(r['se'])


a, na, sea = cv(3)   # 处理组 · 政策前
b, nb, seb = cv(4)   # 处理组 · 政策后
c, nc, sec = cv(1)   # 对照组 · 政策前
d, nd, sed = cv(2)   # 对照组 · 政策后

dT, se_dT = b - a, math.hypot(sea, seb)
dC, se_dC = d - c, math.hypot(sec, sed)
DID, se_DID = dT - dC, math.hypot(se_dT, se_dC)
t_did = DID / se_DID
gpre, gpost = a - c, b - d


def stars(t):
    x = abs(t)
    return '***' if x >= 2.576 else ('**' if x >= 1.96 else ('*' if x >= 1.645 else ''))


fig, ax = plt.subplots(figsize=(10, 6.8), dpi=300)
fig.patch.set_facecolor('white')
ax.set_facecolor('white')
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')


def T(x, y, s, size=11, bold=False, ha='left', color='#000000'):
    ax.text(x, y, s, fontproperties=fp(size, bold), ha=ha, va='center', color=color)


# ---- 标题 ----
T(0.5, 0.955, '图 3  双向差分 2x2 四格图（表 2 的矩阵式呈现）', 14, True, 'center')
ax.plot([0.06, 0.94], [0.915, 0.915], color='#999999', lw=0.8, clip_on=False)

# ---- 列 / 行标题 ----
T(0.34, 0.865, f'政策前  2001-{CUT-1}', 11.5, True, 'center')
T(0.64, 0.865, f'政策后  {CUT}-2024', 11.5, True, 'center')
T(0.88, 0.865, '差分 (后 - 前)', 11.5, True, 'center')
T(0.10, 0.65, '处理组\nTreat = 1', 11, True, 'center', RED)
T(0.10, 0.35, '对照组\nTreat = 0', 11, True, 'center', BLUE)


# ---- 四个格子 ----
def card(cx, cy, val, n, color, bg):
    w, h = 0.20, 0.17
    ax.add_patch(FancyBboxPatch(
        (cx - w / 2, cy - h / 2), w, h,
        boxstyle='round,pad=0.006,rounding_size=0.012',
        facecolor=bg, edgecolor=color, linewidth=1.7, zorder=2))
    T(cx, cy + 0.026, f'{val:.3f}', 15, True, 'center', color)
    T(cx, cy - 0.038, f'[N={n:,}]', 9.5, False, 'center', '#333333')


card(0.34, 0.65, a, na, RED, '#fdf1ef')
card(0.64, 0.65, b, nb, RED, '#fdf1ef')
card(0.34, 0.35, c, nc, BLUE, '#eef4f9')
card(0.64, 0.35, d, nd, BLUE, '#eef4f9')


# ---- 行内（水平）差分箭头 ----
def arrow(x1, x2, y, color):
    ax.annotate('', xy=(x2, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle='->', color=color, lw=1.9,
                                shrinkA=0, shrinkB=0))


arrow(0.455, 0.525, 0.65, RED)
arrow(0.455, 0.525, 0.35, BLUE)

T(0.88, 0.672, f'{dT:+.3f}{stars(dT / se_dT)}', 12, True, 'center', RED)
T(0.88, 0.630, f'({se_dT:.3f})', 9.5, False, 'center', '#333333')
T(0.88, 0.372, f'{dC:+.3f}{stars(dC / se_dC)}', 12, True, 'center', BLUE)
T(0.88, 0.330, f'({se_dC:.3f})', 9.5, False, 'center', '#333333')

# ---- 列差分（组间）----
T(0.5, 0.500,
  f'组间差分 (处理 - 对照)： 政策前 {gpre:+.3f}    |    政策后 {gpost:+.3f}',
  10.5, False, 'center', '#444444')

# ---- 交叉 DID 框 ----
ax.text(0.5, 0.212,
        f'双重差分  DID = ({dT:+.3f}) - ({dC:+.3f}) = {DID:+.3f}{stars(t_did)}'
        f'      标准误 {se_DID:.3f}，t = {t_did:.2f}',
        fontproperties=fp(12, True), ha='center', va='center', color='#1a1a1a',
        bbox=dict(boxstyle='round,pad=0.55', facecolor='#faf6f0',
                  edgecolor='#b9a68c', linewidth=1.2))

# ---- 注释 ----
T(0.5, 0.135,
  '四格内为 TobinQ 均值，[N] 为观测数；箭头表示组内前后差分，右侧为差分值（括号内为标准误）。',
  8.8, False, 'center', '#333333')
T(0.5, 0.095,
  f'分界年为 {CUT} 年（处理组政策生效年的城市层面中位数）；***、**、* 为 1%、5%、10% 显著性水平。',
  8.8, False, 'center', '#333333')
T(0.5, 0.055,
  '本图为描述性 2x2 均值差分，未控制协变量与固定效应；正式估计以双向固定效应回归（表 1）为准。',
  8.8, False, 'center', '#333333')

fig.savefig(os.path.join(BASE, '双向差分2x2四格图.png'), dpi=300, facecolor='white')
fig.savefig(os.path.join(BASE, '双向差分2x2四格图.svg'), format='svg', facecolor='white')
plt.close(fig)


# ---- 把图 3 插入现有预览页（幂等）----
html_path = os.path.join(BASE, '双向差分折线图.html')
insert = f'''<h2>图 3　严格 2x2 四格图</h2>
<figure><img src="双向差分2x2四格图.png" alt="双向差分2x2四格图">
<figcaption>表 2 的矩阵式呈现：四个格子为 TobinQ 均值，水平箭头为组内前后差分，中间一行为组间差分，底部为交叉 DID。</figcaption></figure>
<div style="margin:8px 0">
 <a class="btn" href="双向差分2x2四格图.png" download>下载 PNG（300 dpi）</a>
 <a class="btn" href="双向差分2x2四格图.svg" download>下载 SVG（矢量）</a>
</div>

'''
with open(html_path, 'r', encoding='utf-8') as f:
    html = f.read()
if '图 3' not in html:
    html = html.replace('<div class="callout">', insert + '<div class="callout">', 1)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)

print('2x2 grid:', [(round(v, 3), n) for v, n in [(a, na), (b, nb), (c, nc), (d, nd)]])
print('DID =', round(DID, 6), 't =', round(t_did, 3))
print('SAVED: 双向差分2x2四格图.png/.svg  (+ inserted into 双向差分折线图.html)')

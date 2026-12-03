import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

BASE = r'E:\2026-11-13-15-20-18'
OUT = os.path.join(BASE, '基准回归三线表.png')

fonts = {
    'song': r'C:\Windows\Fonts\simsun.ttc',
    'hei': r'C:\Windows\Fonts\simhei.ttf',
    'yahei': r'C:\Windows\Fonts\msyh.ttc',
}
existing = {k: v for k, v in fonts.items() if os.path.exists(v)}
body = existing.get('song') or existing.get('yahei') or existing.get('hei')
bold = existing.get('hei') or existing.get('yahei') or body

fig = plt.figure(figsize=(8.6, 6.8), dpi=300, facecolor='white')
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis('off')


def txt(x, y, s, size=11, is_bold=False, ha='left', color='#000000'):
    path = bold if is_bold else body
    ax.text(x, y, s, fontproperties=FontProperties(fname=path, size=size),
            ha=ha, va='center', color=color)


def rule(y, lw=1.5, x0=0.06, x1=0.94):
    ax.plot([x0, x1], [y, y], color='#000000', lw=lw,
            solid_capstyle='butt', clip_on=False)


XL = 0.10
XV = 0.78

txt(0.5, 0.960, '表 1  基准回归结果（双向固定效应）', size=13, is_bold=True, ha='center')
rule(0.918, lw=1.7)

txt(XL, 0.886, '变量', size=11, is_bold=True)
txt(XV, 0.886, '(1) TobinQ', size=11, is_bold=True, ha='center')
rule(0.858, lw=0.8)

coef_rows = [
    ('Top1',   '-0.751***', '(0.093)', 0.816),
    ('Size',   '-0.573***', '(0.023)', 0.746),
    ('Lev',    '0.461***',  '(0.076)', 0.676),
    ('Growth', '0.163***',  '(0.013)', 0.606),
    ('常数项', '13.289***', '(0.462)', 0.536),
]
for label, coef, se, y in coef_rows:
    txt(XL, y, label, size=11)
    txt(XV, y, coef, size=11, ha='center')
    txt(XV, y - 0.026, se, size=9.5, ha='center', color='#222222')

stat_rows = [
    ('年份固定效应', '控制', 0.468),
    ('公司固定效应', '控制', 0.426),
    ('N',            '57,176', 0.384),
    ('公司数',        '5,270', 0.342),
    ('R² (within)',   '0.243', 0.300),
    ('F 统计量',      '210.46', 0.258),
]
for label, val, y in stat_rows:
    txt(XL, y, label, size=11)
    txt(XV, y, val, size=11, ha='center')

rule(0.222, lw=1.7)

txt(0.06, 0.176, '注：***、**、* 分别表示在 1%、5%、10% 水平上显著；括号内为公司层面聚类稳健标准误。',
    size=8.8, color='#222222')
txt(0.06, 0.142, '被解释变量为 TobinQ；回归同时控制公司固定效应与年份固定效应，标准误按公司（stkcd）聚类调整。',
    size=8.8, color='#222222')

fig.savefig(OUT, dpi=300, facecolor='white', bbox_inches=None)
plt.close(fig)
print('SAVED', OUT)

# -*- coding: utf-8 -*-
"""解析跨境电商综合试验区政策文本，生成城市->生效年份映射，并生成 Stata do 文件。"""
import csv, os, io

BASE = r'E:\2026-11-13-15-20-18'
TMP = r'C:\Users\34912\AppData\Local\Temp'

# ---------- 1. 读入数据中的城市清单 ----------
city_path = os.path.join(TMP, 'city_list.csv')
data_cities = []
for enc in ('utf-8-sig', 'gbk', 'utf-8'):
    try:
        with open(city_path, 'r', encoding=enc) as f:
            rows = list(csv.reader(f))
        data_cities = [r[0].strip() for r in rows[1:] if r and r[0].strip()]
        break
    except UnicodeDecodeError:
        continue
city_set = set(data_cities)
print('数据城市数:', len(data_cities))

# ---------- 2. 政策批次（批复日期 + 城市原文） ----------
batches = [
    (1, '2015-03-07', 3,  ['杭州']),
    (2, '2016-01-06', 1,  ['天津','上海','重庆','合肥','郑州','广州','成都','大连','宁波','青岛','深圳','苏州']),
    (3, '2018-07-24', 7,  ['北京市','呼和浩特市','沈阳市','长春市','哈尔滨市','南京市','南昌市','武汉市','长沙市','南宁市','海口市','贵阳市','昆明市','西安市','兰州市','厦门市','唐山市','无锡市','威海市','珠海市','东莞市','义乌市']),
    (4, '2019-12-15', 12, ['石家庄市','太原市','赤峰市','抚顺市','珲春市','绥芬河市','徐州市','南通市','温州市','绍兴市','芜湖市','福州市','泉州市','赣州市','济南市','烟台市','洛阳市','黄石市','岳阳市','汕头市','佛山市','泸州市','海东市','银川市']),
    (5, '2020-04-27', 4,  ['雄安新区','大同市','满洲里市','营口市','盘锦市','吉林市','黑河市','常州市','连云港市','淮安市','盐城市','宿迁市','湖州市','嘉兴市','衢州市','台州市','丽水市','安庆市','漳州市','莆田市','龙岩市','九江市','东营市','潍坊市','临沂市','南阳市','宜昌市','湘潭市','郴州市','梅州市','惠州市','中山市','江门市','湛江市','茂名市','肇庆市','崇左市','三亚市','德阳市','绵阳市','遵义市','德宏傣族景颇族自治州','延安市','天水市','西宁市','乌鲁木齐市']),
    (6, '2022-01-22', 1,  ['鄂尔多斯市','扬州市','镇江市','泰州市','金华市','舟山市','马鞍山市','宣城市','景德镇市','上饶市','淄博市','日照市','襄阳市','韶关市','汕尾市','河源市','阳江市','清远市','潮州市','揭阳市','云浮市','南充市','眉山市','红河哈尼族彝族自治州','宝鸡市','喀什地区','阿拉山口市']),
    (7, '2022-11-14', 11, ['廊坊市','沧州市','运城市','包头市','鞍山市','延吉市','同江市','蚌埠市','南平市','宁德市','萍乡市','新余市','宜春市','吉安市','枣庄市','济宁市','泰安市','德州市','聊城市','滨州市','菏泽市','焦作市','许昌市','衡阳市','株洲市','柳州市','贺州市','宜宾市','达州市','铜仁市','大理白族自治州','拉萨市','伊犁哈萨克自治州']),
    (8, '2025-04-25', 4,  ['海南全岛','秦皇岛市','保定市','二连浩特市','丹东市','滁州市','三明市','开封市','新乡市','鄂州市','邵阳市','梧州市','北海市','防城港市','广安市','博尔塔拉蒙古自治州']),
]

def eff_year(y, m):
    return y if m <= 6 else y + 1   # 上半年->本年；下半年->次年

def year_of(datestr):
    return int(datestr[:4])

# 特殊名称（非"市"结尾）的人工近似映射：政策名 -> 数据里对应的城市名
# 仅用于诊断建议；是否纳入由 do 文件中的开关决定
approx_map = {
    '大理白族自治州': '大理市',
    '喀什地区':       '喀什市',
}

# ---------- 3. 标准化 + 匹配 ----------
SUFFIX_SPECIAL = ('自治州', '地区', '新区', '全岛', '盟', '县')
def normalize(name):
    """返回 (标准化名, 类型)。类型: city / special"""
    n = name.strip()
    if n.endswith('市'):
        return n, 'city'
    for s in SUFFIX_SPECIAL:
        if n.endswith(s):
            return n, 'special'
    return n + '市', 'city'   # 无后缀 -> 补"市"

policy_map = {}      # 数据城市名 -> (生效年, 批次, 政策原名, 匹配方式)
diagnostic = []      # 逐条诊断
for bno, date, mon, cities in batches:
    y = year_of(date)
    ey = eff_year(y, mon)
    for raw in cities:
        std, kind = normalize(raw)
        if std in city_set:
            policy_map[std] = (ey, bno, raw, '精确')
            diagnostic.append((bno, date, ey, raw, std, '精确匹配'))
        elif raw in approx_map and approx_map[raw] in city_set:
            tgt = approx_map[raw]
            diagnostic.append((bno, date, ey, raw, tgt, '近似匹配(建议)'))
        else:
            diagnostic.append((bno, date, ey, raw, '', '数据中无对应城市'))

print('\n=== 各批次生效年份 ===')
for bno, date, mon, cities in batches:
    print(f'  第{bno}批 {date} (月={mon}) -> 生效 {eff_year(year_of(date), mon)}  城市数 {len(cities)}')

print('\n=== 精确匹配结果 ===')
exact = [d for d in diagnostic if d[5] == '精确匹配']
approx = [d for d in diagnostic if d[5].startswith('近似')]
miss = [d for d in diagnostic if d[5].startswith('数据中无')]
print(f'  精确匹配 {len(exact)} 个；近似(建议) {len(approx)} 个；无对应 {len(miss)} 个')
print('  数据中可标记的政策城市数(精确):', len(policy_map))
print('\n--- 近似匹配建议明细 ---')
for d in approx:
    print(f'    第{d[0]}批 生效{d[2]}  {d[3]}  ->  {d[4]}')
print('\n--- 数据中无对应的政策城市明细 ---')
for d in miss:
    print(f'    第{d[0]}批 生效{d[2]}  {d[3]}')

# ---------- 4. 写出诊断 CSV ----------
with open(os.path.join(BASE, '政策城市匹配诊断.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['批次', '批复日期', '政策生效年', '政策文本城市名', '数据中匹配城市名', '匹配状态'])
    for d in diagnostic:
        w.writerow(d)
with open(os.path.join(BASE, '城市生效年份对照表.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['所属城市', '政策生效年', '批次', '政策文本原名'])
    for k in sorted(policy_map, key=lambda x: (policy_map[x][0], policy_map[x][1], x)):
        ey, bno, raw, _ = policy_map[k]
        w.writerow([k, ey, bno, raw])

# ---------- 5. 生成 do 文件 ----------
# 按批次组织精确匹配到的"数据城市名"
by_batch = {}
for k, (ey, bno, raw, _) in policy_map.items():
    by_batch.setdefault(bno, []).append(k)
for b in by_batch:
    by_batch[b].sort()

batch_meta = {bno: (date, mon, eff_year(year_of(date), mon)) for bno, date, mon, _ in batches}

lines = []
A = lines.append
A('* ============================================================')
A('*  跨境电商综合试验区 政策试点变量生成 (多期/交错 DID)')
A('* ------------------------------------------------------------')
A('*  数据来源：国务院分 8 批设立跨境电商综合试验区的批复')
A('*  被处理数据：D:\\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta')
A('*             变量 year (2001-2024) / 所属城市 (带"市"后缀)')
A('*')
A('*  变量定义：')
A('*    Treat      政策组别虚拟变量：城市 c 曾被纳入试点城市=1，否则=0')
A('*               （城市层面，不随年份变化）')
A('*    Post       政策时点虚拟变量：仅当"试点城市"且 year >= 该市政策')
A('*               生效年份时=1，否则=0')
A('*    DID        交叉项 = Treat * Post  （标准交错 DID 核心解释变量）')
A('*    policy_year 该城市的政策生效年份（对照组为缺失）')
A('*')
A('*  生效年份规则：上半年(1-6月)批复 -> 当年生效；')
A('*                下半年(7-12月)批复 -> 次年生效')
A('*')
A('*  注意：第 8 批 2025 年生效，而样本期截至 2024 年，')
A('*        这些城市在样本内 Post 恒为 0。可用下方开关决定是否')
A('*        把它们计入处理组（Treat=1）。详见文末说明。')
A('* ============================================================')
A('')
A('clear all')
A('set more off')
A('set linesize 255')
A('')
A('* ---------- 0. 读入数据 ----------')
A('use "D:\\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta", clear')
A('')
A('* ---------- 1. 开关设置 ----------')
A('* 第 8 批(2025 年生效)城市在样本期(2001-2024)内没有"政策后"观测。')
A('* 按本题定义"被纳入试点城市即 Treat=1"，默认仍计入处理组：')
A('* 其 Post/DID 在样本期内恒为 0，即多期 DID 中标准的"尚未处理"处理组。')
A('* 若希望改记为对照组(Treat=0)，把下一行设为 1。')
A('local drop_batch8 0')
A('')
A('* ---------- 2. 生成"政策生效年份"映射 ----------')
A('* 规则说明：上半年批复当年生效，下半年批复次年生效')
A('gen int policy_year = .')
A('label variable policy_year "该城市跨境电商综试区政策生效年份(对照组为缺失)"')
A('')

for bno in sorted(by_batch):
    date, mon, ey = batch_meta[bno]
    half = '上半年->当年' if mon <= 6 else '下半年->次年'
    names = by_batch[bno]
    flag = ' (样本期内无政策后观测)' if ey > 2024 else ''
    A(f'* --- 第 {bno} 批 | 批复 {date} | {half} | 生效 {ey}{flag} ---')
    if bno == 8:
        A('if `drop_batch8\' == 0 {')
        prefix = '\t'
    else:
        prefix = ''
    # 分批写 foreach，避免单行过长
    chunk = 8
    for i in range(0, len(names), chunk):
        grp = names[i:i+chunk]
        A(prefix + 'local clist ' + ' '.join(grp))
        A(prefix + 'foreach c of local clist {')
        A(prefix + '\treplace policy_year = ' + str(ey) + ' if 所属城市 == "`c\'" & missing(policy_year)')
        A(prefix + '}')
    if bno == 8:
        A('}')
    A('')

A('* ---------- 2b. 可选：近似匹配（数据里以县级市/市区名登记） ----------')
A('* 政策原文为"XX自治州/XX地区"，而上市公司注册地按县级市登记。')
A('* 下面两行默认注释；若认可该对应关系，去掉星号即可纳入。')
A('* replace policy_year = 2023 if 所属城市 == "大理市" & missing(policy_year)   // 第7批 大理白族自治州')
A('* replace policy_year = 2022 if 所属城市 == "喀什市" & missing(policy_year)   // 第6批 喀什地区')
A('')
A('* ---------- 2c. 关于文末"撤销批复"的说明 ----------')
A('* 原文末段提到国函〔2025〕40号撤销海口市、三亚市、阿拉山口市综试区，')
A('* 该变动发生于 2025 年，超出本样本期(2001-2024)，对 Post 无影响，')
A('* 故本文件按 8 批原始名单生成；若要延伸到 2025 年后的数据需另行调整。')
A('* 另："海南全岛"(第8批, 2025生效)亦在样本期外，海口/三亚已由第3/5批覆盖。')
A('')
A('* ---------- 3. 生成核心变量 ----------')
A('gen byte Treat = !missing(policy_year)')
A('label variable Treat "政策组别虚拟变量: 1=试点城市, 0=非试点城市"')
A('')
A('gen byte Post = (Treat == 1) & (year >= policy_year) & !missing(policy_year)')
A('label variable Post "政策时点虚拟变量: 试点城市进入政策实施后期=1, 否则=0"')
A('')
A('gen byte DID = Treat * Post')
A('label variable DID "交叉项 Treat*Post (交错DID核心解释变量)"')
A('')
A('* 说明：由于 Post 的定义已限定"仅试点城市"，Treat*Post 与 Post 数值相同，')
A('*       这是多期DID的常规写法；Treat 单独用于分组，DID 为回归中的核心变量。')
A('')
A('* ---------- 4. 结果核查 ----------')
A('display "===== 政策生效年份分布(城市层面) ====="')
A('preserve')
A('    bysort 所属城市: keep if _n == 1')
A('    tabulate policy_year, missing')
A('    display "处理组城市数 = " ')
A('    count if Treat == 1')
A('restore')
A('')
A('display "===== 全样本 Treat / Post / DID 分布 ====="')
A('tabulate Treat')
A('tabulate Post')
A('tabulate DID')
A('tabulate year DID if Treat == 1, row')
A('')
A('display "===== 各批次首次进入政策后的观测数 ====="')
A('tabulate policy_year if DID == 1')
A('')
A('* ---------- 5. 保存 ----------')
A('* 如需另存带政策变量的新数据，取消下一行注释')
A('* save "D:\\实证常用控制变量_政策变量.dta", replace')
A('')
A('* ======================= do 文件结束 =======================')

do_text = '\n'.join(lines) + '\n'
do_path = os.path.join(BASE, '生成政策变量.do')
with open(do_path, 'w', encoding='utf-8') as f:
    f.write(do_text)

print('\n=== 已生成 ===')
print(' ', do_path)
print('  政策城市匹配诊断.csv')
print('  城市生效年份对照表.csv')
print('\n各批次精确匹配到数据中的城市数:')
for b in sorted(by_batch):
    print(f'  第{b}批 生效{batch_meta[b][2]}: {len(by_batch[b])} 个')

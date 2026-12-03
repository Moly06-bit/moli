* ============================================================
*  跨境电商综合试验区 政策试点变量生成 (多期/交错 DID)
* ------------------------------------------------------------
*  数据来源：国务院分 8 批设立跨境电商综合试验区的批复
*  被处理数据：D:\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta
*             变量 year (2001-2024) / 所属城市 (带"市"后缀)
*
*  变量定义：
*    Treat      政策组别虚拟变量：城市 c 曾被纳入试点城市=1，否则=0
*               （城市层面，不随年份变化）
*    Post       政策时点虚拟变量：仅当"试点城市"且 year >= 该市政策
*               生效年份时=1，否则=0
*    DID        交叉项 = Treat * Post  （标准交错 DID 核心解释变量）
*    policy_year 该城市的政策生效年份（对照组为缺失）
*
*  生效年份规则：上半年(1-6月)批复 -> 当年生效；
*                下半年(7-12月)批复 -> 次年生效
*
*  注意：第 8 批 2025 年生效，而样本期截至 2024 年，
*        这些城市在样本内 Post 恒为 0。可用下方开关决定是否
*        把它们计入处理组（Treat=1）。详见文末说明。
* ============================================================

clear all
set more off
set linesize 255

* ---------- 0. 读入数据 ----------
use "D:\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta", clear

* ---------- 1. 开关设置 ----------
* 第 8 批(2025 年生效)城市在样本期(2001-2024)内没有"政策后"观测。
* 按本题定义"被纳入试点城市即 Treat=1"，默认仍计入处理组：
* 其 Post/DID 在样本期内恒为 0，即多期 DID 中标准的"尚未处理"处理组。
* 若希望改记为对照组(Treat=0)，把下一行设为 1。
local drop_batch8 0

* ---------- 2. 生成"政策生效年份"映射 ----------
* 规则说明：上半年批复当年生效，下半年批复次年生效
gen int policy_year = .
label variable policy_year "该城市跨境电商综试区政策生效年份(对照组为缺失)"

* --- 第 1 批 | 批复 2015-03-07 | 上半年->当年 | 生效 2015 ---
local clist 杭州市
foreach c of local clist {
	replace policy_year = 2015 if 所属城市 == "`c'" & missing(policy_year)
}

* --- 第 2 批 | 批复 2016-01-06 | 上半年->当年 | 生效 2016 ---
local clist 上海市 合肥市 大连市 天津市 宁波市 广州市 成都市 深圳市
foreach c of local clist {
	replace policy_year = 2016 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 苏州市 郑州市 重庆市 青岛市
foreach c of local clist {
	replace policy_year = 2016 if 所属城市 == "`c'" & missing(policy_year)
}

* --- 第 3 批 | 批复 2018-07-24 | 下半年->次年 | 生效 2019 ---
local clist 东莞市 义乌市 兰州市 北京市 南京市 南宁市 南昌市 厦门市
foreach c of local clist {
	replace policy_year = 2019 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 呼和浩特市 哈尔滨市 唐山市 威海市 无锡市 昆明市 武汉市 沈阳市
foreach c of local clist {
	replace policy_year = 2019 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 海口市 珠海市 西安市 贵阳市 长春市 长沙市
foreach c of local clist {
	replace policy_year = 2019 if 所属城市 == "`c'" & missing(policy_year)
}

* --- 第 4 批 | 批复 2019-12-15 | 下半年->次年 | 生效 2020 ---
local clist 佛山市 南通市 太原市 岳阳市 徐州市 抚顺市 汕头市 泉州市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 泸州市 洛阳市 济南市 海东市 温州市 烟台市 石家庄市 福州市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 绍兴市 芜湖市 赣州市 赤峰市 银川市 黄石市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}

* --- 第 5 批 | 批复 2020-04-27 | 上半年->当年 | 生效 2020 ---
local clist 三亚市 东营市 中山市 临沂市 丽水市 乌鲁木齐市 九江市 南阳市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 台州市 吉林市 嘉兴市 大同市 天水市 安庆市 宜昌市 宿迁市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 常州市 延安市 德阳市 惠州市 梅州市 江门市 淮安市 湖州市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 湘潭市 湛江市 漳州市 潍坊市 盐城市 盘锦市 绵阳市 肇庆市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 茂名市 莆田市 营口市 衢州市 西宁市 连云港市 遵义市 郴州市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 龙岩市
foreach c of local clist {
	replace policy_year = 2020 if 所属城市 == "`c'" & missing(policy_year)
}

* --- 第 6 批 | 批复 2022-01-22 | 上半年->当年 | 生效 2022 ---
local clist 上饶市 云浮市 南充市 宝鸡市 宣城市 扬州市 揭阳市 日照市
foreach c of local clist {
	replace policy_year = 2022 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 景德镇市 河源市 泰州市 淄博市 清远市 潮州市 眉山市 舟山市
foreach c of local clist {
	replace policy_year = 2022 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 襄阳市 鄂尔多斯市 金华市 镇江市 阳江市 韶关市 马鞍山市
foreach c of local clist {
	replace policy_year = 2022 if 所属城市 == "`c'" & missing(policy_year)
}

* --- 第 7 批 | 批复 2022-11-14 | 下半年->次年 | 生效 2023 ---
local clist 伊犁哈萨克自治州 包头市 南平市 吉安市 宁德市 宜宾市 宜春市 廊坊市
foreach c of local clist {
	replace policy_year = 2023 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 德州市 拉萨市 新余市 枣庄市 柳州市 株洲市 沧州市 泰安市
foreach c of local clist {
	replace policy_year = 2023 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 济宁市 滨州市 焦作市 聊城市 菏泽市 萍乡市 蚌埠市 衡阳市
foreach c of local clist {
	replace policy_year = 2023 if 所属城市 == "`c'" & missing(policy_year)
}
local clist 许昌市 贺州市 达州市 运城市 铜仁市 鞍山市
foreach c of local clist {
	replace policy_year = 2023 if 所属城市 == "`c'" & missing(policy_year)
}

* --- 第 8 批 | 批复 2025-04-25 | 上半年->当年 | 生效 2025 (样本期内无政策后观测) ---
if `drop_batch8' == 0 {
	local clist 三明市 丹东市 保定市 北海市 广安市 开封市 新乡市 梧州市
	foreach c of local clist {
		replace policy_year = 2025 if 所属城市 == "`c'" & missing(policy_year)
	}
	local clist 滁州市 秦皇岛市 邵阳市 鄂州市
	foreach c of local clist {
		replace policy_year = 2025 if 所属城市 == "`c'" & missing(policy_year)
	}
}

* ---------- 2b. 可选：近似匹配（数据里以县级市/市区名登记） ----------
* 政策原文为"XX自治州/XX地区"，而上市公司注册地按县级市登记。
* 下面两行默认注释；若认可该对应关系，去掉星号即可纳入。
* replace policy_year = 2023 if 所属城市 == "大理市" & missing(policy_year)   // 第7批 大理白族自治州
* replace policy_year = 2022 if 所属城市 == "喀什市" & missing(policy_year)   // 第6批 喀什地区

* ---------- 2c. 关于文末"撤销批复"的说明 ----------
* 原文末段提到国函〔2025〕40号撤销海口市、三亚市、阿拉山口市综试区，
* 该变动发生于 2025 年，超出本样本期(2001-2024)，对 Post 无影响，
* 故本文件按 8 批原始名单生成；若要延伸到 2025 年后的数据需另行调整。
* 另："海南全岛"(第8批, 2025生效)亦在样本期外，海口/三亚已由第3/5批覆盖。

* ---------- 3. 生成核心变量 ----------
gen byte Treat = !missing(policy_year)
label variable Treat "政策组别虚拟变量: 1=试点城市, 0=非试点城市"

gen byte Post = (Treat == 1) & (year >= policy_year) & !missing(policy_year)
label variable Post "政策时点虚拟变量: 试点城市进入政策实施后期=1, 否则=0"

gen byte DID = Treat * Post
label variable DID "交叉项 Treat*Post (交错DID核心解释变量)"

* 说明：由于 Post 的定义已限定"仅试点城市"，Treat*Post 与 Post 数值相同，
*       这是多期DID的常规写法；Treat 单独用于分组，DID 为回归中的核心变量。

* ---------- 4. 结果核查 ----------
display "===== 政策生效年份分布(城市层面) ====="
preserve
    bysort 所属城市: keep if _n == 1
    tabulate policy_year, missing
    display "处理组城市数 = " 
    count if Treat == 1
restore

display "===== 全样本 Treat / Post / DID 分布 ====="
tabulate Treat
tabulate Post
tabulate DID
tabulate year DID if Treat == 1, row

display "===== 各批次首次进入政策后的观测数 ====="
tabulate policy_year if DID == 1

* ---------- 5. 保存 ----------
* 如需另存带政策变量的新数据，取消下一行注释
* save "D:\实证常用控制变量_政策变量.dta", replace

* ======================= do 文件结束 =======================

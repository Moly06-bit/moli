clear all
set more off
set linesize 255
set varabbrev off
local W "E:/2026-12-04-11-41-00/.workbuddy/stata_check"

* ============================================================
* A. 被解释变量：企业漂绿 (GWS)
* ============================================================
dis "=== A: greenwashing data ==="
use "D:\金融大数据\最终结果：gws漂绿2024.dta", clear
gen double stkcd = real(code)
label variable stkcd "证券代码(数值)"
rename gws GWS
rename esgdis ESGdis
rename esgper ESGper
rename huazhenge HzE
rename bloomberge BloomE
rename industry ind_name
keep stkcd year GWS ESGdis ESGper HzE BloomE ind_name
duplicates report stkcd year
duplicates drop stkcd year, force
dis "A obs = " _N
save "`W'/A_gws.dta", replace

* ============================================================
* B. 控制变量 + 省份/城市 + 产权/管制行业
* ============================================================
dis "=== B: controls data ==="
use "D:\新建文件夹\上市公司 控制变量_剔除金融剔除ST或PT已缩尾 (1).dta", clear
capture rename 省份 province
capture rename 所属城市 city
capture rename 企业区域 region
capture rename 管制行业 regulated
capture rename 行业代码 ind_code
capture rename 证券代码 code_str_b
keep stkcd year province city region regulated ind_code Industry ///
     Size Lev ROA ROE ATO Cashflow INV FIXED Growth Loss Board Indep Dual ///
     Top1 Top5 Balance1 TobinQ SOE ListAge FirmAge INST Mshare Mfee Occupy Big4 Employ
duplicates report stkcd year
duplicates drop stkcd year, force
dis "B obs = " _N
save "`W'/B_ctrl.dta", replace

* ============================================================
* C. 融资约束指数 (机制变量)
* ============================================================
dis "=== C: financing constraints ==="
import excel "D:\金融大数据\上市公司融资约束2000-2025（已剔除STPT已缩尾）.xlsx", firstrow clear
capture rename SA指数 SA
capture rename KZ指数 KZ
capture rename FC指数 FC
capture rename WW指数 WW
keep stkcd year SA KZ FC WW
capture destring stkcd, replace
capture destring year, replace
duplicates report stkcd year
duplicates drop stkcd year, force
dis "C obs = " _N
save "`W'/C_fc.dta", replace

* ============================================================
* D. 合并
* ============================================================
dis "=== D: merge ==="
use "`W'/A_gws.dta", clear
merge 1:1 stkcd year using "`W'/B_ctrl.dta", gen(_mB)
tab _mB
merge 1:1 stkcd year using "`W'/C_fc.dta", gen(_mC)
tab _mC
keep if _mB == 3
dis "after requiring controls: " _N

* --- 省份口径处理组：绿色金融改革创新试验区六省(区) ---
gen byte treat = 0
foreach p in 浙江 江西 广东 贵州 新疆 甘肃 {
    replace treat = 1 if strpos(province, "`p'") > 0 & !missing(province)
}
gen byte post = (year >= 2017) if !missing(year)
gen byte DID = treat * post
label variable DID "绿色金融试验区政策(省份口径)"
label variable treat "试点省份"
label variable post "政策后(2017+)"

* --- 城市口径处理组(严格口径, 稳健性) ---
gen byte treat_city = 0
foreach c in 湖州 衢州 广州 南昌 九江 贵阳 安顺 哈密 昌吉 克拉玛依 兰州 {
    replace treat_city = 1 if strpos(city, "`c'") > 0 & !missing(city)
}
gen byte DID_city = treat_city * post
label variable DID_city "绿色金融试验区政策(城市口径)"

* --- ESG 评级分歧(创新异质性变量) ---
egen double z_Hz = std(HzE)
egen double z_Bloom = std(BloomE)
gen double ESGgap = abs(z_Hz - z_Bloom)
label variable ESGgap "ESG评级分歧"

* --- 行业(字母) ---
gen str1 ind1 = substr(ind_code, 1, 1)
replace ind1 = substr(Industry,1,1) if missing(ind1) | ind1==""
egen long ind_id = group(ind1)

* --- 其他分组 ---
gen byte big = (Size > 22.0) if !missing(Size)
gen byte highgap = (ESGgap > 0.8) if !missing(ESGgap)

xtset stkcd year

dis "=== province values ==="
levelsof province, clean
dis "=== year x treat counts ==="
tab year treat
dis "=== treat_city counts ==="
tab treat_city treat
dis "=== missingness of key vars ==="
foreach v in GWS DID SA KZ FC WW Size Lev ROA ATO Cashflow Growth Board Indep Dual Top1 TobinQ SOE ListAge INST province city region regulated {
    quietly count if missing(`v')
    dis "`v': missing = " r(N)
}
dis "=== describe ==="
describe
dis "=== summarize ==="
summarize GWS ESGdis ESGper DID SA KZ FC WW Size Lev ROA ATO Cashflow Growth TobinQ SOE ESGgap, detail

save "`W'/analysis.dta", replace
dis "PREP_DONE obs=" _N

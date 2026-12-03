* ============================================================
*  跨境电商综合试验区政策 DID：基准回归 + 双向差分表数据
* ------------------------------------------------------------
*  被解释变量：TobinQ
*  核心解释变量：DID = Treat * Post（由 生成政策变量.do 生成）
*  设定：公司固定效应 + 年份固定效应（双向 FE），
*        标准误按公司 stkcd 聚类调整
*  输出（均为 CSV，供绘图脚本读取）：
*    did_coefs.csv / did_stats.csv / did_desc.csv
*    did_2x2.csv   / did_groups.csv / did_cut.csv
* ============================================================
clear all
set more off
set linesize 255
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_baseline.log", text replace

* ---------- 0. 生成政策变量（复用已交付的 do 文件） ----------
do "E:\2026-11-13-15-20-18\生成政策变量.do"

xtset stkcd year

local Y     TobinQ
local CTRL  Size Lev Growth
local CTRL2 Size Lev Growth Cashflow ATO FIXED Loss Dual SOE ListAge Big4

* ---------- 1. 三列基准回归（双向固定效应） ----------
display "===== 模型 (1): 仅 DID ====="
xtreg `Y' DID i.year, fe vce(cluster stkcd)
estimates store m1

display "===== 模型 (2): DID + 基础控制变量 ====="
xtreg `Y' DID `CTRL' i.year, fe vce(cluster stkcd)
estimates store m2

display "===== 模型 (3): DID + 扩展控制变量 ====="
xtreg `Y' DID `CTRL2' i.year, fe vce(cluster stkcd)
estimates store m3

* ---------- 2. 导出回归系数与标准误 ----------
local xlist DID Size Lev Growth Cashflow ATO FIXED Loss Dual SOE ListAge Big4 _cons

tempfile fcoef
capture postclose ph1
postfile ph1 str10 model str24 var double coef se using `fcoef', replace
foreach m in m1 m2 m3 {
    estimates restore `m'
    foreach v of local xlist {
        capture scalar cb = _b[`v']
        if !_rc {
            scalar cs = _se[`v']
            post ph1 ("`m'") ("`v'") (scalar(cb)) (scalar(cs))
        }
    }
}
postclose ph1
preserve
    use `fcoef', clear
    export delimited using "E:\2026-11-13-15-20-18\did_coefs.csv", replace
    list, sepby(model)
restore

* ---------- 3. 导出模型统计量 ----------
tempfile fstat
capture postclose ph2
postfile ph2 str10 model double N N_g N_clust r2_w F using `fstat', replace
foreach m in m1 m2 m3 {
    estimates restore `m'
    local N   = e(N)
    local Ng  = e(N_g)
    local r2w = e(r2_w)
    local F   = e(F)
    capture local Ncl = e(N_clust)
    if _rc local Ncl = `Ng'
    post ph2 ("`m'") (`N') (`Ng') (`Ncl') (`r2w') (`F')
    display "`m' | N=`N' | N_g=`Ng' | N_clust=`Ncl' | r2_w=`r2w' | F=`F'"
}
postclose ph2
preserve
    use `fstat', clear
    export delimited using "E:\2026-11-13-15-20-18\did_stats.csv", replace
    list
restore

* ---------- 4. 描述统计 ----------
tempfile fdesc
capture postclose ph3
postfile ph3 str24 var double N mean sd min max using `fdesc', replace
foreach v of varlist `Y' DID Treat Post Size Lev Growth Cashflow ATO FIXED Loss Dual SOE ListAge Big4 {
    capture confirm variable `v'
    if !_rc {
        quietly summarize `v'
        post ph3 ("`v'") (r(N)) (r(mean)) (r(sd)) (r(min)) (r(max))
    }
}
postclose ph3
preserve
    use `fdesc', clear
    export delimited using "E:\2026-11-13-15-20-18\did_desc.csv", replace
    list
restore

* ---------- 5. 双向差分表：分界年（处理组政策生效年的城市层面中位数） ----------
preserve
    bysort 所属城市: keep if _n == 1
    keep if Treat == 1
    _pctile policy_year, p(50)
    local cut = r(r1)
restore
display "===== 双向差分表分界年(处理组政策生效年中位数) = `cut' ====="

preserve
    clear
    set obs 1
    gen int cut_year = `cut'
    export delimited using "E:\2026-11-13-15-20-18\did_cut.csv", replace
restore

gen byte post_cut = (year >= `cut') if !missing(year)
label variable post_cut "是否处于政策分界年及以后"

* 四格：1=对照组前期 2=对照组后期 3=处理组前期 4=处理组后期
gen byte cell = .
replace cell = 1 if Treat == 0 & post_cut == 0
replace cell = 2 if Treat == 0 & post_cut == 1
replace cell = 3 if Treat == 1 & post_cut == 0
replace cell = 4 if Treat == 1 & post_cut == 1

tempfile f2x2
capture postclose ph4
postfile ph4 byte cell double n mean sd se using `f2x2', replace
forvalues c = 1/4 {
    quietly summarize `Y' if cell == `c'
    post ph4 (`c') (r(N)) (r(mean)) (r(sd)) (r(sd)/sqrt(r(N)))
}
postclose ph4
preserve
    use `f2x2', clear
    export delimited using "E:\2026-11-13-15-20-18\did_2x2.csv", replace
    list
restore

* 交错 DID 口径补充：对照组 / 处理组政策前 / 处理组政策后
gen byte grp = .
replace grp = 1 if Treat == 0
replace grp = 2 if Treat == 1 & Post == 0
replace grp = 3 if Treat == 1 & Post == 1
tempfile fgrp
capture postclose ph5
postfile ph5 byte grp double n mean sd se using `fgrp', replace
forvalues g = 1/3 {
    quietly summarize `Y' if grp == `g'
    post ph5 (`g') (r(N)) (r(mean)) (r(sd)) (r(sd)/sqrt(r(N)))
}
postclose ph5
preserve
    use `fgrp', clear
    export delimited using "E:\2026-11-13-15-20-18\did_groups.csv", replace
    list
restore

display "===== 全部完成 ====="
log close

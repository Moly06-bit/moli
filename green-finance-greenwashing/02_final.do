clear all
set more off
set linesize 255
set varabbrev off
local W "E:/2026-12-04-11-41-00/.workbuddy/stata_check"
include "`W'/00_progs.do"

use "`W'/analysis.dta", clear
drop if strpos(province,"开曼")>0 | strpos(province,"香港")>0 | strpos(province,"澳门")>0
global CTRL "Size Lev ROA ATO Cashflow Growth Board Indep Dual Top1 TobinQ SOE ListAge INST"
egen byte nmiss = rowmiss(GWS DID $CTRL SA KZ FC WW ESGgap)
keep if nmiss == 0 & !missing(province)
dis "FULL SAMPLE N = " _N

* --- 派生变量 ---
quietly summarize GWS, detail
gen double GWS_w = min(max(GWS, r(p1)), r(p99))
gen byte GWdummy = (GWS>0)
gen double DIDxSOE = DID*SOE
gen double DIDxREG = DID*regulated
gen double DIDxGAP = DID*ESGgap
gen double DIDxSA  = DID*SA
gen double DIDxKZ  = DID*KZ
gen double DIDxFC  = DID*FC
gen double DIDxWW  = DID*WW
egen long indyear = group(ind1 year)
egen long prov_id = group(province)

save "`W'/final_sample.dta", replace

* ============================================================
* 描述性统计
* ============================================================
tempfile dres
postfile dh str20 var str12 samp double N mean sd min p50 max using "`W'/desc.dta", replace
foreach s in ALL NSOE {
    preserve
    if "`s'"=="NSOE" keep if SOE==0
    foreach v in GWS ESGdis ESGper ESGgap DID SA KZ FC WW Size Lev ROA ATO Cashflow Growth TobinQ SOE ListAge INST regulated region {
        quietly summarize `v', detail
        post dh ("`v'") ("`s'") (r(N)) (r(mean)) (r(sd)) (r(min)) (r(p50)) (r(max))
    }
    restore
}
postclose dh
use "`W'/desc.dta", clear
export delimited using "`W'/desc.csv", replace

* ============================================================
* 回归结果
* ============================================================
use "`W'/final_sample.dta", clear
postfile ph str60 model str12 samp str60 var double b se t p N r2 using "`W'/results_final.dta", replace

* ---------- 表2 基准回归 ----------
areg GWS DID i.year, absorb(stkcd) vce(cluster stkcd)
dumpres "T2M1" ph "ALL"

areg GWS DID $CTRL i.year, absorb(stkcd) vce(cluster stkcd)
dumpres "T2M2" ph "ALL"

areg GWS DID DIDxSOE $CTRL i.year, absorb(stkcd) vce(cluster stkcd)
dumpres "T2M3" ph "ALL"

areg GWS DID $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T2M4" ph "NSOE"

areg GWS DID $CTRL i.year if SOE==1, absorb(stkcd) vce(cluster stkcd)
dumpres "T2M5" ph "SOE"

areg GWS DID $CTRL i.indyear if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T2M6" ph "NSOE"

* ---------- 表3 漂绿结构分解(非国企) ----------
foreach y in GWS ESGdis ESGper {
    areg `y' DID $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
    dumpres "T3_`y'" ph "NSOE"
}
* 全样本对照
foreach y in ESGdis ESGper {
    areg `y' DID $CTRL i.year, absorb(stkcd) vce(cluster stkcd)
    dumpres "T3_`y'_ALL" ph "ALL"
}

* ---------- 表4 平行趋势 / 动态效应(非国企) ----------
gen byte Dm6 = treat*(year<=2011)
gen byte Dm5 = treat*(year==2012)
gen byte Dm4 = treat*(year==2013)
gen byte Dm3 = treat*(year==2014)
gen byte Dm2 = treat*(year==2015)
gen byte Dp0 = treat*(year==2017)
gen byte Dp1 = treat*(year==2018)
gen byte Dp2 = treat*(year==2019)
gen byte Dp3 = treat*(year==2020)
gen byte Dp4 = treat*(year==2021)
gen byte Dp5 = treat*(year==2022)
gen byte Dp6 = treat*(year==2023)
gen byte Dp7 = treat*(year==2024)
local evlist "Dm6 Dm5 Dm4 Dm3 Dm2 Dp0 Dp1 Dp2 Dp3 Dp4 Dp5 Dp6 Dp7"
local kval "-6 -5 -4 -3 -2 0 1 2 3 4 5 6 7"

areg GWS `evlist' $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T4_EVENT" ph "NSOE"
testparm Dm6 Dm5 Dm4 Dm3 Dm2
dis "NSOE_PRETREND_F = " r(F) "  p = " r(p)
testparm Dp0 Dp1 Dp2 Dp3 Dp4 Dp5 Dp6 Dp7
dis "NSOE_POST_F = " r(F) "  p = " r(p)

tempfile ev
postfile eh str10 term double k b se lo hi using "`ev'", replace
local i = 0
foreach v of local evlist {
    local ++i
    local k : word `i' of `kval'
    local bv = _b[`v']
    local sv = _se[`v']
    post eh ("`v'") (`k') (`bv') (`sv') (`bv'-1.96*`sv') (`bv'+1.96*`sv')
}
post eh ("Dm1") (-1) (0) (0) (0) (0)
postclose eh
preserve
use "`ev'", clear
sort k
twoway (rcap lo hi k, lcolor(navy) lwidth(thin)) ///
       (connected b k, lcolor(navy) lwidth(medthick) msymbol(O) msize(small)), ///
       yline(0, lcolor(red) lpattern(dash)) xline(-0.5, lcolor(gray) lpattern(dot)) ///
       xtitle("相对政策年份(2017=0)") ytitle("政策效应(漂绿 GWS)") xlabel(-6(1)7) ///
       legend(off) graphregion(color(white)) plotregion(color(white)) ///
       title("图1  平行趋势与动态效应(非国有企业)") ///
       note("95%置信区间; 企业层面聚类稳健标准误; 基准期=2016年")
capture graph export "`W'/fig1_parallel_trend.png", replace width(1800) height(1100)
dis "GRAPH_RC = " _rc
capture export delimited using "`W'/event_study.csv", replace
restore

* ---------- 表7 稳健性(非国企) ----------
areg GWS_w DID $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T7M1" ph "NSOE"

areg GWS DID_city $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T7M2" ph "NSOE"

areg GWS DID $CTRL i.year if SOE==0 & (year<2020 | year>2021), absorb(stkcd) vce(cluster stkcd)
dumpres "T7M3" ph "NSOE"

areg GWS DID $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster prov_id)
dumpres "T7M4" ph "NSOE"

areg GWdummy DID $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T7M5" ph "NSOE"

areg GWS DID $CTRL i.year if SOE==0 & year!=2017, absorb(stkcd) vce(cluster stkcd)
dumpres "T7M6" ph "NSOE"

* 政策时点安慰剂 (逐个伪政策年, 仅政策前样本)
foreach py in 2010 2011 2012 2013 2014 2015 2016 {
    gen byte did_f`py' = treat*(year>=`py')
    areg GWS did_f`py' $CTRL i.year if SOE==0 & year<=2016, absorb(stkcd) vce(cluster stkcd)
    dumpres "T7P_`py'" ph "NSOE"
    drop did_f`py'
}
* 单一基准安慰剂(2014, 报告用)
preserve
keep if SOE==0 & year<=2016
gen byte did_fake = treat*(year>=2014)
areg GWS did_fake $CTRL i.year, absorb(stkcd) vce(cluster stkcd)
dumpres "T7M7" ph "NSOE"
restore

postclose ph
use "`W'/results_final.dta", clear
export delimited using "`W'/results_final.csv", replace
dis "FINAL_BASELINE_DONE"

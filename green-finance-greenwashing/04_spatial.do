clear all
set more off
set linesize 255
set varabbrev off
local W "E:/2026-12-04-11-41-00/.workbuddy/stata_check"
include "`W'/00_progs.do"

use "`W'/final_sample.dta", clear
global CTRL "Size Lev ROA ATO Cashflow Growth Board Indep Dual Top1 TobinQ SOE ListAge INST"

* ============================================================
* 1. 省份编号 1-31
* ============================================================
gen int spid = .
local plist "北京市 天津市 河北省 山西省 内蒙古自治区 辽宁省 吉林省 黑龙江省 上海市 江苏省 浙江省 安徽省 福建省 江西省 山东省 河南省 湖北省 湖南省 广东省 广西壮族自治区 海南省 重庆市 四川省 贵州省 云南省 西藏自治区 陕西省 甘肃省 青海省 宁夏回族自治区 新疆维吾尔自治区"
local i = 0
foreach p of local plist {
    local ++i
    replace spid = `i' if province == "`p'"
}
keep if !missing(spid)

* ============================================================
* 2. 31x31 邻接矩阵 (Mata)
* ============================================================
mata:
pairs = (1,2 \ 1,3 \ 2,3 \ 3,4 \ 3,5 \ 3,6 \ 3,15 \ 3,16 \ 4,5 \ 4,16 \ 4,27 \ 5,6 \ 5,7 \ 5,8 \ 5,27 \ 5,28 \ 5,30 \ 6,7 \ 7,8 \ 9,10 \ 9,11 \ 10,11 \ 10,12 \ 10,15 \ 11,12 \ 11,13 \ 11,14 \ 12,14 \ 12,15 \ 12,16 \ 12,17 \ 13,14 \ 13,19 \ 14,17 \ 14,18 \ 14,19 \ 15,16 \ 16,17 \ 16,27 \ 17,18 \ 17,22 \ 17,27 \ 18,19 \ 18,20 \ 18,22 \ 18,24 \ 19,20 \ 19,21 \ 20,24 \ 20,25 \ 22,23 \ 22,24 \ 22,27 \ 23,24 \ 23,25 \ 23,26 \ 23,27 \ 23,28 \ 23,29 \ 24,25 \ 25,26 \ 26,29 \ 26,31 \ 27,28 \ 27,30 \ 28,29 \ 28,30 \ 28,31 \ 29,31)
W0 = J(31,31,0)
for (p=1; p<=rows(pairs); p++) {
    i = pairs[p,1]; j = pairs[p,2]
    W0[i,j] = 1; W0[j,i] = 1
}
Wr = W0
for (i=1; i<=31; i++) {
    s = sum(Wr[i,.])
    if (s>0) Wr[i,.] = Wr[i,.] :/ s
}
st_matrix("SPW0", W0)
st_matrix("SPWR", Wr)
st_numscalar("W_links", sum(W0)/2)
end
dis "W_links = " W_links

* ============================================================
* 3. 省份-年份面板 (31省 x 16年 = 496) + 空间滞后项
* ============================================================
preserve
collapse (mean) GWS (mean) ESGdis (mean) ESGper (mean) SA ///
         (mean) Size (mean) Lev (mean) ROA (mean) TobinQ (mean) SOE_share=SOE ///
         (count) nfirm=GWS, by(spid year)
fillin spid year
gen byte treatp = inlist(spid,11,14,19,24,28,31)
gen byte postp  = (year>=2017)
gen byte DIDp   = treatp*postp
gen double W_DIDp = .
gen double W_GWS  = .
sort spid year
dis "GRID_N = " _N
mata:
    Wr = st_matrix("SPWR")
    D  = rowshape(st_data(., "DIDp"), 31)
    st_store(., "W_DIDp", colshape((Wr*D)', 1))
    Y  = rowshape(st_data(., "GWS"), 31)
    st_store(., "W_GWS", colshape((Wr*Y)', 1))
end
label variable W_DIDp "邻省政策冲击(空间滞后DID)"
label variable W_GWS  "邻省平均漂绿(空间滞后被解释变量)"

* --- 平衡面板: 剔除无上市公司的省份 ---
bys spid: egen int nm = total(missing(GWS))
dis "dropped provinces (spid):"
levelsof spid if nm>0, clean
keep if nm == 0
dis "balanced province-year N = " _N
sort spid year

* --- 重新编号为 1..30 并重建 30x30 权重矩阵 ---
egen int sid = group(spid)
mata:
    keepidx = (1..20, 22..31)
    W0s = st_matrix("SPW0")[keepidx, keepidx]
    Wrs = W0s
    for (i=1; i<=30; i++) {
        s = sum(Wrs[i,.])
        if (s>0) Wrs[i,.] = Wrs[i,.] :/ s
    }
    ids = (1::30)
    D2  = rowshape(st_data(., "DIDp"), 30)
    st_store(., "W_DIDp", colshape((Wrs*D2)', 1))
    Y2  = rowshape(st_data(., "GWS"), 30)
    st_store(., "W_GWS", colshape((Wrs*Y2)', 1))
end
save "`W'/prov_panel.dta", replace
restore

* ============================================================
* 4. 表8 空间双重差分 (企业层面 SDID)
* ============================================================
preserve
use "`W'/prov_panel.dta", clear
keep spid year W_DIDp
save "`W'/Wdid_map.dta", replace
restore
merge m:1 spid year using "`W'/Wdid_map.dta", gen(_mw)
keep if _mw==3

postfile ph str60 model str12 samp str60 var double b se t p N r2 using "`W'/results_spatial_firm.dta", replace
areg GWS DID W_DIDp $CTRL i.year, absorb(stkcd) vce(cluster stkcd)
dumpres "T8M1" ph "ALL"
areg GWS DID W_DIDp $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T8M2" ph "NSOE"
areg GWS W_DIDp $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T8M3" ph "NSOE"
areg GWS DID $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T8M4" ph "NSOE"
postclose ph
use "`W'/results_spatial_firm.dta", clear
export delimited using "`W'/results_spatial_firm.csv", replace

* ============================================================
* 5. 表9 空间面板模型 (省份层面 SAR)
* ============================================================
use "`W'/prov_panel.dta", clear
xtset sid year
capture noisily spset sid
dis "SPSET_RC = " _rc
capture noisily spmatrix spfrommata Wsp = W0s ids, replace normalize(row)
dis "SPFROMMATA_RC = " _rc
capture spmatrix dir

postfile sh str60 model str12 samp str60 var double b se z p N r2 using "`W'/results_spatial_panel.dta", replace

capture noisily spxtregress GWS DIDp W_DIDp Size Lev ROA TobinQ SOE_share i.year, fe dvarlag(Wsp)
dis "SPXT_FE_RC = " _rc
if _rc == 0 {
    tempname B V
    matrix `B' = e(b)
    matrix `V' = e(V)
    local cn : colfullnames `B'
    local j = 0
    foreach v of local cn {
        local ++j
        local bv = `B'[1,`j']
        local sv = sqrt(`V'[`j',`j'])
        local zv = `bv'/`sv'
        post sh ("T9_SAR_FE") ("PROV") ("`v'") (`bv') (`sv') (`zv') (2*(1-normal(abs(`zv')))) (e(N)) (e(r2))
    }
    capture noisily estat impact
    dis "IMPACT_RC = " _rc
}
else {
    capture noisily spxtregress GWS DIDp W_DIDp Size Lev ROA TobinQ SOE_share i.year, re dvarlag(Wsp)
    dis "SPXT_RE_RC = " _rc
    if _rc == 0 {
        tempname B V
        matrix `B' = e(b)
        matrix `V' = e(V)
        local cn : colfullnames `B'
        local j = 0
        foreach v of local cn {
            local ++j
            local bv = `B'[1,`j']
            local sv = sqrt(`V'[`j',`j'])
            local zv = `bv'/`sv'
            post sh ("T9_SAR_RE") ("PROV") ("`v'") (`bv') (`sv') (`zv') (2*(1-normal(abs(`zv')))) (e(N)) (e(r2))
        }
        capture noisily estat impact
        dis "IMPACT_RE_RC = " _rc
    }
}

* 固定效应 SAR (不含因子时间虚拟变量, 以线性时间趋势代替)
capture noisily spxtregress GWS DIDp W_DIDp Size Lev ROA TobinQ SOE_share c.year, fe dvarlag(Wsp)
dis "SPXT_FE2_RC = " _rc
if _rc == 0 {
    tempname B V
    matrix `B' = e(b)
    matrix `V' = e(V)
    local cn : colfullnames `B'
    local j = 0
    foreach v of local cn {
        local ++j
        local bv = `B'[1,`j']
        local sv = sqrt(`V'[`j',`j'])
        local zv = `bv'/`sv'
        post sh ("T9_SAR_FE") ("PROV") ("`v'") (`bv') (`sv') (`zv') (2*(1-normal(abs(`zv')))) (e(N)) (e(r2))
    }
    capture noisily estat impact
    dis "IMPACT_FE2_RC = " _rc
}

* 对照: 省份双向固定效应 (SDM 形式)
areg GWS DIDp W_DIDp Size Lev ROA TobinQ SOE_share i.year, absorb(sid) vce(cluster sid)
dumpres "T9_TWFE" sh "PROV"
areg GWS DIDp W_GWS Size Lev ROA TobinQ SOE_share i.year, absorb(sid) vce(cluster sid)
dumpres "T9_SAR_LAGY" sh "PROV"

postclose sh
use "`W'/results_spatial_panel.dta", clear
export delimited using "`W'/results_spatial_panel.csv", replace
dis "SPATIAL_DONE"

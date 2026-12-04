clear all
set more off
set linesize 255
set varabbrev off
local W "E:/2026-12-04-11-41-00/.workbuddy/stata_check"
include "`W'/00_progs.do"

use "`W'/final_sample.dta", clear
global CTRL "Size Lev ROA ATO Cashflow Growth Board Indep Dual Top1 TobinQ SOE ListAge INST"

* 分组变量 (final_sample 中已含部分交互项, 先删除再重建)
capture drop DIDxSOE DIDxREG DIDxGAP DIDxSA DIDxKZ DIDxFC DIDxWW
gen double DIDxSOE = DID*SOE
gen double DIDxREG = DID*regulated
gen double DIDxGAP = DID*ESGgap
gen double DIDxSA  = DID*SA
gen double DIDxKZ  = DID*KZ
gen double DIDxFC  = DID*FC
gen double DIDxWW  = DID*WW
quietly summarize SA, detail
gen byte hiSA = (SA > r(p50)) if !missing(SA)
quietly summarize KZ, detail
gen byte hiKZ = (KZ > r(p50)) if !missing(KZ)
gen byte east = (region==2) if !missing(region)

postfile ph str60 model str12 samp str60 var double b se t p N r2 using "`W'/results_mech.dta", replace
postfile ih str20 dim str20 spec double b se t p N using "`W'/hetero_tests.dta", replace

* ============================================================
* 表5 机制检验 (非国有企业样本)
* ============================================================
dis "=== 机制1: 融资约束的调节作用 ==="
foreach x in SA KZ FC WW {
    areg GWS DID DIDx`x' `x' $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
    dumpres "T5_MECH_`x'" ph "NSOE"
    post ih ("FC_`x'") ("interaction") (_b[DIDx`x']) (_se[DIDx`x']) ///
        (_b[DIDx`x']/_se[DIDx`x']) (2*ttail(e(df_r), abs(_b[DIDx`x']/_se[DIDx`x']))) (e(N))
}

dis "=== 机制2: 融资约束分组 ==="
foreach g in hiSA hiKZ {
    foreach v in 0 1 {
        areg GWS DID $CTRL i.year if SOE==0 & `g'==`v', absorb(stkcd) vce(cluster stkcd)
        dumpres "T5_`g'`v'" ph "NSOE"
    }
    * 组间差异
    gen double DIDx`g' = DID*`g'
    areg GWS DID DIDx`g' `g' $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
    post ih ("`g'") ("interaction") (_b[DIDx`g']) (_se[DIDx`g']) ///
        (_b[DIDx`g']/_se[DIDx`g']) (2*ttail(e(df_r), abs(_b[DIDx`g']/_se[DIDx`g']))) (e(N))
    drop DIDx`g'
}

dis "=== 机制3: ESG评级分歧的调节作用 ==="
areg GWS DID DIDxGAP ESGgap $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
dumpres "T5_MECH_GAP_NSOE" ph "NSOE"
post ih ("ESGgap") ("NSOE_inter") (_b[DIDxGAP]) (_se[DIDxGAP]) ///
    (_b[DIDxGAP]/_se[DIDxGAP]) (2*ttail(e(df_r), abs(_b[DIDxGAP]/_se[DIDxGAP]))) (e(N))
areg GWS DID DIDxGAP ESGgap $CTRL i.year, absorb(stkcd) vce(cluster stkcd)
dumpres "T5_MECH_GAP_ALL" ph "ALL"
post ih ("ESGgap") ("ALL_inter") (_b[DIDxGAP]) (_se[DIDxGAP]) ///
    (_b[DIDxGAP]/_se[DIDxGAP]) (2*ttail(e(df_r), abs(_b[DIDxGAP]/_se[DIDxGAP]))) (e(N))
foreach v in 0 1 {
    areg GWS DID $CTRL i.year if SOE==0 & highgap==`v', absorb(stkcd) vce(cluster stkcd)
    dumpres "T5_GAP`v'" ph "NSOE"
}

* ============================================================
* 表6 异质性分析 (非国有企业样本)
* ============================================================
dis "=== 异质性: 分组回归 + 交互检验 ==="
foreach d in regulated big east {
    foreach v in 0 1 {
        areg GWS DID $CTRL i.year if SOE==0 & `d'==`v', absorb(stkcd) vce(cluster stkcd)
        dumpres "T6_`d'`v'" ph "NSOE"
    }
    gen double DIDx`d' = DID*`d'
    areg GWS DID DIDx`d' `d' $CTRL i.year if SOE==0, absorb(stkcd) vce(cluster stkcd)
    post ih ("`d'") ("interaction") (_b[DIDx`d']) (_se[DIDx`d']) ///
        (_b[DIDx`d']/_se[DIDx`d']) (2*ttail(e(df_r), abs(_b[DIDx`d']/_se[DIDx`d']))) (e(N))
    drop DIDx`d'
}

* 三大地带
foreach v in 0 1 2 {
    areg GWS DID $CTRL i.year if SOE==0 & region==`v', absorb(stkcd) vce(cluster stkcd)
    dumpres "T6_region`v'" ph "NSOE"
}

* 产权(全样本)交互, 供表6列示
areg GWS DID DIDxSOE $CTRL i.year, absorb(stkcd) vce(cluster stkcd)
dumpres "T6_SOE_inter" ph "ALL"
post ih ("SOE") ("interaction") (_b[DIDxSOE]) (_se[DIDxSOE]) ///
    (_b[DIDxSOE]/_se[DIDxSOE]) (2*ttail(e(df_r), abs(_b[DIDxSOE]/_se[DIDxSOE]))) (e(N))

postclose ph
postclose ih
use "`W'/results_mech.dta", clear
export delimited using "`W'/results_mech.csv", replace
use "`W'/hetero_tests.dta", clear
export delimited using "`W'/hetero_tests.csv", replace
dis "MECH_HETERO_DONE"

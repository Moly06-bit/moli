* ============================================================
*  稳健性：更换被解释变量（同一双向固定效应设定）
* ============================================================
clear all
set more off
set linesize 255
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_alt_y.log", text replace

do "E:\2026-11-13-15-20-18\生成政策变量.do"

xtset stkcd year

* 候选控制变量（去掉被公司 FE 吸收的 SOE）
local CAND Size Lev Growth Cashflow ATO FIXED Loss Dual ListAge Big4

capture file close fh
file open fh using "E:\2026-11-13-15-20-18\did_alt_y.csv", write replace text
file write fh "Y,coef,se,N,r2_w" _n

foreach Y in TobinQ ROA ROE ATO Cashflow {
    * 动态剔除被解释变量自身，避免完全共线（R2=1）
    local CTRL
    foreach v of local CAND {
        if "`v'" != "`Y'" local CTRL `CTRL' `v'
    }
    display "===== 被解释变量 = `Y' | 控制变量: `CTRL' ====="
    xtreg `Y' DID `CTRL' i.year, fe vce(cluster stkcd)
    scalar cb = _b[DID]
    scalar cs = _se[DID]
    local N  = e(N)
    local r2 = e(r2_w)
    file write fh "`Y'," (scalar(cb)) "," (scalar(cs)) "," (`N') "," (`r2') _n
    display "`Y' | DID coef=" scalar(cb) " se=" scalar(cs) " N=`N' r2_w=`r2'"
}

file close fh
display "===== 完成 ====="
log close

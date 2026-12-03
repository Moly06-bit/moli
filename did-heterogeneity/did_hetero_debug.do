* 诊断：分组回归 vs 交互项回归（规模维度）
clear all
set more off
set linesize 255
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_hetero_debug.log", text replace

do "E:\2026-11-13-15-20-18\生成政策变量.do"
xtset stkcd year

local Y TobinQ
local CTRL Size Lev Growth Cashflow ATO FIXED Loss Dual ListAge Big4

bysort stkcd: egen mean_size = mean(Size)
preserve
    bysort stkcd: keep if _n == 1
    quietly summarize mean_size, detail
    local medsize = r(p50)
    display "公司层面 mean_size 中位数 = " `medsize'
restore
gen byte big = (mean_size >= `medsize') if !missing(mean_size)

display "===== big 分布 ====="
tabulate big

display "===== big 是否时变 ====="
bysort stkcd: egen bmin = min(big)
bysort stkcd: egen bmax = max(big)
count if bmin != bmax
display "big 时变观测数 = " r(N)
drop bmin bmax

display "===== 分组回归 big==0 ====="
xtreg `Y' DID `CTRL' i.year if big == 0, fe vce(cluster stkcd)
display "big=0 DID = " _b[DID] "  N = " e(N)

display "===== 分组回归 big==1 ====="
xtreg `Y' DID `CTRL' i.year if big == 1, fe vce(cluster stkcd)
display "big=1 DID = " _b[DID] "  N = " e(N)

display "===== 完全交互回归 i.big##(c.DID controls) ====="
xtreg `Y' i.big##(c.DID `CTRL') i.year, fe vce(cluster stkcd)
display "交互项回归 N = " e(N)
display "---- e(b) 系数名 ----"
matrix list e(b)
display "DID 主效应 = " _b[DID]
display "1.big#c.DID = " _b[1.big#c.DID]

log close

* 机制分析 Bootstrap 语法小样本测试（ATO 一个渠道、50 次重抽样）
clear all
set more off
set linesize 255
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_mech_debug.log", text replace

do "E:\2026-11-13-15-20-18\生成政策变量.do"
xtset stkcd year

local M ATO
local CAND Size Lev Growth Cashflow ATO FIXED Loss Dual ListAge Big4
local CTRL_M
foreach v of local CAND {
    if "`v'" != "`M'" local CTRL_M `CTRL_M' `v'
}
egen byte miss = rowmiss(TobinQ DID `M' `CTRL_M')
gen byte sample = (miss == 0)
drop miss

global MECH_M "`M'"
global MECH_CM "`CTRL_M'"
global MECH_SAMPLE "sample"

capture program drop mech_boot
program define mech_boot, rclass
    quietly xtreg $MECH_M DID $MECH_CM i.year if $MECH_SAMPLE, fe i(newid)
    scalar aa = _b[DID]
    quietly xtreg TobinQ DID $MECH_M $MECH_CM i.year if $MECH_SAMPLE, fe i(newid)
    scalar bb = _b[$MECH_M]
    return scalar indirect = aa*bb
end

set seed 20261201
tsset, clear
bootstrap indirect=r(indirect), reps(50) cluster(stkcd) idcluster(newid) nodots: mech_boot
display "===== e(b) ====="
matrix list e(b)
display "===== e(V) ====="
matrix list e(V)

log close

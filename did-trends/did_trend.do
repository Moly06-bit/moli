* ============================================================
*  导出逐年（2001-2024）处理组 / 对照组的 TobinQ 均值
*  供双向差分折线图与趋势图使用
* ============================================================
clear all
set more off
set linesize 255
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_trend.log", text replace

do "E:\2026-11-13-15-20-18\生成政策变量.do"

capture file close fh
file open fh using "E:\2026-11-13-15-20-18\did_trend.csv", write replace text
file write fh "year,mean_treat,n_treat,se_treat,mean_ctrl,n_ctrl,se_ctrl" _n

forvalues y = 2001/2024 {
    quietly summarize TobinQ if year == `y' & Treat == 1
    local mt = r(mean)
    local nt = r(N)
    local st = r(sd)/sqrt(r(N))
    quietly summarize TobinQ if year == `y' & Treat == 0
    local mc = r(mean)
    local nc = r(N)
    local sc = r(sd)/sqrt(r(N))
    local line "`y',`mt',`nt',`st',`mc',`nc',`sc'"
    file write fh "`line'" _n
    display "`line'"
}

file close fh
display "===== 完成 ====="
log close

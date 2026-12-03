*=============================================================
* 基准回归：股权集中度(Top1)对企业价值(TobinQ)的影响
* 双向固定效应：公司FE + 年份FE，公司层面聚类稳健标准误
*=============================================================
clear all
set more off
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\baseline_gui.log", replace text

use "D:\新建文件夹\上市公司 控制变量_剔除金融剔除ST或PT已缩尾 (1).dta", clear

* 设定面板：公司 stkcd，年份 year
xtset stkcd year

display "=============================================================="
display " 基准回归：双向固定效应 (Two-way FE)"
display " 被解释变量: TobinQ | 核心解释变量: Top1"
display " 控制变量: Size, Lev, Growth"
display "=============================================================="

* 双向固定效应回归
xtreg TobinQ Top1 Size Lev Growth i.year, fe vce(cluster stkcd)
estimates store baseline

display "--------------------------------------------------------------"
display " 样本量 N   = " e(N)
display " 公司数     = " e(N_g)
display " 组内 R2    = " e(r2_w)
display " F 统计量   = " e(F)
display "--------------------------------------------------------------"

log close

* ============================================================
*  机制分析：跨境电商综试区政策 -> 渠道变量 -> TobinQ
* ------------------------------------------------------------
*  重要：基准 DID -> TobinQ 主效应不显著。
*  本分析只检验"政策是否与渠道变量相关"以及"渠道变量是否与
*  企业价值相关"，不把间接效应包装成已验证的因果机制。
*
*  三步回归（同一样本、公司FE + 年份FE、公司聚类SE）：
*    (0) TobinQ = c  + DID + controls
*    (1) M      = a  + DID + controls(M 不作为控制)
*    (2) TobinQ = c' + DID + b*M + controls(M 不作为控制)
*  间接效应 = a*b；报告 Sobel z 与公司层面聚类 Bootstrap z。
* ============================================================
clear all
set more off
set linesize 255
set seed 20261201
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_mechanism.log", text replace

do "E:\2026-11-13-15-20-18\生成政策变量.do"
xtset stkcd year

local Y TobinQ
local CAND Size Lev Growth Cashflow ATO FIXED Loss Dual ListAge Big4
local MLIST ATO Cashflow Growth AgC1_2 ROA Lev
local LABELS 经营效率 现金流 市场扩张 成本效率 盈利能力 融资结构
local REPS 200

* ---- Bootstrap 程序：公司层面整群重抽样 ----
capture program drop mech_boot
program define mech_boot, rclass
    quietly xtreg $MECH_M DID $MECH_CM i.year if $MECH_SAMPLE, fe i(newid)
    scalar aa = _b[DID]
    quietly xtreg $MECH_Y DID $MECH_M $MECH_CM i.year if $MECH_SAMPLE, fe i(newid)
    scalar bb = _b[$MECH_M]
    return scalar indirect = aa*bb
end

capture file close fh
file open fh using "E:\2026-11-13-15-20-18\did_mech_results.csv", write replace text
file write fh "mediator,channel,a_coef,a_se,a_t,a_p,b_coef,b_se,b_t,b_p,direct_coef,direct_se,direct_t,direct_p,total_coef,total_se,total_t,total_p,ind_sobel,sobel_se,sobel_z,sobel_p,ind_boot,boot_se,boot_z,boot_p,N,N_g,r2_a,r2_b,reps" _n

local i = 0
foreach M of local MLIST {
    local i = `i' + 1
    local lbl : word `i' of `LABELS'

    * 动态剔除中介变量自身，避免完全共线
    local CTRL_M
    foreach v of local CAND {
        if "`v'" != "`M'" local CTRL_M `CTRL_M' `v'
    }

    * 为三步回归固定同一样本（rowmiss 可接受带空格的 varlist）
    capture drop miss sample
    egen byte miss = rowmiss(`Y' DID `M' `CTRL_M')
    gen byte sample = (miss == 0)
    drop miss

    global MECH_Y "`Y'"
    global MECH_M "`M'"
    global MECH_CM "`CTRL_M'"
    global MECH_SAMPLE "sample"

    display "===== 渠道 `lbl' (`M') ====="

    * --- (1) 政策 -> 中介变量 ---
    capture quietly xtreg `M' DID `CTRL_M' i.year if sample, fe vce(cluster stkcd)
    if _rc {
        display "渠道 `lbl' 第一步回归失败 rc=" _rc
        capture drop sample
        continue
    }
    local dfa = e(df_r)
    scalar ac = _b[DID]
    scalar ase = _se[DID]
    scalar at = ac/ase
    scalar ap = 2*ttail(`dfa',abs(at))
    local r2a = e(r2_w)

    * --- (2) 中介变量 + DID -> TobinQ ---
    capture quietly xtreg `Y' DID `M' `CTRL_M' i.year if sample, fe vce(cluster stkcd)
    if _rc {
        display "渠道 `lbl' 第二步回归失败 rc=" _rc
        capture drop sample
        continue
    }
    local dfb = e(df_r)
    scalar bc = _b[`M']
    scalar bse = _se[`M']
    scalar bt = bc/bse
    scalar bp = 2*ttail(`dfb',abs(bt))
    scalar dc = _b[DID]
    scalar dse = _se[DID]
    scalar dt = dc/dse
    scalar dp = 2*ttail(`dfb',abs(dt))
    local N = e(N)
    local Ng = e(N_g)
    local r2b = e(r2_w)

    * --- (0) 同一样本总效应 ---
    capture quietly xtreg `Y' DID `CTRL_M' i.year if sample, fe vce(cluster stkcd)
    if _rc {
        display "渠道 `lbl' 总效应回归失败 rc=" _rc
        capture drop sample
        continue
    }
    local dft = e(df_r)
    scalar tc = _b[DID]
    scalar tse = _se[DID]
    scalar tt = tc/tse
    scalar tp = 2*ttail(`dft',abs(tt))

    * --- Sobel 检验（假定 a 与 b 独立） ---
    scalar ind = ac*bc
    scalar sse = sqrt(bc^2*ase^2 + ac^2*bse^2)
    scalar sz = ind/sse
    scalar sp = 2*normal(-abs(sz))

    * --- 公司层面聚类 Bootstrap 间接效应 ---
    capture drop newid
    tsset, clear
    capture noisily bootstrap indirect=r(indirect), reps(`REPS') cluster(stkcd) idcluster(newid) nodots: mech_boot
    local brc = _rc
    if !`brc' {
        matrix bm = e(b)
        matrix vm = e(V)
        scalar ib = bm[1,1]
        scalar ibse = sqrt(vm[1,1])
        scalar ibz = ib/ibse
        scalar ibp = 2*normal(-abs(ibz))
    }
    if `brc' {
        display "渠道 `lbl' Bootstrap 失败 rc=" `brc'
        scalar ib = .
        scalar ibse = .
        scalar ibz = .
        scalar ibp = .
    }
    capture drop newid
    xtset stkcd year

    file write fh "`M',`lbl'," (scalar(ac)) "," (scalar(ase)) "," (scalar(at)) "," (scalar(ap)) "," ///
        (scalar(bc)) "," (scalar(bse)) "," (scalar(bt)) "," (scalar(bp)) "," ///
        (scalar(dc)) "," (scalar(dse)) "," (scalar(dt)) "," (scalar(dp)) "," ///
        (scalar(tc)) "," (scalar(tse)) "," (scalar(tt)) "," (scalar(tp)) "," ///
        (scalar(ind)) "," (scalar(sse)) "," (scalar(sz)) "," (scalar(sp)) "," ///
        (scalar(ib)) "," (scalar(ibse)) "," (scalar(ibz)) "," (scalar(ibp)) "," ///
        (`N') "," (`Ng') "," (`r2a') "," (`r2b') "," (`REPS') _n

    display "渠道 `lbl' | a=" %8.5f scalar(ac) " (se=" %7.5f scalar(ase) ") b=" %8.5f scalar(bc) ///
        " (se=" %7.5f scalar(bse) ") ind=" %9.6f scalar(ind) " Sobel z=" %6.2f scalar(sz) ///
        " Boot z=" %6.2f scalar(ibz) " N=`N' N_g=`Ng'"
    capture drop sample
}

file close fh
display "===== 机制分析完成 ====="
log close

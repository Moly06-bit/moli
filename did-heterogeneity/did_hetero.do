* ============================================================
*  异质性分析：地区 / 产权性质 / 企业规模 / 管制行业
* ------------------------------------------------------------
*  重要：主效应(DID->TobinQ)在双向固定效应下不显著。
*  本分析仅用于识别组间差异，不能据此宣称整体政策有效。
*  设定与基准列(3)一致：公司FE + 年份FE，stkcd 聚类。
* ============================================================
clear all
set more off
set linesize 255
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_hetero.log", text replace

do "E:\2026-11-13-15-20-18\生成政策变量.do"

xtset stkcd year

local Y TobinQ
local CTRL Size Lev Growth Cashflow ATO FIXED Loss Dual ListAge Big4
local CTRLI c.Size c.Lev c.Growth c.Cashflow c.ATO c.FIXED c.Loss c.Dual c.ListAge c.Big4

* ---- 时间不变分组（关键：分组回归与交互项检验必须口径一致）----
* 第一版用"当年 Size 中位数"分组，随时间变化，导致分组回归与交互项
* 检验不可比。现统一改为时间不变分组：
*   规模 = 公司样本期平均 Size 是否 >= 公司中位数；
*   产权/管制/地区 = 公司基期(首次出现年份)特征。
* 为保持后续引用一致，这里回写原分组变量名（不 save，不改原始 dta）。
bysort stkcd: egen mean_size = mean(Size)
preserve
    bysort stkcd: keep if _n == 1
    quietly summarize mean_size, detail
    local medsize = r(p50)
restore

bysort stkcd (year): gen byte soe_base = SOE[1]
bysort stkcd (year): gen byte reg_base = 管制行业[1]
bysort stkcd (year): gen byte region_base = 企业区域[1]

gen byte big = (mean_size >= `medsize') if !missing(mean_size)
label variable big "规模分组(时间不变): 1=大规模 0=小规模"
replace SOE = soe_base
replace 管制行业 = reg_base
replace 企业区域 = region_base

* 分组时变程度核查（输出到日志）
foreach v in SOE 管制行业 企业区域 {
    bysort stkcd: egen vmin = min(`v')
    bysort stkcd: egen vmax = max(`v')
    quietly count if vmin != vmax & !missing(vmin)
    display "分组变量 `v' 仍存在时变的观测数 = " r(N)
    drop vmin vmax
}

* ---------- A. 分组回归 ----------
capture file close fh
file open fh using "E:\2026-11-13-15-20-18\did_hetero_groups.csv", write replace text
file write fh "dimension,group,glabel,coef,se,N,N_g,r2_w,t,p" _n

* --- 1) 地区: 企业区域 0=西部 1=中部 2=东部 ---
foreach g in 0 1 2 {
    local lbl "西部"
    if `g' == 1 local lbl "中部"
    if `g' == 2 local lbl "东部"
    capture quietly xtreg `Y' DID `CTRL' i.year if 企业区域 == `g', fe vce(cluster stkcd)
    if !_rc {
        capture scalar cb = _b[DID]
        if !_rc {
            scalar cs = _se[DID]
            scalar ct = cb/cs
            scalar cp = 2*ttail(e(df_r),abs(ct))
            local N = e(N)
            local Ng = e(N_g)
            local r2 = e(r2_w)
            file write fh "地区,`g',`lbl'," (scalar(cb)) "," (scalar(cs)) "," (`N') "," (`Ng') "," (`r2') "," (scalar(ct)) "," (scalar(cp)) _n
            display "地区-`lbl' | DID=" %8.4f scalar(cb) " se=" %7.4f scalar(cs) " N=`N' N_g=`Ng' r2_w=" %6.3f `r2'
        }
    }
    else display "地区-`lbl' 回归失败 rc=" _rc
}

* --- 2) 产权性质: SOE 0=非国有 1=国有 ---
foreach g in 0 1 {
    local lbl "非国有"
    if `g' == 1 local lbl "国有"
    capture quietly xtreg `Y' DID `CTRL' i.year if SOE == `g', fe vce(cluster stkcd)
    if !_rc {
        capture scalar cb = _b[DID]
        if !_rc {
            scalar cs = _se[DID]
            scalar ct = cb/cs
            scalar cp = 2*ttail(e(df_r),abs(ct))
            local N = e(N)
            local Ng = e(N_g)
            local r2 = e(r2_w)
            file write fh "产权性质,`g',`lbl'," (scalar(cb)) "," (scalar(cs)) "," (`N') "," (`Ng') "," (`r2') "," (scalar(ct)) "," (scalar(cp)) _n
            display "产权-`lbl' | DID=" %8.4f scalar(cb) " se=" %7.4f scalar(cs) " N=`N' N_g=`Ng' r2_w=" %6.3f `r2'
        }
    }
    else display "产权-`lbl' 回归失败 rc=" _rc
}

* --- 3) 企业规模: big 0=小规模 1=大规模 ---
foreach g in 0 1 {
    local lbl "小规模"
    if `g' == 1 local lbl "大规模"
    capture quietly xtreg `Y' DID `CTRL' i.year if big == `g', fe vce(cluster stkcd)
    if !_rc {
        capture scalar cb = _b[DID]
        if !_rc {
            scalar cs = _se[DID]
            scalar ct = cb/cs
            scalar cp = 2*ttail(e(df_r),abs(ct))
            local N = e(N)
            local Ng = e(N_g)
            local r2 = e(r2_w)
            file write fh "企业规模,`g',`lbl'," (scalar(cb)) "," (scalar(cs)) "," (`N') "," (`Ng') "," (`r2') "," (scalar(ct)) "," (scalar(cp)) _n
            display "规模-`lbl' | DID=" %8.4f scalar(cb) " se=" %7.4f scalar(cs) " N=`N' N_g=`Ng' r2_w=" %6.3f `r2'
        }
    }
    else display "规模-`lbl' 回归失败 rc=" _rc
}

* --- 4) 管制行业: 0=非管制 1=管制 ---
foreach g in 0 1 {
    local lbl "非管制"
    if `g' == 1 local lbl "管制"
    capture quietly xtreg `Y' DID `CTRL' i.year if 管制行业 == `g', fe vce(cluster stkcd)
    if !_rc {
        capture scalar cb = _b[DID]
        if !_rc {
            scalar cs = _se[DID]
            scalar ct = cb/cs
            scalar cp = 2*ttail(e(df_r),abs(ct))
            local N = e(N)
            local Ng = e(N_g)
            local r2 = e(r2_w)
            file write fh "管制行业,`g',`lbl'," (scalar(cb)) "," (scalar(cs)) "," (`N') "," (`Ng') "," (`r2') "," (scalar(ct)) "," (scalar(cp)) _n
            display "管制-`lbl' | DID=" %8.4f scalar(cb) " se=" %7.4f scalar(cs) " N=`N' N_g=`Ng' r2_w=" %6.3f `r2'
        }
    }
    else display "管制-`lbl' 回归失败 rc=" _rc
}

file close fh

* ---------- B. 完全交互模型检验组间差异 ----------
* i.group##(c.DID controls i.year) 让 DID、控制变量与年份效应均随组变化，
* 因而与逐组分别回归口径一致；分组主效应被公司 FE 吸收不影响交互项识别。
capture file close fi
file open fi using "E:\2026-11-13-15-20-18\did_hetero_interact.csv", write replace text
file write fi "dimension,term,coef,se,t,p" _n

* 产权性质（基准=非国有 SOE=0）
capture quietly xtreg `Y' i.SOE##(c.DID `CTRLI' i.year), fe vce(cluster stkcd)
if !_rc {
    capture scalar cb = _b[1.SOE#c.DID]
    if !_rc {
        scalar cs = _se[1.SOE#c.DID]
        scalar tt = cb/cs
        scalar pp = 2*ttail(e(df_r),abs(tt))
        file write fi "产权性质,国有 vs 非国有," (scalar(cb)) "," (scalar(cs)) "," (scalar(tt)) "," (scalar(pp)) _n
        display "交互-产权 | coef=" %8.4f scalar(cb) " t=" %6.2f scalar(tt) " p=" %6.4f scalar(pp)
    }
}

* 企业规模（基准=小规模 big=0）
capture quietly xtreg `Y' i.big##(c.DID `CTRLI' i.year), fe vce(cluster stkcd)
if !_rc {
    capture scalar cb = _b[1.big#c.DID]
    if !_rc {
        scalar cs = _se[1.big#c.DID]
        scalar tt = cb/cs
        scalar pp = 2*ttail(e(df_r),abs(tt))
        file write fi "企业规模,大规模 vs 小规模," (scalar(cb)) "," (scalar(cs)) "," (scalar(tt)) "," (scalar(pp)) _n
        display "交互-规模 | coef=" %8.4f scalar(cb) " t=" %6.2f scalar(tt) " p=" %6.4f scalar(pp)
    }
}

* 管制行业（完全交互；基准=非管制）
capture quietly xtreg `Y' i.管制行业##(c.DID `CTRLI' i.year), fe vce(cluster stkcd)
if !_rc {
    capture scalar cb = _b[1.管制行业#c.DID]
    if !_rc {
        scalar cs = _se[1.管制行业#c.DID]
        scalar tt = cb/cs
        scalar pp = 2*ttail(e(df_r),abs(tt))
        file write fi "管制行业,管制 vs 非管制," (scalar(cb)) "," (scalar(cs)) "," (scalar(tt)) "," (scalar(pp)) _n
        display "交互-管制 | coef=" %8.4f scalar(cb) " t=" %6.2f scalar(tt) " p=" %6.4f scalar(pp)
    }
}

* 地区（完全交互；基准=西部 企业区域=0；1=中部 2=东部）
capture quietly xtreg `Y' i.企业区域##(c.DID `CTRLI' i.year), fe vce(cluster stkcd)
if !_rc {
    foreach lev in 1 2 {
        local lbl "中部 vs 西部"
        if `lev' == 2 local lbl "东部 vs 西部"
        capture scalar cb = _b[`lev'.企业区域#c.DID]
        if !_rc {
            scalar cs = _se[`lev'.企业区域#c.DID]
            scalar tt = cb/cs
            scalar pp = 2*ttail(e(df_r),abs(tt))
            file write fi "地区,`lbl'," (scalar(cb)) "," (scalar(cs)) "," (scalar(tt)) "," (scalar(pp)) _n
            display "交互-地区`lbl' | coef=" %8.4f scalar(cb) " t=" %6.2f scalar(tt) " p=" %6.4f scalar(pp)
        }
    }
    * 东部 vs 中部（同一完全交互模型内的线性组合检验）
    capture quietly lincom 2.企业区域#c.DID - 1.企业区域#c.DID
    if !_rc {
        scalar cb = r(estimate)
        scalar cs = r(se)
        scalar tt = cb/cs
        scalar pp = r(p)
        file write fi "地区,东部 vs 中部," (scalar(cb)) "," (scalar(cs)) "," (scalar(tt)) "," (scalar(pp)) _n
        display "交互-地区东部 vs 中部 | coef=" %8.4f scalar(cb) " t=" %6.2f scalar(tt) " p=" %6.4f scalar(pp)
    }
}

file close fi
display "===== 异质性分析完成 ====="
log close

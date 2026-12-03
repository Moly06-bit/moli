clear all
set more off
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\policy_inspect.log", text replace

use "D:\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta", clear

display "========== 数据规模 =========="
display "N = " _N ", 变量数 = " c(k)

display "========== 变量清单(名称 | 类型 | 标签) =========="
foreach v of varlist _all {
    local lbl : variable label `v'
    local typ : type `v'
    display "`v' | `typ' | `lbl'"
}

display "========== 数值变量取值范围 =========="
foreach v of varlist _all {
    capture confirm numeric variable `v'
    if !_rc {
        quietly summarize `v'
        display "NUM `v' | min=" r(min) " max=" r(max) " | N=" r(N) " | nmiss=" (_N-r(N))
    }
}

display "========== 字符串变量取值示例(最多15个) =========="
foreach v of varlist _all {
    capture confirm string variable `v'
    if !_rc {
        quietly levelsof `v', local(lv)
        local cnt : word count `lv'
        display "STR `v' | 取值个数=`cnt'"
        local i = 0
        foreach x of local lv {
            local i = `i' + 1
            if `i' <= 15 display "      [`i'] `x'"
        }
    }
}

display "========== 前 3 行原始值 =========="
list in 1/3

log close

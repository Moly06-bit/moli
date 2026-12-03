clear all
set more off
use "D:\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta", clear

preserve
    contract 所属城市, freq(nobs)
    sort 所属城市
    export delimited using "C:\Users\34912\AppData\Local\Temp\city_list.csv", replace
restore

preserve
    contract 省份, freq(nobs)
    sort 省份
    export delimited using "C:\Users\34912\AppData\Local\Temp\prov_list.csv", replace
restore

display "CITY_COUNT_DONE"

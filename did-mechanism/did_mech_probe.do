* 机制分析前置检查：输出变量名、标签与描述统计
clear all
set more off
set linesize 255
capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\did_mech_probe.log", text replace

use "D:\实证常用控制变量_剔除金融剔除ST或PT已缩尾.dta", clear

display "===== 变量结构 (describe) ====="
describe, fullnames

display "===== 全变量描述统计 ====="
summarize _all, separator(0)

display "===== 常见机制候选变量描述统计 ====="
capture noisily summarize TobinQ ROA ROE Growth Cashflow ATO Lev Size FIXED Loss Dual ListAge Big4 SOE, separator(0)

display "===== 是否存在融资约束 / 创新 / 数字化变量 ====="
lookfor SA KZ 研发 创新 数字 专利 融资 约束 TFP 全要素 周转 存货 成本

log close

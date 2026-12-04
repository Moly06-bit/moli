* ============================================================
* 一键复现：绿色金融试验区政策与企业漂绿
* Stata/SE 18.0，批处理模式：
*   "C:\Program Files\Stata18\StataSE-64.exe" /e do run_all.do
* 每个子脚本自带 local W，故此处使用绝对路径调用。
* ============================================================
clear all
set more off
set linesize 255

dis "=== [1/4] 数据清洗、合并与变量构造 ==="
do "E:/2026-12-04-11-41-00/.workbuddy/stata_check/01_prep.do"

dis "=== [2/4] 描述统计、基准回归、结构分解、事件研究、稳健性 ==="
do "E:/2026-12-04-11-41-00/.workbuddy/stata_check/02_final.do"

dis "=== [3/4] 机制检验与异质性分析 ==="
do "E:/2026-12-04-11-41-00/.workbuddy/stata_check/03_mech_hetero.do"

dis "=== [4/4] 空间矩阵、空间 DID 与空间面板 SAR ==="
do "E:/2026-12-04-11-41-00/.workbuddy/stata_check/04_spatial.do"

dis "=== 生成报告 (Python 标准库，无需第三方包) ==="
* 在命令行另行执行：
* "C:/Users/34912/.workbuddy/binaries/python/versions/3.13.12/python.exe" ^
*   "E:/2026-12-04-11-41-00/.workbuddy/stata_check/build_report.py"

dis "ALL_DONE"

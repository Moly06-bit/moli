capture log close _all
log using "C:\Users\34912\AppData\Local\Temp\policy_test.log", text replace
do "E:\2026-11-13-15-20-18\生成政策变量.do"
display "===== 额外抽查：杭州市(2015生效) DID ====="
tabulate year DID if 所属城市 == "杭州市"
display "===== 额外抽查：深圳市(2016生效) DID ====="
tabulate year DID if 所属城市 == "深圳市"
display "===== 额外抽查：对照组(如开曼群岛) ====="
tabulate Treat if 所属城市 == "开曼群岛"
display "===== 第8批城市(2025生效): 三明市 应 Treat=1 且样本期内 DID=0 ====="
tabulate policy_year if 所属城市 == "三明市"
tabulate Treat if 所属城市 == "三明市"
tabulate DID if 所属城市 == "三明市"
display "===== 缺失城市检查 ====="
count if missing(policy_year) & Treat == 1
log close

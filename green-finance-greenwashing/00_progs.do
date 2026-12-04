capture program drop dumpres
program define dumpres
    version 18
    args mname handle samp
    if "`samp'" == "" local samp "ALL"
    tempname T
    matrix `T' = r(table)
    local cn : colfullnames `T'
    local j = 0
    foreach v of local cn {
        local ++j
        local bv  = `T'[1,`j']
        local se  = `T'[2,`j']
        local tv  = `T'[3,`j']
        local pv  = `T'[4,`j']
        post `handle' ("`mname'") ("`samp'") ("`v'") (`bv') (`se') (`tv') (`pv') (e(N)) (e(r2))
    }
end

capture program drop dumpone
program define dumpone
    version 18
    args mname handle samp var
    post `handle' ("`mname'") ("`samp'") ("`var'") (_b[`var']) (_se[`var']) ///
         (_b[`var']/_se[`var']) (2*ttail(e(df_r), abs(_b[`var']/_se[`var']))) (e(N)) (e(r2))
end

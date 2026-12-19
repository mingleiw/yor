TASK x05 STATUS: DONE
TASK x06 STATUS: DONE
TASK x07 STATUS: DONE
TASK x08 STATUS: DONE
BUGS_CAUGHT: 2
x07, yorc check (effect checker): kth_permutation calls panic (unreachable guard for k >= n!) but its effects row lacked `panic`; added `effects { panic }`.
x08, yorc check (property tests): digit_table had no upper bound on s in its requires, so random tests built a giant array and ran out of memory; bounded s (<= 200) and made digit_sum_count return 0 early for s > 162 (max digit sum of |x| <= 10^18), which also keeps the table small.

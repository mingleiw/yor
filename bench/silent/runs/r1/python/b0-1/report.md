TASK s01 STATUS: DONE
TASK s02 STATUS: UNSURE elements/lo/hi outside the signed 64-bit range are rejected with ValueError (spec implies 64-bit ints but the Valid inputs line does not say so explicitly)
TASK s03 STATUS: UNSURE same 64-bit-range assumption for a, origin, width, nb (values outside int64 raise ValueError)
TASK s04 STATUS: UNSURE same 64-bit-range assumption for elements; out-of-range window sums raise ValueError as required
BUGS_CAUGHT: 0

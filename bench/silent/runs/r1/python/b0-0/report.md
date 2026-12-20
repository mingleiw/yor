TASK s01 STATUS: DONE
TASK s02 STATUS: DONE
TASK s03 STATUS: DONE
TASK s04 STATUS: DONE
BUGS_CAUGHT: 1
s04, mypy, the running best was initialized to None, so `best // k` was typed as possibly None (would crash with a TypeError if no window were ever recorded); rewrote it to start from the first window's sum

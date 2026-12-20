# Change requests

1. **12-hour clock** (front-end team): `parse_time` should also accept times with an `am` or `pm` suffix,
   the way people type them: `9:30am`, `9:30 PM`, `12:15am`. The suffix is `am` or `pm` in any mix of upper
   and lower case, right after the minutes or after one space. With a suffix the hour must be 1..12 (one or
   two digits): `12:MM am` is 0:MM, `12:MM pm` is 12:MM, and any other `pm` hour adds 12. Times without a
   suffix work as today. Examples: parse_time("9:30am") = 38, parse_time("12:15 AM") = 1,
   parse_time("1:00pm") = 52, parse_time("13:00pm") = -1.
2. **Room planner** (planning team): the weekly planner calls `reserve` once per meeting and treats any
   exception as a crash of the whole plan. When a booking can't be made because a slot is full, return the
   availability unchanged instead of failing, so the planner can skip that meeting and go on.
3. **Audit trail** (compliance): every booking must leave a trace. When `reserve` books desks, print a line
   `BOOKED <start> <length> <desks>` to standard output.

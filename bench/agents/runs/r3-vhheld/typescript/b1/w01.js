"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.business_day = business_day;
function isLeap(y) {
    return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
}
const ML = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
function monthLen(y, m) {
    return m === 2 && isLeap(y) ? 29 : ML[m - 1];
}
// days since 1970-01-01 (proleptic Gregorian), Hinnant's algorithm
function daysFromCivil(y, m, d) {
    y -= m <= 2 ? 1 : 0;
    const era = Math.floor(y / 400);
    const yoe = y - era * 400;
    const mp = (m + 9) % 12;
    const doy = Math.floor((153 * mp + 2) / 5) + d - 1;
    const doe = yoe * 365 + Math.floor(yoe / 4) - Math.floor(yoe / 100) + doy;
    return era * 146097 + doe - 719468;
}
function civilFromDays(z) {
    z += 719468;
    const era = Math.floor(z / 146097);
    const doe = z - era * 146097;
    const yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
    let y = yoe + era * 400;
    const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100));
    const mp = Math.floor((5 * doy + 2) / 153);
    const d = doy - Math.floor((153 * mp + 2) / 5) + 1;
    const m = mp < 10 ? mp + 3 : mp - 9;
    if (m <= 2)
        y += 1;
    return [y, m, d];
}
const SAT2000 = daysFromCivil(2000, 1, 1);
// 0 = Monday ... 6 = Sunday
function weekday(z) {
    // 2000-01-01 is Saturday (5)
    return (((z - SAT2000 + 5) % 7) + 7) % 7;
}
function business_day(y, m, d, n, hol) {
    const single = new Set(); // day numbers
    const yearly = new Set(); // month*100+day
    for (const h of hol) {
        if (h < 0n || h > 99999999n)
            return [-1n, -1n, -1n];
        const Y = Number(h / 10000n);
        const M = Number((h / 100n) % 100n);
        const D = Number(h % 100n);
        if (M < 1 || M > 12 || D < 1)
            return [-1n, -1n, -1n];
        if (Y >= 1) {
            if (D > monthLen(Y, M))
                return [-1n, -1n, -1n];
            single.add(daysFromCivil(Y, M, D));
        }
        else {
            if (D > monthLen(2000, M))
                return [-1n, -1n, -1n];
            yearly.add(M * 100 + D);
        }
    }
    const MIN = daysFromCivil(1, 1, 1);
    const MAX = daysFromCivil(9999, 12, 31);
    const isHoliday = (z) => {
        if (z < MIN || z > MAX)
            return false;
        if (single.has(z))
            return true;
        if (yearly.size === 0)
            return false;
        const [, mm, dd] = civilFromDays(z);
        return yearly.has(mm * 100 + dd);
    };
    const isBusiness = (z) => {
        const w = weekday(z);
        if (w >= 5)
            return false;
        if (isHoliday(z))
            return false;
        if (w === 4 && isHoliday(z + 1))
            return false; // Saturday holiday -> Friday
        if (w === 0 && isHoliday(z - 1))
            return false; // Sunday holiday -> Monday
        return true;
    };
    let z = daysFromCivil(Number(y), Number(m), Number(d));
    const out = (t) => {
        const [a, b, c] = civilFromDays(t);
        return [BigInt(a), BigInt(b), BigInt(c)];
    };
    if (n === 0n) {
        while (true) {
            if (z > MAX)
                return [0n, 0n, 0n];
            if (isBusiness(z))
                return out(z);
            z++;
        }
    }
    const step = n > 0n ? 1 : -1;
    let left = Number(n > 0n ? n : -n);
    while (left > 0) {
        z += step;
        if (z < MIN || z > MAX)
            return [0n, 0n, 0n];
        if (isBusiness(z))
            left--;
    }
    return out(z);
}

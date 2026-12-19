"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.utf16_count = utf16_count;
function utf16_count(u) {
    let count = 0n;
    let i = 0;
    while (i < u.length) {
        const c = u[i];
        if (c >= 0xd800n && c <= 0xdbffn) {
            if (i + 1 < u.length && u[i + 1] >= 0xdc00n && u[i + 1] <= 0xdfffn) {
                count += 1n;
                i += 2;
            }
            else {
                return -1n;
            }
        }
        else if (c >= 0xdc00n && c <= 0xdfffn) {
            return -1n;
        }
        else {
            count += 1n;
            i += 1;
        }
    }
    return count;
}

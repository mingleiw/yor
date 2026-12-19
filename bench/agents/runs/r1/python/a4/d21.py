def three_sum_count(a: list[int], t: int) -> int:
    n = len(a)
    count = 0
    for i in range(n):
        ai = a[i]
        for j in range(i + 1, n):
            need = t - ai - a[j]
            for k in range(j + 1, n):
                if a[k] == need:
                    count += 1
    return count

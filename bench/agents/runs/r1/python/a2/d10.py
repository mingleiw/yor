def count_distinct_sorted(a: list[int]) -> int:
    count = 0
    for i, v in enumerate(a):
        if i == 0 or v != a[i - 1]:
            count += 1
    return count

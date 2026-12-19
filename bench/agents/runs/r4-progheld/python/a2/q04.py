from collections import deque


def _parse(procs):
    ps = []
    i = 0
    L = len(procs)
    while i < L:
        a = procs[i]
        if not (0 <= a <= 100) or i + 1 >= L:
            return None, len(ps)
        n = procs[i + 1]
        if not (1 <= n <= 9) or n % 2 == 0:
            return None, len(ps)
        bs = procs[i + 2:i + 2 + n]
        if len(bs) < n or any(not (1 <= b <= 20) for b in bs):
            return None, len(ps)
        ps.append((a, list(bs)))
        i += 2 + n
    return ps, len(ps)


def cpu_sched(procs: list[int]) -> list[int]:
    ps, k = _parse(procs)
    if ps is None:
        return [-1, k]
    N = len(ps)
    bursts = [b for _, b in ps]
    idx = [0] * N
    rem = [b[0] for b in bursts]
    level = [0] * N
    wait = [0] * N
    fin = [0] * N
    ready_at = [a for a, _ in ps]
    queues = [deque(), deque(), deque()]
    QUANT = (2, 4)
    running = None
    qu = 0
    disp = 0
    done = 0
    t = 0
    while done < N:
        # 1. arrivals / I/O completions
        for p in range(N):
            if ready_at[p] == t:
                ready_at[p] = None
                queues[level[p]].append(p)
        # 2. preemption
        if running is not None and any(queues[j] for j in range(level[running])):
            queues[level[running]].append(running)
            running = None
        # 3. dispatch
        if running is None:
            for j in range(3):
                if queues[j]:
                    running = queues[j].popleft()
                    qu = 0
                    disp += 1
                    break
        # 4. run + waiting
        if running is not None:
            rem[running] -= 1
            qu += 1
        for q in queues:
            for p in q:
                wait[p] += 1
        # 5. end of tick
        if running is not None:
            p = running
            if rem[p] == 0:
                running = None
                if idx[p] == len(bursts[p]) - 1:
                    fin[p] = t + 1
                    done += 1
                else:
                    ready_at[p] = t + 1 + bursts[p][idx[p] + 1]
                    idx[p] += 2
                    rem[p] = bursts[p][idx[p]]
            elif level[p] < 2 and qu == QUANT[level[p]]:
                running = None
                level[p] += 1
                queues[level[p]].append(p)
        t += 1
    out = [disp]
    for p in range(N):
        out += [fin[p], wait[p], level[p]]
    return out

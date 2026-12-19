from collections import deque

_QUANTUM = (2, 4)


def _parse(procs):
    descs = []
    i = 0
    L = len(procs)
    while i < L:
        arr = procs[i]
        if not (0 <= arr <= 100):
            return None, len(descs)
        if i + 1 >= L:
            return None, len(descs)
        n = procs[i + 1]
        if not (1 <= n <= 9) or n % 2 == 0:
            return None, len(descs)
        if i + 2 + n > L:
            return None, len(descs)
        bursts = procs[i + 2:i + 2 + n]
        if any(not (1 <= b <= 20) for b in bursts):
            return None, len(descs)
        descs.append((arr, list(bursts)))
        i += 2 + n
    return descs, len(descs)


def cpu_sched(procs: list[int]) -> list[int]:
    descs, k = _parse(procs)
    if descs is None:
        return [-1, k]
    P = len(descs)
    level = [0] * P
    bidx = [0] * P            # index of current CPU burst
    rem = [d[1][0] for d in descs]
    ready_at = [d[0] for d in descs]   # tick when becomes ready, or None
    wait = [0] * P
    finish = [0] * P
    done = [False] * P
    queues = [deque(), deque(), deque()]
    running = None
    quse = 0
    dispatches = 0
    finished = 0
    t = 0
    while finished < P:
        # 1. arrivals / I/O completions
        for p in range(P):
            if ready_at[p] is not None and ready_at[p] == t:
                ready_at[p] = None
                queues[level[p]].append(p)
        # 2. preemption
        if running is not None:
            lv = level[running]
            if any(queues[q] for q in range(lv)):
                queues[lv].append(running)
                running = None
        # 3. dispatch
        if running is None:
            for q in range(3):
                if queues[q]:
                    running = queues[q].popleft()
                    quse = 0
                    dispatches += 1
                    break
        # 4. run & wait
        if running is not None:
            rem[running] -= 1
            quse += 1
        for q in range(3):
            for p in queues[q]:
                wait[p] += 1
        # 5. end of tick
        if running is not None:
            p = running
            if rem[p] == 0:
                running = None
                bursts = descs[p][1]
                if bidx[p] == len(bursts) - 1:
                    done[p] = True
                    finish[p] = t + 1
                    finished += 1
                else:
                    io = bursts[bidx[p] + 1]
                    bidx[p] += 2
                    rem[p] = bursts[bidx[p]]
                    ready_at[p] = t + 1 + io
            elif level[p] < 2 and quse == _QUANTUM[level[p]]:
                running = None
                level[p] += 1
                queues[level[p]].append(p)
        t += 1
    out = [dispatches]
    for p in range(P):
        out.extend([finish[p], wait[p], level[p]])
    return out

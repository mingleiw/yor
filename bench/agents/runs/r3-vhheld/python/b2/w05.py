def hyphen_wrap(s: list[int], width: int) -> list[int]:
    text = "".join(chr(c) for c in s)
    out: list[int] = []
    for para in text.split("\n"):
        words = []
        for raw in para.split(" "):
            if raw == "":
                continue
            printed = []
            breaks = set()
            pending = False
            for ch in raw:
                if ch == "~":
                    pending = True
                else:
                    if pending and printed:
                        breaks.add(len(printed))
                    pending = False
                    printed.append(ch)
            if not printed:
                continue
            words.append(("".join(printed), breaks))
        if not words:
            out.append(0)
            continue
        line = 0  # current line length
        for pw, breaks in words:
            n = len(pw)
            o = 0  # start offset of r within pw
            while True:
                rl = n - o
                if line > 0 and line + 1 + rl <= width:
                    line += 1 + rl
                    break
                if line == 0 and rl <= width:
                    line = rl
                    break
                best = -1
                for b in breaks:
                    if o < b < n:
                        pl = b - o
                        if line > 0:
                            ok = line + 1 + pl + 1 <= width
                        else:
                            ok = pl + 1 <= width
                        if ok and b > best:
                            best = b
                if best != -1:
                    pl = best - o
                    if line > 0:
                        line += 1 + pl + 1
                    else:
                        line = pl + 1
                    out.append(10 * line + 1)
                    line = 0
                    o = best
                    continue
                if line > 0:
                    out.append(10 * line)
                    line = 0
                    continue
                out.append(10 * width + 2)
                o += width
        if line > 0:
            out.append(10 * line)
    return out

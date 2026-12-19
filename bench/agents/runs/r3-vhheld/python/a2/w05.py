def _parse_word(w):
    """Return (printed, set of break positions in printed)."""
    printed = []
    breaks = set()
    pending = False
    for ch in w:
        if ch == '~':
            pending = True
        else:
            if pending and printed:
                breaks.add(len(printed))
            pending = False
            printed.append(ch)
    # a '~' at the end gives no break point; one at start gives none (printed empty then)
    return ''.join(printed), breaks


def _wrap_paragraph(chars, width, out):
    text = ''.join(chars)
    words = []
    for w in text.split(' '):
        if w == '':
            continue
        p, b = _parse_word(w)
        if p:
            words.append((p, b))
    if not words:
        out.append(0)
        return
    line = 0  # current line length
    for printed, breaks in words:
        start = 0  # r = printed[start:]
        n = len(printed)
        while True:
            rlen = n - start
            if line > 0 and line + 1 + rlen <= width:
                line += 1 + rlen
                break
            if line == 0 and rlen <= width:
                line = rlen
                break
            # step 3: hyphen break
            best = None
            for bp in breaks:
                if start < bp < n:
                    plen = bp - start
                    if line > 0:
                        ok = line + 1 + plen + 1 <= width
                    else:
                        ok = plen + 1 <= width
                    if ok and (best is None or bp > best):
                        best = bp
            if best is not None:
                plen = best - start
                total = (line + 1 + plen + 1) if line > 0 else (plen + 1)
                out.append(10 * total + 1)
                line = 0
                start = best
                continue
            if line > 0:
                out.append(10 * line + 0)
                line = 0
                continue
            # step 5: forced split
            out.append(10 * width + 2)
            start += width
    if line > 0:
        out.append(10 * line)


def hyphen_wrap(s: list[int], width: int) -> list[int]:
    out = []
    para = []
    for c in s:
        if c == 10:
            _wrap_paragraph(para, width, out)
            para = []
        else:
            para.append(chr(c))
    _wrap_paragraph(para, width, out)
    return out

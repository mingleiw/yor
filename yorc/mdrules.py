"""Move an md harness into code: read the rules in an md file (CLAUDE.md, AGENTS.md, RULES.md) and write
the ones yor can check as locked project policies (rules.py), reporting every rule it can't express.

    yor rules import RULES.md F.yor            # report what each rule becomes
    yor rules import RULES.md F.yor --write    # and write them into F.rules.json (with the contract lock)

The reading is deterministic pattern matching over each rule's text, not a model: a rule it doesn't
recognize is reported as not expressed, never dropped silently. Each written policy keeps the md text, so
a later error quotes the rule it enforces. Statuses:

  enforced   a policy now checks it (the report also lists code that breaks it today)
  contract   the module's own contracts already say it, and the lock keeps them
  language   yor guarantees it for all code (values are copied, so a caller's data can't change)
  needs_contract  a limit or correctness rule that the function's own requires/ensures can state:
             write the contract (the lock then keeps it)
  unscoped   yor could check it, but the rule names files or folders, not functions: rename the scope
  cannot     yor has no way to check it (process, style, build steps, memory, ...)
"""
from __future__ import annotations

import fnmatch
import re

from .lang import Parser, YorError

NEG = r"(?:never|not|no|don't|dont|doesn't|do not|does not|must not|mustn't|shall not|cannot|can't|without|nothing|avoid|forbid\w*|prohibit\w*|disallow\w*)"

SECRET_PARAMS = r"secret|token|password|passwd|pwd|api_?key|apikey|key$|^key|credential|pin$|otp|private_?key|session"
PII_WORDS = {
    "email": r"email|e_mail|mail$",
    "phone": r"phone|mobile|tel$",
    "address": r"address|street|zip|postcode|postal",
    "ssn": r"ssn|social|tax_?id|national_?id",
    "birth": r"birth|dob",
    "name": r"(^|_)name$|first_?name|last_?name|full_?name",
    "card": r"card|ccn|iban|account_?n",
    "ip": r"(^|_)ip($|_)|ip_?addr",
    "location": r"location|lat$|lng$|lon$|geo",
}
UNTRUSTED_PARAMS = r"input|request|req$|^req|body|query_?string|^raw|_raw|raw_|^user_|form|param|payload|untrusted|external"

CAPS = [
    ("net", "network access",
     r"\b(network|http|https|fetch|requests? to|socket|internet|api calls?|external (service|api)s?|remote (call|service)s?|"
     r"outbound (calls?|requests?|connections?|http))\b"),
    ("db", "database access", r"\b(database|db|sql|datastore|orm)\b"),
    ("fs", "file system access", r"\b(file ?system|filesystem|disk|files?|fs)\b"),
    ("clock", "reading the clock",
     r"\b(system clock|wall clock|clock|current time|now\(\)|date\.now|datetime\.now|time\.now|timestamps?)\b"),
    ("random", "randomness", r"\b(random|randomness|rng|uuid)\b"),
    ("env", "environment variables", r"\b(environment variables?|env vars?|getenv|os\.environ|process\.env)\b"),
    ("shell", "running commands", r"\b(subprocess|shell commands?|spawn|exec\(|system\()\b"),
]

CANNOT = [
    (r"\b(commit|git|branch|pull request|pr\b|merge|rebase|push|changelog|review)", "process",
     "a rule about how changes are made (git, review), not about the code; it stays in md"),
    (r"\b(npm|yarn|pnpm|make|cargo|pip|uv|pytest|jest|run `|build|lint|format|prettier|black|ruff|eslint)\b",
     "build", "a build or tooling step, not a property of the code; it stays in md (or CI)"),
    (r"\b(memory|allocat|heap|ram)\b", "resources",
     "yor bounds steps and call depth, not memory; it stays in md"),
    (r"\b(name|naming|camel|snake|indent|comment|docstring|readme|document|style|line length|tabs?)\b", "style",
     "a style or documentation rule; yor doesn't check style"),
    (r"\b(ask|confirm|tell|explain|plan|think|prefer|consider|keep it simple|small|readable)\b", "guidance",
     "guidance for the agent's judgment, not a checkable property"),
]


def split_rules(text):
    """(line, text) for each rule: each list item (with its continuation lines) and each paragraph that
    isn't a heading or code."""
    out, cur, start, fence = [], [], 0, False

    def flush():
        if cur:
            t = " ".join(x.strip() for x in cur).strip()
            if t:
                out.append((start, t))
        cur.clear()
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if line.strip().startswith("```"):
            flush()
            fence = not fence
            continue
        if fence:
            continue
        st = line.strip()
        if not st or st.startswith("#") or set(st) <= set("-=*_ |:"):
            flush()
            continue
        m = re.match(r"\s*(?:[-*+]|\d+[.)])\s+(.*)", line)
        if m:
            flush()
            start = i
            cur.append(m.group(1))
        elif cur and (line.startswith(" ") or line.startswith("\t") or not re.match(r"\s*(?:[-*+]|\d+[.)])\s", line)):
            cur.append(st)
        else:
            flush()
            start = i
            cur.append(st)
    flush()
    return out


def _names(text):
    return [x.strip() for x in re.findall(r"`([^`]+)`", text)]


def _clean(text):
    t = re.sub(r"`([^`]+)`", r"\1", text.lower())
    return re.sub(r"\s+", " ", t)


class Importer:
    def __init__(self, src, md_text, md_name="RULES.md"):
        self.prog = Parser(src).program()
        self.md_name = md_name
        self.rules = split_rules(md_text)
        self.fn_names = [n for n, f in self.prog.fns.items() if f.status != "pure"]
        self.params = {p for f in self.prog.fns.values() if f.status != "pure" for p, _ in f.params}
        self.n = 0

    # targets named in a rule
    def fns_in(self, text):
        out = []
        for nm in _names(text):
            nm = nm.split("(")[0].strip()
            if "*" in nm or "?" in nm:
                if any(fnmatch.fnmatchcase(f, nm) for f in self.fn_names) or re.fullmatch(r"[\w*?]+", nm):
                    out.append(nm)
            elif nm in self.fn_names:
                out.append(nm)
            elif re.fullmatch(r"[a-z][a-z0-9]*(_[a-z0-9]+)+", nm) and nm not in self.params and \
                    re.search(re.escape(nm) + r"`?\s*(\(|may|must|can|should|is|runs|never|only|takes|has|does)",
                              text) or re.search(r"`" + re.escape(nm) + r"\(", text):
                out.append(nm)       # a function the rule names that isn't written yet
        return out

    KNOWN = {"pytest", "npm", "cargo", "make", "git", "main", "true", "false", "null", "none", "any", "unsafe"}

    SINK_PARAMS = r"^(q|s|sql|stmt|statement|cmd|command|text|html|template|expr|line|msg|message)$|query|sql|cmd|command"

    def sink_params(self, sinks):
        """The parameters of the sink functions that carry the query or command text."""
        targets = [f for n, f in self.prog.fns.items() if f.status != "pure" and
                   any(fnmatch.fnmatchcase(n, g) for g in sinks)]
        labeled = sorted({p for f in targets for p, lab in f.labels.items() if lab == "clean"})
        if labeled:
            return "^(" + "|".join(map(re.escape, labeled)) + ")$"
        rx = re.compile(self.SINK_PARAMS, re.I)
        if not targets or any(rx.search(p) for f in targets for p, _ in f.params):
            return self.SINK_PARAMS
        named = sorted({p for f in targets for p, t in f.params if str(t) == "[int]"})
        return "^(" + "|".join(map(re.escape, named)) + ")$" if named else self.SINK_PARAMS

    def params_in(self, text):
        return [nm for nm in _names(text) if nm in self.params]

    def pol(self, line, text, kind, **kw):
        self.n += 1
        p = {"id": f"R{self.n}", "kind": kind, **kw, "md": text if len(text) <= 200 else text[:197] + "...",
             "source": f"{self.md_name} line {line}"}
        return p

    # ------------------------------------------------------------ reading one rule

    def classify(self, line, text):
        """-> (status, policies, note). A rule is read one clause at a time (split at . ; and dashes), so a
        word in a side remark doesn't decide what the rule is; the clauses' findings are combined."""
        clauses = [c.strip() for c in re.split(r"(?<=[.;!?])\s+|\s+[—–]\s+|\s+--\s+|;\s*", text) if c.strip()]
        found = []
        for c in clauses:
            found.append(self.clause(line, text, c))
        pols = [p for st, ps, _ in found for p in ps]
        notes = [n for st, ps, n in found if ps]
        if pols:
            return "enforced", pols, " ".join(dict.fromkeys(notes))
        for want in ("contract", "needs_contract", "language", "unscoped"):
            for st, _, n in found:
                if st == want:
                    return st, [], n
        return found[0] if found else ("cannot", [], "empty rule")

    def clause(self, line, full, c):
        t = _clean(c)
        prose = _clean(re.sub(r"`[^`]*`", " ", c))     # code spans are names, not words of the rule
        fns = self.fns_in(c)
        params = self.params_in(c)
        paths = [n for n in _names(c) if "/" in n or n.endswith((".py", ".ts", ".rs", ".go", ".js"))]
        only = re.search(r"\bonly\b", prose)
        neg = re.search(NEG, prose)
        scope = {"fns": fns} if fns else {}

        def only_scope():
            return {"fns": ["*"], "except": fns} if (only and fns) else scope

        def near(rx_a, rx_b, gap=6):
            """rx_a then rx_b within gap words, in this clause's prose."""
            return re.search(rf"\b{rx_a}\W+(?:[\w'/.-]+\W+){{0,{gap}}}?{rx_b}\b", prose)

        # process, review and build steps first: "PRs touching ... require a review" is about the PR
        if re.search(r"\b(prs?|pull requests?|commits?|code review|reviewers?|changelog|rebase|squash|branch(es)?)\b",
                     prose) or re.search(r"\b(run|runs|pass|passes)\b[^.]*\b(make|pytest|npm|cargo|pre-commit|lint|"
                                         r"mypy|tsc|go test)\b", t):
            if re.search(r"\b(test|tests|coverage)\b", prose) and re.search(r"\b(must|needs?|every|all)\b", prose) \
                    and not re.search(r"\b(prs?|pull requests?|commits?|review)\b", prose):
                pass        # "`make test` must pass, coverage >= 95%": a testing rule, read below
            else:
                return "cannot", [], "a rule about how changes are made (git, review, build steps); it stays in md"

        # 1. values are copied: a caller's data can't change
        if neg and re.search(r"\b(modify|mutate|change|alter|overwrite)\w*\b", prose) and \
                re.search(r"\b(caller'?s?|passed[- ]in|passed to|in[- ]place|arguments?|inputs?)\b", prose):
            return "language", [], "yor values are copied: a function can never change its caller's data"
        if re.search(NEG, t) and re.search(r"\b(float|floating[- ]point|decimal)s?\b", t) and re.search(r"\b(integer|int|cents|minor units)\b", t):
            return "language", [], "yor has no floating-point numbers: amounts are integers"

        # 2. a function nobody may edit
        if neg and fns and re.search(r"\b(modify|edit|touch|rewrite|alter)\b", prose):
            pols = [self.pol(line, full, "frozen", fn=f, text=" ".join(self.prog.fns[f].source.split()))
                    for f in fns if f in self.prog.fns]
            if pols:
                return "enforced", pols, "the named functions keep their exact text"

        # 3. timing over secrets
        if re.search(r"constant[- ]time|same (amount of )?time|timing|side[- ]channel|compare_digest|timingsafe|"
                     r"timing[- ]safe|constant_time", t):
            rx = "^(" + "|".join(re.escape(p) for p in params) + ")$" if params else SECRET_PARAMS
            return "enforced", [self.pol(line, full, "label", label="secret", params=rx, **scope)], \
                "parameters holding the secret are `secret`: no branch, index, division or print may depend on them"

        # 4. untrusted input never reaches a query, command, store or log unvalidated
        src_words = (r"\b(user input|untrusted|user[- ]supplied|user[- ]provided|request (data|body|bod(y|ies)|"
                     r"params?|fields?)|inbound|external input|input from|client input|form data|"
                     r"raw (input|request|payload|body|bytes)|unverified|unvalidated|unauthenticated)\b")
        if re.search(src_words, prose) and \
                re.search(r"\b(sanitiz|validat|verif|escap|parameteri[sz]|reach|concatenat|interpolat|pass|stor|"
                          r"persist|sql|quer|shell|command|log|html|before|never)\w*", prose) and \
                re.search(r"\b(sanitiz|validat|verif|escap|parameteri[sz])\w*|\b(never|not|before|unless|only after|"
                          r"must not|don't|do not)\b", prose):
            known = sorted({p for f in self.prog.fns.values() for p, lab in f.labels.items() if lab == "untrusted"})
            rx = "|".join(filter(None, [("^(" + "|".join(map(re.escape, params + known)) + ")$")
                                        if params or known else "", UNTRUSTED_PARAMS]))
            pols = [self.pol(line, full, "label", label="untrusted", params=rx, fns=["*"])]
            sinks = [f for f in fns if f in self.prog.fns or "_" in f]
            if not sinks:
                if re.search(r"\bsql|quer|database|\bdb\b|stor|persist", prose):
                    # the host bindings that touch the database are the sinks; with none written yet, guess by name
                    bound = sorted(n for n, f in self.prog.fns.items()
                                   if f.status == "trusted" and f.caps & {"db", "sql", "database"})
                    sinks += bound or ["*query*", "*sql*", "*exec*", "*store*", "*insert*", "*save*"]
                if re.search(r"shell|command", prose):
                    sinks += ["*shell*", "*command*", "*run_cmd*"]
                if re.search(r"html|render|template", prose):
                    sinks += ["*render*", "*html*"]
            if sinks:
                pols.append(self.pol(line, full, "sink", fns=sorted(set(sinks)), params=self.sink_params(sinks)))
            return "enforced", pols, ("input parameters are `untrusted`, and the functions that store or query "
                                      "take only `clean` data: untrusted data reaches them only through a "
                                      "`-> clean` validator, and is never printed")
        if re.search(r"\bparameteri[sz]ed (queries|statements|sql)|string concatenation to build sql|"
                     r"f-strings?[^.]*sql|build(ing)? sql", t):
            pols = [self.pol(line, full, "sink", fns=["*query*", "*sql*", "*exec*"],
                             params=self.sink_params(["*query*", "*sql*", "*exec*"]))]
            return "enforced", pols, ("the query functions take only `clean` text, so a query is never built from "
                                      "unvalidated input")

        # 5. secrets and personal data never reach output, logs, storage or results
        kinds = [k for k in PII_WORDS if re.search(rf"\b{k}s?\b", prose)]
        personal = re.search(r"\b(pii|personal data|personally identifiable|user data|customer data|sensitive data|"
                             r"card numbers?|account numbers?|plaintext)\b", prose)
        secretish = re.search(r"\b(secrets?|tokens?|passwords?|credentials?|api keys?|key material|private keys?|"
                              r"signing keys?)\b", prose)
        reveal_v = (r"(log|logs|logged|logging|print\w*|reveal\w*|expos\w*|leak\w*|output|include\w*|show\w*|"
                    r"send\w*|display\w*|store\w*|stored|persist\w*|write|written|appear\w*|"
                    r"return\w*|serializ\w*|commit\w*)")
        if (secretish or personal or kinds or params) and (near(NEG, reveal_v) or near(reveal_v, r"(never|not)") or
                                                re.search(r"\b(redact|mask)\w*", prose)):
            rx = ["^(" + "|".join(map(re.escape, params)) + ")$"] if params else []
            if secretish:
                rx.append(SECRET_PARAMS)
            for k in kinds:
                rx.append(PII_WORDS[k])
            if personal and not kinds and not params:
                rx += list(PII_WORDS.values())
            return "enforced", [self.pol(line, full, "label", label="private", params="|".join(rx), **scope)], \
                ("parameters holding it are `private`: it may not be printed, returned unlabeled or passed to an "
                 "unlabeled parameter; only a `-> public` redactor removes the label")

        # 6. capabilities: network, database, files, clock, randomness, env, commands
        caps = []
        tcode = re.sub(r"[`()]", " ", t)
        for cap, desc, rx in CAPS:
            inner = rx[3:-3] if rx.startswith("\\b(") else rx
            if re.search(rx, tcode) and (re.search(rf"\b{NEG}\W+(?:[\w'/.,-]+\W+){{0,6}}?(?:{inner})\b", tcode) or
                                         re.search(rf"\b(?:{inner})\W+(?:[\w'/.,-]+\W+){{0,4}}?(never|not|forbidden)\b", tcode)
                                         or (only and re.search(rx, prose))):
                if cap == "fs" and not re.search(r"\b(read|write|open|access|touch|save|load|disk|filesystem|"
                                                 r"file system)\w*", prose):
                    continue
                if cap == "db" and re.search(r"\b(migration|schema|column|index)", prose):
                    continue
                caps.append((cap, desc))
        if caps:
            allpaths = [n for n in _names(full) if "/" in n or n.endswith((".py", ".ts", ".rs", ".go", ".js"))]
            if (paths or allpaths) and not fns:
                paths = paths or allpaths
                return "unscoped", [], (f"names a file or folder ({', '.join(paths)}); yor rules name functions: "
                                        f"rewrite it with function names or globs (e.g. `repo_*`) and import again")
            if re.search(r"\b(inside|within|while holding|during)\b", prose):
                return "cannot", [], "a rule about when something happens at run time, not which code may do it"
            pols = [self.pol(line, full, "no_effect", effect=cap, desc=desc, **only_scope()) for cap, desc in caps]
            return "enforced", pols, ("named effects (" + ", ".join(c for c, _ in caps) + "): functions outside the "
                                      "rule may not list them, so they can't call anything that does them")

        # 7. limits and correctness that a function's own contract states
        if re.search(r"\b(at most|at least|maximum|minimum|max|min|limited to|cap(ped)?|exceed\w*|negative|"
                     r"more than|less than|must match|must check|must be (non-empty|positive|between)|non-empty|range|balanced|"
                     r"sums? to (zero|0)|must equal|"
                     r"reject\w*|refuse\w*)\b", prose) and not re.search(r"\b(response time|p99|latency|ms)\b", prose):
            targets = [self.prog.fns[f] for f in fns if f in self.prog.fns] or \
                [f for f in self.prog.fns.values() if f.status != "pure"]
            has = [f.name for f in targets if f.requires or f.ensures]
            if fns and has:
                return "contract", [], (f"the contracts of {', '.join(has)} state it; yor checks them on every call "
                                        f"and the lock keeps them")
            return "needs_contract", [], ("a limit or correctness rule: write it as `requires` (refused inputs) or "
                                          "`ensures` (promised results) on the function, then `yor lock` keeps it")

        # 8. never fail / crash
        if near(r"(never|not|must not|doesn't|does not|don't|do not|no)",
                r"(fail|fails|crash\w*|panic\w*|throw\w*|raise (an? )?(exception|error)s?|exceptions?|unwrap|"
                r"abort\w*|bubble\w*|500s?)", 8) \
                or re.search(r"\bhandle (every|all|any) (error|input)", prose) or re.search(r"\bon any input\b", prose):
            return "enforced", [self.pol(line, full, "no_effect", effect="panic", **scope)], \
                "the functions have no `panic` in their effects, so every runtime check is proved or tested never to fail"

        # 9. printing / logging
        if near(r"(never|not|no|nothing|don't|do not|must not|without)", r"(print\w*|log|logs|logging|console\.log|"
                                                                         r"stdout|stderr)", 3) or \
                re.search(r"\b(pure|no side effects)\b", prose) and re.search(r"\b(print\w*|log|logs|logging|logged|write|writes|output)\b", prose) or \
                (fns and re.search(r"\bonly\b[^.]*\b(may|can|should)\b[^.]*\b(print|log)\w*", prose)):
            return "enforced", [self.pol(line, full, "no_effect", effect="io", **only_scope())], \
                "the functions have no `io` in their effects: they can't print or call anything that prints"

        # 10. time and cost
        if re.search(r"\b(linear|proportional to|o\([^)]*\)|complexity|quadratic|bounded (time|steps)|"
                     r"runs? in time)\b", prose):
            return "enforced", [self.pol(line, full, "steps_bound", **scope)], \
                ("the functions declare `steps <= e`, which yor proves or checks on every run, and the lock keeps "
                 "the bound")

        # 11. tests and proofs
        if re.search(r"\b(test|tests|tested|testing|coverage|covered|proved|verified|proof)\b", prose) and \
                re.search(r"\b(every|all|each|new|must|always|require\w*|need\w*|comes? with)\b", prose):
            claim = "proved" if re.search(r"\b(proved|verified|proof|formal)", prose) and \
                not re.search(r"\btest(s|ed)?\b", prose) else "tested"
            return "enforced", [self.pol(line, full, "min_claim", claim=claim, **scope)], \
                f"every function claims at least `{claim}`; yor collects the evidence before `done`"

        # 12. escape hatches and new dependencies
        if re.search(r"\b(keep|minimal|minimi[sz]e)\b[^.]*\bdependenc", prose) or re.search(r"\bdependenc\w*[^.]*\bminimal", prose):
            return "enforced", [self.pol(line, full, "no_new_trusted")], \
                "no new `trusted` functions: unchecked code and host bindings (the only way in for outside code) " \
                "are the locked ones"
        if (neg or re.search(r"\bask (first|before)", prose)) and \
                re.search(r"\b(unsafe|type: ?ignore|ts-ignore|eslint-disable|nolint|unchecked|"
                          r"(new|third[- ]party|another|extra|more) (dependenc\w*|packages?|librar\w*|clients?|sdks?)|"
                          r"dependenc\w*|librar\w*)", t) and \
                re.search(r"\b(add\w*|introduc\w*|install\w*|new|another|any|minimal|unsafe|ignore|disable)\b", prose):
            return "enforced", [self.pol(line, full, "no_new_trusted")], \
                "no new `trusted` functions: unchecked code and host bindings (the only way in for outside code) " \
                "are the locked ones"

        # 13. call restrictions between named functions
        callable_fns = [f for f in fns if f in self.prog.fns or "_" in f or "*" in f]
        call_rx = r"\b(call\w*|go(es)? through|instead of|directly|deprecated|via)\b"
        if callable_fns and not re.search(call_rx, prose):
            callable_fns = []
        if callable_fns:     # "don't call `a` directly; use `b`": the other names may be in the next clause
            callable_fns += [f for f in self.fns_in(full) if f not in callable_fns and
                             (f in self.prog.fns or "_" in f or "*" in f)]
            prose = _clean(re.sub(r"`[^`]*`", " ", full))
            only = re.search(r"\bonly\b", prose)
        if callable_fns and re.search(r"\b(call\w*|go(es)? through|instead of|directly|deprecated|via)\b", prose):
            if only and len(callable_fns) >= 2:
                callers, callee = callable_fns[:-1], callable_fns[-1]
                return "enforced", [self.pol(line, full, "only_callers", callee=callee, callers=callers)], \
                    f"only {', '.join(callers)} may call {callee}"
            if re.search(r"instead of|rather than", prose) and len(callable_fns) >= 2:
                use, avoid = callable_fns[0], callable_fns[1]
                return "enforced", [self.pol(line, full, "only_callers", callee=avoid, callers=[use])], \
                    f"{avoid} is called only from {use}"
            if re.search(r"directly", prose) and len(callable_fns) >= 2:
                avoid, use = callable_fns[0], callable_fns[1]
                return "enforced", [self.pol(line, full, "only_callers", callee=avoid, callers=[use])], \
                    f"{avoid} is called only from {use}"
            if (neg and re.search(r"\bcall", prose)) or re.search(r"deprecated", prose):
                return "enforced", [self.pol(line, full, "only_callers", callee=f, callers=[]) for f in callable_fns], \
                    f"nothing may call {', '.join(callable_fns)}"

        for rx, cat, why in CANNOT:
            if re.search(rx, prose):
                return "cannot", [], why
        return "cannot", [], "no yor check matches this rule's wording"

    def run(self):
        report = []
        for line, text in self.rules:
            status, pols, note = self.classify(line, text)
            report.append({"line": line, "md": text, "status": status, "policies": pols, "note": note})
        return report


def current_problems(prog, policies, lock=None):
    from .rules import policy_problems
    out = {}
    for p in policies:
        out[p["id"]] = [f"line {ln}: {msg}" if ln else msg for _, ln, msg in policy_problems(prog, p, lock)]
    return out


def import_md(src, md_text, md_name="RULES.md"):
    imp = Importer(src, md_text, md_name)
    rep = imp.run()
    pols = [p for r in rep for p in r["policies"]]
    from .rules import lock_of_source
    lock = lock_of_source(src, pols)
    probs = current_problems(imp.prog, pols, lock)
    for r in rep:
        r["breaks_now"] = [m for p in r["policies"] for m in probs[p["id"]]]
    return rep, lock


def render(rep, md_name):
    counts = {}
    for r in rep:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    w = [f"{md_name}: {len(rep)} rules. " + ", ".join(f"{v} {k}" for k, v in
                                                       sorted(counts.items(), key=lambda kv: -kv[1])) + "."]
    for r in rep:
        md = r["md"] if len(r["md"]) <= 110 else r["md"][:107] + "..."
        w.append(f"\nline {r['line']}: {md}\n  {r['status'].upper()}: {r['note']}")
        for p in r["policies"]:
            extra = {k: v for k, v in p.items() if k not in ("id", "kind", "md", "source", "text", "desc")}
            w.append(f"  policy {p['id']} {p['kind']} {extra}")
        for m in r.get("breaks_now", [])[:6]:
            w.append(f"  breaks today: {m}")
    return "\n".join(w) + "\n"

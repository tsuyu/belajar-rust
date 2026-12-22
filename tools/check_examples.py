"""Check the book's Rust code blocks: compile them and, on request, run them.

Always:
  * ```rust blocks that contain `fn main` must compile (cargo check, edition 2024,
    crate versions from tools/harness-Cargo.toml). `no_run` and `should_panic` blocks too.
  * ```rust,compile_fail blocks must FAIL to compile, with the error code in the tag if any.
  * ```rust,ignore blocks are skipped.
  * Blocks without `fn main` are wrapped in `fn main() { ... }` the way mdBook/rustdoc
    do, but only for chapters passed with --fragments.

--run [a.md ...]    Build and run the same blocks (no file names = every chapter).
  * Must exit 0 before --timeout; ```rust,should_panic must panic (exit code 101).
    A lab starter may also stop at one of its own todo!().
  * Not run, but listed: `no_run` blocks, and blocks that match SKIP_RUN below.
  * This checks exit codes, panics and hangs. It does NOT compare the output with what the
    chapter says: a wrong result in a comment is caught only if the block asserts it.

--tests [a.md ...]  Build every block that has a #[test] and run its tests.
  * All must pass, and at least one must run. A #[test] inside `fn main` never runs.
  * A block that matches SKIP_RUN is built but not run.

A block that is meant to end differently (a lab starter with failing tests, a program that
shows process::exit or a deadlock) is listed in tools/example_expect.py. Read the chapter
before adding an entry: an entry for a real mistake hides it.

Each block runs in its own empty folder under <scratch-dir>/run, with TEMP pointing there,
closed stdin, a proxy that refuses outside HTTP, and none of your environment variables
except the few in KEEP_ENV. So DATABASE_URL and the like never reach an example.

Usage:
  python tools/check_examples.py --work <scratch-dir> [--fragments a.md b.md ...]
                                 [--run [a.md ...]] [--tests [a.md ...]] [--timeout 10]

<scratch-dir> is created if needed and must be OUTSIDE the book (src = "." publishes
every non-.md file). Requires cargo. First run downloads and builds all crates. --run on the
whole book links over 1000 programs: slow the first time, and it needs several GB.
"""
import argparse, collections, concurrent.futures, glob, json, os, re, shutil, subprocess, sys

sys.dont_write_bytecode = True  # no tools/__pycache__: mdBook would publish it
import example_expect

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.dirname(HERE)
SKIP_TAGS = ("ignore", "text")
TEST_ATTR = re.compile(r"^\s*#\[(\w+::)?test\b", re.M)
KEEP_ENV = ("PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "LANG")

# Never run these, whatever the chapter: they need a service, reach the internet or never end.
SKIP_RUN = [
    (r"redis://127\.0\.0\.1:6379", "needs Redis"),
    (r'env::var\("DATABASE_URL"\)\s*\.expect', "needs MySQL"),
    (r"https?://jsonplaceholder\.", "uses the internet"),
    (r'bind\("0\.0\.0\.0', "server open to the network, never ends"),
    (r'(?s)bind\("127\.0\.0\.1:3000"\).*axum::serve\(', "server, never ends"),
]


def hidden_lines(body):
    """The code that mdBook's Run button sends: '# code' -> 'code', '#' -> '', '##x' -> '#x'.

    The page hides the first two, so a shown line that starts with '# ' must be written '## '.
    """
    out = []
    for l in body.split("\n"):
        m = re.match(r"(\s*)#(#| |$)(.*)", l)
        out.append(l if not m else m[1] + ("#" if m[2] == "#" else "") + m[3])
    return "\n".join(out)


def wrap(code):
    """Emulate rustdoc: items and statements inside one fn main."""
    return "#![allow(unused)]\nfn main() {\n" + code + "\n}\n"


def rust_blocks():
    """Every ```rust block that is not skipped: (file name, key stem, line, tag, code, has fn main)."""
    for path in sorted(glob.glob(os.path.join(BOOK, "*.md"))):
        name = os.path.basename(path)
        stem = re.sub(r"[^a-z0-9_]", "_", os.path.splitext(name)[0].lower())
        text = open(path, encoding="utf-8").read()
        for m in re.finditer(r"^```rust([^\n]*)\n(.*?)^```", text, re.M | re.S):
            tag = m.group(1)
            if any(t in tag for t in SKIP_TAGS): continue
            code = hidden_lines(m.group(2))
            line = text[: m.start()].count("\n") + 1
            yield name, stem, line, tag, code, re.search(r"fn main\s*\(", code) is not None


def extract(fragments):
    ok, fail = {}, {}
    n = collections.Counter()
    for name, stem, line, tag, code, has_main in rust_blocks():
        if not has_main and name not in fragments: continue
        if not has_main: code = wrap(code)
        n[name] += 1
        want = re.findall(r"E\d{4}", tag)  # ```rust,compile_fail,E0382 (rustdoc syntax)
        if "compile_fail" in tag: fail[f"{stem}__{n[name]:03d}"] = (f"{name}:{line}", code, want)
        else: ok[f"{stem}__{n[name]:03d}"] = (f"{name}:{line}", code, tag)
    return ok, fail


def extract_tests():
    """Blocks with tests, as they are: wrapping them in fn main would hide the tests."""
    out, n = {}, collections.Counter()
    for name, stem, line, tag, code, _ in rust_blocks():
        if "compile_fail" in tag or not TEST_ATTR.search(code): continue
        n[name] += 1
        out[f"{stem}__t{n[name]:03d}"] = (f"{name}:{line}", code, tag)
    return out


def put(path, text):
    """Write only what changed, so cargo reuses the other results."""
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            if f.read() == text: return
    with open(path, "w", encoding="utf-8", newline="") as f: f.write(text)


def make_crate(root, name, blocks, folder="examples"):
    crate = os.path.join(root, name)
    for d in ("src", folder): os.makedirs(os.path.join(crate, d), exist_ok=True)
    put(os.path.join(crate, "src", "lib.rs"), "")
    with open(os.path.join(HERE, "harness-Cargo.toml"), encoding="utf-8") as f: toml = f.read()
    put(os.path.join(crate, "Cargo.toml"), toml.replace('name = "harness"', f'name = "{name}"'))
    for old in glob.glob(os.path.join(crate, folder, "*.rs")):
        if os.path.basename(old)[:-3] not in blocks: os.remove(old)
    for key, (_, code, _t) in blocks.items(): put(os.path.join(crate, folder, key + ".rs"), code)


def cargo(root, name, args, kind="example", **extra_env):
    """Run cargo; return ({block: [error, ...]}, {block: program})."""
    env = dict(os.environ, CARGO_TARGET_DIR=os.path.join(root, "target"), **extra_env)
    p = subprocess.run(["cargo", *args, "--keep-going", "--message-format=json"],
                       cwd=os.path.join(root, name), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    errs, programs = collections.defaultdict(list), {}
    for line in p.stdout.splitlines():
        try: msg = json.loads(line)
        except ValueError: continue
        if kind not in msg.get("target", {}).get("kind", ()): continue
        if msg["reason"] == "compiler-artifact" and msg.get("executable"):
            programs[msg["target"]["name"]] = msg["executable"]
        if msg["reason"] != "compiler-message": continue
        d = msg["message"]
        if d["level"] != "error" or d["message"].startswith(("aborting", "could not compile")): continue
        code = (d.get("code") or {}).get("code") or ""
        errs[msg["target"]["name"]].append(f"{code} {d['message'][:140]}".strip())
    if p.returncode != 0 and not errs:
        sys.stderr.write(p.stderr[-3000:])
        raise SystemExit(f"cargo failed in {name} without per-block errors (dependency problem?)")
    return errs, programs


def check(root, name):
    return cargo(root, name, ["check", "--examples"])[0]


def build(root, name, keys, total, flag, all_flag, kind):
    """Build only `keys`, unless that is (nearly) everything. No debug info: far smaller programs."""
    pick = [x for k in keys for x in (flag, k)] if len(keys) < min(total, 400) else [all_flag]
    return cargo(root, name, ["build", *pick], kind, CARGO_PROFILE_DEV_DEBUG="0", CARGO_INCREMENTAL="0")


def execute(root, program, key, timeout):
    """Run one program in a fresh folder; return (exit code or "timeout", output)."""
    cwd = os.path.join(root, "run", key)
    shutil.rmtree(cwd, ignore_errors=True)
    os.makedirs(cwd, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k.upper() in KEEP_ENV}
    env.update(TEMP=cwd, TMP=cwd, TMPDIR=cwd, NO_PROXY="localhost,127.0.0.1")
    env.update(dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"), "http://127.0.0.1:9"))
    try:
        p = subprocess.run([program], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        code, out = p.returncode, p.stdout
    except subprocess.TimeoutExpired as e:
        code, out = "timeout", e.stdout or b""
    out = out.decode("utf-8", "replace")
    if "has overflowed its stack" in out: code = "stack overflow"  # the number depends on the system
    return code, out


def execute_all(root, programs, timeout):
    with concurrent.futures.ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        results = dict(zip(programs, pool.map(lambda k: execute(root, programs[k], k, timeout), programs)))
    for key in programs:  # a busy computer can cause a timeout: try again alone
        if results[key][0] == "timeout": results[key] = execute(root, programs[key], key, timeout)
    return results


def expectations(entries, blocks, files):
    """Match example_expect entries to blocks: ({block: expected}, [problem, ...])."""
    want, problems = {}, []
    for name, snippet, expected in entries:
        if files and name not in files: continue
        hits = [k for k, (where, code, _) in blocks.items() if where.split(":")[0] == name and snippet in code]
        if len(hits) != 1:
            problems.append(f"example_expect.py: {name} {snippet!r} matches {len(hits)} blocks, must be 1")
        elif hits[0] in want:
            problems.append(f"example_expect.py: two entries for {blocks[hits[0]][0]}")
        else: want[hits[0]] = expected
    return want, problems


def chosen(blocks, files):
    return {k: b for k, b in blocks.items() if not files or b[0].split(":")[0] in files}


def not_run(blocks):
    """Blocks that must not be run, printed with the reason: {block: reason}."""
    skipped, places = {}, collections.defaultdict(list)
    for k, (where, code, tag) in blocks.items():
        why = "no_run" if "no_run" in tag else next((w for p, w in SKIP_RUN if re.search(p, code)), None)
        if why:
            skipped[k] = why
            places[why].append(where)
    for why in sorted(places): print(f"not run ({why}): {', '.join(places[why])}")
    return skipped


def tail(out, n=5):
    return "".join(f"\n     {l[:160]}" for l in [l for l in out.splitlines() if l.strip()][-n:])


def run_examples(root, ok, broken, files, timeout):
    """--run. `broken` are blocks that already failed the compile check."""
    blocks = chosen(ok, files)
    want, problems = expectations(example_expect.RUN, blocks, files)
    skipped = not_run({k: b for k, b in blocks.items() if want.get(k) != "skip"})
    for k in [k for k in want if want[k] == "skip"]:
        skipped[k] = want.pop(k)
        print(f"not run (example_expect.py): {blocks[k][0]}")
    problems += [f"example_expect.py has an entry for a block that is not run: {blocks[k][0]}" for k in want if k in skipped]
    todo = [k for k in blocks if k not in broken and k not in skipped]
    errs, programs = build(root, "harness", todo, len(ok), "--example", "--examples", "example") if todo else ({}, {})
    results = execute_all(root, {k: programs[k] for k in todo if k in programs}, timeout)
    for k in todo:
        where, source, tag = blocks[k]
        if k not in results:
            problems.append(f"does not build: {where}" + "".join(f"\n     {e}" for e in errs.get(k, [])[:4]))
            continue
        code, out = results[k]
        if k not in want and code == 101 and "todo!(" in source and "not yet implemented" in out: continue
        expected = want.get(k, 101 if "should_panic" in tag else 0)
        if code != expected: problems.append(f"RUN {where}: exit {code}, expected {expected}{tail(out)}")
    return problems, f"{len(results)} blocks run, {len(skipped)} not run"


def run_tests(root, files, timeout):
    """--tests."""
    every = extract_tests()
    blocks = chosen(every, files)
    skipped = not_run(blocks)
    make_crate(root, "harness_tests", every, "tests")
    want, problems = expectations(example_expect.TESTS, blocks, files)
    errs, programs = build(root, "harness_tests", list(blocks), len(every), "--test", "--tests", "test") if blocks else ({}, {})
    results = execute_all(root, {k: programs[k] for k in blocks if k in programs and k not in skipped}, timeout)
    passed = failed = 0
    for k, (where, _, _) in blocks.items():
        if k in skipped and k in programs: continue
        if k not in results:
            problems.append(f"tests do not build: {where}" + "".join(f"\n     {e}" for e in errs.get(k, [])[:4]))
            continue
        code, out = results[k]
        m = re.search(r"^test result: .*?(\d+) passed; (\d+) failed", out, re.M)
        got = (int(m[1]), int(m[2])) if m else f"exit {code}, no result"
        if m: passed += got[0]; failed += got[1]
        if k in want:
            if got != want[k]: problems.append(f"TESTS {where}: {got} (passed, failed), expected {want[k]}{tail(out)}")
        elif got == (0, 0): problems.append(f"TESTS {where}: no test ran")
        elif not m or got[1] or code != 0: problems.append(f"TESTS {where}: {got} (passed, failed), expected all to pass{tail(out, 12)}")
    return problems, f"{len(results)} test blocks run: {passed} tests passed, {failed} failed as expected or listed above, {len(skipped)} blocks not run"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--fragments", nargs="*", default=[])
    ap.add_argument("--run", nargs="*", metavar="FILE")
    ap.add_argument("--tests", nargs="*", metavar="FILE")
    ap.add_argument("--timeout", type=float, default=10, help="seconds for each program (default 10)")
    a = ap.parse_args()
    for f in [*a.fragments, *(a.run or []), *(a.tests or [])]:
        if not os.path.isfile(os.path.join(BOOK, f)): raise SystemExit(f"no such chapter: {f}")
    root = os.path.abspath(a.work)
    try:
        inside = os.path.commonpath([os.path.normcase(root), os.path.normcase(BOOK)]) == os.path.normcase(BOOK)
    except ValueError:  # different drives on Windows
        inside = False
    if inside:
        raise SystemExit("--work must be outside the book directory")
    ok, fail = extract(set(a.fragments))
    make_crate(root, "harness", ok)
    make_crate(root, "harness_fail", fail)
    bad = 0
    errs = check(root, "harness")
    for key in sorted(errs):
        bad += 1
        print(f"MUST COMPILE but fails: {ok[key][0]}")
        for e in errs[key][:4]: print("    ", e)
    ferrs = check(root, "harness_fail")
    for key in sorted(fail):
        where, _, want = fail[key]
        if key not in ferrs:
            bad += 1
            print(f"compile_fail block COMPILES (wrong tag or wrong example): {where}")
        elif want and not any(w in e for w in want for e in ferrs[key]):
            bad += 1
            print(f"compile_fail block fails with a different error than {want}: {where}")
            for e in ferrs[key][:3]: print("    ", e)
    summary = [f"{len(ok)} must-compile blocks, {len(fail)} compile_fail blocks"]
    if a.run is not None:
        problems, line = run_examples(root, ok, errs, set(a.run), a.timeout)
        for p in problems: print(p)
        bad += len(problems); summary.append(line)
    if a.tests is not None:
        problems, line = run_tests(root, set(a.tests), a.timeout)
        for p in problems: print(p)
        bad += len(problems); summary.append(line)
    print("\n" + "\n".join(summary) + f"\n{bad} problem(s)" if len(summary) > 1 else f"\n{summary[0]}, {bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

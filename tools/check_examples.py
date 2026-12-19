"""Compile-check the book's Rust code blocks.

  * ```rust blocks that contain `fn main` must compile (cargo check, edition 2024,
    crate versions from tools/harness-Cargo.toml).
  * ```rust,compile_fail blocks must FAIL to compile.
  * ```rust,ignore / ```text blocks are skipped.
  * Blocks without `fn main` are wrapped in `fn main() { ... }` the way mdBook/rustdoc
    do, but only for chapters passed with --fragments (book-wide fragment checking is
    not enabled yet).

Usage:
  python tools/check_examples.py --work <scratch-dir> [--fragments a.md b.md ...]

<scratch-dir> is created if needed and must be OUTSIDE the book (src = "." publishes
every non-.md file). Requires cargo. First run downloads and builds all crates.
"""
import argparse, collections, glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.dirname(HERE)
SKIP_TAGS = ("ignore", "no_run", "text")


def hidden_lines(body):
    """mdBook hidden lines: '# code' -> 'code', lone '#' -> ''."""
    out = []
    for l in body.split("\n"):
        if l == "#": out.append("")
        elif l.startswith("# ") and not l.startswith("# ["): out.append(l[2:])
        else: out.append(l)
    return "\n".join(out)


def wrap(code):
    """Emulate rustdoc: items and statements inside one fn main."""
    return "#![allow(unused)]\nfn main() {\n" + code + "\n}\n"


def extract(fragments):
    ok, fail = {}, {}
    for path in sorted(glob.glob(os.path.join(BOOK, "*.md"))):
        name = os.path.basename(path)
        stem = re.sub(r"[^a-z0-9_]", "_", os.path.splitext(name)[0].lower())
        text = open(path, encoding="utf-8").read()
        n = 0
        for m in re.finditer(r"^```rust([^\n]*)\n(.*?)^```", text, re.M | re.S):
            tag, body = m.group(1), m.group(2)
            if any(t in tag for t in SKIP_TAGS): continue
            code = hidden_lines(body)
            has_main = re.search(r"fn main\s*\(", code) is not None
            if not has_main and name not in fragments: continue
            if not has_main: code = wrap(code)
            n += 1
            line = text[: m.start()].count("\n") + 1
            key = f"{stem}__{n:03d}"
            want = re.findall(r"E\d{4}", tag)  # ```rust,compile_fail,E0382 (rustdoc syntax)
            (fail if "compile_fail" in tag else ok)[key] = (f"{name}:{line}", code, want)
    return ok, fail


def make_crate(root, name, blocks):
    ex = os.path.join(root, name, "examples")
    shutil.rmtree(os.path.join(root, name), ignore_errors=True)
    os.makedirs(ex)
    os.makedirs(os.path.join(root, name, "src"))
    open(os.path.join(root, name, "src", "lib.rs"), "w").close()
    toml = open(os.path.join(HERE, "harness-Cargo.toml"), encoding="utf-8").read()
    open(os.path.join(root, name, "Cargo.toml"), "w", encoding="utf-8").write(toml.replace('name = "harness"', f'name = "{name}"'))
    for key, (_, code, _w) in blocks.items():
        open(os.path.join(ex, key + ".rs"), "w", encoding="utf-8").write(code)


def check(root, name):
    env = dict(os.environ, CARGO_TARGET_DIR=os.path.join(root, "target"))
    p = subprocess.run(["cargo", "check", "--examples", "--keep-going", "--message-format=json"],
                       cwd=os.path.join(root, name), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    errs = collections.defaultdict(list)
    for line in p.stdout.splitlines():
        try: msg = json.loads(line)
        except ValueError: continue
        if msg.get("reason") != "compiler-message" or "example" not in msg["target"]["kind"]: continue
        d = msg["message"]
        if d["level"] != "error" or d["message"].startswith(("aborting", "could not compile")): continue
        code = (d.get("code") or {}).get("code") or ""
        errs[msg["target"]["name"]].append(f"{code} {d['message'][:140]}".strip())
    if p.returncode != 0 and not errs:
        sys.stderr.write(p.stderr[-3000:])
        raise SystemExit(f"cargo failed in {name} without per-example errors (dependency problem?)")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--fragments", nargs="*", default=[])
    a = ap.parse_args()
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
    print(f"\n{len(ok)} must-compile blocks, {len(fail)} compile_fail blocks, {bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

"""Apply an explicitly reviewed, content-only diff between separate Git histories."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess


def git(repo, *args, data=None):
    return subprocess.run(["git", "-C", repo, *args], input=data,
                          stdout=subprocess.PIPE, check=True).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("base")
    parser.add_argument("head")
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--approve", metavar="SHA256")
    args = parser.parse_args()
    src, dst = args.source.resolve(), args.target.resolve()
    if src == dst or git(dst, "status", "--porcelain"):
        parser.error("Use a separate, clean target checkout")
    for repo in (src, dst):
        if Path(git(repo, "rev-parse", "--show-toplevel").decode().strip()) != repo:
            parser.error("Use checkout roots")
    for path in args.paths:
        if not re.fullmatch(r"[\w./-]+", path) or any(
            p.startswith((".", "-")) or not p for p in path.split("/")
        ) or Path(path).suffix.lower() not in {
            ".go", ".rs", ".js", ".ts", ".tsx", ".py", ".mjs", ".css", ".md",
        }:
            parser.error("Specify individual source or Markdown files")
    def commit(repo, ref):
        return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip().decode()
    base, head = commit(src, args.base), commit(src, args.head)
    options = ["--no-renames", "--no-ext-diff", "--no-textconv", base, head, "--", *args.paths]
    files = git(src, "diff", "--name-only", "-z", *options).decode().split("\0")[:-1]
    if not files or set(files) != set(args.paths):
        parser.error("Every path must select exactly one changed file")
    for rev in (base, head):
        for entry in git(src, "ls-tree", "-z", rev, "--", *files).split(b"\0"):
            if entry and not entry.startswith((b"100644 blob ", b"100755 blob ")):
                parser.error("Only regular files are supported")
    patch = git(src, "diff", "--full-index", *options)
    if b"Binary files " in patch or b"\x00" in patch:
        parser.error("Only text patches are supported")
    git(dst, "apply", "--check", "--index", "-", data=patch)
    digest = hashlib.sha256(str(dst).encode() + b"\0" + commit(dst, "HEAD").encode() + patch).hexdigest()
    subprocess.run(["gitleaks", "stdin", "--no-banner", "--redact=100"], cwd=dst, input=patch, check=True)
    if not args.approve:
        print(patch.decode(), end="")
        print("Review the entire patch locally. To stage it, repeat with --approve", digest)
        return
    if args.approve != digest:
        parser.error("Approval does not match the target and patch")
    git(dst, "apply", "--index", "-", data=patch)
    print("Staged locally. Run project checks and review git diff --cached before committing.")


if __name__ == "__main__":
    main()

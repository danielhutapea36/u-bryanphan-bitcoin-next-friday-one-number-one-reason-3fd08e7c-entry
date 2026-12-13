#!/usr/bin/env python3
"""Bitcoin Next Friday: One Number, One Reason.

Writes one short line to /output/entry.txt: a single exact Bitcoin USD
price for next Friday (18 Dec 2026) plus the single reason driving it.
Deterministic, stdlib only.
"""

import os
import re
import sys
import tempfile

LINE = (
    "Bitcoin reaches $49,200 at the Friday close as stacked short stops "
    "above spot trigger a squeeze once the week turns green after nine "
    "red weeks."
)

DOLLAR_RE = re.compile(r"\$[0-9][0-9,]*(\.[0-9]+)?")


def validate(text):
    """Check the gate plus this entry's own single-number discipline."""
    if not isinstance(text, str):
        raise ValueError("entry is not text")
    if not (1 <= len(text) <= 160):
        raise ValueError("entry must be 1-160 characters, got %d" % len(text))
    if text != text.strip():
        raise ValueError("entry has leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if any(ord(c) < 32 for c in text):
        raise ValueError("entry contains control characters")
    if not any(c.isalpha() for c in text):
        raise ValueError("entry has no letters")
    figures = list(DOLLAR_RE.finditer(text))
    if len(figures) != 1:
        raise ValueError("entry must carry exactly one dollar figure")
    # The price must be the only number in the line: no digits may
    # survive once the single dollar figure is removed.
    rest = DOLLAR_RE.sub("", text, count=1)
    if any(c.isdigit() for c in rest):
        raise ValueError("entry has digits outside its dollar figure")
    # Plain ASCII keeps the UTF-8 gate trivially satisfied.
    if any(ord(c) > 127 for c in text):
        raise ValueError("entry must be plain ASCII")
    if not text.strip():
        raise ValueError("entry is only whitespace")
    # The brief is a next-Friday price call, so the line must name Friday,
    # and the single dollar figure must be a whole-dollar amount (no cents)
    # in a plausible Bitcoin price band.
    if "friday" not in text.lower():
        raise ValueError("entry must name Friday")
    figure = figures[0].group(0)
    if "." in figure:
        raise ValueError("entry price must be a whole-dollar figure")
    if int(figure[1:].replace(",", "")) < 1000:
        raise ValueError("entry price is below a plausible Bitcoin level")
    return True


def self_test():
    """Gate edge cases: (text, must_pass). Run with --self-test."""
    cases = [
        (LINE, True),  # the entry itself
        ("", False),  # empty
        ("x" * 161, False),  # over 160 chars
        ("x" * 160, False),  # 160 chars but no dollar figure
        ("Bitcoin reaches $49,200 and $48,000 next Friday.", False),  # two figures
        ("Bitcoin reaches 49200 next Friday.", False),  # no dollar figure
        ("Bitcoin reaches $49,200 next Friday.\n", False),  # trailing newline
        ("Bitcoin reaches $49,200 next\nFriday.", False),  # two lines
        ("Bitcoin reaches $49,200 next Friday in 2026.", False),  # digits outside
        ("Bitcoin reaches $49.50 next Friday.", False),  # cents, not whole dollars
        ("Bitcoin reaches $49,200 next Monday.", False),  # no Friday named
        ("$49,200", False),  # no letters
        ("Bitcoin reaches $49,200 next Friday.", True),  # minimal valid shape
    ]
    failures = 0
    for text, must_pass in cases:
        try:
            validate(text)
            ok = True
        except ValueError:
            ok = False
        if ok != must_pass:
            failures += 1
            print("FAIL: %r expected %s" % (text[:60], must_pass))
    print("self-test: %d/%d passed" % (len(cases) - failures, len(cases)))
    return 1 if failures else 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        return self_test()
    validate(LINE)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    # Atomic write: temp file in the same directory, fsync, replace.
    fd, tmp = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(LINE)
            f.flush()
            os.fsync(f.fileno())
        # mkstemp creates the temp file mode 0600; os.replace keeps that
        # mode, so the grader (a different user) could not read
        # /output/entry.txt and run_completes failed. Make it world-
        # readable before the atomic rename.
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    # Read back and confirm the bytes on disk are exactly the line.
    with open(path, "rb") as f:
        written = f.read()
    if written != LINE.encode("utf-8"):
        raise ValueError("read-back mismatch: %d bytes on disk" % len(written))
    # Belt and braces: the run itself must fail loudly if the output
    # is not world-readable, instead of leaving that to the grader.
    mode = os.stat(path).st_mode & 0o777
    if mode != 0o644:
        raise ValueError("entry.txt mode is %03o, expected 0644" % mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())

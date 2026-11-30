"""Every `python main.py ...` command written in the README and the docs must parse with the real argument parser (nothing is run)."""
import contextlib
import io
import os
import re
import shlex
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["README.md", "AGENTS.md", os.path.join("docs", "GUIDE.md"), os.path.join("docs", "FEATURES.md")]


def commands():
    out = []
    for name in FILES:
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8").read()
        for block in re.findall(r"```[a-z]*\n(.*?)```", text, re.S):
            joined = re.sub(r"\\r?\n", " ", block)
            for line in joined.splitlines():
                line = line.split(" # ")[0].strip()
                m = re.match(r"(?:python3?|py)\s+main\.py\s+(.*)", line)
                if m:
                    out.append((name, m.group(1)))
                c = re.match(r"shortsflow\s+clip\s+(.*)", line)
                if c:
                    out.append((name, "clip " + c.group(1)))
    return out


@pytest.mark.parametrize("name,args", commands())
def test_the_documented_command_parses(name, args):
    from test_cli_help_groups import _parser
    parser, _ = _parser()
    try:
        argv = shlex.split(args.replace("…", "x"))
    except ValueError:
        pytest.skip("not a plain command line")
    if argv[:1] == ["clip"]:                     # `shortsflow clip FILE flags` becomes the pipeline flags first
        from shortsflow.cli import clip_plan
        argv = clip_plan(argv[1:], base_dir=ROOT)["flags"]
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        try:
            parser.parse_args(argv)
        except SystemExit as e:
            assert e.code in (0, None), f"{name}: {args}\n{err.getvalue()[-300:]}"

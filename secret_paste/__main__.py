"""Command line: render one of secret_paste's files from a site's TOML file.

``secret-paste {explainer,privatebin-template} SITE.toml -o OUT [--check]``. With
``--check`` nothing is written; the exit status is 1 when OUT differs from a fresh render,
so a platform's test can catch a committed copy that fell behind the template.
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

from secret_paste import RENDERERS, Site


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="secret-paste", description=__doc__)
    parser.add_argument("what", choices=sorted(RENDERERS))
    parser.add_argument("site", type=Path, help="TOML file with the site's fields")
    parser.add_argument("-o", "--out", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="compare, do not write")
    args = parser.parse_args(argv)

    site = Site.from_mapping(tomllib.loads(args.site.read_text(encoding="utf-8")))
    text = RENDERERS[args.what](site)
    if args.check:
        current = args.out.read_text(encoding="utf-8") if args.out.exists() else None
        if current != text:
            print(
                f"{args.out} is stale: re-render with `secret-paste {args.what} {args.site} -o {args.out}`",
                file=sys.stderr,
            )
            return 1
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

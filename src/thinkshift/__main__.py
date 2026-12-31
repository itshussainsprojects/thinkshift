"""Allow invoking ThinkShift via ``python -m thinkshift``."""

from thinkshift.cli import main

if __name__ == "__main__":
    raise SystemExit(main())

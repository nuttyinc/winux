import argparse

from . import __version__, core


def main():
    parser = argparse.ArgumentParser(description="Winux Windows application manager")
    parser.add_argument("--version", action="version", version=f"Winux {__version__}")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--recharge", action="store_true", help="check the Soda release catalog")
    mode.add_argument("--check-ui", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.recharge:
        try:
            print(core.recharge())
        except Exception as error:
            parser.exit(1, f"Recharge failed: {error}\n")
        return 0
    from .app import Winux
    return Winux(smoke=args.check_ui).run([])


if __name__ == "__main__":
    raise SystemExit(main())

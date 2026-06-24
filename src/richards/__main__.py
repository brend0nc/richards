
import sys


def main() -> None:
    if "--classic" in sys.argv:
        from richards.richards import main as classic_main
        classic_main()
    else:
        from richards.tui import run_tui
        run_tui()


if __name__ == "__main__":
    main()

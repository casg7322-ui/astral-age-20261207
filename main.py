"""Entrypoint: deliver the ASTRAL AGE keyframes sheet as entry.png."""

from pathlib import Path

HERE = Path(__file__).resolve().parent
SHEET = HERE / "keyframes.jpg"


def destination() -> Path:
    import os

    folder = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "entry.png"


def main() -> None:
    if not SHEET.is_file():
        raise SystemExit(f"missing keyframes sheet: {SHEET}")
    target = destination()
    target.write_bytes(SHEET.read_bytes())
    print(target)


if __name__ == "__main__":
    main()

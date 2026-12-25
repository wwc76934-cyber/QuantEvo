"""Copy everything the portable app needs into dist/QuantEvo (files only, no processes).

Usage: python stage.py <node.exe>. Run after `npm run build` in web/ and after .build/python exists.
"""
from pathlib import Path
import shutil
import sys

DESK = Path(__file__).resolve().parent
REPO = DESK.parent.parent
APP = REPO / "dist" / "QuantEvo"
ALWAYS_SKIP = ("__pycache__", "*.pyc", "*.map")


def tree(source: Path, target: Path, *skip: str) -> None:
    shutil.copytree(source, target, ignore=shutil.ignore_patterns(*ALWAYS_SKIP, *skip), dirs_exist_ok=True)


def put(source: Path, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, folder / source.name)


def main() -> None:
    if APP.exists():
        shutil.rmtree(APP)
    put(DESK / "start.mjs", APP)
    put(DESK / "extension" / "quantevo.ts", APP / "extension")
    put(Path(sys.argv[1]), APP / "node")
    tree(REPO / ".build" / "python", APP / "python", "tests", "pytest", "_pytest", "Scripts", "bin")
    (APP / "python" / "python312._pth").write_text("python312.zip\n.\nLib\\site-packages\n..\\research\nimport site\n", encoding="ascii")
    research = APP / "research"
    tree(REPO / "quantevo", research / "quantevo")
    tree(REPO / "apps" / "server", research / "apps" / "server", "data")
    tree(REPO / "configs", research / "configs")
    for stage in ("p05k", "p05m", "p05n", "p05o"):
        tree(REPO / "experiments" / stage, research / "experiments" / stage)
    web = DESK / "web"
    for name in ("package.json", "package-lock.json", "next.config.ts", "LICENSE"):
        put(web / name, APP / "web")
    tree(web / "public", APP / "web" / "public")
    tree(web / "bin", APP / "web" / "bin")
    tree(web / ".next", APP / "web" / ".next", "cache", "dev", "diagnostics", "types")
    for doc in (DESK / "UPSTREAM.md", DESK / "THIRD_PARTY.md", REPO / "docs" / "product" / "DESKTOP_V1_GUIDE.md"):
        put(doc, APP / "docs")
    print("staged", APP)


if __name__ == "__main__":
    main()

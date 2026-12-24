"""Offline integrity check by default. Provision only the reviewed, digest-locked generator."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delaycue.assistant.model import MANIFEST, MODEL_DIR, verified_bytes, revision


def check_limits():
    if MANIFEST["license"] != "Apache-2.0" or MANIFEST["model"] != "HuggingFaceTB/SmolLM2-135M-Instruct":
        raise ValueError("Unreviewed generator manifest")
    memory = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    ceiling = Path("/sys/fs/cgroup/memory.max")
    if ceiling.exists() and (limit := ceiling.read_text().strip()).isdigit():
        memory = min(memory, int(limit))
    if memory < MANIFEST["min_memory_mib"] * 2**20:
        raise ValueError("Insufficient generator memory")


def prepare(folder: Path | None):
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if MODEL_DIR.resolve() != MODEL_DIR:
        raise ValueError("No symlinked model directories")
    if shutil.disk_usage(MODEL_DIR).free < MANIFEST["min_free_storage_mib"] * 2**20:
        raise ValueError("Insufficient local storage to prepare generator")
    with TemporaryDirectory(dir=MODEL_DIR) as directory:
        for name, spec in MANIFEST["files"].items():
            target = Path(directory) / name
            if folder is None:
                url = f"https://huggingface.co/{MANIFEST['model']}/resolve/{revision()}/{spec['source']}"
                subprocess.run(["curl", "--fail", "--silent", "--location", "--proto", "=https",
                                "--proto-redir", "=https", "--max-filesize", str(spec["bytes"]),
                                "--retry", "2", "--max-time", "180", "--output", str(target), url],
                               check=True)
                verified_bytes(target, name)
            else:
                local = folder / name
                if not local.exists():
                    local = folder / spec["source"]
                target.write_bytes(verified_bytes(local, name))
            target.chmod(0o444)
        for name in MANIFEST["files"]:
            (Path(directory) / name).replace(MODEL_DIR / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--fetch", action="store_true", help="Fetch the pinned Apache-2.0 assets once")
    source.add_argument("--import-dir", type=Path, help="Local folder containing both pinned files")
    args = parser.parse_args()
    check_limits()
    if args.fetch or args.import_dir:
        prepare(args.import_dir)
    for name, spec in MANIFEST["files"].items():
        verified_bytes(MODEL_DIR / name, name)
        print(name, spec["sha256"])
    print("Verified", MANIFEST["model"], revision(), MANIFEST["license"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Generator unavailable ({type(exc).__name__}). "
                         "Check config/generator.json and use --import-dir or permitted --fetch.") from None

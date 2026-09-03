"""Generate Python protobuf and gRPC stubs for every ``proto/*.proto`` file.

Usage::

    uv run python scripts/generate_proto.py          # (re)generate proto/*_pb2*.py[i]
    uv run python scripts/generate_proto.py --check  # exit 1 if the committed stubs are stale

Stubs are generated with the repository root as the import root, so ``proto/echo.proto`` becomes
``proto/echo_pb2.py`` importable as ``from proto import echo_pb2``. They are committed on purpose:
running a scenario or building the image needs no code generation step; CI runs ``--check``.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from importlib import resources
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO_DIR = ROOT / "proto"
GENERATED_SUFFIXES = ("_pb2.py", "_pb2.pyi", "_pb2_grpc.py")


def _well_known_types_include() -> Path:
    """Directory with google/protobuf/*.proto shipped inside grpcio-tools."""
    return Path(str(resources.files("grpc_tools") / "_proto"))


def generate(out_dir: Path) -> None:
    """Run protoc for all ``proto/*.proto`` files, writing under ``out_dir/proto``."""
    from grpc_tools import protoc  # dev dependency; imported lazily so --help works without it

    protos = sorted(PROTO_DIR.glob("*.proto"))
    if not protos:
        raise SystemExit(f"no .proto files found in {PROTO_DIR}")
    args = [
        "protoc",
        f"-I{ROOT.as_posix()}",
        f"-I{_well_known_types_include().as_posix()}",
        f"--python_out={out_dir.as_posix()}",
        f"--pyi_out={out_dir.as_posix()}",
        f"--grpc_python_out={out_dir.as_posix()}",
        *(proto.as_posix() for proto in protos),
    ]
    exit_code = protoc.main(args)
    if exit_code != 0:
        raise SystemExit(f"protoc failed with exit code {exit_code}")


def _normalized(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def check() -> int:
    """Regenerate into a temporary directory and compare with the committed stubs."""
    with tempfile.TemporaryDirectory() as tmp:
        generate(Path(tmp))
        fresh = {
            path.name: _normalized(path)
            for path in (Path(tmp) / "proto").iterdir()
            if path.name.endswith(GENERATED_SUFFIXES)
        }
    committed = {path.name: _normalized(path) for path in PROTO_DIR.iterdir() if path.name.endswith(GENERATED_SUFFIXES)}
    stale = sorted(name for name, content in fresh.items() if committed.get(name) != content)
    orphaned = sorted(set(committed) - set(fresh))
    if stale or orphaned:
        for name in stale:
            print(f"stale: proto/{name}", file=sys.stderr)
        for name in orphaned:
            print(f"orphaned: proto/{name}", file=sys.stderr)
        print("run `uv run python scripts/generate_proto.py` and commit the result", file=sys.stderr)
        return 1
    print(f"proto stubs are up to date ({len(fresh)} files)")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description="Generate protobuf/gRPC stubs for proto/*.proto")
    parser.add_argument("--check", action="store_true", help="verify committed stubs instead of writing them")
    args = parser.parse_args(argv)
    if args.check:
        return check()
    generate(ROOT)
    generated = sorted(path.name for path in PROTO_DIR.iterdir() if path.name.endswith(GENERATED_SUFFIXES))
    print("generated: " + ", ".join(f"proto/{name}" for name in generated))
    return 0


if __name__ == "__main__":
    sys.exit(main())

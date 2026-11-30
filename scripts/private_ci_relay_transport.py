#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import socket
import subprocess
from pathlib import Path


def serve_key(directory: Path) -> int:
    identity = subprocess.run(
        ["age-keygen"], capture_output=True, check=True,
    ).stdout
    recipient = subprocess.run(
        ["age-keygen", "-y"], input=identity, capture_output=True, check=True,
    ).stdout
    endpoint = directory / "key.sock"

    with socket.socket(socket.AF_UNIX) as server:
        server.bind(str(endpoint))
        server.listen(1)
        server.settimeout(1200)
        (directory / "recipient.txt").write_bytes(recipient)
        connection, _ = server.accept()
        with connection:
            result = subprocess.run(
                [
                    "age", "--decrypt", "--identity", "/dev/stdin",
                    "--output", str(directory / "bundle.tar.gz"),
                    str(directory / "bundle.tar.gz.age"),
                ],
                input=identity, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                check=False, timeout=150,
            )
            connection.sendall(str(result.returncode).encode("ascii"))
    return result.returncode


def decrypt(directory: Path) -> int:
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(160)
        connection.connect(str(directory / "key.sock"))
        reply = connection.recv(32)
    if reply != b"0":
        print("sealed bundle authentication or decryption failed")
        return 1
    return 0


def main() -> int:
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("serve-key", "decrypt"):
        subparsers.add_parser(command).add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "serve-key":
        return serve_key(args.directory)
    return decrypt(args.directory)


if __name__ == "__main__":
    raise SystemExit(main())

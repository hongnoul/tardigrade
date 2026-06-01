#!/usr/bin/env bash
# Bootstrap a dev environment for tardigrade on Arch Linux.
# Idempotent; safe to re-run.
set -euo pipefail

echo "[tardigrade] checking host..."
if ! command -v pacman >/dev/null; then
    echo "this script targets Arch. patches welcome for other distros." >&2
    exit 1
fi

echo "[tardigrade] installing system deps..."
sudo pacman -S --needed --noconfirm \
    python python-pip python-virtualenv \
    protobuf grpc \
    qemu-user-static \
    git base-devel

echo "[tardigrade] creating venv..."
python -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip
pip install grpcio grpcio-tools cryptography pytest

echo "[tardigrade] generating gRPC stubs..."
mkdir -p runtime/src/_generated
python -m grpc_tools.protoc \
    -I runtime/proto \
    --python_out=runtime/src/_generated \
    --grpc_python_out=runtime/src/_generated \
    runtime/proto/signing.proto

echo "[tardigrade] done. activate the venv with: source .venv/bin/activate"

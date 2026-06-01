#!/usr/bin/env bash
# Bootstrap a dev environment for tardigrade.
# Idempotent; safe to re-run. Distro-agnostic: detects the package manager
# and uses it, or prints what to install if none is recognized.
set -euo pipefail

# Required system packages, expressed by intent. Per-distro mapping below.
NEED=(python3 git protoc qemu-user-static)

install_pkgs() {
    if command -v pacman >/dev/null; then
        sudo pacman -S --needed --noconfirm python python-pip python-virtualenv \
            protobuf grpc qemu-user-static git base-devel
    elif command -v apt-get >/dev/null; then
        sudo apt-get update
        sudo apt-get install -y python3 python3-pip python3-venv \
            protobuf-compiler qemu-user-static git build-essential
    elif command -v dnf >/dev/null; then
        sudo dnf install -y python3 python3-pip python3-virtualenv \
            protobuf-compiler qemu-user-static git gcc make
    elif command -v zypper >/dev/null; then
        sudo zypper --non-interactive install python3 python3-pip python3-virtualenv \
            protobuf-devel qemu-linux-user git gcc make
    elif command -v apk >/dev/null; then
        sudo apk add --no-cache python3 py3-pip py3-virtualenv \
            protobuf-dev qemu-user git build-base
    elif command -v brew >/dev/null; then
        brew install python protobuf git
        echo "[tardigrade] note: qemu-user-static is Linux-only. On macOS the"
        echo "             emulated-macos backend uses Darling or runs natively."
    elif command -v nix-env >/dev/null; then
        nix-env -iA nixpkgs.python3 nixpkgs.protobuf nixpkgs.qemu nixpkgs.git
    else
        echo "[tardigrade] no recognized package manager. Please install:"
        printf '  - %s\n' "${NEED[@]}"
        echo "...then re-run this script (it will skip the install step)."
        return 1
    fi
}

echo "[tardigrade] installing system deps..."
install_pkgs || true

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

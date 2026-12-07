#!/bin/bash

# Build the yespower shared library used by electrum/yespower.py
# (yespowerLTNCG proof-of-work hashing for LNCR).
#
# Produces libyespower.so.0 (Linux), libyespower-0.dll (Windows, with
# BUILD_TYPE=wine) or libyespower.0.dylib (macOS), next to the 'electrum'
# package, and in $DLL_TARGET_DIR when set (wine and AppImage builds).
#
# The C sources are vendored in contrib/yespower/ (reference implementation,
# portable C, no SIMD), copied from the LNCR node repository.

set -e

. "$(dirname "$0")/build_tools_util.sh" || (echo "Could not source build_tools_util.sh" && exit 1)

here="$(dirname "$(realpath "$0" 2> /dev/null || grealpath "$0")")"
CONTRIB="$here"
PROJECT_ROOT="$CONTRIB/.."

pkgname="yespower"
info "Building $pkgname..."

(
    cd "$CONTRIB/yespower"

    if [ "$BUILD_TYPE" = "wine" ] ; then
        # windows target
        CC=x86_64-w64-mingw32-gcc
        dlname=libyespower-0.dll
    elif [ "$(uname)" = "Darwin" ]; then
        # macos target
        CC=cc
        dlname=libyespower.0.dylib
    else
        # linux target
        CC="${CC:-cc}"
        dlname=libyespower.so.0
    fi
    export CC

    # -O2 only; the reference implementation is deliberately unoptimized,
    # and -O3 with strict aliasing is not safe for this code.
    if [ "$(uname)" = "Darwin" ]; then
        "$CC" -O2 -dynamiclib -o "$dlname" yespower-ref.c sha256.c \
            || fail "Could not build $pkgname"
    else
        "$CC" -O2 -shared -fPIC -o "$dlname" yespower-ref.c sha256.c \
            || fail "Could not build $pkgname"
    fi
    host_strip "$dlname" || true
    cp -fpv "$dlname" "$PROJECT_ROOT/electrum" || fail "Could not copy the $pkgname binary to its destination"
    info "$dlname has been placed in the 'electrum' folder."
    if [ -n "$DLL_TARGET_DIR" ] ; then
        cp -fpv "$dlname" "$DLL_TARGET_DIR/" || fail "Could not copy the $pkgname binary to DLL_TARGET_DIR"
    fi
)

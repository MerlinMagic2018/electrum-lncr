#!/bin/bash
#
# Build libyespower (yespowerLTNCG) from the vendored C sources in
# contrib/yespower/ (Openwall yespower 1.0.1, reference implementation).
#
# This script was tested on Linux and macOS hosts, where it can be used
# to build the native library for local use.
#
# It can also be used to cross-compile to Windows:
# $ sudo apt-get install mingw-w64
# For a Windows x86_64 (64-bit) target, run:
# $ GCC_TRIPLET_HOST="x86_64-w64-mingw32" ./contrib/make_libyespower.sh
# Or for a Windows x86 (32-bit) target, run:
# $ GCC_TRIPLET_HOST="i686-w64-mingw32" ./contrib/make_libyespower.sh
#
# The Windows build (contrib/build-wine/make_win.sh) and the Linux
# AppImage build (contrib/build-linux/appimage/make_appimage.sh) call
# this script with DLL_TARGET_DIR set, so the library lands in their
# build cache. Otherwise the library is placed in the 'electrum' folder
# (gitignored) next to the Python bindings in electrum/yespower.py.

set -e

. "$(dirname "$0")/build_tools_util.sh" || (echo "Could not source build_tools_util.sh" && exit 1)

here="$(dirname "$(realpath "$0" 2> /dev/null || grealpath "$0")")"
CONTRIB="$here"
PROJECT_ROOT="$CONTRIB/.."

pkgname="yespower"
info "Building $pkgname..."

# pick the output name for the target platform
if [ -n "$GCC_TRIPLET_HOST" ]; then
    case "$GCC_TRIPLET_HOST" in
        *mingw*) dlname="libyespower.dll" ;;
        *darwin*) dlname="libyespower.dylib" ;;
        *) dlname="libyespower.so" ;;
    esac
else
    case "$(uname -s)" in
        Darwin) dlname="libyespower.dylib" ;;
        MINGW*|MSYS*|CYGWIN*) dlname="libyespower.dll" ;;
        *) dlname="libyespower.so" ;;
    esac
fi

if [ "$(uname -s)" = "Darwin" ] && [ -z "$GCC_TRIPLET_HOST" ]; then
    SHARED_FLAGS="-dynamiclib"
else
    SHARED_FLAGS="-shared -fPIC"
fi

# -Wno-cpp silences the reference implementation's #warning that it is
# deliberately not optimized (we use it on purpose: portable, no
# platform-specific code).
gcc_host gcc -O2 $SHARED_FLAGS -Wno-cpp \
    -I"$CONTRIB/yespower" \
    "$CONTRIB/yespower/yespower-ref.c" \
    "$CONTRIB/yespower/sha256.c" \
    -o "$CONTRIB/yespower/$dlname" || fail "Could not build $pkgname"

host_strip "$CONTRIB/yespower/$dlname"

if [ -n "$DLL_TARGET_DIR" ] ; then
    cp -fpv "$CONTRIB/yespower/$dlname" "$DLL_TARGET_DIR/" || fail "Could not copy the $pkgname binary to DLL_TARGET_DIR"
else
    cp -fpv "$CONTRIB/yespower/$dlname" "$PROJECT_ROOT/electrum" || fail "Could not copy the $pkgname binary to its destination"
    info "$dlname has been placed in the 'electrum' folder."
fi

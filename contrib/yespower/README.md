# yespower C sources (vendored)

Reference implementation of yespower 1.0.1 by Openwall
(https://www.openwall.com/yespower/), as used by the LightningCash-Reborn
node (MerlinMagic2018/LightningCash-R, `src/yespower/`).

Files (license headers preserved in each file; BSD-style license,
copyright Colin Percival and Alexander Peslyak):

- `yespower.h`, `yespower-ref.c` - yespower 1.0 reference implementation
  (`yespower_tls()` is the entry point used here).
- `sha256.c`, `sha256.h` - SHA-256 (needed by yespower).
- `sysendian.h`, `insecure_memzero.h` - small helpers.

Only the reference implementation is vendored (`yespower-ref.c`), not the
optimized one (`yespower-opt.c`), to keep the build to a single portable
C file with no platform detection.

## Parameters used by LightningCash-Reborn (yespowerLTNCG)

From the node (`src/primitives/block.cpp`,
`CBlockHeader::GetHashYespower()`):

- version: `YESPOWER_1_0` (10)
- N: 2048
- r: 32
- pers: `"LTNCGYES"` (8 bytes)
- input: the serialized 80-byte block header
- output: 32 bytes

See `electrum/yespower.py` for the Python bindings.

## Build

    ./contrib/make_libyespower.sh

Builds `libyespower.so` (Linux), `libyespower.dll` (Windows, when
`GCC_TRIPLET_HOST` is a mingw triplet, as set by
`contrib/build-wine/make_win.sh`) or `libyespower.dylib` (macOS),
and places it in `DLL_TARGET_DIR` when set, otherwise in `electrum/`
(the library files there are gitignored).

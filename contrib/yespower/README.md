# yespower (vendored C sources)

Reference implementation of the yespower proof-of-work hash function,
used by LightningCash-Reborn (LNCR) for block proof-of-work
(yespowerLTNCG parameters: version YESPOWER_1_0, N=2048, r=32,
pers="LTNCGYES").

Files copied verbatim from the LNCR node repository
(MerlinMagic2018/LightningCash-R, `src/yespower/`), which itself vendors
the reference implementation written by Alexander Peslyak (Solar Designer),
based on Colin Percival's scrypt. BSD licensed; see the license header in
each file.

Only the portable reference implementation is used (`yespower-ref.c`).
The optimized version (`yespower-opt.c`) is intentionally not vendored:
it needs runtime CPU feature detection and is harder to build portably.

Build with `contrib/make_yespower.sh`, which produces a shared library
(`libyespower.so.0` on Linux, `libyespower-0.dll` on Windows,
`libyespower.0.dylib` on macOS) next to the `electrum` package.
`electrum/yespower.py` loads it with ctypes and exposes
`yespower_ltcncg()`.

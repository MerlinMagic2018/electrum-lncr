# Electrum-LNCR - yespower (yespowerLTNCG) bindings, used to verify block headers.
#
# The parameters come from the LNCR node
# (MerlinMagic2018/LightningCash-R, src/primitives/block.cpp,
# CBlockHeader::GetHashYespower):
#   version = YESPOWER_1_0 (10), N = 2048, r = 32, pers = b"LTNCGYES".
# The native library is built from the vendored C sources in
# contrib/yespower/ (Openwall yespower 1.0.1, reference implementation)
# with contrib/make_libyespower.sh.
#
# The library is loaded lazily, only when a hash is actually computed, so
# that importing this module (and electrum.blockchain) works even when the
# native library is not installed. Computing a hash without the library
# raises YespowerUnavailable.

import ctypes
import ctypes.util
import os
import sys

YESPOWER_VERSION_1_0 = 10
YESPOWER_LTNCG_N = 2048
YESPOWER_LTNCG_R = 32
YESPOWER_LTNCG_PERS = b"LTNCGYES"


class YespowerUnavailable(Exception):
    """Raised when the native libyespower library cannot be loaded."""


class YespowerError(Exception):
    """Raised when the native yespower call itself fails."""


class _YespowerParams(ctypes.Structure):
    _fields_ = [
        ("version", ctypes.c_int),
        ("N", ctypes.c_uint32),
        ("r", ctypes.c_uint32),
        ("pers", ctypes.POINTER(ctypes.c_uint8)),
        ("perslen", ctypes.c_size_t),
    ]


_lib = None
_lib_error = None


def _candidate_paths():
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("libyespower.dll", "libyespower.so", "libyespower.dylib"):
        yield os.path.join(here, name)
    # PyInstaller onefile bundles binaries at the top of the temp dir.
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        for name in ("libyespower.dll", "libyespower.so"):
            yield os.path.join(meipass, name)
    # PyInstaller onedir / NSIS install: binaries sit next to the exe.
    exe_dir = os.path.dirname(sys.executable)
    for name in ("libyespower.dll", "libyespower.so"):
        yield os.path.join(exe_dir, name)


def _load_lib():
    global _lib, _lib_error
    if _lib is not None:
        return _lib
    if _lib_error is not None:
        raise _lib_error
    lib = None
    for path in _candidate_paths():
        if os.path.isfile(path):
            try:
                lib = ctypes.CDLL(path)
            except OSError:
                continue
            else:
                break
    if lib is None:
        # Last resort: the system loader (LD_LIBRARY_PATH, /usr/lib, ...).
        # This is how the Linux AppImage finds it (in $APPDIR/usr/lib).
        name = ctypes.util.find_library("yespower")
        if name is not None:
            try:
                lib = ctypes.CDLL(name)
            except OSError:
                lib = None
    if lib is None:
        _lib_error = YespowerUnavailable(
            "libyespower not found. Build it with contrib/make_libyespower.sh "
            "and make sure the library is next to the electrum package, in the "
            "application directory, or on the library search path."
        )
        raise _lib_error
    try:
        lib.yespower_tls.argtypes = [
            ctypes.c_char_p,
            ctypes.c_size_t,
            ctypes.POINTER(_YespowerParams),
            ctypes.c_void_p,
        ]
        lib.yespower_tls.restype = ctypes.c_int
    except AttributeError as e:
        _lib_error = YespowerUnavailable(f"libyespower has no yespower_tls symbol: {e}")
        raise _lib_error
    _lib = lib
    return lib


def is_available() -> bool:
    """Return True if the native libyespower library can be loaded."""
    try:
        _load_lib()
    except YespowerUnavailable:
        return False
    return True


def yespower_ltncg_hash(header: bytes) -> bytes:
    """Return the yespowerLTNCG hash of an 80-byte block header.

    The result is the raw 32-byte output of yespower_tls(), in the same
    byte order as the LNCR node returns it from GetHashYespower().
    Callers that compare the hash against a target must reverse it first,
    exactly like electrum.blockchain.pow_hash_header does for scrypt.
    """
    if not isinstance(header, bytes) or len(header) != 80:
        raise ValueError("header must be 80 bytes")
    lib = _load_lib()
    pers_buf = (ctypes.c_uint8 * len(YESPOWER_LTNCG_PERS)).from_buffer_copy(
        YESPOWER_LTNCG_PERS
    )
    params = _YespowerParams(
        YESPOWER_VERSION_1_0,
        YESPOWER_LTNCG_N,
        YESPOWER_LTNCG_R,
        pers_buf,
        len(YESPOWER_LTNCG_PERS),
    )
    out = ctypes.create_string_buffer(32)
    ret = lib.yespower_tls(header, len(header), ctypes.byref(params), out)
    if ret != 0:
        raise YespowerError(f"yespower_tls failed with return code {ret}")
    return out.raw

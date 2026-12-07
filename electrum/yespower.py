# Electrum-LNCR: yespower proof-of-work hashing for LNCR.
#
# The LNCR node (LightningCash-R, src/primitives/block.cpp and
# src/validation.cpp) verifies block proof-of-work with yespower using
# the yespowerLTNCG parameters below, from block height 10
# (nYesPowerFork = 10); blocks 0-9 use scrypt instead, and Hive-mined
# blocks (nonce == 192, the hiveNonceMarker) carry no proof of work.
# See electrum/blockchain.py, pow_hash_header().
#
# The hash is computed by the vendored reference C implementation
# (contrib/yespower/), built with contrib/make_yespower.sh into a
# shared library loaded here with ctypes, like libmwebd in mwebd.py.

from ctypes import *
from functools import lru_cache
import os
import sys

from .logging import get_logger

_logger = get_logger(__name__)

if sys.platform == 'darwin':
    name = 'libyespower.0.dylib'
elif sys.platform in ('windows', 'win32'):
    name = 'libyespower-0.dll'
else:
    name = 'libyespower.so.0'


class _YespowerParams(Structure):
    _fields_ = [('version', c_int),
                ('N', c_uint32),
                ('r', c_uint32),
                ('pers', c_void_p),
                ('perslen', c_size_t)]


class _YespowerBinary(Structure):
    _fields_ = [('uc', c_ubyte * 32)]


@lru_cache()
def libyespower():
    ex = []
    for path in [os.path.join(os.path.dirname(__file__), name), name]:
        try:
            lib = cdll.LoadLibrary(path)
            lib.yespower_tls.argtypes = [c_char_p, c_size_t,
                                         POINTER(_YespowerParams),
                                         POINTER(_YespowerBinary)]
            lib.yespower_tls.restype = c_int
            return lib
        except Exception as e:
            ex.append(e)
    _logger.error(f"failed to load yespower library. exceptions: {ex!r}")
    raise RuntimeError("libyespower could not be loaded")


# yespowerLTNCG parameters, as used by the LNCR node:
# version YESPOWER_1_0 (10), N=2048, r=32, pers="LTNCGYES".
_YESPOWER_VERSION_1_0 = 10
_YESPOWER_LTNCG_N = 2048
_YESPOWER_LTNCG_R = 32
_PERS_BUF = create_string_buffer(b"LTNCGYES", 8)


def yespower_ltcncg(header: bytes) -> bytes:
    """Return the 32-byte yespowerLTNCG hash of an 80-byte block header.

    The returned bytes are in the internal (little-endian) byte order,
    same convention as mwebd.scrypt().
    """
    params = _YespowerParams(version=_YESPOWER_VERSION_1_0,
                             N=_YESPOWER_LTNCG_N,
                             r=_YESPOWER_LTNCG_R,
                             pers=cast(_PERS_BUF, c_void_p),
                             perslen=8)
    out = _YespowerBinary()
    ret = libyespower().yespower_tls(header, len(header),
                                     byref(params), byref(out))
    if ret != 0:
        raise RuntimeError(f"yespower failed with code {ret}")
    return bytes(out.uc)

#!/usr/bin/env python3
"""Generate electrum/chains/mainnet/checkpoints.json from the LNCR node.

Electrum verifies block headers against checkpoints: one entry per
difficulty retarget period (2016 blocks), of the form::

    [hash, target, timestamp]

where hash and timestamp come from the last block of the chunk, and
target is the difficulty target that applies to the *next* chunk,
computed exactly like electrum/blockchain.py Blockchain.get_target()
(Litecoin retarget: 2016 blocks, 84-hour target timespan, actual
timespan clamped to [1/4, 4x] of that).

The checkpoint file is a snapshot up to the chain tip at generation
time. Electrum verifies headers after the last checkpoint normally,
so regenerate the file from time to time as the chain grows.

Usage (from the repository root, with the LNCR node running)::

    LNCR_RPC_USER=<rpc user> LNCR_RPC_PASSWORD=<rpc password> \\
        python3 contrib/generate_lncr_checkpoints.py

Options:
    --rpc-url       LNCR node JSON-RPC URL (default http://127.0.0.1:9112,
                    or LNCR_RPC_URL)
    --rpc-user      RPC user (or LNCR_RPC_USER)
    --rpc-password  RPC password (or LNCR_RPC_PASSWORD)
    --max-height    generate checkpoints only up to this height
                    (default: current chain tip)
    --output        where to write checkpoints.json
                    (default: electrum/chains/mainnet/checkpoints.json,
                    relative to the repository root)

Credentials are taken from the arguments or the environment, never
hardcoded. Standard library only.
"""

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request

CHUNK_SIZE = 2016
# see https://github.com/litecoin-project/litecoin/blob/0.21/src/chainparams.cpp#L78
# (same value as electrum/blockchain.py)
MAX_TARGET = 0x00000fffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
# Litecoin retarget: 2016 blocks, 3.5 days target timespan
# (same value as electrum/blockchain.py Blockchain.get_target())
TARGET_TIMESPAN = 84 * 60 * 60


def bits_to_target(bits: int) -> int:
    # arith_uint256::SetCompact in Bitcoin Core
    # (same as electrum/blockchain.py Blockchain.bits_to_target())
    if not (0 <= bits < (1 << 32)):
        raise ValueError(f"bits should be uint32. got {bits!r}")
    bits_n = (bits >> 24) & 0xFF
    bits_base = bits & 0x7FFFFF
    if bits_n <= 3:
        target = bits_base >> (8 * (3 - bits_n))
    else:
        target = bits_base << (8 * (bits_n - 3))
    if target != 0 and bits & 0x800000 != 0:
        raise ValueError("target cannot be negative")
    return target


def target_to_bits(target: int) -> int:
    # arith_uint256::GetCompact in Bitcoin Core
    # (same as electrum/blockchain.py Blockchain.target_to_bits())
    c = target.to_bytes(length=32, byteorder="big")
    bits_n = len(c)
    while bits_n > 0 and c[0] == 0:
        c = c[1:]
        bits_n -= 1
        if len(c) < 3:
            c += b"\x00"
    bits_base = int.from_bytes(c[:3], byteorder="big")
    if bits_base >= 0x800000:
        bits_n += 1
        bits_base >>= 8
    return (bits_n << 24) | bits_base


class LNCRRPC:
    """Minimal JSON-RPC client for the LNCR node (Bitcoin Core API)."""

    def __init__(self, url: str, user: str, password: str):
        self.url = url
        credentials = base64.b64encode(f"{user}:{password}".encode("ascii")).decode("ascii")
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Basic {credentials}",
        }

    def call(self, method: str, *params):
        payload = json.dumps(
            {"jsonrpc": "1.0", "id": "generate_lncr_checkpoints", "method": method, "params": list(params)}
        ).encode("utf-8")
        request = urllib.request.Request(self.url, data=payload, headers=self.headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.load(response)
        except urllib.error.HTTPError as exc:
            raise SystemExit(f"RPC request failed: HTTP {exc.code} ({method}). Check the URL and credentials.") from exc
        except urllib.error.URLError as exc:
            raise SystemExit(f"Cannot reach the LNCR node at {self.url}: {exc.reason}. Is the node running?") from exc
        if result.get("error"):
            raise SystemExit(f"RPC error calling {method}: {result['error']}")
        return result["result"]


def compute_target(first_timestamp: int, last_header: dict) -> int:
    """Target for the chunk after the one ending at last_header.

    Mirrors electrum/blockchain.py Blockchain.get_target().
    """
    target = bits_to_target(int(last_header["bits"], 16))
    actual_timespan = last_header["time"] - first_timestamp
    actual_timespan = max(actual_timespan, TARGET_TIMESPAN // 4)
    actual_timespan = min(actual_timespan, TARGET_TIMESPAN * 4)
    new_target = min(MAX_TARGET, (target * actual_timespan) // TARGET_TIMESPAN)
    # not every target can be represented in 32 bits:
    new_target = bits_to_target(target_to_bits(new_target))
    return new_target


def main() -> None:
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    default_output = os.path.join(repo_root, "electrum", "chains", "mainnet", "checkpoints.json")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rpc-url", default=os.environ.get("LNCR_RPC_URL", "http://127.0.0.1:9112"))
    parser.add_argument("--rpc-user", default=os.environ.get("LNCR_RPC_USER"))
    parser.add_argument("--rpc-password", default=os.environ.get("LNCR_RPC_PASSWORD"))
    parser.add_argument("--max-height", type=int, default=None)
    parser.add_argument("--output", default=default_output)
    args = parser.parse_args()

    if not args.rpc_user or not args.rpc_password:
        parser.error(
            "RPC credentials are required: pass --rpc-user and --rpc-password, "
            "or set LNCR_RPC_USER and LNCR_RPC_PASSWORD."
        )

    rpc = LNCRRPC(args.rpc_url, args.rpc_user, args.rpc_password)

    tip = rpc.call("getblockcount")
    max_height = tip if args.max_height is None else min(args.max_height, tip)
    n_chunks = max_height // CHUNK_SIZE
    print(f"chain tip: {tip}, generating {n_chunks} checkpoints (up to height {max_height})")

    checkpoints = []
    # timestamp of the last block of the previous chunk; for chunk 0 it is
    # the genesis block timestamp (mirrors Blockchain.get_target()).
    prev_last_timestamp = rpc.call("getblockheader", rpc.call("getblockhash", 0))["time"]
    for index in range(n_chunks):
        height_last = (index + 1) * CHUNK_SIZE - 1
        block_hash = rpc.call("getblockhash", height_last)
        last_header = rpc.call("getblockheader", block_hash)
        target = compute_target(prev_last_timestamp, last_header)
        checkpoints.append([block_hash, target, last_header["time"]])
        prev_last_timestamp = last_header["time"]
        if (index + 1) % 500 == 0 or index + 1 == n_chunks:
            print(f"  ... {index + 1}/{n_chunks} chunks (height {height_last})")

    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(checkpoints, fh)
        fh.write("\n")
    print(f"wrote {len(checkpoints)} checkpoints to {args.output}")
    print("Commit the file, then rebuild the wallet: the first header sync will be much faster.")


if __name__ == "__main__":
    main()

#!/usr/bin/env bash
# Start a Bitcoin Core regtest daemon for the regtest tests.
# The workflow installs Bitcoin Core (bitcoind/bitcoin-cli); the scripts
# used to call litecoind/litecoin-cli, which are not installed.
# The RPC port here (18554) must match the one used by
# tests/regtest/regtest.sh and by tests/regtest/run_electrumx.sh
# (DAEMON_URL).
export HOME=~
set -eux pipefail
mkdir -p ~/.bitcoin
cat > ~/.bitcoin/bitcoin.conf <<EOF
regtest=1
txindex=1
# ElectrumX (spesmilo, pinned by regtest.yml) requires Bitcoin Core >= 31
# with txospenderindex=1; the workflow fetches the latest Core (32.1).
txospenderindex=1
printtoconsole=1
rpcuser=doggman
rpcpassword=donkey
rpcallowip=127.0.0.1
zmqpubrawblock=tcp://127.0.0.1:29332
zmqpubrawtx=tcp://127.0.0.1:29333
fallbackfee=0.0002
[regtest]
rpcbind=0.0.0.0
rpcport=18554
EOF
rm -rf ~/.bitcoin/regtest
bitcoind -regtest -daemon
sleep 6
bitcoin-cli -regtest createwallet test_wallet
addr=$(bitcoin-cli -regtest getnewaddress)
bitcoin-cli -regtest generatetoaddress 150 $addr
tail -f ~/.bitcoin/regtest/debug.log

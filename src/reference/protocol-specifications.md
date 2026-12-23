# Protocol Specifications

Bitcoin Improvement Proposals (BIPs) implemented in BLVM. Consensus-critical behavior lives in **`blvm-consensus`** with tests, review, and **BLVM Specification Lock** proofs. See [Formal Verification](../consensus/formal-verification.md).

## Consensus-Critical BIPs

**Script Opcodes**:
- **BIP65** (CLTV, opcode 0xb1): Locktime validation (`blvm-consensus/src/script/`)
- **BIP112** (CSV, opcode 0xb2): Relative locktime via sequence numbers (`blvm-consensus/src/script/`)
- **BIP68**: Relative locktime sequence encoding (used by BIP112)

**Time Validation**:
- **BIP113**: Median time-past for CLTV timestamp validation (`blvm-consensus/src/block/mod.rs`)

**Transaction Features**:
- **BIP125** (RBF): Replace-by-fee with all 5 requirements (`blvm-consensus/src/mempool.rs`) with tests
- **BIP141/143** (SegWit): Witness validation, weight calculation, P2WPKH/P2WSH (`blvm-consensus/src/segwit.rs`)
- **BIP340/341/342** (Taproot): P2TR validation framework (`blvm-consensus/src/taproot.rs`)

## Network Protocol BIPs

- **BIP152**: Compact block relay - short transaction IDs, block reconstruction (see [Compact block relay (BIP152)](../protocol/overview.md#compact-blocks))
- **BIP157/158**: Client-side block filtering - GCS filter construction, integrated with network layer, works over all transports (see [BIP157/158](../protocol/overview.md#bip157-158))
- **BIP155** addrv2: Varint-length peer addresses (`addrv2`) on P2P wire ([serialization in **blvm-protocol `wire`**](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/wire/mod.rs), `deserialize_addrv2` / `serialize_addrv2`; node handling in **`blvm-node`** [protocol_adapter.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/network/protocol_adapter.rs), [wire_dispatch.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/network/wire_dispatch.rs))
- **BIP331**: Package relay - efficient transaction relay (see [Package Relay](../node/package-relay.md))

## Application-Level BIPs

- **BIP21**: Bitcoin URI scheme (`blvm-node/src/bip21.rs`)
- **BIP32/39/44**: HD wallets, mnemonic phrases, and standard derivation paths. The node does not hold wallets. Wallet RPCs are absent.
- **BIP70**: Payment protocol. The node publishes the peer frame. `blvm-payment` owns the state machine and the reply. `bip70-http` is off the default build.
- **BIP174**: PSBT. `analyzepsbt` is the `blvm-miniscript` override.
- **BIP350/351**: Bech32m for Taproot (P2TR) and Bech32 for SegWit (`blvm-protocol/src/address.rs`)

## Experimental Features

[UTXO commitments](../node/utxo-commitments.md), [Dandelion++](../node/privacy-relay.md), and sigop counting are in the shared release set on every platform. `rocksdb` is in the default Linux x86_64 and Windows base builds, and off the aarch64 and musl portable set. BIP119 CTV, the [Stratum V2 node demux](../node/mining-stratum-v2.md), `p2mr-delving`, and Quinn need an explicit compile-time feature.

- **Post-quantum proposals (opt-in, off by default):** **BIP 360 P2MR** (`OP_2 PUSH_32`, Bech32m `bc1z`/`tb1z`/`bcrt1z`), **Hashcover SHRINCS** (`OP_CHECKSHRINCS*`), **`shrincsnet`** custom signet, **Hashstone** (P-521 Schnorr tapscript), and **PANIC** (`CHECKSIGMUX`). See [Experimental post-quantum proposals](../consensus/post-quantum.md).

The full feature matrix is on [Release process: Build variants](../development/release-process.md#build-variants).


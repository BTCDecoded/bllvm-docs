# Protocol Layer Overview

The protocol layer (`blvm-protocol`) abstracts Bitcoin protocol for multiple variants and protocol evolution. It sits between the pure mathematical consensus rules ([blvm-consensus](../consensus/overview.md)) and the Bitcoin node implementation ([blvm-node](../node/overview.md)), supporting mainnet, testnet, testnet4, signet, and regtest. The experimental `shrincsnet` custom signet is a separate `--network` preset; see [Experimental post-quantum proposals](../consensus/post-quantum.md).

## Architecture Position

**Stack layer 3**: protocol abstraction between [blvm-consensus](../consensus/overview.md) and [blvm-node](../node/overview.md).

```
1. Orange Paper (mathematical foundation)
2. blvm-consensus (pure math implementation)
3. blvm-protocol (Bitcoin abstraction) ← THIS CRATE
4. blvm-node (full node implementation)
5. blvm-sdk (developer toolkit)
6. blvm-commons (governance tools; enforcement is off)
```

Full stack: [Stack overview](../architecture/system-overview.md).

## Protocol Variants

The protocol layer supports multiple Bitcoin network variants:

| Variant | Network Name | Magic (hex) | Default P2P | Default RPC (`blvm`) | Purpose |
|---------|--------------|-------------|-------------|----------------------|---------|
| **BitcoinV1** | mainnet | `f9beb4d9` | 8333 | 8332 | Production Bitcoin network |
| **Testnet3** | testnet | `0b110907` | 18333 | 18332 | Bitcoin test network |
| **Testnet4** | testnet4 | `1c163f28` | 48333 | 48332 | BIP94 test network |
| **Signet** | signet | `0a03cf40` | 38333 | 38332 | BIP325 default signet |
| **Regtest** | regtest | `fabfb5da` | 18444 | 18443 | Regression testing network |

`--network shrincsnet` selects a custom signet (magic `2dae4e98`, P2P `38333`) used for the experimental Hashcover / P2MR testbed. It is off the default network list and is documented on [Experimental post-quantum proposals](../consensus/post-quantum.md).

### Network Parameters

Each variant also defines genesis block hash, difficulty targets, halving interval (210,000 blocks), and feature activation heights ([SegWit](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki), [Taproot](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki)).


## Core Components

### Protocol Engine

`BitcoinProtocolEngine` in `blvm-protocol/src/lib.rs` holds the consensus proof, the protocol version, the network parameters, and the protocol config.

**Features**:
- Protocol variant selection
- Network parameter access
- Feature flag management
- Validation rule enforcement


### Network Messages

Supports Bitcoin P2P protocol messages:

**Core Messages**:
- `Version`, `VerAck` - Connection handshake
- `Addr`, `GetAddr` - Peer address management
- `Inv`, `GetData`, `NotFound` - Inventory management
- `Block`, `Tx` - Block and transaction relay
- `GetHeaders`, `Headers`, `GetBlocks` - Header synchronization
- `Ping`, `Pong` - Connection keepalive
- `MemPool`, `FeeFilter` - Mempool synchronization

**BIP152 (Compact Block Relay)**:
- `SendCmpct` - Compact block negotiation
- `CmpctBlock` - Compact block transmission
- `GetBlockTxn`, `BlockTxn` - Transaction reconstruction

**FIBRE Protocol**:
- `FIBREPacket` - High-performance relay protocol
- Packet format and serialization
- Performance optimizations

**Governance Messages**:
- Governance messages via P2P protocol
- Message format and routing
- Integration with governance system

**Commons Extensions**:
- `GetUTXOSet`, `UTXOSet` - [UTXO commitment protocol](../node/utxo-commitments.md)
- `GetFilteredBlock`, `FilteredBlock` - Spam-filtered blocks
- `GetBanList`, `BanList` - Distributed ban list sharing


### Service Flags

Service flags indicate node capabilities:

**Standard Flags**:
- `NODE_NETWORK` - Full node with all blocks
- `NODE_WITNESS` - SegWit support
- `NODE_COMPACT_FILTERS` - BIP157/158 support
- `NODE_NETWORK_LIMITED` - Pruned node

**Commons Flags**:
- `NODE_UTXO_COMMITMENTS` - UTXO commitment support
- `NODE_BAN_LIST_SHARING` - Ban list sharing
- `NODE_FIBRE` - FIBRE protocol support
- `NODE_DANDELION` - Dandelion++ privacy relay
- `NODE_PACKAGE_RELAY` - BIP331 package relay


### Validation Rules

Protocol-specific validation rules:

- **Size Limits**: Block (4MB), transaction (1MB), script (10KB)
- **Feature Flags**: [SegWit](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki), [Taproot](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki), RBF support
- **Fee Rules**: Minimum and maximum fee rates
- **DoS Protection**: Message size limits, address count limits


## Commons-Specific Extensions

### UTXO Commitments

Protocol messages for [UTXO set synchronization](../node/utxo-commitments.md):

- `GetUTXOSet` - Request UTXO set at specific height
- `UTXOSet` - UTXO set response with merkle proof


### Filtered Blocks

Spam-filtered block relay for efficient syncing:

- `GetFilteredBlock` - Request filtered block
- `FilteredBlock` - Filtered block with spam transactions removed


### Ban List Sharing

Distributed ban list management:

- `GetBanList` - Request ban list
- `BanList` - Ban list response with signatures


## BIP Support

### Compact block relay (BIP152) {#compact-blocks}

Short transaction IDs and block reconstruction (`SendCmpct`, `CmpctBlock`). See [Network messages](#network-messages) above.

### Client-side block filtering (BIP157/158) {#bip157-158}

GCS compact block filters and filter header chain. Node handlers and UTXO-commitment integration: [BIP158 in UTXO Commitments](../node/utxo-commitments.md#bip158-compact-block-filters).

Implemented Bitcoin Improvement Proposals:

- **BIP152**: Compact Block Relay: [above](#compact-blocks)
- **BIP157**: Client-side Block Filtering: [above](#bip157-158)
- **BIP158**: Compact Block Filters: [above](#bip157-158)
- **BIP173/350/351**: Bech32/Bech32m Address Encoding
- **BIP70**: Payment Protocol


## Protocol Evolution

The protocol layer supports protocol evolution:

- **Version Support**: Multiple protocol versions
- **Feature Management**: Enable/disable features based on version
- **Breaking Changes**: Track and manage protocol evolution
- **Backward Compatibility**: Maintain compatibility with existing nodes
- **Wire and transport**: P2P message formats and Bitcoin-compatible peer behavior live in **blvm-protocol**; the reference node delivers them over [transports](../node/transport-abstraction.md) (TCP by default; optional QUIC-based paths where features enable them). Treat **encrypted Bitcoin P2P (BIP324)** and other transport experiments as **build- and release-specific**, see **`blvm-protocol`** and **`blvm-node`** features and release notes rather than assuming one global default.

## Usage Example

```rust
use blvm_protocol::{BitcoinProtocolEngine, ProtocolVersion};

// Create a mainnet protocol engine
let engine = BitcoinProtocolEngine::new(ProtocolVersion::BitcoinV1)?;

// Get network parameters
let params = engine.get_network_params();
println!("Network: {}", params.network_name);
println!("Port: {}", params.default_port);

// Check feature support
if engine.supports_feature("segwit") {
 println!("SegWit is supported");
}
```

## Source

- [network_params.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/network_params.rs)
- [lib.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/lib.rs)
- [network.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/network.rs) (`NetworkMessage`), [wire/mod.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/wire/mod.rs) (command names and serialization)
- [service_flags.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/service_flags.rs)
- [validation.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/validation.rs)
- [commons.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/commons.rs) (message structs); [utxo_commitments/mod.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/utxo_commitments/mod.rs) (UTXO commitment protocol)
- [commons.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/commons.rs) (`GetFilteredBlockMessage`, `FilteredBlockMessage`)
- [commons.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/commons.rs) (`GetBanListMessage`, `BanListMessage`)
- [bip157.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/bip157.rs)
## See Also

- [Network Protocol](network-protocol.md) - Transport abstraction, wire framing, and message types
- [Protocol Specifications](../reference/protocol-specifications.md) - BIP implementations
- [Node Configuration](../node/configuration.md) - Configuring protocol variants

# UTXO Commitments

> **Layer**: Optional **node fast-sync** feature (`blvm-protocol` / `blvm-node`). Not part of Orange Paper consensus rules; see [Consensus overview](../consensus/overview.md).

> **Build**: `utxo-commitments` is in `blvm` default features (and in the release feature set on every platform). Enable at runtime via `[utxo_commitments]` in `blvm.toml`.

## Overview

UTXO Commitments allow a node to bootstrap from a verified UTXO set snapshot at a checkpoint height and sync forward while optionally replaying from genesis in the background. **Reported bandwidth savings depend on chain height, filter settings, and peer behavior**; measure on your deployment.

## Hybrid Sync & Serving Safety Gate

```mermaid
flowchart TD
    HDR["1. Verify header chain<br/>real proof-of-work + tip height"]
    PEERS["2. Query diverse peers<br/>ASN + /24 limits; silent peers count against agreement"]
    PIN["3. Check commitment<br/>Bitcoin Core AssumeUTXO hash pin + supply <= subsidy ceiling"]
    DL["4. Download full UTXO set<br/>recompute Merkle root &amp; MuHash locally"]
    FWD["5. Sync forward to tip<br/>full validation from checkpoint"]
    SERVE["6. Tip cross-check<br/>require >= 1 matching tip reply before serving snapshots"]
    BG["7. Hybrid background replay from genesis<br/>alert &amp; halt serving immediately on mismatch"]
    HDR --> PEERS --> PIN --> DL --> FWD --> SERVE --> BG
```

## Security Invariants

`blvm-protocol` (`0.1.58+`) and `blvm-node` (`0.2.0+`) enforce the following checks before accepting or serving a UTXO commitment:

- **Default mode is `Hybrid`:** Fast bootstrap is paired with background verification from genesis rather than blind peer trust.
- **Real proof-of-work:** Header chains that fail real PoW verification are rejected before checkpoint selection.
- **Core AssumeUTXO pinning:** Mainnet snapshots are pinned against Bitcoin Core AssumeUTXO hashes.
- **Download and recompute:** The node downloads the full UTXO set and recomputes the UTXO Merkle root (and folds coins into MuHash) before accepting the commitment.
- **Supply ceiling:** Total committed value must not exceed the cumulative block subsidy schedule at the checkpoint height.
- **Strict peer diversity & silence accounting:** Commitment peers are capped per ASN and per `/24` subnet, and silent/non-responding peers count against consensus agreement rather than inflating the ratio.
- **Guarded snapshot serving:** A node refuses to serve a UTXO set when storage has no chain, requires at least one matching tip cross-check reply before serving a downloaded snapshot, and alerts and stops serving immediately if tip cross-check or background genesis replay disagrees.

## Merkle Tree Implementation

### Sparse Merkle Tree

- **Incremental Updates**: Insert/remove UTXOs without full tree rebuild
- **Proof Generation**: Merkle inclusion proofs for individual UTXOs
- **Root Calculation**: Deterministic SHA-256 root over the live UTXO set

```rust
use blvm_protocol::utxo_commitments::{UtxoMerkleTree, UtxoCommitment};
use blvm_consensus::types::{OutPoint, UTXO};

let mut tree = UtxoMerkleTree::new()?;
let outpoint = OutPoint { hash: [1; 32], index: 0 };
let utxo = UTXO { value: 1000, script_pubkey: vec![].into(), height: 0, is_coinbase: false };
tree.insert(outpoint, utxo)?;
let commitment = tree.generate_commitment(block_hash, height);
```

## Peer Consensus Protocol

Diverse peers must agree on a UTXO commitment before fast sync uses it. Peer selection, ASN/`/24` bounds, silent-peer handling, and checkpoint margin are detailed on [Peer consensus](peer-consensus.md).

## Spam Filtering Integration

UTXO commitments can pair with [Spam Filtering](spam-filtering.md) during forward sync (`blvm-protocol/src/utxo_commitments/initial_sync.rs`):

- All transactions are processed so **inputs are always removed** (preserving UTXO consistency).
- Optional output filtering reduces ongoing relay bandwidth in deployments that configure it.

## BIP158 Compact Block Filters

BIP158 compact block filters support light clients and integrate with filtered block serving.

- **Protocol (algorithm)**: `blvm-protocol/src/bip158.rs`, `blvm-protocol/src/bip157.rs`
- **Node (handlers)**: `blvm-node/src/network/bip157_handler.rs`, `blvm-node/src/network/filter_service.rs`
- **Parameters**: Golomb-Rice `P = 19`, range multiplier `M = 784,931` (~1 in `M` false positive rate); filter header checkpoints every 1,000 blocks per BIP157.
- **Contents**: Spendable output `scriptPubKey`s and spent input `scriptPubKey`s (empty scripts and `OP_RETURN` outputs excluded), hashed via SipHash-2-4 keyed by the first 16 bytes of the block hash into `[0, N * 784931)`.

## Verification Levels

1. **Minimal**: Peer consensus only
2. **Standard**: Peer consensus + PoW + AssumeUTXO pin + supply ceiling + local root recomputation
3. **Paranoid**: All Standard checks + mandatory background genesis verification

## Network Integration

Works over both **TCP** and **Iroh/QUIC** via the [transport abstraction](transport-abstraction.md).

Wire messages: `GetUTXOSet`, `UTXOSet`, `GetFilteredBlock`, `FilteredBlock`.

## Configuration

### Sync Modes

- **`Hybrid` (default)**: Bootstrap from a verified checkpoint UTXO set and verify from genesis in the background.
- **`Genesis`**: Full sync from genesis with no peer snapshot trust.
- **`PeerConsensus`**: Bootstrap from peer-agreed checkpoint without background genesis replay.

```toml
[utxo_commitments]
sync_mode = "Hybrid"           # "Hybrid" (default), "Genesis", or "PeerConsensus"
verification_level = "Standard" # "Minimal", "Standard", or "Paranoid"

[utxo_commitments.consensus]
min_peers = 5
target_peers = 10
consensus_threshold = 0.8
max_peers_per_asn = 2
safety_margin = 2016

[utxo_commitments.spam_filter]
min_value = 546 # dust threshold (satoshis)
min_fee_rate = 1 # sat/vB
```

## Formal Verification

`blvm-protocol` carries `blvm-spec-lock` contracts on Merkle tree operations, commitment generation, verification checks, and peer consensus thresholds. See [Formal Verification](../consensus/formal-verification.md) for what a passing Z3 check covers.

## Usage

```rust
use blvm_protocol::utxo_commitments::{InitialSync, update_commitments_after_block};

let sync = InitialSync::new(config);

// Downloads and verifies the checkpoint commitment and full UTXO set before accepting
let commitment = sync.execute_initial_sync(
    peers,
    header_chain,
    network_client,
).await?;

// Apply subsequent blocks incrementally
update_commitments_after_block(&mut utxo_tree, block, height)?;
```

## Source

- [blvm-protocol/src/utxo_commitments/](https://github.com/BTCDecoded/blvm-protocol/tree/main/src/utxo_commitments/) (`mod.rs`, `merkle_tree.rs`, `peer_consensus.rs`, `initial_sync.rs`, `verification.rs`, `config.rs`, `network_integration.rs`)
- [blvm-protocol/src/bip158.rs](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/bip158.rs)
- [blvm-node/src/network/utxo_commitments_client.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/network/utxo_commitments_client.rs)

## See Also

- [IBD UTXO engine](ibd-engine.md)
- [Peer Consensus Protocol](peer-consensus.md)
- [Spam Filtering](spam-filtering.md)
- [Storage Backends](storage-backends.md)
- [Formal Verification](../consensus/formal-verification.md)

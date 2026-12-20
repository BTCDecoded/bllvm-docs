# Glossary

Key terms and concepts used throughout the BLVM documentation.

## BLVM Components

**BLVM** (Bitcoin Low-Level Virtual Machine) - Compiler-like infrastructure for Bitcoin implementations. See [Introduction](../introduction.md#what-is-blvm) and [compiler-like architecture](#compiler-like-architecture).

**Orange Paper** - Normative mathematical specification of Bitcoin consensus (the reference IR for BLVM). Canonical edition: [thebitcoincommons.org/orange-paper.html](https://thebitcoincommons.org/orange-paper.html) (overview hub); auditable rule register: [spec.html](https://thebitcoincommons.org/spec.html). This book: [Orange Paper](orange-paper.md). See [compiler-like architecture](#compiler-like-architecture).

**Specification tiers** - Observable classes on the Orange Paper rules: T1 mainnet consensus, T2 alternative-network consensus, T3a P2P wire interoperability, T3b relay and mempool policy, T4 inactive proposals and optional extensions, T5 derived theorems and scaffolding. Defined in [blvm-spec TIERS.md](https://github.com/BTCDecoded/blvm-spec/blob/main/TIERS.md) and published at [thebitcoincommons.org/tiers.html](https://thebitcoincommons.org/tiers.html). Not the governance action tiers. See [Orange Paper: Specification tiers](orange-paper.md#specification-tiers).

**Optimization Passes** - Runtime optimizations in [blvm-consensus](../consensus/overview.md) (constant folding, SIMD, etc.). See [Optimization passes](../consensus/overview.md#optimization-passes).

**blvm-primitives** - Shared foundation crate: Bitcoin types, serialization, crypto, opcodes, constants. Used by blvm-consensus and blvm-protocol; consensus re-exports for API compatibility. See [API Index](api-index.md#foundation-blvm-primitives).

**blvm-consensus** - Optimized mathematical implementation of Bitcoin consensus rules with [formal verification](../consensus/formal-verification.md). Builds on **blvm-primitives**; block/script logic in `block/` and `script/` submodules. See [Consensus Overview](../consensus/overview.md).

**blvm-protocol** - Protocol abstraction layer for multiple Bitcoin variants (mainnet, testnet, regtest) while maintaining consensus compatibility. Uses **blvm-primitives**. See [Protocol Overview](../protocol/overview.md).

**blvm-node** - Bitcoin node implementation with [storage](../node/storage-backends.md), [networking](../node/transport-abstraction.md), [RPC](../node/rpc-api.md), and [mining](../node/mining.md) capabilities. Intended as the reference full node; treat production deployment like any consensus-adjacent system (hardening, monitoring, [System Status](https://github.com/BTCDecoded/.github/blob/main/SYSTEM_STATUS.md)). See [Node Overview](../node/overview.md).

**blvm-sdk** - Developer toolkit: [governance primitives](../governance/overview.md), [node module authoring](../sdk/module-development.md) (macros, `run_module!`, `node` feature), [composition](../architecture/module-system.md), and CLI tools (keygen, sign, compose, etc.). See [SDK Overview](../sdk/overview.md).

## Governance

**Bitcoin Commons** - The specification and the governance model. The specification is the Orange Paper. BLVM is one implementation of that spec. See [Governance Overview](../governance/overview.md).

**5-Tier Governance Model** - Constitutional governance system with graduated signature thresholds ([[gov:tier_1_signatures]] to [[gov:layer_1_signatures]]) and review periods ([[gov:tier_1_review_days]] days to [[gov:layer_1_consensus_review_days]] days on constitutional layers) based on change impact. See [Layer-Tier Model](../governance/layer-tier-model.md).

**Forkable Governance** - Governance rules can be forked by users if they disagree with decisions, creating exit competition and preventing capture. See [Governance Fork](../governance/governance-fork.md).

**Cryptographic Enforcement** - The written schedule says a governance action carries maintainer signatures. That check is Designed and is not on. The keys are test keys. See [Keyholder Procedures](../governance/keyholder-procedures.md).


## Technical Concepts

### Verification and cryptography {#verification-and-cryptography}

**BLVM Specification Lock**: Z3 checks spec-locked Rust functions against Orange Paper contracts. Lean checks that an Orange Paper sentence is a theorem of the spec model and does not check the Rust. See [Formal Verification](../consensus/formal-verification.md).

**Orange Paper (primary spec)**: Normative mathematical specification; audit surface for mathematicians independent of any implementation language. Not generated from code.

**Differential testing**: Empirical cross-check of BLVM vs Bitcoin Core (and `libbitcoinkernel` in Phase 2). Complements spec-lock; full-chain runs are operator-driven. See [Differential Testing](../development/differential-testing.md).

**Constant-time (secret-path crypto)**: Side-channel discipline in **`blvm-secp256k1`** for signing and secret scalars; consensus verify paths use public data only. [timing policy](https://github.com/BTCDecoded/blvm-secp256k1/blob/main/TIMING.md). Distinct from spec-lock.

**Proofs Locked to Code** - Spec-lock proofs live with the functions they verify; code changes require proof updates. See [Formal Verification](../consensus/formal-verification.md).

**Spec Drift Detection** - Automated detection when implementation code diverges from the [Orange Paper](orange-paper.md) mathematical specification.

### Compiler-Like Architecture {#compiler-like-architecture}

The [Orange Paper](orange-paper.md) is the spec (IR); [blvm-consensus](../consensus/overview.md) is the implementation, **validated against** that spec through tests, review, and [BLVM Specification Lock](../consensus/formal-verification.md). [Optimization passes](../consensus/overview.md#optimization-passes) optimize the implementation. No code is generated from the IR. See [Stack overview](../architecture/system-overview.md).

**Process Isolation** - [Module system](../architecture/module-system.md) design where each module runs in a separate process with isolated memory, preventing failures from propagating to the base node.

**IPC** (Inter-Process Communication) - Communication mechanism between modules and the node using Unix domain sockets with length-delimited binary messages. See [Module IPC Protocol](../architecture/module-ipc-protocol.md).

## Storage & Networking

**Storage Backends** - Database backends for blockchain data. **`database_backend = auto`** selects by build features (heed3 when enabled, then RocksDB, then redb). `sled` is a retired empty feature and does not open a store. See [Storage Backends](../node/storage-backends.md) and [Configuration Reference](configuration-reference.md).

**Pruning** - Storage optimization that removes old block data while keeping the UTXO set. Configurable to keep last N blocks.

**Transport Abstraction** - Unified abstraction supporting multiple transport protocols: **TCP** (default, Bitcoin P2P compatible) and **Iroh/QUIC** (experimental). See [Transport Abstraction](../node/transport-abstraction.md).

**Network Variants** - Bitcoin network types: **mainnet**, **testnet**, **testnet4**, **signet**, and **regtest**. `BitcoinV1` and `Testnet3` are aliases the file accepts. The binary writes the five names.

**IBD engine** - Age-tiered UTXO store during initial sync. See [IBD UTXO engine](../node/ibd-engine.md).

**admin_tokens** - RPC Bearer tokens with permission to call admin methods (`getblocktemplate`, `submitblock`, destructive control). Tokens in `tokens` alone are read-only unless also listed here. **`[rpc_auth].password`** (HTTP Basic) is registered as admin when set.

**HTTP Basic RPC** - `Authorization: Basic` using **`[rpc_auth].username`** / **`password`**. Used by ckpool and Bitcoin Core-style tools; bind RPC to loopback when using Basic auth.

**ckpool** - Solo mining pool software that talks to the node over JSON-RPC (HTTP Basic). See [Mining Integration](../node/mining.md#ckpool-solo-bitaxe-stratum-v1).

**Core drop-in** - Import a synced Bitcoin Core datadir into BLVM’s native store at `<datadir>/blvm/` (requires a build with `rocksdb`, which is a default feature). Stop Core before migrate. See [Storage Backends: Bitcoin Core drop-in](../node/storage-backends.md#bitcoin-core-drop-in-migrate-on-start).

**Consensus Rules** - Mathematical rules that all Bitcoin nodes must follow to maintain network consensus. Defined in the [Orange Paper](orange-paper.md) and implemented in [blvm-consensus](../consensus/overview.md).

**BIP** (Bitcoin Improvement Proposal) - Standards for Bitcoin protocol changes. BLVM implements numerous BIPs including BIP30, BIP34, BIP66, BIP90, BIP147, BIP141/143, BIP340/341/342. See [Protocol Specifications](protocol-specifications.md).

**SegWit** (Segregated Witness) - [BIP141/143](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki) implementation separating witness data from transaction data, enabling transaction malleability fixes and capacity improvements.

**Taproot** - [BIP340/341/342](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki) implementation providing Schnorr signatures, Merkle tree scripts, and improved privacy.

**RBF** (Replace-By-Fee) - BIP125 implementation allowing transaction replacement with higher fees before confirmation.

## Development

**Module System** - [Process-isolated system](../architecture/module-system.md) supporting optional features ([Lightning](../modules/lightning.md), [merge mining](../node/mining-stratum-v2.md), privacy enhancements) without affecting consensus or base node stability.

**Module Manifest** (`module.toml`) - Configuration file defining module metadata, capabilities, dependencies, and entry point.

**Capabilities** - Permissions system for modules. Capabilities use snake_case in `module.toml` and map to `Permission` enum variants. Core capabilities include: `read_blockchain`, `read_utxo`, `read_chain_state`, `subscribe_events`, `send_transactions`, `read_mempool`, `read_network`, `network_access`, `read_lightning`, `read_payment`, `read_storage`, `write_storage`, `manage_storage`, `read_filesystem`, `write_filesystem`, `manage_filesystem`, `register_rpc_endpoint`, `manage_timers`, `report_metrics`, `read_metrics`, `discover_modules`, `publish_events`, `call_module`, `register_module_api`. See [Permission System](../architecture/module-system.md#permission-system) for complete list.

**RPC** (Remote Procedure Call) - [JSON-RPC 2.0 interface](../node/rpc-api.md) for interacting with the node. Methods follow conventions widely used by Bitcoin node RPC documentation.

## Governance Status

**Governance activation** - Governance rules are not yet activated; test keys are used. When activated, real cryptographic keys and keyholder onboarding enforce governance. The system is experimental until then. See [System Status](https://github.com/BTCDecoded/.github/blob/main/SYSTEM_STATUS.md).

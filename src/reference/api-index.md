# API Index

Quick reference and cross-references to all BLVM APIs across the ecosystem.

## Complete API Documentation

API reference in this book (hosted at [docs.btcdecoded.org/blvm](https://docs.btcdecoded.org/blvm)):

- **JSON-RPC errors:** [JSON-RPC error reference](rpc-errors.md)
- **[blvm-primitives](#foundation-blvm-primitives)** - Foundation crate: types, serialization, crypto, opcodes, constants (shared by consensus and protocol; blvm-consensus re-exports for API compatibility)
- **[blvm-consensus](#consensus-layer-blvm-consensus)** - Consensus layer APIs (transaction validation, block validation, script execution)
- **[blvm-protocol](#protocol-layer-blvm-protocol)** - Protocol abstraction layer APIs (network variants, message handling)
- **[blvm-node](#node-implementation-blvm-node)** - Node implementation APIs (storage, networking, RPC, modules)
- **[blvm-sdk](#developer-sdk-blvm-sdk)** - Developer SDK APIs (governance primitives, composition framework)

For full Rust type/signature documentation, build `cargo doc --open` in each crate repository.

## Quick Reference by Component

### Foundation (blvm-primitives)

Shared types, serialization, and crypto live in **blvm-primitives**. **blvm-consensus** depends on primitives and re-exports many types; **blvm-protocol** and **blvm-node** use those types through the Cargo dependency graph on consensus and protocol crates, not ad hoc duplicated definitions.

**Key areas:** types (Transaction, Block, BlockHeader, UTXO, Script, etc.), serialization, cryptographic operations, opcodes, constants.

**Documentation:** See [Consensus Overview](../consensus/overview.md) and [Stack overview](../architecture/system-overview.md).

### Consensus Layer (blvm-consensus)

Block and script logic live in the `block/` and `script/` submodules (directories), not single files. Canonical types and crypto are in blvm-primitives and re-exported by consensus.

**Core Functions** (Orange Paper spec names): full catalog: [Consensus function catalog](#consensus-function-catalog-orange-paper-names) below.

- `CheckTransaction` - Validate transaction structure and signatures
- `ConnectBlock` - Validate and connect block to chain
- `EvalScript` - Execute Bitcoin script
- `VerifyScript` - Verify script execution results

**Note**: These are Orange Paper mathematical specification names (PascalCase). The Rust API uses `ConsensusProof` struct methods (see [API Usage Patterns](#api-usage-patterns) below).

**Key Types:**
- `Transaction`, `Block`, `BlockHeader`
- `UTXO`, `OutPoint`
- `Script`, `ScriptOpcode`
- `ValidationResult`

**Documentation:** See [Consensus Overview](../consensus/overview.md) and [Formal Verification](../consensus/formal-verification.md).

#### Consensus function catalog (Orange Paper names)

Reference list for contributors and spec readers. Rust paths: [blvm-consensus](https://github.com/BTCDecoded/blvm-consensus).

| Category | Functions |
|----------|-----------|
| **Transaction validation** | `CheckTransaction`, `CheckTxInputs`, `EvalScript`, `VerifyScript` |
| **Block validation** | `ConnectBlock`, `ApplyTransaction`, `CheckProofOfWork`, `ShouldReorganize` |
| **Economic model** | `GetBlockSubsidy`, `TotalSupply`, `GetNextWorkRequired` |
| **Mempool protocol** | `AcceptToMemoryPool`, `IsStandardTx`, `ReplacementChecks` |
| **Mining protocol** | `CreateNewBlock`, `MineBlock`, `GetBlockTemplate` |
| **SegWit / Taproot** | Witness weight, P2TR validation (see `segwit.rs`) |

### Protocol Layer (blvm-protocol)

**Core Abstractions:**
- `BitcoinProtocolEngine` - Protocol engine for network variants
- `NetworkMessage` - P2P message types
- `ProtocolVersion` - Network variant (BitcoinV1, Testnet3, Testnet4, Signet, Regtest)

**Key Types:**
- `NetworkMessage`, `MessageType`
- `PeerConnection`, `ConnectionState`
- `BlockTemplate` (for mining)

**Documentation:** See [Protocol Overview](../protocol/overview.md) and [Network Protocol](../protocol/network-protocol.md).

### Node Implementation (blvm-node)

#### Node API

**Main Node Type:**
- `Node` - Main node orchestrator

**Key Methods:**
- `Node::new(protocol_version: Option<ProtocolVersion>) -> Result<Self>` - Create new node
- `Node::start() -> Result<()>` - Start the node
- `Node::stop() -> Result<()>` - Stop the node gracefully

#### Module System API

**NodeAPI Trait** - Interface for modules to query node state:

```rust
pub trait NodeAPI {
 async fn get_block(&self, hash: &Hash) -> Result<Option<Block>, ModuleError>;
 async fn get_block_header(&self, hash: &Hash) -> Result<Option<BlockHeader>, ModuleError>;
 async fn get_transaction(&self, hash: &Hash) -> Result<Option<Transaction>, ModuleError>;
 async fn has_transaction(&self, hash: &Hash) -> Result<bool, ModuleError>;
 async fn get_chain_tip(&self) -> Result<Hash, ModuleError>;
 async fn get_block_height(&self) -> Result<u64, ModuleError>;
 async fn get_utxo(&self, outpoint: &OutPoint) -> Result<Option<UTXO>, ModuleError>;
 async fn subscribe_events(&self, event_types: Vec<EventType>) -> Result<Receiver<ModuleMessage>, ModuleError>;
 // … plus P2P serve denylists, get_sync_status, ban_peer, maintenance mode: see trait.
}
```

The full **`NodeAPI`** surface includes **events** (`subscribe_events`) and **targeted writes** for P2P policy (block/tx `getdata` denylists), **sync status**, **peer ban**, and **maintenance mode**; see [Module development](../sdk/module-development.md#querying-node-data).

**Event Types:** Catalog of shared **`EventType`** variants (not every module emits every type: see [module pages](../modules/overview.md)).
- `EventType::NewBlock` - New block connected to chain
- `EventType::NewTransaction` - New transaction in mempool
- `EventType::BlockDisconnected` - Block disconnected (chain reorg)
- `EventType::ChainReorg` - Chain reorganization occurred

**Mining Events:**
- `EventType::BlockMined`, `EventType::BlockTemplateUpdated`, `EventType::MiningDifficultyChanged`

**Network Events:**
- `EventType::PeerConnected`, `EventType::PeerDisconnected`, `EventType::PeerBanned`, `EventType::PeerUnbanned`, `EventType::MessageReceived`, `EventType::MessageSent`

**Module Lifecycle Events:**
- `EventType::ModuleLoaded`, `EventType::ModuleUnloaded`, `EventType::ModuleCrashed`, `EventType::ModuleDiscovered`, `EventType::ModuleInstalled`, `EventType::ModuleUpdated`, `EventType::ModuleRemoved`

**Module-defined events:** `EventType::ModuleEvent`. Payment, channel, share, governance, and route names are reserved node slots (`Reserved*`) since `blvm-node` e292087; nothing publishes them.

**And many more.** For complete list, see [EventType enum](https://github.com/BTCDecoded/blvm-node/blob/main/src/module/traits.rs) and [Event System](../architecture/module-system.md#event-system).

**ModuleContext** - Context provided to modules:

```rust
pub struct ModuleContext {
 pub module_id: String,
 pub socket_path: String,
 pub data_dir: String,
 pub config: HashMap<String, String>,
}
```

**Documentation:** See [Building modules](../sdk/module-development.md) for complete module API details.

#### RPC API

**RPC Methods:** JSON-RPC methods aligned with widely documented Bitcoin node APIs. The names in `CORE_RPC_METHODS` are listed in [RPC API Reference](../node/rpc-api.md#available-methods). Module-loaded methods (mesh, miniscript overrides) register at runtime.

**Key categories (summary: not exhaustive):**
- **Blockchain / raw tx / mempool / network / mining / control**: Core parity surface (`getblockchaininfo`, `sendrawtransaction`, `getblocktemplate`, `generatetoaddress`, …)
- **Module lifecycle**: `loadmodule`, `unloadmodule`, `listmodules`, `getmoduleclispecs`, `runmodulecli` (**admin**; local discovery; optional **`[modules].marketplace_fetch_enabled`** for remote fetch via `blvm-marketplace`)
- **Mesh** (requires `blvm-mesh` loaded): `meshsendpacket`, `meshpollreceived`, `meshquoteroute`, `meshrequesthopinvoice`
- **Miniscript overrides** (requires `blvm-miniscript`): `getdescriptorinfo`, `analyzepsbt`
- **Payment verification** (compile-time `bip70-http` / `ctv`; platform-dependent): `verifyonchainpayment`, `verifyonchainpaymentbytx`, `verifycovenantproof`, `createpaymentrequest`
- **REST `/api/v1/*`**: separate server; enable with **`[rest_api].enabled`** (`rest-api` feature; see [REST API](../node/rpc-api.md#rest-api))

**Documentation:** See [RPC API Reference](../node/rpc-api.md).

#### Storage API

**Storage Trait:**
- `Storage` - Storage backend interface

**Key Methods:**
- `get_block(&self, hash: &Hash) -> Result<Option<Block>>`
- `get_block_header(&self, hash: &Hash) -> Result<Option<BlockHeader>>`
- `get_utxo(&self, outpoint: &OutPoint) -> Result<Option<UTXO>>`
- `get_chain_tip(&self) -> Result<Hash>`
- `get_block_height(&self) -> Result<u64>`

**Backends:** Selected by `database_backend` (default `auto` resolves by build features: `heed3` when enabled, then `rocksdb`, then `redb`). See [Storage Backends](../node/storage-backends.md) and [Configuration Reference](configuration-reference.md).

**Documentation:** See [Storage Backends](../node/storage-backends.md) and [Node Configuration](../node/configuration.md#storage-backends).

### Developer SDK (blvm-sdk)

#### Module authoring (`node` feature)

- **Crate:** [blvm-sdk](../sdk/api-reference.md) (feature **`node`**); procedural macros in **[blvm-sdk-macros](https://github.com/BTCDecoded/blvm-sdk/tree/main/crates/blvm-sdk-macros)** (`#[module]`, `#[command]`, `#[rpc_method]`, `#[on_event]`, `#[config]`, `#[migration]`, etc.).
- **Entry:** `blvm_sdk::module::prelude::*`, **`run_module!`**, **`run_module_main!`**, `ModuleBootstrap`, `ModuleDb`, `InvocationContext`.
- **Documentation:** [Building modules](../sdk/module-development.md#sdk-declarative-style-recommended), [hello-module example](https://github.com/BTCDecoded/blvm-sdk/tree/main/examples/hello-module).

#### Governance Primitives

**Core Types:**
- `GovernanceKeypair` - Keypair for signing
- `PublicKey` - Public key (secp256k1)
- `Signature` - Cryptographic signature
- `GovernanceMessage` - Message types (Release, ModuleApproval, BudgetDecision)
- `Multisig` - Threshold signature configuration

**Functions:**
- `sign_message(secret_key: &SecretKey, message: &[u8]) -> GovernanceResult<Signature>`
- `verify_signature(signature: &Signature, message: &[u8], public_key: &PublicKey) -> GovernanceResult<bool>`

**Documentation:** See [SDK API Reference](../sdk/api-reference.md#governance-primitives).

#### Composition Framework

**Core Types:**
- `ModuleRegistry` - Module discovery and management
- `NodeComposer` - Node composition from modules
- `ModuleLifecycle` - Module lifecycle management
- `NodeSpec`, `ModuleSpec` - Composition specifications

**Documentation:** See [SDK API Reference](../sdk/api-reference.md#composition-framework).

## API Usage Patterns

### Consensus Validation

```rust
use blvm_consensus::{ConsensusProof, Transaction, Block};

// Create consensus proof instance
let proof = ConsensusProof::new();

// Validate transaction
let result = proof.validate_transaction(&tx)?;

// Validate and connect block
let (result, new_utxo_set) = proof.validate_block(&block, utxo_set, height)?;
```

**Alternative**: Direct module functions are also available:
```rust
use blvm_consensus::{transaction, block, types::*};

// Validate transaction using direct module function
let result = transaction::check_transaction(&tx)?;

// Connect block using direct module function
let (result, new_utxo_set, _undo_log) = block::connect_block(
 &block,
 &witnesses,
 utxo_set,
 height,
 None,
 network_time,
 network,
)?;
```

### Protocol Abstraction

```rust
use blvm_protocol::{BitcoinProtocolEngine, ProtocolVersion};

// Create protocol engine for testnet
let engine = BitcoinProtocolEngine::new(ProtocolVersion::Testnet3)?;
```

### Building modules

```rust
use blvm_node::module::traits::NodeAPI;

// In module code, use NodeAPI trait through IPC
let block = node_api.get_block(&hash).await?;
let tip = node_api.get_chain_tip().await?;
```

### Governance Operations

```rust
use blvm_sdk::{GovernanceKeypair, GovernanceMessage, Multisig};

// Generate keypair and sign message
let keypair = GovernanceKeypair::generate()?;
let message = GovernanceMessage::Release { version, commit_hash };
let signature = sign_message(&keypair.secret_key_bytes(), &message.to_signing_bytes())?;
```

## API Stability

**Stable APIs:**
- Consensus layer (`blvm-consensus`) - Stable API; validated with tests and spec-lock proofs
- Protocol layer (`blvm-protocol`) - Stable, Bitcoin-compatible
- Node storage APIs - Stable

**Development APIs:**
- Module system APIs - Stable interface; implementation evolves with releases
- Composition framework - Active development
- Experimental features - Subject to change

## Error Handling

All APIs use consistent error types:
- `blvm_consensus::ConsensusError` - Consensus validation errors
- `blvm_protocol::ProtocolError` - Protocol layer errors
- `blvm_node::module::ModuleError` - Module system errors
- `blvm_sdk::GovernanceError` - Governance operation errors

## See Also

- [SDK API Reference](../sdk/api-reference.md) - Detailed SDK documentation
- [Building modules](../sdk/module-development.md) - Module API usage
- [RPC API Reference](../node/rpc-api.md) - RPC method documentation
- [Configuration Reference](configuration-reference.md) - Configuration APIs

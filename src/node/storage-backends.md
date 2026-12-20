# Storage Backends

## Overview

Persistent node storage is split between an **embedded key-value engine** (headers, chainstate metadata, UTXO store, indexes, and 24-byte flat-file locators) and **flat append-only files** (raw block bodies `blkNNNNN.dat`, undo logs `revNNNNN.dat`, and the IBD age-tiered UTXO engine under `ibd_engine/`).

When `database_backend = "auto"` (the default), the embedded KV engine is chosen by **build features** via `default_backend()`—not by host OS. **heed3 (LMDB)** wins when compiled in, followed by **RocksDB**, then **redb**. **`blvm` and `blvm-node` default features enable `heed3` and `rocksdb`**. `redb` stays opt-in. A default build still resolves `auto` → **`heed3`**, because heed3 is compiled in. aarch64 and musl release builds leave `rocksdb` off and also resolve `auto` → **`heed3`**.

The three engines are isolated inside one crate, **`blvm-storage-fence`** (`blvm-node/crates/blvm-storage-fence`). It is the only crate that depends on `heed3`, `redb`, and `rocksdb`. TidesDB was removed in `blvm-node` `6dd5964`, and `sled` was dropped from `blvm-storage-fence` (`sled = []` remains only as an empty compatibility feature in `blvm-node/Cargo.toml`).

## On-disk `<data_dir>` layout

```mermaid
flowchart LR
    DIR["&lt;data_dir&gt;/"]
    KV["heed3/ (or rocksdb/, redb/)<br/>Headers, chainstate, indexes,<br/>24B BLVF/BLVR flat-file locators"]
    FLAT["blkNNNNN.dat &amp; revNNNNN.dat<br/>Raw block bodies &amp; undo logs<br/>(batched fdatasync + CRC32 + DONTNEED)"]
    ENG["ibd_engine/<br/>utxo_table.bin, seg_*.dat,<br/>.commit_a / .commit_b, WAL"]
    META["Runtime files<br/>.cookie (0600), mempool.dat,<br/>blvm_meta/ (Core migration)"]
    DIR --> KV
    DIR --> FLAT
    DIR --> ENG
    DIR --> META
```

- **Flat block & undo files (`blkNNNNN.dat` / `revNNNNN.dat`):** Block bodies and undo logs stream to flat segment files with `POSIX_FADV_DONTNEED` page-cache eviction and SIMD-accelerated IEEE CRC32 checks. Every batch calls `fdatasync` before LMDB commits its 24-byte `BLVF`/`BLVR` locator (`file_no`, `offset`, `len`, `crc32`).
- **Open-time repair & prune reclamation:** On startup, `BlockStore` audits the newest 2,000 `BLVF` and `BLVR` locators against file bounds and CRC32. After pruning (and at startup), older unreferenced `blk`/`rev` segment files are unlinked automatically while the active append segment stays intact.

## Supported Backends

| Backend | `auto` rank | Production | Core migrate | Notes |
|---------|-------------|------------|--------------|-------|
| **heed3** (LMDB) | 1st (default and release builds) | Yes | No | `{datadir}/heed3/`; needs `liblmdb` |
| **rocksdb** | 2nd | Yes | **Yes** | Default `rocksdb` feature; needs `libclang`. Off `minimal`, aarch64, and musl release builds |
| **redb** | 3rd | Yes | No | Opt-in `redb` feature; pure Rust |

### heed3 (LMDB `mdb.master3`)

**heed3** wraps LMDB with MVCC concurrent readers (`WithoutTls` read transactions). **Default backend** when `database_backend = "auto"` in standard builds (`heed3` feature enabled):

- **MVCC**: Many concurrent read transactions; single writer (LMDB model)
- **rkyv UTXO encoding**: Zero-copy field access from mmap'd pages (`storage/rkyv_codec.rs`, `storage/utxo_value_codec.rs`)
- **Build**: Requires system `liblmdb` (bundled/static in musl builds)
- **Data directory**: `{datadir}/heed3/`
- **Feature**: `heed3` (enabled in default `blvm` / `blvm-node` features)

An unset LMDB map is 70% of free disk, clamped from 48 GiB to 4 TiB. An existing `data.mdb` is opened at least at that file's size plus 128 GiB of headroom, still capped at 4 TiB. `dbcache_mb` does not set the map. `map_size_mb` or `BLVM_HEED3_MAP_SIZE_MB` sets a fixed cap.

```toml
[storage]
database_backend = "heed3"

[storage.heed3]
max_readers = 512
```

**Existing RocksDB datadir:** `auto` on a tree that already has `{datadir}/rocksdb/` does not migrate it. Use a fresh datadir for `heed3`, or set `database_backend = "rocksdb"` to keep the existing store.

### rocksdb (default; Core migration)

**RocksDB** is in the `blvm` and `blvm-node` default features. `auto` still opens heed3 when both are compiled. Use `database_backend = "rocksdb"` to keep a RocksDB store. Core LevelDB import needs this feature. Linux x86_64 and Windows base release builds include it. aarch64, musl, `minimal`, and the Nix package leave it off.

- **Build**: Requires system `libclang` / LLVM for `librocksdb-sys`
- **Feature**: `rocksdb` (default; off `minimal`)
- **Note**: `rocksdb` and `erlay` features are mutually exclusive in this tree.

### redb (pure Rust)

**redb** is a pure-Rust ACID embedded database with no C dependencies. `auto` selects it when `heed3` and `rocksdb` are absent from the build, or when you set `database_backend = "redb"`.

## Backend Selection

When `database_backend = "auto"`, the node picks the **first compiled-in backend** below (not OS). Explicit values skip this chain.

```mermaid
flowchart TD
    START[database_backend] --> AUTO{auto?}
    AUTO -->|No| PIN[Use pinned backend]
    AUTO -->|Yes| P1{heed3 feature?}
    P1 -->|yes| H[heed3]
    P1 -->|no| P2{rocksdb feature?}
    P2 -->|yes| R[rocksdb]
    P2 -->|no| P3{redb feature?}
    P3 -->|yes| RD[redb]
    P3 -->|no| ERR[Build error: no KV backend enabled]
    PIN --> OPEN{Opens OK?}
    H --> OPEN
    R --> OPEN
    RD --> OPEN
    OPEN -->|No| FB[fallback_backend: next enabled]
    OPEN -->|Yes| RUN[Store under data_dir]
```

**Core chainstate import** requires the **`rocksdb`** feature (`blvm migrate core` / auto-migrate), independent of `auto` selection above. Linux x86_64 and Windows base release builds compile it. aarch64, musl, `minimal`, and the Nix package do not; those builds need a source build with `--features rocksdb` (the LevelDB reader in `storage/bitcoin_core_leveldb.rs` is gated behind that feature).

### Selection order (`auto`)

1. **heed3 / LMDB** (default in standard and release builds)
2. **RocksDB** (when `rocksdb` feature is enabled)
3. **redb** (when `redb` feature is enabled and neither higher-priority backend is)

At least one backend feature must be enabled at build time. If the chosen backend fails to open, `fallback_backend()` tries the next enabled backend where implemented.

### Core LevelDB interop {#core-leveldb-interop}

Bitcoin Core **`chainstate/`** uses **LevelDB** (`.ldb` / `.log` files). BLVM’s **`rocksdb`** migration path reads typical Core layouts via a dedicated LevelDB reader—not by opening chainstate as a native RocksDB database.

| Layout | Expected use |
|--------|----------------|
| Core `chainstate/` + `blocks/` | `blvm start --data-dir …` or `blvm migrate core` with `rocksdb` feature; imports into `<datadir>/blvm/` |
| Mixed or corrupt index (`.ldb` + stray `.sst`, wrong magic) | Migration fails: stop the node, back up the datadir, fix or use a fresh Core sync |
| Existing `{datadir}/heed3/` or `rocksdb/` BLVM store | Core drop-in does **not** overwrite; use a fresh datadir or explicit backend choice |

A build without the `rocksdb` feature cannot import a Core chainstate. That includes aarch64 and musl release binaries, `blvm-minimal`, and the Nix package. A default-feature build includes the feature. Sync from peers when the binary was built without it.

See [Starting from a Bitcoin Core datadir](operations.md#starting-from-a-bitcoin-core-datadir) and [Troubleshooting: Corrupted database](../appendices/troubleshooting.md#corrupted-database).

## Database Abstraction

The KV layer sits behind the `Database` and `Tree` traits (`storage/database/mod.rs`):

```rust
pub trait Database: Send + Sync {
    fn open_tree(&self, name: &str) -> Result<Box<dyn Tree>>;
    fn flush(&self) -> Result<()>;
}

pub trait Tree: Send + Sync {
    fn insert(&self, key: &[u8], value: &[u8]) -> Result<()>;
    fn get(&self, key: &[u8]) -> Result<Option<Vec<u8>>>;
    fn remove(&self, key: &[u8]) -> Result<()>;
    fn contains_key(&self, key: &[u8]) -> Result<bool>;
    fn len(&self) -> Result<usize>;
    fn iter(&self) -> Box<dyn Iterator<Item = Result<(Vec<u8>, Vec<u8>)>> + '_>;
}
```

## Storage Components

- **`BlockStore`**: Indexes block headers and maps 32-byte block hashes to 24-byte `BLVF`/`BLVR` locators into `blkNNNNN.dat` and `revNNNNN.dat` flat files (with fallback inline storage when needed).
- **`UtxoStore`**: Maps 36-byte `OutPoint` (`txid` + `vout`) to rkyv-encoded UTXO entries for post-IBD tip validation and RPC reads. During IBD, live UTXOs run through [`ibd_engine/`](ibd-engine.md).
- **`ChainState`**: Persists tip hash, height, cumulative chain work, and UTXO statistics.
- **`TxIndex`**: Optional 32-byte txid index for fast transaction lookup.

## Configuration

`database_backend` chooses the KV engine. All other `[storage]` keys (caches, indexing, compression, pruning) are listed in the [configuration reference](../reference/configuration-reference.md#storage).

- `auto`: `heed3` when compiled in, then `rocksdb`, then `redb`
- `heed3`: LMDB with rkyv UTXO encoding
- `rocksdb`, `redb`: explicit engine (requires matching Cargo feature)

### Building with RocksDB

```bash
cargo build -p blvm-node
```

System requirements: `libclang` (`libclang-dev` on Debian/Ubuntu, `clang` on Arch, `llvm` on macOS).

## Migration

### Bitcoin Core drop-in (migrate on start)

With a build that includes `rocksdb` (the default `blvm` build does), point `--data-dir` at a **synced Core** tree (`chainstate/` + `blocks/`) to import once into `<datadir>/blvm/`. Stop `bitcoind` first and match `--network` to the datadir.

**Operator steps:** [Starting from a Bitcoin Core datadir](operations.md#starting-from-a-bitcoin-core-datadir). **Flags and ENV:** [Bitcoin Core drop-in](configuration.md#bitcoin-core-drop-in). **Config keys:** `storage.auto_migrate_core`, `core_migrate_destination`, `storage.reuse_core_block_files`.

After success, `blvm_meta/migration.json` marks the store; interrupted runs resume via `blvm_meta/migration_checkpoint.json`.

**Reuse Core block files (default):** `storage.reuse_core_block_files` defaults to `true`. Migration converts the UTXO set and builds indexes under `blvm/` while reading Core `blocks/blk*.dat` in place. **Do not delete** Core `blocks/` while this mode is active. Set `storage.reuse_core_block_files = false` or `BLVM_REUSE_CORE_BLOCK_FILES=0` to copy block bodies into the BLVM store.

**Pruned Core:** migration may fail if block files do not cover the chain tip. **Limits:** no concurrent Core + BLVM on the same chainstate; no write-back into Core LevelDB.

## Pruning Support

Every backend supports pruning (`[storage.pruning]`): `disabled` (keep every block), `normal` (keep trailing `keep_blocks` bodies and reclaim older unreferenced `blk`/`rev` segments), or `aggressive` (same window plus UTXO commitments; requires `utxo-commitments`). See [`[storage.pruning]`](../reference/configuration-reference.md#storage).

## Source

- [blvm-storage-fence/Cargo.toml](https://github.com/BTCDecoded/blvm-node/blob/main/crates/blvm-storage-fence/Cargo.toml)
- [database/mod.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/database/mod.rs), [heed3_impl.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/database/heed3_impl.rs)
- [blockstore.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/blockstore.rs), [utxostore.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/utxostore.rs), [chainstate.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/chainstate.rs), [txindex.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/txindex.rs)
- [bitcoin_core_migrate.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/bitcoin_core_migrate.rs), [storage/mod.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/mod.rs)

## See Also

- [IBD UTXO engine](ibd-engine.md): Flat files, dual-slot commit seals, and startup CRC32 repair
- [Node Configuration](configuration.md)
- [Node Operations](operations.md)

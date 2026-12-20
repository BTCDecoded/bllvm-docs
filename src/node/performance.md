# Performance Optimizations

## Overview

The node combines parallel Initial Block Download (IBD), zero-copy block parsing (`FlatBlock`), an age-tiered UTXO engine with an auto-sized RAM hash index (`P9`), SIMD/SHA-NI hashing, and Rayon intra-block script verification. Actual throughput depends on CPU cores, RAM tier, NVMe I/O, and WAN peer quality. For local measurement workflows, see [Benchmarking](../development/benchmarking.md).

| Question | Section |
|---|---|
| How IBD downloads and validates | [Parallel IBD](#parallel-initial-block-download-ibd) |
| Measured Round 3 IBD hot-path profile | [Measured IBD hot-path profile](#measured-ibd-hot-path-profile) |
| Skipping signatures below a height | [Assume-valid height](#assume-valid-height) |
| Validating blocks and transactions in parallel | [Parallel block and transaction validation](#parallel-block-and-transaction-validation) |
| Address and value indexes | [Advanced indexing](#advanced-indexing) |
| Consensus and runtime tuning knobs | [Performance configuration](#performance-configuration) |

## Parallel Initial Block Download (IBD)

Full end-to-end architecture, thread map, `MemoryGuard` tiers, and crash-recovery invariants live on [IBD UTXO engine](ibd-engine.md). The core performance mechanisms are:

1. **Zero-disk anti-DoS headers sync (`PRESYNC` → `REDOWNLOAD`):** Downloads ~980k mainnet headers in **~80.4 s** (~12,196 headers/s, **~0.9%** of a full `--noassumevalid` IBD) with zero LMDB writes until `nMinimumChainWork` is proven. Uses a 48 KiB RAM retarget window and 128-bit SipHash-2-4 salted 1-bit commitments (~189 bytes total), rotating slow peers automatically.
2. **Zero-copy `FlatBlock` views:** Incoming blocks stay in a single `Arc<[u8]>` wire buffer with compact byte-offset tables from P2P parse (`parse-offload`) through `connect_block_ibd_flat`, eliminating owned `Block` and `Vec<Vec<Witness>>` allocations on the IBD hot path.
3. **Flat-file block & undo streaming:** `blkNNNNN.dat` and `revNNNNN.dat` append sequentially with `POSIX_FADV_DONTNEED` eviction, SIMD-accelerated CRC32, and batched `fdatasync` ahead of 24-byte `BLVF`/`BLVR` LMDB locators.
4. **Age-tiered UTXO engine + `P9` 64-shard RAM index:** `BLVM_IBD_RAM_INDEX` defaults to `auto` (`Disabled` `<16 GiB`, `BoundedCache` `16–32 GiB`, `FullResident` `>=32 GiB` up to `16 GiB` cap), eliminating `DiskIndex` random preads during the dense 800k–950k UTXO cliff.
5. **Dual-slot commit sealing (`.commit_a` / `.commit_b`):** Replaces periodic checkpoint exports (which previously added **527.3 s** of periodic stall across a full mainnet run) with a bounded WAL and background durability sealer.
6. **Hardware-scaled validation workers (`P10`):** Scales `ibd-val-worker-*` from host RAM and CPU count: below 16 GiB, half the CPUs clamped to 1–6; 16–24 GiB and 32–64 GiB, CPUs minus 2 clamped to 4–16; 24–32 GiB, three quarters of the CPUs clamped to 2–16; 64 GiB and above, CPUs minus 2 clamped to 4–30. Undo/delta allocations stay skipped below the 288-block undo horizon.

### Download scheduling and pipelining

- **`ChunkAssigner` (default, `BLVM_IBD_SCHEDULER=chunk`):** Shared work-stealing chunk queue (`chunk_size` default `128`, `download_timeout_secs` default `30`), slow-peer rotation, and adaptive tip-hole hedging.
- **`FrontierScheduler` (opt-in, `BLVM_IBD_SCHEDULER=frontier`):** Per-height active window with per-peer and global in-flight caps, single-height frontier hedging (`<= 2` owners, at most 1 active hedge), and helper-peer rotation.

```toml
[ibd]
chunk_size = 128
download_timeout_secs = 30
mode = "parallel"
eviction = "fifo"
headers_timeout_secs = 30
headers_max_failures = 10
```

See [IBD UTXO engine](ibd-engine.md) and [Configuration reference: `[ibd]`](../reference/configuration-reference.md#ibd) for the trimmed operator environment variable set.

## Measured IBD hot-path profile

Controlled local replay of **4,200 real mainnet blocks** (`300,387 → 304,587`, 25.6M live UTXOs, `--noassumevalid`, zero WAN variance, 32 logical cores / 91 GiB RAM / NVMe / `jemalloc`) comparing `blvm-node` `0.3.14` against the Round 3 hot-path pipeline (`P1`–`P10`):

![IBD hot-path throughput at 300k mainnet snapshot](../images/charts/ibd-hotpath-300k.svg)

| Configuration | Workers | `P9` RAM index | Throughput | `query_ms` | `disk_ms` | `preads/blk` |
|---|---:|---|---:|---:|---:|---:|
| Baseline (`0.3.14`) | 16 | off | 669.2 BPS | 0.91 ms | 0.30 ms | 198.0 |
| Round 3 (`P1`–`P8`) | 16 | off | 706.2 BPS | 0.92 ms | 0.29 ms | 198.0 |
| Round 3 + `P9` `BoundedCache` (2 GiB) | 16 | 2 GiB cap | 685.3 BPS | 0.42 ms | 0.01 ms | 49.6 |
| Round 3 + `P9` `FullResident` | 16 | full | 710.3 BPS | 0.12 ms | 0.00 ms | 0.0 |
| Round 3 + `P10` workers | 30 | off | 845.7 BPS | 1.95 ms | 0.91 ms | 198.0 |
| **Round 3 + `P9` + `P10`** | **30** | **full** | **915.1 BPS** | **0.44 ms** | **0.00 ms** | **0.0** |

On full cold-start WAN mainnet A/B runs (`--noassumevalid`, 2 runs each), flipping `BLVM_IBD_RAM_INDEX` to `auto` reduced mean full-chain wall time from **9,968.4 s** (`0`) to **9,549.2 s** (`auto`, **−4.2%**), and `P1` commit-slot sealing removed **527.3 s** (~8.8 min) of periodic checkpoint stalls observed in the Dec 6 full-chain banding run.

## Assume-Valid Height

### Overview

Assume-valid height skips signature verification for blocks below a configured ancestor pin, reducing IBD CPU time while still validating block structure, Merkle roots, UTXO state transitions, and proof-of-work. The node merges **`[block_validation]`** into consensus validation config at startup.

### Configuration

```toml
[block_validation]
assume_valid_height = 912683
assume_valid_hash = "00000000000000000000611fd22f2df7c8fbd0688745c3a6c3bb5109cc2a12cb"
```

With no `[block_validation]` table, a config file without `profile` seeds that mainnet height and header hash. Testnet (`4550000`) and signet (`267665`) seed a height with no hash, so script checks still run. Testnet4 and regtest seed `0`.

**Environment variable** (overrides the height only):

```bash
export BLVM_ASSUME_VALID_HEIGHT=912683
```

There is no hash environment variable. Script checks skip below that height only when the hash is set, the block is on that pin's chain, chainwork meets the minimum, and the pin is more than two weeks of proof-equivalent time behind the best header. A build without the `production` feature does not skip. `local` and `minimal-hardened` profiles do not receive the seed. Set `assume_valid_height = 0` or pass `--noassumevalid` for full script verification from genesis.

## Parallel block and transaction validation

### Parallel block validation

During IBD, `ibd-engine-prep` builds each block's UTXO `SpendSession` ahead of time so the `ibd-val-worker-*` pool can execute `connect_block_ibd_flat_with_undo` concurrently across deep blocks, while `drain.rs` retires completed results in strict ascending height order. Post-IBD tip validation near the chain tip runs sequentially (`max_parallel_depth` default `100` blocks).

### Intra-block script verification & batch UTXO lookup

Within each block, read-only checks (transaction structure, input validation, fee calculation, and ECDSA/Schnorr/Taproot script verification) fan out across Rayon (`RAYON_NUM_THREADS` / `BLVM_SCRIPT_THREADS`), while state mutation applies sequentially. Prevouts are resolved in a single sorted batch pass rather than per-input locks.

### Hardware acceleration & low-level optimizations

- **SHA-NI & SIMD:** Hardware SHA-256 extensions (stack-allocated padding without per-hash `Vec` allocation in `blvm-primitives`), SIMD flat-file CRC32, and thread-local Merkle buffers.
- **Compact memory layouts:** 48-byte `OutputKV` packing in the UTXO engine, inline 35-byte `SharedByteString` cap for common `scriptPubKey` payloads, and 32-byte cache-aligned hash types (`optimizations.rs`).
- **Allocator hygiene:** Production Linux builds use `jemalloc` with RAM-tiered decay and explicit `MALLCTL_ARENAS_ALL` arena purge under `MemoryGuard` `Emergency` pressure.

## Advanced Indexing

### Address Indexing

Optional address-to-transaction index (`[storage.indexing].enable_address_index`) for fast address history lookup; for full Electrum/Esplora script history serving, use the [`blvm-index`](../modules/wallet-index.md) module.

### Value Range Indexing

Optional sparse index (`[storage.indexing].enable_value_index`) for querying UTXOs by satoshi value range.

## Performance configuration

Consensus performance tuning uses environment variables ([blvm-consensus `config.rs`](https://github.com/BTCDecoded/blvm-consensus/blob/main/src/config.rs)). There is **no** `[performance]` section in `blvm.toml`.

| Variable | Default | Purpose |
|----------|---------|---------|
| `BLVM_SCRIPT_THREADS` | `0` (auto CPU count) | Script verification thread pool |
| `BLVM_PARALLEL_BATCH_SIZE` | `8` | Transactions per parallel validation batch |
| `BLVM_SIMD` | `true` | SIMD / vectorization when available |
| `BLVM_CACHE_OPTIMIZATIONS` | `true` | Cache-friendly memory layouts |
| `BLVM_BATCH_UTXO_LOOKUPS` | `true` | Pre-fetch UTXOs before batch validation |
| `BLVM_ECDSA_WAVE_DEPTH` | `4` | Batch wave depth for parallel signature verification |

Assume-valid height is configured under **`[block_validation]`** or via **`BLVM_ASSUME_VALID_HEIGHT`**. IBD runtime knobs are on [IBD UTXO engine](ibd-engine.md#operator-environment-variables).

## Source

- [IBD_ARCHITECTURE.md](https://github.com/BTCDecoded/blvm-node/blob/main/docs/IBD_ARCHITECTURE.md), [HEADERS_SYNC_ANTI_DOS.md](https://github.com/BTCDecoded/blvm-node/blob/main/docs/HEADERS_SYNC_ANTI_DOS.md)
- [parallel_ibd/](https://github.com/BTCDecoded/blvm-node/blob/main/src/node/parallel_ibd/), [ibd_engine/](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/ibd_engine/)
- [blvm-consensus `block/mod.rs`](https://github.com/BTCDecoded/blvm-consensus/blob/main/src/block/mod.rs), [optimizations.rs](https://github.com/BTCDecoded/blvm-consensus/blob/main/src/optimizations.rs), [config.rs](https://github.com/BTCDecoded/blvm-consensus/blob/main/src/config.rs)
- [blvm-primitives `flat_block.rs`](https://github.com/BTCDecoded/blvm-primitives/blob/main/src/flat_block.rs)

## See Also

- [IBD UTXO engine](ibd-engine.md): Pipeline, RAM tiers, durability barriers, and env vars
- [Operator guide: IBD hub](../getting-started/operator-guide.md#initial-block-download-ibd)
- [Benchmarking](../development/benchmarking.md)
- [Storage Backends](storage-backends.md)
- [UTXO Commitments](utxo-commitments.md)

# IBD UTXO engine

## Sync tuning guide

First mainnet sync starts from [First Node Setup: Mainnet IBD](../getting-started/first-node.md#mainnet-initial-sync) (release IBD example config). For related topics, use the [operator IBD hub](../getting-started/operator-guide.md#initial-block-download-ibd) or:

| Topic | Page |
|-------|------|
| Parallel validation, assume-valid, benchmarks | [Performance optimizations](performance.md) |
| `[ibd]` keys and operator `BLVM_IBD_*` vars | [Configuration reference: IBD](../reference/configuration-reference.md#ibd) |
| Serving-side bandwidth limits | [IBD bandwidth protection](ibd-protection.md) |
| LAN Core / same-subnet peers | [LAN peering](lan-peering.md) |
| Chainstate backend, flat files, and `data_dir` | [Storage backends](storage-backends.md) |

## Overview

During initial block download (IBD), the node validates blocks in strict ascending height order while downloading from multiple peers concurrently. The **age-tiered UTXO engine** (`<data_dir>/ibd_engine/`) is the only IBD UTXO path, paired with flat block/undo storage (`blkNNNNN.dat` / `revNNNNN.dat`), zero-copy `FlatBlock` views, a RAM-tiered hash index (`P9`), and alternating dual-slot commit seals (`.commit_a` / `.commit_b`) for power-loss recovery.

## End-to-end pipeline and durability barriers

```mermaid
flowchart TB
    subgraph P1["Phase 1: Anti-DoS Headers Sync"]
        PRE["PRESYNC (0 disk writes)<br/>2,017-entry RAM window, 1-bit SipHash commitments"]
        RED["REDOWNLOAD<br/>Verify bit commitments, write canonical headers to LMDB"]
        PRE -->|"work >= nMinimumChainWork"| RED
    end

    subgraph P2["Phase 2: Zero-Copy Block Download"]
        NET["P2P Peers (ChunkAssigner default / FrontierScheduler opt-in)"]
        PARSE["parse-offload: Header PoW + FlatBlock::parse + wire Merkle root"]
        PERSIST["ibd-persist-lane: blkNNNNN.dat + fdatasync -> 24B BLVF locator"]
        REORD["reorder_buffer -> ibd-feeder (contiguous height stream)"]
        NET --> PARSE
        PARSE --> PERSIST
        PARSE --> REORD
    end

    subgraph P3["Phase 3: Parallel Validation & Dual-Slot Seal"]
        PREP["ibd-engine-prep: SpendSession (P9 RAM index / MemoryRun / DiskIndex)"]
        WORK["ibd-val-worker-* + Rayon: connect_block_ibd_flat_with_undo"]
        DRAIN["drain.rs (strict ascending H): UtxoTable + WAL + revNNNNN.dat"]
        BARR["CommitSealDurabilityBarrier<br/>blk/rev + BLVF/BLVR + UtxoTable + seg_*.dat + WAL synced"]
        SEAL["CommitSealWorker: alternating .commit_a / .commit_b<br/>monotonic generation + SHA-256 + dir fsync"]
        PREP --> WORK --> DRAIN --> BARR --> SEAL
    end

    RED --> NET
    REORD --> PREP
```

### Phase 1: Zero-disk headers sync (`PRESYNC` → `REDOWNLOAD`)

1. **`PRESYNC`:** Downloads headers while verifying proof-of-work and retarget difficulty inside a bounded 2,017-entry in-RAM ancestor window (`<= 48 KiB`). Records per-session 128-bit SipHash-2-4 salted 1-bit commitments (~189 bytes across ~980k mainnet headers at `commitment_period = 649`). Writes **zero** bytes to LMDB until cumulative work reaches `nMinimumChainWork`. Slow peers rotate automatically.
2. **`REDOWNLOAD`:** Frees the RAM retarget window, re-downloads from the anchor, verifies every committed bit, and writes canonical headers to LMDB. Any commitment mismatch or peer fault rolls back the batch cursor and rotates peers without advancing `tip_height`.
3. **`FINAL`:** Hands the canonical height→hash map to the block scheduler.

### Phase 2: Zero-copy `FlatBlock` download & admission

- **Single block representation (`FlatBlock`):** Incoming wire bytes stay in one `Arc<[u8]>` buffer wrapped with compact transaction/input/output/witness byte-offset tables. Header PoW and Merkle root checks run directly over wire slices off Tokio I/O workers (`parse-offload`), avoiding a second owned `Block` allocation in the hot path.
- **Download schedulers:** `ChunkAssigner` (`BLVM_IBD_SCHEDULER=chunk`) is the default. `FrontierScheduler` (`BLVM_IBD_SCHEDULER=frontier`) is opt-in and provides a per-height active window, single-height frontier hedging (`<= 2` owners, at most 1 active hedge), and slow helper-peer rotation without evicting permanent, pinned, or manual peers.

### Phase 3: Age-tiered UTXO engine & `P9` RAM index

| Component | Location / scope | Behaviour |
|---|---|---|
| `UtxoTable` | `<data_dir>/ibd_engine/utxo_table.bin` | Append-only value log; sequential writes + `POSIX_FADV_DONTNEED` eviction |
| `MemoryRun`s (`a0`–`a6`) | In-RAM recent UTXO index | Age-tiered runs; spilled and compacted by `ibd-compacter` into immutable sorted `DiskSegment`s |
| `DiskIndex` | `<data_dir>/ibd_engine/seg_*.dat` | Immutable sorted LSM segments with Bloom filters and sparse block index in RAM |
| `P9` `RamUtxoHashIndex` | 64-shard open-addressed `(OutPoint -> TableOffset)` table | Defaults to `auto` (`BLVM_IBD_RAM_INDEX=0` opts out); eliminates `DiskIndex` preads on 16+ GiB hosts and sheds cleanly under pressure |

Below the undo retention horizon (`BLVM_IBD_UNDO_HORIZON`, default `288` blocks below tip), `connect_block_ibd_flat` skips undo-log and delta allocations to keep hot-path allocation flat.

## Memory tiers and `MemoryGuard`

`MemoryGuard` derives the process RSS budget from host RAM, Linux cgroup `memory.max` when present, and `BLVM_IBD_RSS_BUDGET_MB` when set. Pressure transitions react strictly to process `RssAnon` (+ process `VmSwap` when host `MemAvailable < 32 GiB`), with a host-OOM backstop below `1,536 MiB` `MemAvailable`.

![IBD host RAM tier policy](../images/charts/ibd-ram-tiers.svg)

| Host effective RAM | `P9` RAM index (`auto`) | Default validation workers | `MemoryGuard` behaviour |
|---|---|---|---|
| `< 16 GiB` | `Disabled` (LSM `MemoryRun` + `DiskIndex`) | half the CPUs, clamped `1..=6` | Tighter `max_ahead` and dynamic spill/trim for 4–8 GiB hosts |
| `16–24 GiB` | `BoundedCache` (2–6 GiB, scaled) | `cpus - 2`, clamped `4..=16` | Sheds cache under `Critical` / `Emergency` pressure |
| `24–32 GiB` | `BoundedCache` (2–6 GiB, scaled) | three quarters of the CPUs, clamped `2..=16` | Sheds cache under `Critical` / `Emergency` pressure |
| `32–64 GiB` | `FullResident` (8–16 GiB cap) | `cpus - 2`, clamped `4..=16` | Sheds cleanly on `Emergency` and falls back to LSM |
| `>= 64 GiB` | `FullResident` (8–16 GiB cap) | `cpus - 2`, clamped `4..=30` | Full concurrency with `MemoryGuard` pressure backstop |

| `PressureLevel` | Action |
|---|---|
| `None` | Recover download `max_ahead` toward nominal |
| `Elevated` | Halve `max_ahead` (min `128`), flush engine more aggressively |
| `Critical` | Shrink `max_ahead` to 1/4–1/3, force `MemoryRun` spill and shed hot caches |
| `Emergency` | Minimal pipeline (`max_ahead` min `48`), synchronous drain, shed `P9`, jemalloc arena purge |

## Durability ordering and crash recovery

Every write path enforces four happens-before invariants (BFS model-checked in `blvm-node/docs/models/COMMIT_SLOT_PROTOCOL.md` and exercised across 220 simulated OS power-loss cycles in `tests/ibd_power_loss_harness.rs`):

1. **Flat-file bytes before LMDB locator:** `blkNNNNN.dat` and `revNNNNN.dat` are `fdatasync`ed per batch (and `fsync`ed + parent directory synced on segment creation/rollover) before LMDB commits any 24-byte `BLVF` or `BLVR` locator.
2. **Preimage durability before commit seal:** `CommitSealWorker` waits on `CommitSealDurabilityBarrier` until `blk`/`rev` files, LMDB locators, `utxo_table.bin`, all referenced `seg_*.dat` files, and the active commit WAL are synced through height `H`.
3. **Alternating dual-slot seal:** Seals alternate between `.commit_a` and `.commit_b`, always overwriting the older or invalid slot with a strictly increasing `generation` and SHA-256 checksum. A torn write leaves the partner slot intact at the previous sealed tip.
4. **Startup audit and deterministic resume:** On open, `BlockStore` audits the newest 2,000 `BLVF` and `BLVR` locators against disk bounds and IEEE CRC32 (dropping corrupt block locators for refetch; demoting the commit slot below any corrupt undo locator so replay regenerates undo cleanly). `UtxoDatabase::open` selects the highest-generation valid commit slot, truncates `utxo_table.bin` and active WAL/undo logs to the sealed lengths, unlinks orphaned segments, and resumes from `sealed_height + 1`.

## Operator environment variables

Legacy checkpoint-export paths and 202 experiment toggles were retired (`blvm-node` `dfe6f05`, `24577ce`). The remaining operator-relevant knobs are:

| Variable | Default | Purpose |
|---|---|---|
| `BLVM_IBD_ENGINE_PATH` | `<data_dir>/ibd_engine/utxo_table.bin` | Override engine flat table path |
| `BLVM_IBD_RAM_INDEX` | `auto` | `P9` RAM hash index mode (`auto`, `0`/`off` to disable) |
| `BLVM_IBD_SCHEDULER` | `chunk` | Download scheduler (`chunk` default, `frontier` opt-in) |
| `BLVM_IBD_RSS_BUDGET_MB` | Auto (host RAM / cgroup) | Explicit process RSS ceiling in MiB |
| `BLVM_IBD_COMMIT_INTERVAL_BLOCKS` | `1000` | Durable commit-seal spacing in blocks |
| `BLVM_IBD_COMMIT_INTERVAL_SECS` | `30` | Time upper bound between durable commit seals |
| `BLVM_IBD_UNDO_HORIZON` | `288` | Trailing blocks that retain undo logs during IBD |
| `BLVM_IBD_PEERS` | Unset | Explicit comma-separated peer list for IBD |
| `BLVM_IBD_PIN_PEERS` | Unset | Peer addresses protected from slow-peer rotation |
| `BLVM_ASSUME_VALID_HEIGHT` | Chain default | Override assume-valid height (`0` = full script checks from genesis) |
| `BLVM_VERIFY_IBD_UTXO_MUHASH` | `false` | Run full UTXO MuHash verification when IBD finishes |

A config file that still carries `utxo_engine = false` is accepted and ignored. For the complete remaining variable table (including replay/benchmark hooks), see [blvm-node `docs/IBD_ENV_VARS.md`](https://github.com/BTCDecoded/blvm-node/blob/main/docs/IBD_ENV_VARS.md).

## Operator notes

- Use the **same** `storage.data_dir` on every run; never delete `heed3/`, `blk*.dat`, `rev*.dat`, or `ibd_engine/` mid-sync.
- On **SIGTERM** / **SIGINT** during IBD, `shutdown.rs` drains in-flight validation, syncs flat files, and writes a final commit seal before exit.
- **`io_uring`** accelerates engine table I/O on **Linux**; other platforms use a `pread` fallback.
- **[Assume-valid](../reference/configuration-reference.md#top-level)** skips script checks below the configured height only when the hash is set, the block is on that pin's chain, chainwork meets the minimum, and the pin is more than two weeks of proof-equivalent time behind the best header. A build without the `production` feature does not skip. A config file that omits `profile` seeds mainnet height **912683**; `local` and `minimal-hardened` do not. Block structure, Merkle roots, and proof-of-work are always verified.

## Source

- [IBD_ARCHITECTURE.md](https://github.com/BTCDecoded/blvm-node/blob/main/docs/IBD_ARCHITECTURE.md), [HEADERS_SYNC_ANTI_DOS.md](https://github.com/BTCDecoded/blvm-node/blob/main/docs/HEADERS_SYNC_ANTI_DOS.md), [IBD_ENV_VARS.md](https://github.com/BTCDecoded/blvm-node/blob/main/docs/IBD_ENV_VARS.md)
- [parallel_ibd/headers_presync.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/node/parallel_ibd/headers_presync.rs), [parallel_ibd/validation_loop_parts/](https://github.com/BTCDecoded/blvm-node/blob/main/src/node/parallel_ibd/validation_loop_parts/)
- [ibd_engine/](https://github.com/BTCDecoded/blvm-node/blob/main/src/storage/ibd_engine/) (`mod.rs`, `ram_index.rs`, `commit.rs`, `spend_session.rs`)
- [docs/models/COMMIT_SLOT_PROTOCOL.md](https://github.com/BTCDecoded/blvm-node/blob/main/docs/models/COMMIT_SLOT_PROTOCOL.md), [docs/models/FRONTIER_SCHEDULER_PROTOCOL.md](https://github.com/BTCDecoded/blvm-node/blob/main/docs/models/FRONTIER_SCHEDULER_PROTOCOL.md)

# Experimental Post-Quantum Proposals

> **Status: Experimental, opt-in, off by default.** None of the rules on this page are active on Bitcoin mainnet or enabled by default in `blvm`. Mainnet activation requires both an explicit activation height and `allow_mainnet_experimental = true`. `profile = "minimal-hardened"` rejects experimental consensus activations.

BLVM implements an experimental post-quantum (PQ) consensus testbed aligned with **Orange Paper §11.6** (`blvm-spec/PROTOCOL.md`) for testing BIP 360 Pay-to-Merkle-Root (P2MR) and hash-based / hybrid signature schemes on regtest and the `shrincsnet` custom signet. Those rules are inactive on Bitcoin mainnet. The specification-tier table in [TIERS.md](https://github.com/BTCDecoded/blvm-spec/blob/main/TIERS.md) was published before §11.6 and does not yet list that section. See [Orange Paper: Specification tiers](../reference/orange-paper.md#specification-tiers).

## Witness and tapleaf dispatch

```mermaid
flowchart TD
    OUT["Witness Program"] --> V1["v1: OP_1 PUSH_32 (P2TR, BIP 341)<br/>Key path (BIP 340) OR Script path"]
    OUT --> V2["v2: OP_2 PUSH_32 (P2MR, BIP 360)<br/>Bech32m bc1z / tb1z / bcrt1z<br/>Script path ONLY — no internal key"]
    V1 --> L0["Leaf 0xc0 (Tapscript)"]
    V2 --> L0
    V2 --> L2["Leaf 0xc2"]
    L0 --> HC["Hashcover (SCRIPT_VERIFY_CHECKSHRINCS)<br/>OP_CHECKSHRINCS / VERIFY / ADD (0xd2–0xd4)<br/>48B pubkey, 75/750 sigops, 6000B element limit"]
    L0 --> HS["Hashstone (SCRIPT_VERIFY_P521)<br/>66B P-521 Schnorr tapscript (key_version 0x04, cost 201)"]
    L2 --> PN["PANIC (SCRIPT_VERIFY_CSMUX | PANIC)<br/>CHECKSIGMUX: flag 0x02 BIP340 (cost 50)<br/>flag 0x03 SHRINCS (cost 75/750)"]
    L2 --> DL["p2mr-delving (--features p2mr-delving)<br/>Delving 0xc2 / 0xc4 leaves (wins over PANIC on 0xc2)"]
```

## Summary of proposals

| Proposal | Orange Paper | Consensus rules | Default activation in `blvm` | Verification status |
|---|---|---|---|---|
| **BIP 360 P2MR + Hashcover SHRINCS** | §11.6 | Witness v2 (`OP_2 PUSH_32`, Bech32m `bc1z`/`tb1z`/`bcrt1z`), script-path only (`1 + 32*m`, `m <= 128`); `OP_CHECKSHRINCS` (`0xd2`), `OP_CHECKSHRINCSVERIFY` (`0xd3`), `OP_CHECKSHRINCSADD` (`0xd4`); 48-byte SHA-256 SHRINCS pubkeys; stateful (`548..=4619` B, sigops weight `75`) & stateless (`5777` B, weight `750`); `MAX_SHRINCS_SCRIPT_ELEMENT_SIZE = 6000`; `key_version = 0x03` | Off on all networks until `consensus_activations.hashcover` or `--hashcover-activation-height` | Merged across `blvm-primitives`, `blvm-consensus`, `blvm-protocol`, `blvm-node`, `blvm`. Unit vectors (`104/104` PQ script assets, `41/41` SHRINCS), 51-case 4-way regtest differential, 10,000-case adversarial differential fuzz (0 mismatches), §11.6 spec-lock proofs |
| **SHRINCSnet (`--network shrincsnet`)** | §11.6 | Custom signet preset: magic `2dae4e98`, port `38333`, peer `shrincsnet.com:38333`, 150 s block spacing, 8,064-block retarget, Hashcover active at height `1850`. Optional compile-time `--features p2mr-delving` enables Delving leaves `0xc2`/`0xc4` | Selected explicitly via `--network shrincsnet` | Merged in `blvm-protocol` & `blvm-node`; synced with exact 32-byte MuHash parity against reference R1 (`5886` unknown-leaf / `5895` Delving) |
| **Hashstone** | §11.6.5 | Packed 66-byte SHAKE256 P-521 Schnorr tapscript (`CHECKSIG`/`VERIFY`/`ADD`, `key_version = 0x04`, sigops cost `201`, `SCRIPT_VERIFY_P521`); also enables Hashcover flags | Off on all networks until `consensus_activations.hashstone` / `--hashstone-activation-height` | Implemented in `blvm-consensus` (`0.1.100`), `blvm-protocol` (`0.1.63`), `blvm-node`; unit vectors (`19` Schnorr + `44` `p521/` script assets) & §11.6.5 spec-lock proofs; full cross-client differential pending |
| **PANIC (`CHECKSIGMUX`)** | §11.6.6 | Tapleaf `0xc2` `CHECKSIGMUX` (`SCRIPT_VERIFY_CSMUX`, `SCRIPT_VERIFY_PANIC`): flag `0x02` BIP340 (65-byte sig, nonzero `hash_type`, cost `50`) and flag `0x03` SHRINCS (48-byte key, cost `75`/`750`). Enables P2MR + `CHECKSIGMUX` without enabling `OP_CHECKSHRINCS*` | Off on all networks until `consensus_activations.panic` / `--panic-activation-height` | Implemented in `blvm-consensus` (`0.1.100`), `blvm-protocol` (`0.1.63`), `blvm-node`; `52` unit vectors + signed SHRINCS spend fixtures & §11.6.6 spec-lock proofs; full cross-client differential pending |

## Build features and runtime gates

- **Compiled into default build (runtime-gated):** `hashcover`, `hashstone`, and `panic` verifiers are compiled in and remain **inactive** until an operator configures an activation height.
- **Compile-time opt-in:** Delving leaves `0xc2` / `0xc4` compile only with `--features p2mr-delving`. If both Delving and PANIC are active on a P2MR `0xc2` leaf, Delving takes precedence.
- **Library vs node regtest default:** `blvm-consensus` library helper `default_hashcover_activation` defaults regtest to height `1`, but **`blvm-node` does not enable it automatically**—a running node stays off until explicitly configured.
- **Mempool relay policy:** `[mempool].max_standard_tapscript_stack_item_size` defaults to `80` bytes and accepts `80..=6000` when relaying SHRINCS tapscript spends on a test network.

## Example configuration (regtest or custom signet)

```toml
[consensus_activations]
hashcover = 1

[mempool]
max_standard_tapscript_stack_item_size = 6000
```

Or via CLI on the `shrincsnet` custom signet:

```bash
blvm --network shrincsnet --data-dir ~/.local/share/blvm-shrincsnet
```

## Source

- [blvm-spec `PROTOCOL.md` §11.6](https://github.com/BTCDecoded/blvm-spec/blob/main/PROTOCOL.md)
- [blvm-consensus `src/shrincs.rs`](https://github.com/BTCDecoded/blvm-consensus/blob/main/src/shrincs.rs), [`src/taproot.rs`](https://github.com/BTCDecoded/blvm-consensus/blob/main/src/taproot.rs)
- [blvm-consensus `tests/hashcover_vectors.rs`](https://github.com/BTCDecoded/blvm-consensus/blob/main/tests/hashcover_vectors.rs), [`tests/hashcover_adversarial.rs`](https://github.com/BTCDecoded/blvm-consensus/blob/main/tests/hashcover_adversarial.rs)
- [blvm-protocol `src/network_params.rs`](https://github.com/BTCDecoded/blvm-protocol/blob/main/src/network_params.rs)

## See also

- [Consensus overview](overview.md)
- [Formal verification](formal-verification.md)
- [Protocol specifications (BIPs)](../reference/protocol-specifications.md)
- [Configuration reference](../reference/configuration-reference.md#top-level)

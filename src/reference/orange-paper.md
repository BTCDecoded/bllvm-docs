# Orange Paper

The normative Bitcoin consensus specification lives on **[thebitcoincommons.org](https://thebitcoincommons.org)**. This manual, at **[docs.btcdecoded.org/blvm](https://docs.btcdecoded.org/blvm/)**, documents how BLVM implements and operates on the network. The commons site hosts the auditable spec text itself.

## Where to read the spec

Bitcoin Commons publishes several linked viewers, all sourced from [blvm-spec](https://github.com/BTCDecoded/blvm-spec) on GitHub:

| Page | Source file | Open it when |
|------|-------------|--------------|
| [**Consensus Spec**](https://thebitcoincommons.org/spec.html) | `CONSENSUS_SPEC.md` | You need a numbered consensus requirement (MUST / SHOULD / MAY), tied to an Orange Paper §ref and `blvm-consensus`. Primary entry. |
| [**Orange Paper**](https://thebitcoincommons.org/orange-paper.html) | `THE_ORANGE_PAPER.md` | You want the full formal model and how the documents relate. Navigation hub for PROTOCOL, ARCHITECTURE, and related definitions. |
| [**PROTOCOL**](https://thebitcoincommons.org/protocol.html) | `PROTOCOL.md` | You want the math for a rule: functions, invariants, proofs, preconditions, and postconditions. |
| [**ARCHITECTURE**](https://thebitcoincommons.org/architecture.html) | `ARCHITECTURE.md` | You want how the spec maps onto implementation structure and how the pieces compose. |
| [**TIERS.md**](https://thebitcoincommons.org/tiers.html) | `TIERS.md` | You want the observable split between mainnet consensus and the other rule classes. |

To run a node, configure RPC, or deploy modules, stay in this book: [Introduction](../introduction.md), [First node](../getting-started/first-node.md).

## Specification tiers

`blvm-spec` pull request 47, merged 2026-12-11 as `ba516cb`, tags every rule in `CONSENSUS_SPEC.md` and classifies the numbered sections. The three commits on that pull request are `e6ac956` (classify rules and sections), `6a7eb46` (Core-alignment repairs and the resolved tier decisions), and `7e89a72` (neutral identifiers and Lean proofs for the repaired rules). The canonical `PROTOCOL.md` and `ARCHITECTURE.md` files stay intact so spec-lock anchors do not move. Each of the 172 rules in `CONSENSUS_SPEC.md` carries a `**Tier:**` field. `scripts/generate-tier-views.py` writes the outside-implementer views from `tier-manifest.json`.

| Tier | Name | Observable test |
|------|------|-----------------|
| **T1** | Mainnet consensus | Two honest mainnet nodes given the same blocks could disagree on validity or tip if one obeys the rule and the other does not. |
| **T2** | Alternative-network consensus | Differing splits only testnet3, testnet4, signet, or regtest. |
| **T3a** | P2P wire interoperability | Differing does not change validity or fork choice, and can stop header, block, or transaction exchange over Bitcoin P2P TCP. |
| **T3b** | Relay and mempool policy | Differing changes local mempool admission, standardness, RBF, or fee estimation only. |
| **T4** | Proposed soft forks and optional extensions | The rule is inactive on mainnet today, or it is an optional extension outside standard mainnet consensus. |
| **T5** | Derived theorems, proofs, and scaffolding | The text is a consequence of T1, an internal algorithm, or BLVM / spec-lock / Z3 material. |

The published classification table covers 103 numbered sections and 172 rules: T1 59 sections and 129 rules, T2 1 and 3, T3a 7 and 0, T3b 4 and 7, T4 6 and 9, T5 26 and 24. The generated views on GitHub `main` are [BITCOIN_CONSENSUS_RULES.md](https://github.com/BTCDecoded/blvm-spec/blob/main/generated/BITCOIN_CONSENSUS_RULES.md), [BITCOIN_CONSENSUS_SPEC.md](https://github.com/BTCDecoded/blvm-spec/blob/main/generated/BITCOIN_CONSENSUS_SPEC.md), [BITCOIN_INTEROP.md](https://github.com/BTCDecoded/blvm-spec/blob/main/generated/BITCOIN_INTEROP.md), and [TIER_CLASSIFICATION_TABLE.md](https://github.com/BTCDecoded/blvm-spec/blob/main/generated/TIER_CLASSIFICATION_TABLE.md). The [Consensus Spec](https://thebitcoincommons.org/spec.html) viewer loads `CONSENSUS_SPEC.md`, including those `**Tier:**` fields.

The same merge also repaired the canonical text: valid most-work fork choice, a complete `ConnectBlock` formula, witness-commitment checks on zero-witness blocks, future-block time against the local clock, 4-byte and 5-byte script-integer widths, and the 1,000,000-byte stripped-transaction limit. Lean proofs for those repairs landed in `lean/SpecLock/Chain.lean`, `Witness.lean`, `ScriptNum.lean`, and `Tx.lean`.

Later spec commits after that merge:

- `5d8d4da` (2026-12-11) states missing lower bounds on eight `PROTOCOL.md` formula preconditions and regenerates `generated/BITCOIN_CONSENSUS_SPEC.md`.
- `c11242f`, `f5f9273`, and `7d4a238` add Orange Paper §11.6: BIP 360 P2MR, Hashcover SHRINCS, Hashstone P-521, and PANIC CHECKSIGMUX. Those rules are inactive on mainnet. They landed in `PROTOCOL.md` and `THE_ORANGE_PAPER.md`. They are not yet rows in `CONSENSUS_SPEC.md`, `TIERS.md`, `tier-manifest.json`, or the 103-section, 172-rule classification table. See [Experimental post-quantum](../consensus/post-quantum.md).

These specification tiers are not the governance action tiers and not the `verification-tiers.toml` proof-depth groups.

Cross-links between viewers rewrite internal markdown references (for example `§5.3.1` in the Consensus Spec jumps to the matching section in PROTOCOL or ARCHITECTURE). The [homepage spec section](https://thebitcoincommons.org/#path-orange-paper) includes an interactive structure map (sunburst) over Orange Paper content. The [spec visualizations](https://thebitcoincommons.org/spec-viz/index.html) page on the commons site has the interactive views of Orange Paper sections.

The **Orange Paper** name refers to the extended formal specification (`THE_ORANGE_PAPER.md` and its PROTOCOL / ARCHITECTURE companions). In BLVM discussions it is also treated as the **intermediate representation (IR)**—the reference against which **blvm-consensus** is validated, not generated.

## Source and changes

All spec markdown is maintained in **[blvm-spec](https://github.com/BTCDecoded/blvm-spec)** (Layer 1 constitutional repo). The commons viewers load the same-origin copies under `/assets/spec/`, which Pages rebuilds from `blvm-spec` `main`. Edit the markdown there and open a pull request. Do not expect the full spec text in **blvm-docs**.

## In BLVM

[blvm-consensus](../consensus/overview.md) implements these rules. [BLVM Specification Lock](../consensus/formal-verification.md), tests, and review validate code against the spec. The Orange Paper is the IR—the implementation is **not** generated from it. See [compiler-like architecture](glossary.md#compiler-like-architecture).

## See also

- [Stack overview](../architecture/system-overview.md)
- [Formal verification](../consensus/formal-verification.md)
- [Bitcoin Commons homepage](https://thebitcoincommons.org)
- [Specification tiers](https://thebitcoincommons.org/tiers.html)
- [blvm-spec TIERS.md](https://github.com/BTCDecoded/blvm-spec/blob/main/TIERS.md)

# Frequently Asked Questions

Short answers for operators and developers. **Project positioning** (Bitcoin Commons narrative, governance framing): [thebitcoincommons.org FAQ](https://thebitcoincommons.org/#faq).

Governance philosophy and tier mechanics: [Governance Overview](../governance/overview.md) and [Governance Model](../governance/governance-model.md).

## General

### What is BLVM?

BLVM (Bitcoin Low-Level Virtual Machine) is compiler-like infrastructure for Bitcoin: the [Orange Paper](../reference/orange-paper.md) spec, **blvm-consensus**, **blvm-protocol**, **blvm-node**, and **blvm-sdk**. See [Introduction](../introduction.md).

### Is this a fork of Bitcoin?

No. BLVM does not fork Bitcoin’s chain or consensus rules. It implements the same consensus rules as mainnet Bitcoin.

### Is the system production ready?

BLVM publishes a full node stack, crates, tests, and formal verification tooling. Readiness of a deployment is your own security review, RPC hardening, and monitoring. See [Deployment posture](../security/deployment-posture.md).

Governance is in Phase 1. The rules and the tooling exist. Enforcement is off and the keys are test keys. See [Governance overview](../governance/overview.md) and [System Status](https://github.com/BTCDecoded/.github/blob/main/SYSTEM_STATUS.md).

### Where is the code?

Repositories under [BTCDecoded](https://github.com/BTCDecoded) (e.g. `blvm`, `blvm-node`, `blvm-consensus`). The umbrella release binary is built from the `blvm` crate.

## Running a node

### How do I install BLVM?

Pre-built packages and binaries: **[btcdecoded.org/install](https://btcdecoded.org/install)** (current release). Platform/feature notes: [Installation](../getting-started/installation.md). Verify checksums on every download.

### How do I run my first node?

[Quick Start](../getting-started/quick-start.md) (regtest, ~5 minutes) or [First Node Setup](../getting-started/first-node.md) (config file; [mainnet IBD](../getting-started/first-node.md#mainnet-initial-sync) for first sync).

### What must I do before mainnet?

See [Deployment posture](../security/deployment-posture.md): RPC auth, bind addresses, release verification, backups, and module supply chain.

### How do I configure the node?

`blvm.toml`, CLI flags, and `BLVM_*` environment variables. Precedence: CLI > ENV > file > defaults. [Node Configuration](../node/configuration.md), [Configuration Reference](../reference/configuration-reference.md).

### Can I start from an existing Bitcoin Core datadir?

Yes, with a build that includes the **`rocksdb`** feature. That feature is in the `blvm` defaults and in the Linux x86_64 and Windows base release binaries. aarch64, musl, `minimal`, and the Nix package leave it off. Stop **`bitcoind`**, point **`--data-dir`** at a synced Core tree, migrate once to **`<datadir>/blvm/`**. See [Operations: Core datadir](../node/operations.md#starting-from-a-bitcoin-core-datadir).

### What storage backends are supported?

`database_backend = "auto"` (usually **heed3** in default builds), or explicit **rocksdb** or **redb** when those features are compiled in. `sled` is a retired empty feature. See [Storage Backends](../node/storage-backends.md).

### What experimental compile-time features exist?

Stable GitHub Releases do not ship one identical feature set on every platform (see [Release process: Build variants](../development/release-process.md#build-variants)). **`blvm` default features** (local `cargo build`, Linux x86_64, and Windows base artifacts) include Dandelion++, Iroh, UTXO commitments, REST, **`compression`**, and **`rocksdb`**. **`governance` and `bip70-http` are off that set.** Linux aarch64 and musl release builds use the portable cross set: `governance` on, `rocksdb` off. Sigop counting is in both sets. BIP119 CTV, Stratum V2 node demux, Quinn, and the redb engine need explicit `--features`. See [Installation: experimental variant](../getting-started/installation.md#experimental-variant).

### What RPC methods are available?

JSON-RPC aligned with common Bitcoin node docs, plus BLVM-specific and module-extended methods. See [RPC API Reference](../node/rpc-api.md) and the parity table there.

### How do I troubleshoot?

[Appendix: Troubleshooting](troubleshooting.md). Mainnet IBD: [Troubleshooting: Mainnet IBD](troubleshooting.md#mainnet-ibd).

## Governance

Questions operators and new contributors often ask before reading the full governance docs.

### Do I need governance to run a node?

No. Running a BLVM node does not require tiers, multisig, or governance tooling. Use the [Operator guide](../getting-started/operator-guide.md) and [Deployment posture](../security/deployment-posture.md). Governance applies when you contribute code, review PRs, or sign releases.

### What is Bitcoin Commons vs BLVM?

BLVM is the technical stack (spec, node, SDK). Bitcoin Commons is the governance framework (tiers, signatures, fork rules). They are related but serve different roles. See [Governance Overview](../governance/overview.md).

### What are layers, tiers, and signatures?

**Layers** map repo areas (consensus, protocol, node, modules). **Tiers** set how many signatures a change needs. **Signatures** are cryptographic approvals from registered keyholders. Constitutional layers need more signatures than extension layers. Details: [Governance Model](../governance/governance-model.md), [Layer-Tier Model](../governance/layer-tier-model.md).

### Why graduated signature thresholds?

Constitutional layers ask for more signatures than extension layers, and the review window is longer. The schedule is published. See [Governance Model](../governance/governance-model.md).

## Modules and development

### How does the module system work?

Optional features run in isolated processes with IPC. See [Module catalog](../modules/overview.md) and [Building modules](../sdk/module-development.md).

### Can I build my own module?

Yes. Start with [Building your first module](../getting-started/first-module.md), then [Building modules](../sdk/module-development.md).

### How can I contribute?

[Contributing](../development/contributing.md), [Contributing to Documentation](contributing-docs.md).

### What documentation should I read?

Use the [Introduction: Who is this for](../introduction.md#who-is-this-for) paths. Operators: Getting Started + Node + Security. Developers: SDK + Modules. Researchers: Orange Paper + Formal Verification.

## Spec and verification

### What is the Orange Paper?

The normative mathematical specification of Bitcoin consensus (implementation-agnostic IR). Hosted on [thebitcoincommons.org](https://thebitcoincommons.org/orange-paper.html); in-book digest: [Orange Paper](../reference/orange-paper.md).

### What is the primary verification artifact?

**The Orange Paper** is the normative spec. Spec-lock, differential testing, fuzzing, and proptest enforce alignment with it; they do not replace it. Details: [Formal Verification](../consensus/formal-verification.md).

### Is formal verification “proof instead of testing”?

**No.** **Rust + Tests + Math Specs = Source of Truth.** See [Formal Verification](../consensus/formal-verification.md) and [Differential Testing](../development/differential-testing.md).

### Does spec-lock prove constant-time cryptography?

**No.** Spec-lock checks consensus conformance on public inputs; secret-path timing is **`blvm-secp256k1`**. See [Formal Verification → What formal verification delivers](../consensus/formal-verification.md#what-formal-verification-delivers).

### How does formal verification work?

**BLVM Specification Lock** binds `#[spec_locked]` functions to Orange Paper contracts; Z3 checks obligations on merge. [Formal Verification](../consensus/formal-verification.md), [verification policy](https://github.com/BTCDecoded/blvm-consensus/blob/main/docs/VERIFICATION.md).

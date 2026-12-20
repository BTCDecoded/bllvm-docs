# Installation

Pre-built **`blvm`** binaries, static `musl` builds, Linux packages, Windows builds, Nix flake outputs, Docker images, and the **Commons Node** web console are published on GitHub Releases. The book does not pin rolling release tags: use the install page for the current tag, filenames, and checksum commands.

**Install (downloads + verify):** [btcdecoded.org/install](https://btcdecoded.org/install)

Always verify `checksums.sha256` (or run `scripts/verify-release.sh` against the release attestation bundle) before running a downloaded artifact.

## Platform matrix {#platform-matrix}

| Artifact | Platform | Feature set | Typical use |
|----------|----------|-------------|-------------|
| `.deb`, `.rpm`, and Arch packages | Linux **x86_64**; aarch64 packages when the extra-artifact job builds them | x86_64 packages use `blvm` default features (`heed3`, `rocksdb`, `rest-api`, `compression`, `iroh`, `dandelion`, `utxo-commitments`, `sigop`, …). `governance` and `bip70-http` are not defaults. An aarch64 package, when built, wraps the portable aarch64 binary (`governance` on, `rocksdb` off) | Installs `blvm.service` and the mainnet IBD config. Leaves the unit disabled |
| Tarballs and standalone binaries | Linux **x86_64** | `blvm` default features, including `rocksdb`. `governance` is off | Binary only |
| Tarballs and standalone binaries | Linux **aarch64** | Portable cross set: `governance` on, `rocksdb` off (`scripts/ci-portable-cross-features.sh`) | Binary only |
| Static `musl` binaries | Linux **x86_64** and **aarch64** | Same portable cross set, statically linked (no CUDA kernels; maintainer rebuild target) | Portable Linux hosts and reproducible verification |
| Windows `.exe` / `.zip` | Windows **x86_64** | `cargo build --features production`, which keeps defaults: `rocksdb` on, `governance` off | Binary only (WinSW sample in `contrib/init/`) |
| Docker | GHCR [ghcr.io/btcdecoded/blvm](https://github.com/BTCDecoded/blvm/pkgs/container/blvm) | Per-release tag; runs as uid `61100` | Container ops |
| Nix flake / NixOS module | Linux **x86_64** and **aarch64** (`github:BTCDecoded/blvm`) | `packages.default` (`heed3`) + `nixosModules.default` (`services.blvm`) | Declarative Linux / NixOS installs |
| `blvm-minimal` | Release archives | `heed3` and production consensus build. No `iroh`, Dandelion, REST, governance, UTXO commitments, sigop, or module HTTP | No config file loads `minimal-hardened`: no inbound peers, modules off, assume-valid off |
| **Commons Node** (`blvm-ui`) | Linux, macOS, Windows, Docker, Umbrel, Start9 | Standalone RPC watch or Managed BLVM (Standard or Minimal) | Browser console and guided operator setup |
| Source build | Any supported Rust target | Default features, or explicit `--features` | Core import (`rocksdb` is a default), experimental flags (`p2mr-delving`, `ctv`, …), custom arch |

The Linux `.deb`, `.rpm`, and Arch packages install the systemd unit and leave it disabled. On first install they create the `blvm` account, reload systemd, and copy the mainnet IBD config to `/etc/blvm/blvm.toml` when that file is missing. Then run `sudo systemctl enable --now blvm`. Tarballs, standalone binaries, and the Windows zip do not install a unit. OpenRC, launchd, and the Windows WinSW sample stay in `blvm/contrib/init/`.

Details: [Release process: Build variants](../development/release-process.md#build-variants) and [Release attestation](../development/release-process.md#release-attestation-and-verification).

## Verifying a release

Every official release publishes checksums, Sigstore build provenance across uploaded files, and a deterministic verification bundle (`blvm-<tag>-verification-bundle.tar.gz`) that pins `source_hash`, `build_config_hash`, and `spec_hash` (`spec_lock_verify.json`).

```bash
scripts/verify-release.sh --tag <tag> --file blvm-<tag>-linux-x86_64-musl
```

See [Release attestation and verification](../development/release-process.md#release-attestation-and-verification) for what is currently built versus designed (maintainer signature threshold is currently `0` with no enrolled keys).

## Managed installs and web console

Use **[Commons Node](commons-node.md)** (`BTCDecoded/blvm-ui`) for a browser console that can either watch an existing node over JSON-RPC or download, checksum-verify, and run BLVM (Standard or Minimal) for you—including multi-arch desktop packages, **Umbrel**, and local **Start9** packaging.

## Experimental build variant {#experimental-variant}

Stable GitHub Releases ship the **base** binary set per tag. Linux x86_64 and Windows base builds keep `blvm` defaults, including `rocksdb` for Bitcoin Core LevelDB migration. aarch64 and musl base builds use the portable cross set, which leaves `rocksdb` off and turns `governance` on. Extra compile-time features—`redb`, BIP119 `ctv`, `p2mr-delving`, Stratum V2 node demux, or Quinn transport—require a **source build** with explicit `--features`.

## Build from source

```bash
# Default features (heed3 store, rocksdb compiled in for Core import)
cargo build --release

# With Nix flake
nix build github:BTCDecoded/blvm
```

For other architectures or experimental compile-time features, see [blvm on GitHub](https://github.com/BTCDecoded/blvm) and [Release process](../development/release-process.md).

## Who is this for?

- **Operators (guided UI):** [Commons Node](commons-node.md)
- **Operators (CLI):** [Quick Start](quick-start.md) (regtest) → [First Node Setup](first-node.md) (config + [mainnet IBD](first-node.md#mainnet-initial-sync))
- **Module developers:** [Developer guide](developer-guide.md) → [Building your first module](first-module.md)
- **Researchers:** [Introduction](../introduction.md#who-is-this-for)

## Next steps

- [Commons Node](commons-node.md)
- [Quick Start](quick-start.md)
- [Deployment posture](../security/deployment-posture.md) (before mainnet RPC)
- [Node configuration](../node/configuration.md)
- [Service manager](../node/operations.md#service-manager)

## See also

- [Install page](https://btcdecoded.org/install): current release downloads
- [GitHub Releases (latest)](https://github.com/BTCDecoded/blvm/releases/latest)

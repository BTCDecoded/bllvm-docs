# Commons Node (Web Console)

**Commons Node** (`BTCDecoded/blvm-ui`) is a lightweight browser console served by a small Rust host for watching or managing a Bitcoin node. It never holds private keys, wallets, or funds. The node runs and syncs identically when the browser tab is closed.

**Repository & releases:** [BTCDecoded/blvm-ui](https://github.com/BTCDecoded/blvm-ui) (binary/crate `blvm-ui-next`, container prefix `btc-commons-node-view`).

## Two operating modes

| Mode | What it does | Compatible nodes |
|---|---|---|
| **Standalone** (default) | Connects to an already-running node over standard JSON-RPC to display sync progress, peers, disk usage, blocks, mempool, and logs | BLVM, Bitcoin Core, Bitcoin Knots |
| **Managed** | Downloads an official BLVM release (**Standard** or **`blvm-minimal`**), checks the published checksum, stores each network in its own directory, and starts/stops/updates the node for you | Official `BTCDecoded/blvm` releases |

You can switch later from **Settings** (*Use a managed node* or *Run setup again*).

## Guided first start (Managed mode)

Nothing is downloaded or started until you finish the setup steps:

1. **Mode:** *Run a node for me* or *Connect to my existing node* (RPC address + optional credentials + *Test connection*).
2. **Network:** Mainnet, Testnet4, Testnet3, or Signet (Regtest under *Developer options*). Nothing is pre-selected.
3. **Validation:** Assume-valid (*Node default*, *Verify everything*, or *Custom height*).
4. **Blocks to keep:** Full archive or pruned (newest `N` blocks, `N >= 288`), with live disk-space estimates.
5. **Get the node:** Downloads the latest official release (**Standard** or **Minimal**), verifies its checksum, smoke-tests the binary, and installs it.
6. **Storage & options (desktop):** Data folder, auto-start, and stop-on-quit behaviour.
7. **Modules:** Install and toggle verified modules (Stratum V2, Commons Pool, DATUM, Miniscript, ZeroMQ, Script History / `blvm-index`, Selective Sync, Governance) from **Settings → Modules**.
8. **Summary:** Writes choices to `console.json` and starts the node.

## What the console shows

- **Home:** Validated height (`blocks`) vs network height, 30-second smoothed block rate during IBD, peer connection ring (inbound vs outbound), offline country-level peer globe (bundled GeoIP database), latest-blocks rail, and for pruned/managed nodes a **Blocks stored** row reading live `getpruneinfo` state.
- **Insights:** Uptime, node version, chain badge, disk usage vs volume free space, and 12-minute block arrival history.
- **Settings & Logs:** Live node log stream, network switching, pruning/module management, login configuration, and console self-update.

## Deployment targets

- **Desktop (Linux, macOS, Windows):** Multi-arch release binaries; Windows supports managed mode.
- **Docker:** Multi-arch GHCR image (`blvm-ui`).
- **Umbrel:** Dedicated app package (mainnet node published on port `8334`; streamlined managed-only setup).
- **Start9:** Local Start9 packaging supported in `blvm-ui` (`v0.2.6+`).

## See also

- [Installation](installation.md)
- [First Node Setup](first-node.md) (CLI & TOML walkthrough)
- [Deployment posture](../security/deployment-posture.md)
- [Module catalog](../modules/overview.md)

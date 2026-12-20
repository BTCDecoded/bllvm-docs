# Node Operations

Operational guide for running and maintaining a BLVM node.

## Operations runbook

| Task | Section |
|------|---------|
| Start regtest / testnet / mainnet | [Starting the Node](#starting-the-node) |
| Import Bitcoin Core datadir | [Starting from a Bitcoin Core datadir](#starting-from-a-bitcoin-core-datadir) |
| Graceful shutdown | [Service manager](#service-manager) (`systemctl stop` or RPC `stop`) |
| Backup datadir | [Maintenance: Backup](#backup) |
| Mainnet first sync | [First Node Setup: Mainnet IBD](../getting-started/first-node.md#mainnet-initial-sync) |
| RPC hardening before exposure | [Deployment posture](../security/deployment-posture.md) |
| IBD stuck / slow | [Troubleshooting: Mainnet IBD](../appendices/troubleshooting.md#mainnet-ibd) |

## Starting the Node

### Basic Startup

```bash
# Regtest mode (default, safe for development)
blvm

# Testnet mode
blvm --network testnet

# Mainnet: first sync: see First Node Setup (IBD example config), not bare mainnet
# blvm --network mainnet
```

### With Configuration

```bash
blvm --config blvm.toml
```

## Service manager

`systemctl start` returns when the RPC port is bound. The process sends systemd `READY=1` at that moment and leaves the notify socket open. Ready is not tip, and it is not `/health/ready`. Sync is `getblockchaininfo`: `initialblockdownload` and `verificationprogress`.

The sample `TimeoutStartSec` is 61 seconds: an empty regtest start reached `RPC server listening` in 0.101 seconds, and the heed open inside that was 0.002 seconds, plus 60 seconds of slack. A larger store that opens slower needs `systemctl edit blvm` to raise it. A shell start with no `NOTIFY_SOCKET` is unchanged.

`WatchdogSec` is 240 seconds, the same floor as the stop timeout. After the port is bound, a thread outside the runtime sends `WATCHDOG=1` only while a runtime heartbeat is younger than that. The runtime stamps that heartbeat every 30 seconds, the same period as the main-loop shutdown poll. A busy sync that still polls is left alone. A wedged runtime that stops polling is killed by systemd. This does not change the 30-second or 180-second stop exits. A start without `WATCHDOG_USEC` does not send those pings.

`/health/live` is component liveness (network flag, storage bounds, RPC) and does not require auth. It is 200 when that status is `healthy` or `degraded`. `/health/ready` is the same report and is 200 only for `healthy`. Neither field is the sync flag.

`systemctl stop` sends `SIGTERM`. RPC `stop` sets the same shutdown watch, so both end the process. The main loop then waits up to 30 seconds. A second timer exits 0 at 180 seconds if that wait cannot finish. A service timeout at or below 180 seconds kills the flush the process is still allowing. The sample unit uses 240 seconds.

Logs go to stderr. Under systemd, journald collects them. The sample sets `NO_COLOR=1`. It does not add a log file. A configured file log rotates at the UTC day boundary or when the file passes 200 MiB.

A fresh config loads `blvm-zmq`. The module's own manifest binds `127.0.0.1:28332`. Two nodes on one host collide on that port. `/metrics` uses the same auth as RPC once a cookie or password is set. This page does not install LND, CLN, or Prometheus.

The container image runs `/usr/local/bin/blvm` as uid **61100** (gid 61100), with `STOPSIGNAL SIGTERM`. The engine’s default stop grace is still 10 seconds. Stop with `docker stop --time 240`, or set Compose `stop_grace_period: 240s`. Bind-mount a data directory you create and `chown` to 61100:61100. The image does not declare a volume.

```bash
mkdir -p /var/lib/blvm && chown 61100:61100 /var/lib/blvm
docker run --rm --stop-timeout 240 -p 8333:8333 \
  -v /var/lib/blvm:/var/lib/blvm \
  ghcr.io/btcdecoded/blvm
```

The image ships `/etc/blvm/blvm.toml` with the mainnet IBD settings and sets `BLVM_CONFIG` to that file. RPC stays on loopback, so this example does not publish 8332. The install page uses this command. A tag built from the older Dockerfile still runs as user `blvm` with its data in `/app/data`, and with no config it starts regtest.

`BLVM_DATA_DIR` defaults to `/var/lib/blvm`. Set `BLVM_CONFIG` to a different TOML file when you need one. The image healthcheck runs `blvm health` with those same arguments. That command reads `{datadir}/.cookie` when the config has no password or bearer token, then calls `getblockchaininfo`. A closed RPC port exits 1. The call stays success while `initialblockdownload` is true. The healthcheck `start-period` is 300 seconds and is not a measured store-open time.

The Linux `.deb`, `.rpm`, and Arch packages install `/usr/lib/systemd/system/blvm.service`, `/usr/lib/sysusers.d/blvm.conf`, and `/usr/share/doc/blvm/blvm.toml.example`. They do not enable the service. On first install they create the `blvm` account, reload systemd, and copy the example to `/etc/blvm/blvm.toml` when that file is missing. Then run `sudo systemctl enable --now blvm`. The release job links the published `blvm-node` crate in `Cargo.lock`. This tree's lock sends `READY=1` after the RPC port binds. `systemctl start` fails at the 61-second start timeout if that crate does not. The NixOS module is `services.blvm` and is off until `enable = true`.

| | Linux | macOS LaunchAgent | Windows sample |
|---|---|---|---|
| Binary | `/usr/bin/blvm` | `/usr/local/bin/blvm` | `blvm.exe` |
| Config | `/etc/blvm/blvm.toml` | the path in the plist | `%ProgramData%\BLVM\blvm.toml` |
| State | `/var/lib/blvm` | the path in the plist | `%ProgramData%\BLVM` |
| Runtime | `/run/blvm` | — | — |
| Account | user and group `blvm` | the user who loads the agent | the account that runs the sample |

`ExecStart` is `/usr/bin/blvm --config /etc/blvm/blvm.toml --data-dir /var/lib/blvm`. The sample TOML sets `protocol_version = "mainnet"`, `rpc_addr = "127.0.0.1:8332"`, pruning, and `[ibd].mode = "parallel"`. A file that omits `protocol_version` starts regtest.

The shipped samples are the systemd unit, the OpenRC script, the launchd plist, and `contrib/init/blvm-windows.xml` (WinSW). Copy `blvm.openrc` to `/etc/init.d/blvm` and `blvm.openrcconf` to `/etc/conf.d/blvm`. The plist is a LaunchAgent: copy it to `~/Library/LaunchAgents/org.blvm.blvm.plist` and replace the config and data-dir arguments. The checked-in arguments use `/Library/Application Support/BLVM`. Load it with `launchctl load`. WinSW stop sends Ctrl+C, which sets the same shutdown watch as `SIGTERM`. `sc.exe create` does not: the binary has no service control handler. The Windows release omits `libc`, so it does not take the datadir lock. Run one Windows process against a datadir. The sample start mode is Manual. It is not an installer.

## Starting from a Bitcoin Core datadir

Use when Core is **fully synced** and you want the same tip without full IBD.

<div class="admonition danger">

<div class="admonition-title">Danger</div>

Stop **`bitcoind`** before migrate or start against a Core datadir. Running both nodes against the same chainstate can corrupt data.

</div>

```mermaid
flowchart TD
 STOP[Stop bitcoind] --> CHOICE{How to migrate?}
 CHOICE -->|Recommended| AUTO["blvm start --data-dir ~/.bitcoin<br/>auto-migrate on first start"]
 CHOICE -->|Explicit| MAN["blvm migrate core --verify<br/>then start --data-dir .../blvm"]
 AUTO --> OUT["UTXO + indexes → datadir/blvm/"]
 MAN --> OUT
 OUT --> BLOCKS["blocks/ stays in Core path<br/>BLVM reads block files in place"]
 BLOCKS --> KEEP[Do not delete blocks/ while node runs]
```

```bash
# Recommended: auto-migrate on start → ~/.bitcoin/blvm/
blvm start --network mainnet --data-dir ~/.bitcoin
```

On first start a binary built with **`rocksdb`** detects the Core layout, migrates once into **`<datadir>/blvm/`**, then opens the BLVM store. That feature is in the default build and in the Linux x86_64 and Windows base release binaries. aarch64, musl, `minimal`, and the Nix package leave it off; without it there is no `migrate` command and no reader for Core **`blocks/`**. With heed3 and rocksdb both compiled, the BLVM store is still heed3. Block files stay in Core **`blocks/`**, and BLVM reads them there. The migration converts the UTXO set and indexes under **`blvm/`**.

```bash
# Optional: explicit migrate with verify, then start the BLVM store
blvm migrate core --source ~/.bitcoin --destination ~/.bitcoin/blvm \
 --network mainnet --verify
blvm start --network mainnet --data-dir ~/.bitcoin/blvm
```

### What gets migrated

| Core path | Migrated? | Notes |
|-----------|-----------|--------|
| `chainstate/` (UTXO) | **Yes** → `blvm/` | One-time convert |
| `blocks/blk*.dat` | **No** (default) | BLVM reads in place; **do not delete** `blocks/` |
| `blocks/index/` | Partial | Height/header metadata copied when readable |

<div class="admonition warning">

<div class="admonition-title">Warning</div>

Keep Core **`blocks/`** on disk unless you explicitly copied block bodies into the BLVM store. Deleting `blocks/` while BLVM reads them in place will break the node.

</div>

After a successful migrate you may delete Core **`chainstate/`** if you will not run **`bitcoind`** on that datadir again.

### Flags and settings

| Flag / setting | Effect |
|----------------|--------|
| `--no-auto-migrate` | Skip Core import on start |
| `--migrate-destination PATH` | BLVM store path (default `<datadir>/blvm`) |
| `--migrate-core-only` | Migrate and exit |
| `storage.auto_migrate_core = false` | Same as `--no-auto-migrate` |
| `storage.reuse_core_block_files = false` | Copy block bodies into BLVM store (large disk use) |
| `BLVM_REUSE_CORE_BLOCK_FILES=0` | Same as `reuse_core_block_files = false` |
| `BLVM_CORE_MIGRATE_BLOCK_WORKERS` / `BLVM_CORE_MIGRATE_BLOCK_BATCH` | Parallel block read tuning |

Requires the **`rocksdb`** Cargo feature. It is in the `blvm` default features and in the Linux x86_64 and Windows base release binaries. aarch64, musl, `minimal`, and the Nix package need a source build with `--features rocksdb` ([Release process: Build variants](../development/release-process.md#build-variants)). Config and ENV details: [Bitcoin Core drop-in](configuration.md#bitcoin-core-drop-in), [Storage Backends](storage-backends.md#bitcoin-core-drop-in-migrate-on-start).

**Verify:** `--verify` on `blvm migrate core`; regtest test `core_drop_in` (fixture: `blvm-node/scripts/gen-core-regtest-fixture.sh`); mainnet smoke: `blvm-node/scripts/core-drop-in-mainnet-smoke.sh`.

## Node Lifecycle

The node follows a lifecycle with multiple states and transitions.

### Sync state machine

```mermaid
stateDiagram-v2
 [*] --> Initial
 Initial --> Headers: sync begins
 Headers --> Blocks: headers complete
 Blocks --> Synced: blocks complete
 Initial --> Error: failure
 Headers --> Error: failure
 Blocks --> Error: failure
 Synced --> Error: failure
 Error --> Initial: recovery / restart
```

**State descriptions**:

| State | Meaning |
|-------|---------|
| **Initial** | Startup; components initializing |
| **Headers** | Downloading and validating block headers |
| **Blocks** | Downloading and validating full blocks |
| **Synced** | Caught up; normal relay and RPC |
| **Error** | Recoverable or fatal fault (logged) |

State transitions are managed by the `SyncStateMachine` (`Initial → Headers → Blocks → Synced`). Progress is 0.3 for the whole Headers state, 0.6 for the whole Blocks state, and 1.0 when Synced.

### Initial sync checklist

When starting for the first time, the node will:

1. **Initialize Components**: [Storage](storage-backends.md), [network](transport-abstraction.md), [RPC](rpc-api.md), [modules](../modules/overview.md)
2. **Connect to P2P Network**: Discover peers via DNS seeds or persistent peers
3. **Download Headers**: Request and validate block headers
4. **Download Blocks**: Request and validate blocks
5. **Build UTXO Set**: Construct UTXO set from validated blocks
6. **Sync to Current Height**: Continue until caught up with network


### Running State

Once synced, the node maintains:

- **Peer Connections**: Active P2P connections
- **Block Validation**: Validates and relays new blocks (via [blvm-consensus](../consensus/overview.md))
- **Transaction Processing**: Validates and relays transactions
- **Chain State Updates**: Updates chain tip and height
- **RPC Requests**: Serves [JSON-RPC API](rpc-api.md) requests
- **Health Monitoring**: Periodic health checks


### Health States

The node tracks health status for each component:

- **Healthy**: Component operating normally
- **Degraded**: Component functional but with issues
- **Unhealthy**: Component not functioning correctly
- **Down**: Component not responding


### Error Recovery

The node implements graceful error recovery:

- **Network Errors**: Automatic reconnection with exponential backoff
- **Storage Errors**: Timeout protection, graceful degradation
- **Validation Errors**: Logged and reported, node continues operation
- **Disk Space**: Periodic checks with warnings


## Monitoring

### Health Checks

```bash
# CLI health check (uses JSON-RPC getblockchaininfo on the configured RPC address)
blvm health
# Mainnet node:
blvm --network mainnet --rpc-addr 127.0.0.1:8332 health

# HTTP health on the RPC port (GET: same port as JSON-RPC)
curl -s http://127.0.0.1:8332/health # mainnet: quick status
curl -s http://127.0.0.1:18332/health # testnet
curl -s http://127.0.0.1:18443/health # regtest
curl -s http://127.0.0.1:18443/health/live # liveness (same body as /health)
curl -s http://127.0.0.1:18443/health/ready # readiness (healthy only)
curl -s http://127.0.0.1:18443/health/detailed # full gethealth JSON

# Prometheus metrics (GET /metrics: requires auth when [rpc_auth] is enabled)
curl -s http://127.0.0.1:8332/metrics

# JSON-RPC node health extension (blvm-node; not Bitcoin Core): use your RPC port
curl -X POST http://127.0.0.1:18443 \
 -H "Content-Type: application/json" \
 -d '{"jsonrpc": "2.0", "method": "gethealth", "params": [], "id": 1}'

# JSON-RPC metrics extension (blvm-node; not Bitcoin Core)
curl -X POST http://127.0.0.1:18443 \
 -H "Content-Type: application/json" \
 -d '{"jsonrpc": "2.0", "method": "getmetrics", "params": [], "id": 1}'

# JSON-RPC blockchain info
curl -X POST http://127.0.0.1:8332 \
 -H "Content-Type: application/json" \
 -d '{"jsonrpc": "2.0", "method": "getblockchaininfo", "params": [], "id": 1}'
```

### Logging

The node uses structured logging. Set log level via environment variable:

```bash
# Set log level
RUST_LOG=info blvm

# Debug mode
RUST_LOG=debug blvm

# Trace all operations
RUST_LOG=trace blvm
```

## Maintenance

### Database Maintenance

The node automatically maintains [block storage](storage-backends.md), UTXO set, chain indexes, and transaction indexes.

### Backup

Regular backups recommended:

```bash
# Backup data directory
tar -czf blvm-backup-$(date +%Y%m%d).tar.gz /var/lib/blvm
```

### Updates {#updates}

When updating the node:

1. Stop the node ([service manager](#service-manager): `systemctl stop`, or RPC `stop`)
2. Backup data directory
3. Download new binary from [GitHub Releases](https://github.com/BTCDecoded/blvm/releases)
4. Replace old binary with new one
5. Restart node

## Troubleshooting

See [Troubleshooting](../appendices/troubleshooting.md) for detailed solutions to common issues.

## Source

- [sync.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/node/sync.rs)
- [mod.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/node/mod.rs)
- [health.rs](https://github.com/BTCDecoded/blvm-node/blob/main/src/node/health.rs)
## See Also

- [Node Configuration](configuration.md) - Configuration options
- [Node Overview](overview.md) - Node architecture and features
- [RPC API Reference](rpc-api.md) - Complete RPC API documentation
- [Troubleshooting](../appendices/troubleshooting.md) - Common issues and solutions
- [Performance Optimizations](performance.md) - Performance tuning

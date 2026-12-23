# Building your first module

Tutorial: load a minimal read-only module on a regtest node and confirm it receives `NewBlock` events.

**Prerequisites:** [Quick Start](quick-start.md) (regtest node running), Rust toolchain, [Module system](../architecture/module-system.md) overview.

**Time:** ~15 minutes for an experienced Rust developer.

## What you will build

`hello-module`: a process-isolated module that:

- Declares `read_blockchain` and `subscribe_events` in `module.toml`
- Subscribes to `NewBlock` and logs the block hash and height
- Loads from the Quick Start `modules_dir`

Full patterns (manifest fields, NodeAPI, publishing events) live in [Building modules](../sdk/module-development.md).

## 1. Scaffold the crate

```bash
mkdir -p modules/hello-module/src
cd modules/hello-module
```

`Cargo.toml`:

```toml
[package]
name = "hello-module"
version = "0.1.0" # your crate semver (not tied to BLVM releases)
edition = "2024"

[dependencies]
blvm-sdk = "0.1"
blvm-node = "0.3"
anyhow = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
toml = "0.8"
tokio = { version = "1", features = ["macros", "rt-multi-thread"] }
tracing = "0.1"
```

`blvm-node`, `serde_json`, and `toml` are direct dependencies because the SDK macros expand to those crates.

`module.toml`:

```toml
name = "hello-module"
version = "0.1.0" # manifest semver for your module
description = "Tutorial hello module"
entry_point = "hello-module"

capabilities = [
 "read_blockchain",
 "subscribe_events",
]
```

`src/main.rs`:

```rust
use blvm_sdk::module::prelude::*;
use blvm_sdk::module::MigrationContext;
use blvm_sdk::{run_module_main, EventMessage};
use tracing::info;

#[migration(version = 1)]
fn up_initial(ctx: &MigrationContext) -> anyhow::Result<()> {
    ctx.put(b"schema_version", b"1")?;
    Ok(())
}

#[derive(Clone, Default, serde::Serialize, serde::Deserialize)]
#[config(name = "hello-module")]
pub struct HelloConfig {}

#[derive(Clone)]
#[module(
    name = "hello-module",
    config = HelloConfig,
    migrations = ((1, up_initial),)
)]
pub struct HelloModule {
    #[allow(dead_code)]
    config: HelloConfig,
}

#[module]
impl HelloModule {
    #[on_event(NewBlock)]
    async fn on_new_block(&self, event: &EventMessage) -> Result<(), ModuleError> {
        let (block_hash, height) = event
            .payload
            .as_new_block()
            .expect("NewBlock event must have a NewBlock payload");
        info!("NewBlock {block_hash:?} at height {height}");
        Ok(())
    }
}

run_module_main!(HelloModule);
```

The trailing comma in `migrations = ((1, up_initial),)` keeps a one-item list. The node starts this binary with `MODULE_ID`, `SOCKET_PATH`, and `DATA_DIR`. `run_module_main!` reads those values, opens the module database, and dispatches `NewBlock`.

## 2. Build the binary

```bash
cargo build --release
```

Expected: `target/release/hello-module` with no errors.

## 3. Install on the module search path

Use the same directory the Quick Start node will search:

```bash
NODE_MODULES=~/.local/share/blvm-quickstart/modules
mkdir -p "$NODE_MODULES/hello-module"
cp target/release/hello-module "$NODE_MODULES/hello-module/"
cp module.toml "$NODE_MODULES/hello-module/"
```

Discovery also accepts `modules_dir/<name>/target/release/<entry_point>`. Putting the binary beside `module.toml` is enough.

A published crate uses the registry path in [Installing modules](../modules/overview.md#installing-modules).

## 4. Enable in `blvm.toml`

Stop the Quick Start node. Edit `~/.local/share/blvm-quickstart/blvm.toml` so `[modules]` is:

```toml
[modules]
modules_dir = "~/.local/share/blvm-quickstart/modules"
registry_url = ""
allow_unsigned_modules = true
hello-module = "0.1.*"
```

`registry_url = ""` skips the GitHub checksum lookup for this local binary. `allow_unsigned_modules = true` is required because the tutorial binary has no signatures. The default node refuses an unsigned module. A pin under `[modules]` is added to the default set (`blvm-miniscript`, `blvm-zmq`, `blvm-index`).

Restart:

```bash
blvm --config ~/.local/share/blvm-quickstart/blvm.toml --verbose
```

## 5. Verify loading

Expected log lines (wording may vary):

- Module `hello-module` loaded / started
- No capability or manifest errors

Confirm the module is running:

```bash
curl -s -X POST http://127.0.0.1:18443 \
 -H "Content-Type: application/json" \
 -H "Authorization: Bearer quickstart" \
 -d '{"jsonrpc":"2.0","method":"listmodules","params":[],"id":3}'
```

Mine a block ([Quick Start](quick-start.md) step 4). Expected when a block connects:

- A `NewBlock` log line from `hello-module` with the block hash and height

## Troubleshooting

| Symptom | Check |
|---------|--------|
| Module not loaded | Binary sits beside `module.toml`; `modules_dir` matches the copy path |
| `has no signatures` | `allow_unsigned_modules = true` |
| Registry lookup error | `registry_url = ""` for a local unsigned build |
| Manifest error | `module.toml` beside the binary; capabilities match what the code requests |
| No events | Node actually connected a block; module subscribed to `NewBlock` |
| Build fails on `blvm-sdk` | MSRV and crate version: see [Contributing](../development/contributing.md) |
| RPC 401 | `Authorization: Bearer quickstart` from [Quick Start](quick-start.md) |

## Next steps

- [Building modules](../sdk/module-development.md): IPC, NodeAPI, publishing events, inter-module calls
- [Module catalog](../modules/overview.md): production modules (mesh, zmq, stratum-v2, …)
- [SDK overview](../sdk/overview.md)

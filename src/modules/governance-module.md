# Governance module (`blvm-governance`)

On-chain proposal tracking and optional webhook notifications for **`blvm-node`**. Distinct from the **Bitcoin Commons governance framework** documented under [Governance](../governance/overview.md): this page covers the **loadable module** only.

## Overview

**blvm-governance** is not loaded by a fresh node. On a node you run, it posts events to `webhook_url`. On one machine it can listen and forward block posts to `blvm-commons`. It does not start `blvm-commons`, it does not accept GitHub webhooks, and it does not replace tier signatures or repository governance rules.

**Repository:** [BTCDecoded/blvm-governance](https://github.com/BTCDecoded/blvm-governance)

## Requirements

- `blvm-node` with the module system enabled.
- **`governance`** compile-time feature on the **`blvm`** build for the Commons client and `NODE_GOVERNANCE`. It is off the `blvm` default features and off Linux x86_64 and Windows base release artifacts. aarch64 and musl release builds enable it through `scripts/ci-portable-cross-features.sh`.
- Module pinned in **`registry/modules.json`** or built locally.

## Loading

```toml
[modules]
registry_url = "https://raw.githubusercontent.com/BTCDecoded/blvm/main/registry/modules.json"
blvm-governance = "0.1.*"
```

Optional node override. A node that posts out sets `webhook_url`. The one process in front of `blvm-commons` leaves that empty, listens, and names the app:

```toml
[modules.blvm-governance]
webhook_url = "http://127.0.0.1:9417/webhooks/block"
```

```toml
[modules.blvm-governance]
listen = "127.0.0.1:9417"
commons_url = "http://127.0.0.1:3000"
```

Module data dir config: `<modules.data_dir>/blvm-governance/config.toml` (same keys).

## See also

- [Governance overview](../governance/overview.md): tiers, layers, signatures (not this module)
- [Module catalog](overview.md)
- [Installing modules](overview.md#installing-modules)

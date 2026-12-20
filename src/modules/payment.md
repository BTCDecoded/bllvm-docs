# Payment module (`blvm-payment`)

Process-isolated module providing BIP70 payment state machines, vaults, payment pools, and batch/congestion RPC methods. **Not** included in the default module pins on a fresh node (`default_enabled_modules` pins `blvm-miniscript`, `blvm-zmq`, and `blvm-index`).

**Repository:** [BTCDecoded/blvm-payment](https://github.com/BTCDecoded/blvm-payment)

## Architecture boundary

- The base `blvm` binary does **not** hold wallets, private keys, or payment state.
- For BIP70 peer payments, the node publishes the peer frame while `blvm-payment` owns the state machine and signed reply (`merchant_key` in the module's `config.toml`).
- `bip70-http` is **off** in the default `blvm` build and release binaries; HTTP payment endpoints live in this module rather than the base node REST server.
- There is no `[payment]` table on `NodeConfig` (`blvm.toml`); `blvm-payment` reads `<modules.data_dir>/blvm-payment/config.toml`.

## Loading

Pin in `blvm.toml`:

```toml
[modules]
registry_url = "https://raw.githubusercontent.com/BTCDecoded/blvm/main/registry/modules.json"
blvm-payment = "0.1.*"
```

Or load at runtime against a running node with admin RPC credentials (`blvm load blvm-payment`).

## Registered JSON-RPC methods

When `blvm-payment` is not loaded, the default node returns `method not found` for all 20 methods below.

| Area | Methods |
|---|---|
| **Payments** | `createpaymentrequest`, `createcovenantproof`, `getpaymentstate`, `listpayments`, `verifyonchainpayment`, `verifyonchainpaymentbytx`, `verifycovenantproof` |
| **Vaults** | `createvault`, `unvault`, `withdrawfromvault`, `getvaultstate` |
| **Pools** | `createpool`, `joinpool`, `distributepool`, `getpoolstate` |
| **Batching & congestion** | `createbatch`, `addtobatch`, `getcongestion`, `getcongestionmetrics`, `broadcastbatch` |

All chain and mempool reads go through the node IPC API under the module's declared permissions.

## See also

- [Module catalog](overview.md)
- [Operator guide](../getting-started/operator-guide.md)
- [Protocol specifications: BIP70](../reference/protocol-specifications.md#application-level-bips)

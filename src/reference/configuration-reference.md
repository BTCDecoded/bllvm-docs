# Configuration reference

`NodeConfig` is the node file. The `blvm` binary merges CLI, then the environment variables it reads, then this file, then the built-in default. An omitted table stays at that default. A file with no `profile` ignores an unknown key. `profile = "local"` and `profile = "minimal-hardened"` reject an unknown top-level key. Any other known profile name is stored and does not change settings.

`protocol_version` accepts `mainnet`, `testnet`, `testnet4`, `signet`, and `regtest`. `BitcoinV1` and `Testnet3` are aliases. The binary writes the five names above. `--network shrincsnet` selects the experimental post-quantum custom signet preset (see [Experimental post-quantum proposals](../consensus/post-quantum.md)).

There is no `[payment]` table on `NodeConfig`. `blvm-payment` reads its own module file. `[stratum_v2]` has one field, `p2p_stratum_demux` (default true). Miner TCP is the `blvm-stratum-v2` module. Operator exposure and `[rpc_auth]` are on [Deployment posture](../security/deployment-posture.md) and the [RPC transport matrix](../security/rpc-transport-auth-matrix.md). Examples of a running node are on [Node configuration](../node/configuration.md).

| Question | Section |
|---|---|
| Where the node listens, and which chain | [Top level](#top-level) |
| Log filter | [`[logging]`](#logging) |
| Pool size, fees, replacement | [`[mempool]` and `[rbf]`](#mempool-and-rbf) |
| Fee estimator | [`[fees]`](#fees) |
| Data directory, backend, pruning | [`[storage]`](#storage) |
| Initial sync | [`[ibd]`](#ibd) |
| Timeouts, relay, DoS | [Network, RPC, and limits](#network-rpc-and-limits) |
| Auth, modules, ban sharing | [RPC, ban list, governance, modules](#rpc-ban-list-governance-modules) |
| Timer service | [`[timers]`](#timers) |
| What a fresh binary enables | [Defaults this binary ships](#defaults-this-binary-ships) |

## Defaults this binary ships

A config file that omits `[modules]` enables `blvm-miniscript`, `blvm-zmq`, and `blvm-index`, each at `0.1.*`. A start with no config file loads the `local` profile: modules off, and no assume-valid seed. The mainnet IBD example is a file, so it still seeds height 912683. `blvm-payment` is not in the default set. Payment, vault, pool, and congestion methods return method-not-found until that module is loaded.

`blvm-index` is script history. The node binds Electrum and Esplora. An unset `[services]` `listen` does not open a port.

ZMQ's module manifest sets one loopback PUB socket, `endpoint = "tcp://127.0.0.1:28332"`, when the module loads. The node does not write that key. `hashblock`, `hashtx`, `rawblock`, `rawtx`, and `sequence` are subscribe topics on that socket. A topic key binds that topic on its own address.

The `sequence` body is 33 bytes: `0x01` for a mempool entry and `0x02` for a removal. It is not Bitcoin Core's `C`/`D`/`R`/`A` frame. The socket is not authenticated.

- The release default storage feature is heed3.
- A second process cannot open the same data directory. Startup rejects a store that fails the block check.
- Compact filters stay off unless configured.
- A named config file that is missing is refused.
- Stratum flags are refused when the binary was built without the stratum feature.
- `blvm-fibre` is not in the module registry until its `module.toml` has a `[downloads]` table.
- The release binary compiles CUDA kernels and does not link `libcudart`.

REST is compiled into the default binary. It does not listen until `rest_api.enabled` is set. Routes are under `/api/v1`. They are not Bitcoin Core `/rest/*`. Payment REST routes are not served. Fee estimates from `blvm-index` are the node's own paths (`GET /fee-estimates` and `GET /api/fee-estimates`).

`RbfConfig::default` sets `allow_package_replacements` to `true` and `mode` to standard. `min_relay_fee_rate` defaults to `100`, in satoshis per 1,000 virtual bytes. A 67-virtual-byte transaction at that floor pays 7 satoshis. That is 0.1 sat/vB. In standard mode a replacement does not need the original to signal BIP125, as in Core's default; only `mode = "conservative"` requires signaling. The standard-mode bump is the incremental relay fee, not `min_fee_bump_satoshis`.

### Assume-valid

These seeds are this binary's. They are not Bitcoin Core's `defaultAssumeValid`. The Core checkout `f0de87f040` comments mainnet `defaultAssumeValid` as height `966143`. Do not copy that hash onto height `912683`.

| Network | Seeded height | Header hash |
|---------|---------------|-------------|
| mainnet | 912683 | <code>0000000000000000<wbr>0000611fd22f2df7<wbr>c8fbd0688745c3a6<wbr>c3bb5109cc2a12cb</code> |
| testnet | 4550000 | unset |
| signet | 267665 | unset |
| testnet4 | 0 | no assume-valid section |
| regtest | 0 | no assume-valid section |

When the hash is unset, script checks still run. Signatures skip only when the height is strictly below the pin, chain work meets the minimum, the pin hash is set and present, and the best header is more than two weeks of proof-equivalent time ahead. A build without the `production` feature does not skip. A CLI disable sets the height to 0 and clears the hash. Fork choice states no maximum reorg depth. Do not copy another node's 1024 or 288.

The release carries a mainnet AssumeUTXO snapshot. The node checks that commitment with peers. Regtest has a test entry at height 100. A matching MuHash is not a snapshot load.

## Top level

| Key | Meaning |
|---|---|
| `listen` | Omitted stays true. `false` skips the P2P binds. Core `listen=0` converts to this. |
| `listen_addr` | P2P bind. Absent uses the network default port. |
| `profile` | `local` or `minimal-hardened`. |
| `rpc_addr` | RPC bind. Absent uses the network default. CLI and `BLVM_RPC_ADDR` win. |
| `max_peers` | Maximum outbound peers. |
| `protocol_version` | Chain name. |
| `transport_preference` | `tcponly`, `irohonly`, `quinnonly`, `hybrid`, or `all`. |
| `signet_challenge` | Hex script for a custom signet. |
| `enable_self_advertisement` | Send this node's address to peers. |
| `serve_compact_filters` | Serve BIP158 filters. |
| `persistent_peers` | Socket addresses to dial on start. |
| `assumeutxo_blockhash` | Block hash of an AssumeUTXO snapshot. |

`profile = "local"` turns modules off, uses the built-in fee estimator, and saves the mempool to `mempool.dat`. The chain and the ports still come from the CLI. `profile = "minimal-hardened"` is the lock used by `blvm-minimal`: no inbound peers, loopback RPC with authentication required, modules off, assume-valid off, compact filters off, REST off, and Bitcoin TCP only.

`[block_validation]` holds `assume_valid_height` and `assume_valid_hash`. A 64-character block id is stored in internal byte order. Script checks skip below that height only when the hash is set, the block is on that pin's chain, chainwork meets the minimum, and the pin is more than two weeks of proof-equivalent time behind the best header. A build without the `production` feature does not skip. A file that omits `profile` seeds mainnet height `912683` and the checked hash when this table is absent. `local` and `minimal-hardened` do not receive that seed. A seeded height with no hash, which is still the case for testnet and signet, does not skip. `BLVM_ASSUME_VALID_HEIGHT` overrides the height only.

`[consensus_activations]` controls opt-in experimental consensus activation heights (`hashcover`, `allow_mainnet_experimental`; CLI flags also exist for `--hashcover-activation-height`, and on PQ branches `--hashstone-activation-height` / `--panic-activation-height`). Every experimental activation stays **off** by default on all networks; mainnet requires `allow_mainnet_experimental = true`; `profile = "minimal-hardened"` rejects experimental activations. See [Experimental post-quantum proposals](../consensus/post-quantum.md).

## `[logging]`

`filter` (alias `level`) and `json_format`. The subscriber uses `RUST_LOG`, then `BLVM_LOG_LEVEL`, then `filter`, then `--verbose` (`blvm=debug,blvm_node=debug`), then `blvm=info,blvm_node=info`. `json_format` emits JSON only when the `json-logging` feature is compiled in. That feature is off the default build. Without it, the process keeps the text subscriber and warns once.

## `[mempool]` and `[rbf]`

`[mempool]` is the node pool: `max_mempool_mb`, `max_mempool_txs`, `min_relay_fee_rate`, `bytes_per_sigop`, `count_sigops`, `min_tx_fee`, `incremental_relay_fee`, `max_ancestor_count`, `max_ancestor_size`, `max_descendant_count`, `max_descendant_size`, `eviction_strategy`, `mempool_expiry_hours`, `persist_mempool`, `mempool_persistence_path`, `tx_rate_limit_burst`, `tx_rate_limit_per_sec`, `tx_byte_rate_limit`, `tx_byte_rate_burst`, `require_standard`, `max_op_return_script_bytes`, `max_standard_tapscript_stack_item_size` (default `80`, allowed `80..=6000` for post-quantum tapscript relay), `reject_spam_in_mempool`, `spam_filter`. An omitted `max_op_return_script_bytes` is 100,000. That limit is the whole `OP_RETURN` script, opcode included. A loaded mempool reports it from `getmempoolinfo` at `policy.max_op_return_script_bytes`.

When `[mempool]` or `[rbf]` is present, those sizes are copied onto the consensus mempool global. Admission does not call the consensus mempool checker.

`[rbf]`: `mode` (`disabled`, `conservative`, `standard`, `aggressive`), `min_fee_rate_multiplier`, `min_fee_bump_satoshis`, `min_confirmations`, `allow_package_replacements`, `max_replacements_per_tx`, `cooldown_seconds`.

## `[fees]`

The node selects the estimator with `estimator` and `fallback`. The example is on the [fees module](../modules/fees.md) page.

## `[storage]`

`database_backend`, `data_dir`, `dbcache_mb`, `auto_migrate_core`, `core_migrate_destination`, `reuse_core_block_files`.

`[storage.rocksdb]`: `parallelism`, `max_background_compactions`, `max_background_flushes`, `level0_compaction_trigger`, `write_buffer_mb`. The environment wins over the file, and the file wins over the built-in default.

`[storage.heed3]`: `map_size_mb`, `max_readers`, `max_dbs`. A caller override wins, then the environment, then the file, then disk auto-tune for the map size.

`[storage.cache]`: `block_cache_mb`, `utxo_cache_mb`, `header_cache_mb`.

`[storage.indexing]`: `enable_address_index`, `enable_value_index`, `strategy`, `max_indexed_addresses`, `enable_compression`, `background_indexing`.

`[storage.compression]`: `block_compression_enabled`, `block_compression_level`, `utxo_compression_enabled`, `utxo_compression_level`, `witness_compression_enabled`, `witness_compression_level`.

`[storage.pruning]`: `mode` (`disabled`, `normal`, or `aggressive`), `keep_blocks`, `auto_prune`, `incremental_prune_during_ibd`. An omitted `mode` is `aggressive` and expects UTXO commitments. `keep_blocks` defaults to 288; `disabled` ignores it. `auto_prune` and `incremental_prune_during_ibd` default to false. Automatic passes are every 144 blocks. A key other than those four fails to load.

## `[ibd]`

Operator surface, including `dump_dir`. Fields: `chunk_size` (default `128`), `download_timeout_secs`, `mode`, `preferred_peers`, `max_ahead_blocks`, `memory_only`, `dump_dir`, `snapshot_dir`, `yield_interval`, `eviction`, `earliest_first`, `prefetch_workers`, `prefetch_queue_size`, `utxo_prefetch_lookahead`, `max_blocks_in_transit_per_peer`, `headers_timeout_secs`, `headers_max_failures` (default `10`), `dedicated`, `muhash_persist_interval`.

Runtime rollout switches (`BLVM_IBD_RAM_INDEX`, `BLVM_IBD_SCHEDULER`, `BLVM_IBD_RSS_BUDGET_MB`, `BLVM_IBD_COMMIT_INTERVAL_BLOCKS`, `BLVM_IBD_UNDO_HORIZON`) remain environment variables. Legacy checkpoint-export paths and 202 experiment toggles were retired; see [IBD UTXO engine: Operator environment variables](../node/ibd-engine.md#operator-environment-variables) and `blvm-node/docs/IBD_ENV_VARS.md`.

## Network, RPC, and limits

`[dos_protection]`: `max_connections_per_window`, `window_seconds`, `max_message_queue_size`, `max_active_connections`, `auto_ban_threshold`, `ban_duration_seconds`.

`[spam_ban]`: `spam_ban_threshold`, `spam_ban_duration_seconds`.

`[relay]`: `max_relay_age`, `max_tracked_items`, `enable_block_relay`, `enable_tx_relay`, `enable_dandelion`.

`[address_database]`: `max_addresses`, `expiration_seconds`.

`[dandelion]`, when the feature is compiled in: `stem_timeout_seconds`, `fluff_probability`, `max_stem_hops`.

`[peer_rate_limiting]`: `default_burst`, `default_rate`.

`[network_timing]`: `target_peer_count` (`target_outbound_peers` is an alias), `peer_connection_delay_seconds`, `addr_relay_min_interval_seconds`, `max_addresses_per_addr_message`, `max_addresses_from_dns`.

`[request_timeouts]`: `async_request_timeout_seconds`, `utxo_commitment_request_timeout_seconds`, `request_cleanup_interval_seconds`, `pending_request_max_age_seconds`, `storage_timeout_seconds`, `rpc_timeout_seconds`, `handshake_timeout_secs`, `connect_timeout_secs`.

`[protocol_limits]`: `max_protocol_message_length`, `max_addr_to_send`, `max_inv_sz`, `max_headers_results`.

`[background_tasks]`: `dos_cleanup_interval_secs`, `ban_cleanup_outer_interval_secs`, `chain_sync_check_interval_secs`, `chain_sync_timeout_secs`, `peer_eviction_interval_secs`, `ping_timeout_check_interval_secs`, `ping_interval_secs`, `peer_reconnection_interval_secs`, `ping_timeout_secs`, `peer_reconnection_stale_secs`.

`[replay_protection]`: `cleanup_interval_secs`, `message_id_expiration_secs`, `request_id_expiration_secs`, `future_tolerance_secs`.

`[ibd_protection]`: per-peer, per-IP, and per-subnet bandwidth caps, `max_concurrent_ibd_serving`, `ibd_request_cooldown_seconds`, `suspicious_reconnection_threshold`, `reputation_ban_threshold`, `reputation_penalty_per_request`, `enable_emergency_throttle`, `emergency_throttle_percent`.

## RPC, ban list, governance, modules

`[rpc]`: `max_request_size_bytes`, `rate_limit_when_auth_disabled`, `ip_rate_limit_burst`, `ip_rate_limit_rate`, `max_connections_per_ip_per_minute`, `batch_rate_multiplier_cap`, `connection_rate_limit_window_seconds`.

`[rpc_auth]`: `required`, `tokens`, `token_file`, `admin_tokens`, `certificates`, `username`, `password`, `rate_limit_burst`, `rate_limit_rate`, and the same IP rate-limit fields as `[rpc]`.

`[rest_api]`: `enabled`, `listen_addr`, `payment_endpoints_enabled` (does not select a route).

`[ban_list_sharing]`: `enabled` (default true), `share_mode` (`immediate`, `periodic`, `disabled`; default `periodic`), `periodic_interval_seconds` (default 300), `min_ban_duration_to_share` (default 3600).

`[governance]`, when the feature is compiled in: `enabled`, `commons_url`, `api_key`. An empty `api_key` uses `COMMONS_API_KEY`.

`[modules]`: `enabled`, `modules_dir`, `data_dir`, `socket_dir`, `enabled_modules`, `disabled_modules`, `registry_url`, `module_database_backend`, per-module tables, `watch_enabled`, `watch_auto_load`, `watch_auto_unload`, `marketplace_fetch_enabled`, `allow_unsigned_modules`. An unsigned module loads only when `allow_unsigned_modules` is true. An empty `registry_url` skips the GitHub checksum lookup.

`[module_resource_limits]`: `default_max_cpu_percent`, `default_max_memory_bytes`, `default_max_file_descriptors`, `default_max_child_processes`, `module_startup_wait_millis`, `module_socket_timeout_seconds`, `module_socket_check_interval_millis`, `module_socket_max_attempts`.

Each module has its own file at `{modules.data_dir}/{manifest name}/config.toml`. `[modules.<manifest name>]` overrides only the fields that module marks for the environment overlay. The manifest name is the table key. `[modules.blvm-stratum-v2]` is the miner TCP overlay. `[modules.stratum-v2]` is not.

## `[timers]`

`[timers]` is the node-owned timer service. `[module_timers.<name>]` overrides `max_timers` for one module. The behavior is on the [module system](../architecture/module-system.md#module-timers) page.

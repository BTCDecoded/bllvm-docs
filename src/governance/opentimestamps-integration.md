# OpenTimestamps Integration

## Overview

Bitcoin Commons designs OpenTimestamps (OTS) to anchor governance registries to the Bitcoin blockchain. The written schedule is published. Enforcement is off, and the keys are test keys. See [Governance Overview](overview.md).

## Purpose

OpenTimestamps integration serves as a temporal proof mechanism by:
- Anchoring governance registries to Bitcoin blockchain
- Providing cryptographic proof of governance state
- Creating immutable historical records
- Enabling verification of governance timeline

## Architecture

### Monthly Registry Anchoring

**Anchoring Schedule**:
- **Frequency**: Monthly on the 1st day of each month
- **Content**: Complete governance registry snapshot
- **Proof**: OpenTimestamps proof anchored to Bitcoin
- **Storage**: Local proof files and public registry


### Registry Structure

```json
{
  "version": "YYYY-MM",
  "timestamp": "YYYY-MM-DDTHH:MM:SSZ",
  "previous_registry_hash": "sha256:abc123...",
  "maintainers": [...],
  "authorized_servers": [...],
  "audit_logs": {...},
  "multisig_config": {...}
}
```


## OTS Client

### Client Implementation

The `OtsClient` handles communication with OpenTimestamps calendar servers:

- **Calendar Servers**: Multiple calendar servers for redundancy
- **Hash Submission**: Submits SHA256 hashes for timestamping
- **Proof Generation**: Receives OpenTimestamps proofs
- **Verification**: Verifies proofs against Bitcoin blockchain


### Calendar Servers

Default calendar servers:
- `alice.btc.calendar.opentimestamps.org`
- `bob.btc.calendar.opentimestamps.org`


## Proof Generation

### OTS Proof Format

- **Format**: Binary OpenTimestamps proof
- **Extension**: `.json.ots` (e.g., `YYYY-MM.json.ots`)
- **Content**: Cryptographic proof of registry existence
- **Verification**: Can be verified against Bitcoin blockchain

### Proof Process

1. **Calculate Hash**: SHA256 hash of registry JSON
2. **Submit to Calendar**: POST hash to OpenTimestamps calendar
3. **Receive Proof**: Calendar returns OTS proof
4. **Store Proof**: Save proof file locally
5. **Publish**: Make proof publicly available


## Registry Anchorer

### Monthly Anchoring

The `RegistryAnchorer` creates monthly governance registries:

- **Registry Generation**: Creates complete registry snapshot
- **Hash Chain**: Links to previous registry via hash
- **OTS Stamping**: Submits registry for timestamping
- **Proof Storage**: Stores proofs for verification


### Registry Content

Monthly registries include:
- Maintainer information
- Authorized servers
- Audit log summaries
- Multisig configuration
- Previous registry hash (hash chain)


## Verification

### Proof Verification

OTS proofs can be verified:

```bash
ots verify YYYY-MM.json.ots
```


### Verification Process

1. **Load Proof**: Read OTS proof file
2. **Verify Structure**: Validate proof format
3. **Check Calendar**: Verify calendar server signatures
4. **Verify Bitcoin**: Check Bitcoin blockchain anchor
5. **Verify Hash**: Confirm hash matches registry

## Integration with Governance

### Audit Trail Anchoring

Audit log entries are anchored via monthly registries:

- **Monthly Snapshots**: Complete audit log state
- **Hash Chain**: Links between monthly registries
- **Immutable History**: Cannot be retroactively modified
- **Public Verification**: Anyone can verify proofs


### Governance State Proof

Monthly registries prove governance state:

- **Maintainer List**: Who had authority at that time
- **Server Authorization**: Which servers were authorized
- **Configuration**: Governance configuration snapshot
- **Timeline**: Historical record of changes

## Configuration

```toml
[ots]
enabled = true
aggregator_url = "https://alice.btc.calendar.opentimestamps.org"
monthly_anchor_day = 1  # Anchor on 1st of each month
registry_path = "./registries"
proofs_path = "./proofs"
```


## Source

- [anchor.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/ots/anchor.rs)
- [client.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/ots/client.rs)
- [verify.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/ots/verify.rs)
- [entry.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/audit/entry.rs)
- [config.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/config.rs)
- [blvm-commons/src/ots/](https://github.com/BTCDecoded/blvm-commons/tree/main/src/ots/), [blvm-commons/src/audit/](https://github.com/BTCDecoded/blvm-commons/tree/main/src/audit/) (blvm-commons/src/audit/`)


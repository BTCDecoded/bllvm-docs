# Nostr Integration

## Overview

Bitcoin Commons designs Nostr (Notes and Other Stuff Transmitted by Relays) for governance transparency. The written schedule is published. Enforcement is off, and the keys are test keys. See [Governance Overview](overview.md).

## Purpose

Nostr integration serves as a transparency mechanism by:
- Publishing real-time governance status updates
- Providing public verification of server operations
- Enabling decentralized monitoring of governance events
- Creating an immutable public record of governance actions

## Multi-Bot System

### Bot Types

The system uses multiple bot identities for different purposes:

- **gov**: Governance announcements and status updates
- **dev**: Development updates and technical information
- **research**: Educational content (optional)
- **network**: Network metrics and statistics (optional)


### Bot Configuration

```toml
[nostr.bots.gov]
nsec_path = "env:GOV_BOT_NSEC"  # or file path
npub = "npub1..."
# Placeholder LN address (RFC 2606); use a real address in production.
lightning_address = "gov@example.org"

[nostr.bots.gov.profile]
name = "@BTCCommons_Gov"
about = "Bitcoin Commons Governance Bot"
picture = "https://bitcoincommons.org/logo.png"
```


## Nostr Client

### Client Implementation

The `NostrClient` manages connections to multiple Nostr relays:

- **Multi-Relay Support**: Connects to multiple relays for redundancy
- **Event Publishing**: Publishes events to all connected relays
- **Error Handling**: Handles relay failures gracefully
- **Retry Logic**: Automatic retry for failed publishes


### Relay Management

```rust
let client = NostrClient::new(nsec, relay_urls).await?;
client.publish_event(event).await?;
```


## Event Types

### Governance Status Events (Kind 30078)

Published hourly by each authorized server:
- Server health status
- Binary and config hashes
- Audit log status
- Tagged with `d:governance-status`


### Server Health Events (Kind 30079)

Published when server status changes:
- Uptime metrics
- Last merge information
- Operational status
- Tagged with `d:server-health`


### Audit Log Head Events (Kind 30080)

Published when audit log head changes:
- Current audit log head hash
- Entry count
- Tagged with `d:audit-head`


### Governance Action Events

Published for governance actions:
- PR merges
- Review period notifications
- Keyholder announcements


## Governance Publisher

### Status Publishing

The `StatusPublisher` publishes governance status:

- **Hourly Updates**: Regular status updates
- **Event Signing**: Events signed with server key
- **Multi-Relay**: Published to multiple relays
- **Error Recovery**: Handles relay failures


### Action Publishing

The `GovernanceActionPublisher` publishes governance actions:

- **PR Events**: Merge and review events
- **Keyholder Events**: Signature announcements
- **Fork Events**: Governance fork decisions


## Zap Tracking

### Zap Contributions

Zaps are tracked for contribution-based voting:

- **Zap Tracker**: Monitors Nostr zaps
- **Contribution Recording**: Records zap contributions
- **Vote Conversion**: Converts zaps to votes
- **Real-Time Processing**: Processes zaps as received


### Zap-to-Vote

Zaps to governance events become votes:

- **Proposal Zaps**: Zaps to governance event IDs
- **Vote Weight**: Calculated using quadratic formula
- **Vote Type**: Extracted from zap message
- **Database Storage**: Stored in proposal_zap_votes table


## Configuration

```toml
[nostr]
enabled = true
relays = [
    "wss://relay.bitcoincommons.org",
    "wss://nostr.bitcoincommons.org"
]
publish_interval_secs = 3600  # 1 hour
governance_config = "commons_mainnet"

[nostr.bots.gov]
nsec_path = "env:GOV_BOT_NSEC"
npub = "npub1..."
# Placeholder LN address (RFC 2606); use a real address in production.
lightning_address = "gov@example.org"
```


## Real-Time Transparency

### Public Monitoring

Anyone can monitor governance via Nostr:

- **Event Filtering**: Filter by event kind and tags
- **Relay Queries**: Query any Nostr relay
- **Real-Time Updates**: Receive updates as they happen
- **Verification**: Verify event signatures

### Event Verification

All events are signed:

- **Server Keys**: Each server has Nostr keypair
- **Event Signing**: Events signed with server key
- **Public Verification**: Anyone can verify signatures
- **Tamper-Evident**: Cannot modify events without breaking signature

## Source

- [bot_manager.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/nostr/bot_manager.rs)
- [config.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/config.rs)
- [client.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/nostr/client.rs)
- [events.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/nostr/events.rs)
- [governance_publisher.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/nostr/governance_publisher.rs)
- [publisher.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/nostr/publisher.rs)
- [zap_tracker.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/nostr/zap_tracker.rs)
- [zap_voting.rs](https://github.com/BTCDecoded/blvm-commons/blob/main/src/nostr/zap_voting.rs)
- [blvm-commons/src/nostr/](https://github.com/BTCDecoded/blvm-commons/tree/main/src/nostr/)


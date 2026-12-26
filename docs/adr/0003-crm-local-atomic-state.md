# ADR 0003: Make local CRM updates atomic before replacing JSON

Status: Proposed

## Context

The CRM is intended to run as one local process. Its JSON file is already the source of truth for lead notes and statuses. Tests using synthetic data showed that the previous read-modify-write could lose parallel updates or report success after failing to write. A damaged existing file could be replaced by an apparently successful edit. The priorities are data integrity, compatibility and low operational cost.

## Alternatives

1. Keep direct writes and only report their errors. It has little code cost and preserves format, but can still leave an incomplete file if interrupted and does not prevent concurrent updates from colliding.
2. Use a lock and write a complete replacement in the same directory. It preserves the current format and local install, but the lock protects one process rather than multiple workers or machines.
3. Migrate to SQLite immediately. Transactions would be useful for shared-state and richer queries, but a format migration, backups, and upgrade tests add risk and cost without a requirement for multiple processes.

## Decision

Keep the existing JSON schema. Serialize access within the local process and replace completed files atomically; never write over unreadable existing state. Python's [`os.replace` documentation](https://docs.python.org/3.10/library/os.html#os.replace) was consulted in December 2026.

## Consequences

A failed read or write is visible to the HTTP caller. Normal reads and updates retain the same response payloads. The approach does not support multi-process writers. If the product grows beyond its local deployment, reconsider SQLite or a managed database before running more than one writer.

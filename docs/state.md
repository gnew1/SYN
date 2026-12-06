# SYN-CAP 0.13: explicit local state capability
This is a host-level capability adapter, not arbitrary language-level I/O. A pure schema module accepts exactly state and request and returns a nominal record containing exactly state and result. The returned state type must equal the input state type. Only the invoking user supplies a file path; the SYN program cannot inspect the filesystem, choose paths, launch a process or call the network.

~~~sh
python pmv.py state-init counter.json --program examples/counter.synmt --value '{"count":0}'
python pmv.py state-step counter.json --program examples/counter.synmt --request 3
python pmv.py state-read counter.json
python pmv.py state-step counter.json --program examples/counter.synmt --request 3 --commit --expect HASH
~~~
Use the id returned by state-read in place of HASH. Preview is read-only. Commit explicitly grants write for the supplied path and requires the exact current content identity. Program identity is pinned at initialization; other programs cannot silently update state. A failed transition, wrong type, contract error, exhausted fuel, stale identity or lock conflict does not replace state. Revision and parent identity are recorded; no history retention, signatures or authenticated ledger are provided. A hash checks integrity, not authenticity.

For cooperating writers, an exclusive sibling lock serializes updates; a temporary file in the same directory is flushed and fsynced then atomically replaced. An injected pre-replacement failure is tested. This is not a distributed transaction or a power-loss durability guarantee: directory fsync, process-kill tests and multi-filesystem behavior remain open. A crashed writer can leave a lock; inspect the directory and remove it manually only when no writer is active. The parent directory must be trusted and already exist; do not use adversarial filesystem paths, network shares or concurrent noncooperating writers. Symlink leaf rejection is best effort, not an OS sandbox. State is plaintext JSON, not encrypted. No general file/network capability, secret storage or database integration yet.

The portable acceptance test initializes, previews, commits, reloads in a new process and rejects a stale commit. The pure transition remains compilable by the existing compiler independently of the host adapter.

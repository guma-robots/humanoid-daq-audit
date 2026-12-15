# Security Policy

## Reporting a Vulnerability

If you discover a security issue or parsing bug in `humanoid-daq-audit`, please report it privately by emailing `opensource@lllrobots.com` with:

- Affected version and input format (`json`, `jsonl`, `csv`, `parquet`, or `hdf5`)
- Minimal anonymized reproduction payload
- Expected vs. observed behavior

Do not include private dataset credentials, internal hostnames, or raw customer recordings in public issues.

## Safety Scope

`humanoid-daq-audit` performs read-only offline inspection of recorded robot telemetry and never connects to or actuates physical hardware. Before deploying policies trained on audited episodes, validate them in `unitree_mujoco` or Isaac Lab, use a load-rated overhead gantry for humanoids, and keep a wired hardware E-stop within reach.

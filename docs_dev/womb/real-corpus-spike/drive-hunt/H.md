# Drive H: — genie-registry hunt (2026-12-02)

## Identity guard (every connection)
- Hostname: `DESKTOP-B6NEHFT` ✓
- User: `cody` ✓
- CPU: AMD Ryzen 7 3700X ✓
- Route: codypc-exec route 1. Read-only throughout; nothing modified.

## Volume identity
- Label: **VenToyDrive**
- Filesystem: NTFS
- DriveType: Removable
- Total size: 33,538,048 bytes (~32 MB)
- Free: 23,183,360 bytes

This is the small Ventoy boot partition of a removable stick — not a data volume.

## Search performed
- Full recursive listing of the entire volume (it is 32 MB; exhaustive, not sampled).
- Targeted DB search across the whole volume: `*.db`, `*.sqlite`, `*.sqlite3` — **0 hits**.
- Filename search for registry/genie/wa-appellate/rhetorical/labels_audit material is subsumed by the exhaustive listing: no such files exist on the volume.

## Contents (complete)
- `H:\System Volume Information\IndexerVolumeGuid` (76 bytes)
- `H:\System Volume Information\WPSettings.dat` (12 bytes)

Nothing else.

## Verdict
**NEGATIVE — proven.** H: holds no database of any kind, and at 32 MB total capacity it is physically incapable of holding the ~29 GB genie-registry.db or any >500 MB candidate. No scratch-copy verification was needed; there are no candidates.

## Bottom line
Drive H: is fully accounted for. The healthy registry copy is not here.

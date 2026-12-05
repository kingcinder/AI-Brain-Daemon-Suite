# Letterless unmounted volumes — identification, codypc, 2026-12-02 ~06:10 PST

Identity guarded on the probing connection: DESKTOP-B6NEHFT / cody /
AMD Ryzen 7 3700X. Strictly read-only: nothing mounted, no letters
assigned, no repair run. Sources: `mountvol` listing, Get-Volume,
Get-Partition (Disk 2 detail + all-letterless sweep), correlated against
inventory.md.

## Verdict: BOTH volumes ARE the EFI / Recovery pair from the inventory — CLOSED

### Volume{c9011647-3aba-4d6f-8bb7-4c83bd44bc7c} — NO MOUNT POINTS

| Field | Value |
|---|---|
| Disk / partition | Disk 2 (Seagate BarraCuda 510 NVMe), Partition 1 |
| Partition GUID | {c9011647-3aba-4d6f-8bb7-4c83bd44bc7c} — matches the volume GUID exactly |
| GPT type | {c12a7328-f81f-11d2-ba4b-00a0c93ec93b} — EFI System Partition |
| Type / flags | System, IsSystem=True, IsHidden=True |
| Offset | 1,048,576 |
| Partition size | 209,715,200 bytes (200 MiB) |
| Get-Volume size / FS | 205,520,896 bytes, FAT32, Fixed, Healthy |

**This is the inventory's EFI partition (209 MB FAT32).** At ~0.2 GB it is
two orders of magnitude below the smallest known registry copy
(13.4 GB). It cannot hold a genie-registry copy. **Closed.**

### Volume{c10477d3-a658-4ce5-be5a-658661a30714} — NO MOUNT POINTS

| Field | Value |
|---|---|
| Disk / partition | Disk 2 (Seagate BarraCuda 510 NVMe), Partition 4 |
| Partition GUID | {c10477d3-a658-4ce5-be5a-658661a30714} — matches the volume GUID exactly |
| GPT type | {de94bba4-06d1-4d40-a16a-bfd50179d6ac} — Windows Recovery |
| Type / flags | Recovery, IsHidden=True |
| Offset | 499,289,948,160 |
| Partition size | 816,840,704 bytes (~779 MiB) |
| Get-Volume size / FS | 816,836,608 bytes, NTFS, Fixed, Healthy |

**This is the inventory's Recovery partition (817 MB NTFS).** At ~0.8 GB
it is far below the smallest known registry copy (13.4 GB). It cannot
hold a genie-registry copy. **Closed.**

## Completeness note

The all-disk letterless sweep found exactly one further letterless
partition: Disk 2 Partition 2, the 16 MB Microsoft Reserved (MSR)
partition (GPT type {e3c9e316-0b5c-4db8-817d-f92df00215ae}, GUID
{d8d6002f-1cc5-4aea-b594-701641e5696f}, offset 210,763,776). It has no
mountvol volume entry and no filesystem — it is not a data volume and
cannot hold files at all. With that, **every partition on every disk on
codypc is now accounted for**: there are no other unmounted volumes,
letterless or otherwise, that could hold a registry copy.

# Volume inventory — codypc, 2026-12-02 ~06:04 PST

Identity guarded on the probing connections: DESKTOP-B6NEHFT / cody /
AMD Ryzen 7 3700X. Sources: Get-Volume, Get-Disk, Get-Partition, one batch.

## Disks and partitions (complete — every partition on every disk)

| Disk | Device | Bus | Partition | Letter | Label | FS (as Windows sees it) | Size |
|---|---|---|---|---|---|---|---|
| 0 | Seagate ST1500DM003-9YN16G, 1.5 TB, GPT | SATA | 1 | D: | — | **none reported (ext4)** | 1,500,166,225,920 |
| 1 | WDC WD10EZEX-75ZF5A0, 1 TB, GPT | SATA | 1 | F: | — | **none reported (ext4)** | 999,544,586,240 |
| 2 | Seagate BarraCuda 510 SSD ZP500CM30001, 500 GB, GPT | NVMe | 1 | *(none)* | — | FAT32 (EFI System) | 209,715,200 |
| 2 | | NVMe | 3 | C: | New Volume | NTFS | 499,062,403,072 (free ~175 GB) |
| 2 | | NVMe | 4 | *(none)* | — | NTFS (Recovery) | 816,840,704 |
| 3 | Samsung Flash Drive FIT, 64 GB, GPT | USB | 1 | E: | Ventoy | exFAT | 64,125,779,968 |
| 3 | | USB | 2 | H: | VenToyDrive | NTFS | 33,554,432 |
| 4 | USB DISK 3.2, 2 TB, MBR | USB | 1 | I: | Ark | NTFS | 2,000,393,601,024 (free ~32 GB) |
| — | *(no disk/partition)* | — | — | G: | — | CD-ROM, size 0 | 0 — no media |

## Findings that correct the brief's premises

- **J: and K: do not exist.** No such letters, no unlettered partitions left
  to carry them. The live letter set is C, D, E, F, G, H, I — nothing else.
  (The C,E,G,H,I,J,K list came from an earlier probe; it does not match the
  machine today.)
- **G: is a phantom optical letter** — CD-ROM type, size 0, no media, no
  backing partition on any disk. There is nothing on it to walk.
- **ext4 volumes unreadable from Windows natively: D: and F:.** Both report
  size 0 / no filesystem in Get-Volume. Both were already covered by the
  first hunt through the read-only ext4 channel (F: genie tree hashed in
  full; D: 216k-file name hunt) — they are *not* part of the unwalked set.
- The two unlettered partitions (EFI 209 MB FAT32, Recovery 817 MB NTFS)
  are far below the smallest known registry copy (13.4 GB); neither can
  hold a genie-registry.db.
- Walked by hunt 1 already: C:, E:, I: (full metadata walks), F: and D:
  (ext4 channel). Genuinely unwalked before this run: H: (33 MB Ventoy
  ESP partition) and the two unlettered system partitions.

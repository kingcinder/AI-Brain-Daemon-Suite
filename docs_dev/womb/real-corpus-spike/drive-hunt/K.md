# Drive Hunt — K: (2026-12-02)

**Verdict: NO SUCH DRIVE. K: does not exist on codypc — there is nothing to
search.** This is a proven negative about the letter itself, not an unreadable
volume: K: appears in no volume list, no logical-disk list, and no partition
carries or could carry the letter. Every disk and partition on the machine is
enumerated below and accounted for; none is K:.

Method: codypc identity guarded on every connection (DESKTOP-B6NEHFT / cody /
AMD Ryzen 7 3700X, probed fresh). Read-only probes only; nothing modified.

## Evidence

- `Get-Volume -DriveLetter K` → no volume. `Test-Path 'K:\'` → False.
- `Get-Volume` (all): G (CD-ROM, 0), F (Fixed, 0 — ext4, not ready),
  H (VenToyDrive NTFS 33 MB), C (NTFS 499 GB), D (Fixed, 0 — ext4, not ready),
  one unlettered NTFS 817 MB (recovery), one unlettered FAT32 206 MB (EFI),
  I (Ark NTFS 2.0 TB), E (Ventoy exFAT 64 GB). **No K.**
- `Win32_LogicalDisk`: C:, D:, E:, F:, G:, H:, I: only. **No J:, no K:.**
  (The earlier pre-flight note listing letters "C,E,G,H,I,J,K" overstated
  reality — J: does not exist either.)

## Full disk/partition inventory (Get-Disk / Get-Partition)

| Disk | Device | Partitions |
|---|---|---|
| 0 | ST1500DM003-9YN16G (1.5 TB) | 1 = D: (1,500,166,225,920 B) — ext4 Data tree, covered by first hunt |
| 1 | WDC WD10EZEX-75ZF5A0 (1.0 TB) | 1 = F: (999,544,586,240 B) — ext4, covered by first hunt |
| 2 | Seagate BarraCuda 510 SSD (500 GB) | EFI 210 MB (unlettered), MSR 16 MB (unlettered), C: NTFS, Recovery 817 MB (unlettered) |
| 3 | Samsung Flash Drive FIT (64 GB) | 1 = E: (Ventoy exFAT), 2 = H: (VenToyDrive 33 MB) |
| 4 | USB DISK 3.2 (2.0 TB) | 1 = I: (Ark NTFS) — covered by first hunt |

The only unlettered partitions are the boot SSD's EFI, MSR, and Recovery
system partitions — none can hold a user registry copy, and none is K:.

## Conclusion

K: is fully accounted for: the letter is unassigned and no unexamined data
partition exists on codypc. No candidate DB was found because there is no
volume to find one on. The registry hunt's proven-negative verdict stands
unchanged; no healthy genie-registry.db exists on this drive letter.

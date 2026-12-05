# Drive Hunt — G: (2026-12-02)

**Verdict: NOTHING TO SEARCH — G: is an empty CD-ROM drive.** No media, no
filesystem, no bytes. A genie-registry.db cannot exist on G: because nothing
exists on G:.

## Identity guard

Every codypc connection verified before probing: hostname
`DESKTOP-B6NEHFT`, user `cody`, CPU `AMD Ryzen 7 3700X 8-Core Processor`.
Real PC confirmed. All operations read-only; nothing modified.

## Evidence

- `vol G:` → **"The device is not ready."**
- `dir G:\` → **"The device is not ready."**
- `Win32_LogicalDisk` for `G:` → `DriveType=5`, Description **"CD-ROM
  Disc"**, FileSystem empty, Size empty, FreeSpace empty, VolumeName empty.
- `Win32_Volume` for `G:` → DriveType 5, no label, no filesystem, no
  capacity, no free space.
- `Get-Volume -DriveLetter G` produced no volume data (consistent with a
  letter assigned to an optical device with no disc inserted).

DriveType 5 = CD-ROM. The letter belongs to an optical drive with no disc
in it — there is no mounted filesystem, so the targeted search
(`*registry*.db`, `*genie*.db`, `*.db`/`*.sqlite` > 500 MB, filename hits
for wa-appellate / rhetorical / labels_audit) has no target to run against.
This is not an unreadable-ext4 case; it is an empty drive.

## Cross-check against physical disks

codypc has 5 physical disks; none maps to a G: storage volume:

| Disk | Model | Maps to |
|---|---|---|
| 2 | Seagate BarraCuda 510 SSD 500 GB | C: (NTFS, hunted) |
| 3 | Samsung Flash Drive FIT USB 64 GB | E: exFAT "Ventoy" + H: (hunted) |
| 4 | USB DISK 3.2 2 TB | I: "Ark" NTFS (hunted) |
| 0 | Seagate ST1500DM003 1.5 TB | D:/F: ext4 tree (hunted from source) |
| 1 | WDC WD10EZEX 1 TB | D:/F: ext4 tree (hunted from source) |

## Conclusion

G: is accounted for with a verdict: **empty CD-ROM, no media, no registry
copy possible.** Consistent with the first hunt's one-line note ("G:/H:
report 0 GB, empty"), now confirmed at the device level. The corpus
blocker is unchanged by this drive.

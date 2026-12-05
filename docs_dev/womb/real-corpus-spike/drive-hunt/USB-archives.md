# Drive Hunt — USB/External Storage, Archives on Other Drives, Backup Caches (2026-12-02)

**Agent slice:** attached/external storage enumeration (bus types), archive
listings on G:/H:/J:/K:, and Windows File History / backup sets / OneDrive
local caches on any drive. One of six parallel drive-hunt agents; filename
walks of G:/H:/J:/K: belong to sibling agents and were not redone here.

**Verdict: NEGATIVE for this slice.** No healthy `genie-registry.db` copy —
and no candidate of any kind — exists on external storage, in archives on
the other drive letters, or in any backup cache. No candidate was found, so
no scratch-copy verification or extraction was performed.

Method: codypc identity guarded on every connection (DESKTOP-B6NEHFT /
cody / AMD Ryzen 7 3700X, verified live this run). Read-only throughout;
nothing on codypc was modified, moved, or deleted.

---

## 1. Attached / external volumes (bus type per volume)

Live enumeration (Get-Disk / Get-Volume / Get-Partition, this run):

| Disk | Device | Bus | Size | Volumes |
|---|---|---|---|---|
| 0 | ST1500DM003-9YN16G | SATA | 1,397 GB | D: (ext4, 1,397 GB) — internal, first-hunt covered |
| 1 | WDC WD10EZEX-75ZF5A0 | SATA | 931 GB | F: (ext4, 931 GB) — internal, first-hunt covered |
| 2 | Seagate BarraCuda 510 SSD | NVMe | 466 GB | C: (NTFS) + two unlettered partitions |
| 3 | Samsung Flash Drive FIT | **USB** | 59.8 GB | E: (Ventoy, exFAT) + H: (NTFS, 0 GB) |
| 4 | USB DISK 3.2 | **USB** | 1,863 GB | I: ("Ark", NTFS) |

- **The only external storage attached is Disk 3 (Ventoy stick) and Disk 4
  (Ark).** PnP shows exactly two USB mass-storage devices. Both were
  full-walked by the first hunt (registry/genie patterns, large DBs,
  archive listings): nothing. No new or previously unseen external volume
  exists to search.
- **G: is a virtual CD-ROM device with no media** — `Get-ChildItem G:\`
  fails with "path does not exist"; Get-Volume reports 0 GB. Nothing to
  search, by construction.
- **J: and K: do not exist as volumes on this machine.** Current letters
  end at I:. (Any sibling-agent premise of J:/K: walks resolves to this:
  there is nothing mounted at those letters.)
- **H:** (Ventoy's second partition, 0 GB usable) contains only
  `System Volume Information`. No files, no archives.
- The two unlettered partitions on Disk 2 are the EFI system partition
  (0.2 GB FAT32) and the recovery partition (0.8 GB NTFS) — each
  arithmetically incapable of holding a ~29 GB registry file.

## 2. Archives on G:/H:/J:/K:

**None exist.** G: has no media, H: holds only System Volume Information,
J:/K: are not mounted. There is no archive file on any of these letters to
list. Archive coverage for the archives that do exist on external/USB
media stands on the first hunt's listing inspections, not repeated here:
`wa-law.org-main.zip` (C:/I: copies), `The Epics - Complete Repo.zip`,
Toyota ISTA zip, `MediCat.USB.v21.12.7z` — no .db / genie entries in any
listing; remaining I: archives are phone-firmware and driver packages.

## 3. File History / backup sets / OneDrive caches (all drives)

- **File History: not in use.** The per-user config directory
  (`AppData\Local\Microsoft\Windows\FileHistory`) does not exist, and a
  depth-3 directory search for any `FileHistory` data folder across C:, I:,
  and E: found none. No File History backup set exists on any drive.
- **OneDrive: not present on this install.** No OneDrive folder in the
  `cody` profile (the only real user profile), no
  `AppData\Local\Microsoft\OneDrive`, no OneDrive process. There is no
  OneDrive local cache to search.
- **Windows Backup sets:** no `WindowsImageBackup` directory at any drive
  root (C:, I:, E: checked). VSS shadow copies were already checked by the
  first hunt (all predate the WA LAW tree landing; dead lead).
- The only backup-named directory on any root is `I:\authenticator backup`
  — two tiny text files (206 B and 31 B, credential recovery notes by
  filename). Not a database, not a candidate.
- **Recycle bins** (C:, I:): no genie/registry-named files in either
  `$Recycle.Bin`.

## Conclusion

External storage, other-drive archives, and backup caches are all
accounted for and empty of candidates. Combined with the first hunt, every
storage surface attached to or reachable from codypc has now been checked:
the only registry copies in existence remain the three byte-identical,
malformed ones. Recovery-from-copy stays closed; the remaining unblock
paths (regeneration from passages/proposals, or `.recover` surgery on a
scratch copy) are unchanged and are the owner's call.

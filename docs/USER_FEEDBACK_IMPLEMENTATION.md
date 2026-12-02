# (3) TagMaster user feedback implementation

2026-12-02; approved reference 8b8b80850d4ccdd43e1520687bb47c5915be84cb.
Source branch codex/tagmaster-ui-refresh-20261201. Version 0.4.0, product name/icon,
app_id tag-master, AsepriteTagMaster.exe and launcher preservation paths unchanged.
No build, release candidate, catalog, operational deployment or icon selection.

## Policy replacement (supersedes the previous 10MB development policy)

- No size threshold, upper output bound or size-driven retries. Every nonempty
  supported source is inspected, including tiny files. include_small remains only
  as a compatibility keyword for old callers; it does not affect eligibility.
- Auto N defaults to 2 and must be an integer between 2 and the file's tag count.
  Ordered cumulative-frame quantile cuts choose the nearest valid tag boundary,
  reserving at least one tag for each remaining output. This is approximate frame
  balance, not a globally optimal byte or frame partition. Ties choose the earlier
  cut. No tag is cut and N is never silently reduced.
- Preview and execution call the same pure range function. Manual multiple cuts
  are used verbatim after sorting/deduplication, never adjusted for output size.
  A one-tag file has no valid split boundary; this is not a size restriction.
- Multi-file auto sends the same N to every file; too-few tags fail that file.
  Unsupported structures still fail; existing staging, final source lock/hash,
  no overwrite, reopen, duration, pixels, metadata and coverage checks remain.
- UI says animation file split, shows actual sizes as information and an exact
  range plan. Existing 10MB tests were replaced by count/size-independent tests;
  original transaction/failure/backup-input protections were not weakened.

## Backup storage

settings.json adds backup_mode (local default / fixed) and backup_folder. Existing
keys and dictionary/rule formats are preserved. Cancel never writes the new values.
The report's save confirmation shows actual per-source directories and opens a
backup-only settings dialog; explicit changes persist for subsequent runs even if
the user later cancels the resource save (the confirmation explains this).

- Local: source-directory/.aseprite_backup, retaining existing backups untouched.
- Fixed: selected-root/.aseprite_backup/source-directory-name_SHA256-prefix.
  A local .backup_source.json maps the canonical source directory; same basenames
  from different directories remain separate. A mapping mismatch aborts.
- The selected root is never hidden. Only the actual .aseprite_backup subtree is
  excluded by existing input collection; ordinary assets in the selected root
  remain eligible. The project's ignore list also excludes backup metadata.
- Existing absolute directory required; drive roots, existing backup areas,
  original directory selected as fixed root, generated-root links/junctions and
  linked mappings are rejected. There is no fallback to another directory.
- Exclusive .partial creation, timestamp/microseconds + random identity, fsync,
  original/backup SHA-256 comparison, then no-overwrite publication. Failed partials
  stay inside the excluded backup area, not as successful .aseprite files.
- ApplyThread cannot invoke saving Lua when backup/permissions/copy/verification
  fails. Result/log includes the actual backup path. Existing source save and
  post-save tag/Repeat verification continue. This is not crash-atomic resource
  replacement and does not claim automatic original restoration after host failure.

## UX and Windows

Tag word replacement now has the requested label, explains case-sensitive partial
substring and sequential replacement, and has one input/output example instead of
duplicated previews. Dictionary access remains on main, not duplicated in settings.
Introduction adds company naming purpose and actual Loop/Repeat synthetic examples;
the rules dialog describes exact current behavior, not a newly imposed policy.

DWM native captions use supported attributes 20 (fallback 19), with optional
caption/text colors; standard window frames are retained. Qt Show/WinIdChange
application is queued to avoid native-message reentrancy and skips offscreen.
Unsupported OS/API falls back without blocking the app. Known PS2ASE UI references
were inspected; DWM calls were not found in those references, so this helper follows
the documented Windows API rather than claiming a copied PS2ASE implementation:
https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
OS-owned native file pickers are outside the application's caption guarantee.

## Verified

- Updated engine 52, GUI 23, prior UI 13 and polish 11 tests passed. New feedback
  tests 10, including >10MB single-tag outputs via mock, fixed backup persistence,
  same-name source mapping, exclusion, failed hash, no CLI on backup failure,
  unchanged N across files, native fallback and exact old naming behavior.
- New feedback 10 + GUI 23 also passed at Qt scale 2. Stability script and compile
  checks passed. Unchanged lower-level pixel/parser tests remain in the engine suite.
- Actual Aseprite on OS-temp copies of the existing 2,659,969-byte sample: auto N=3
  tag ranges 1-20 / 21-38 / 39-55, sizes 858017 / 993539 / 809337 bytes. Manual
  boundaries 1,20,54 produce four sizes 71067 / 787412 / 1771253 / 31623 bytes.
  All reopen/pixel/metadata/duration/tag checks passed. Existing output conflict
  rejected; requesting 21 outputs from a 20-tag result rejected without publication.
- Two same-name copies in different folders saved to the selected fixed root,
  backup SHA-256 and saved tags/Repeat verified, input collection excluded backups.
  Original sample SHA-256 unchanged: 9438211a737daa0279eac42ce3224e166123bbcff6df6ca8f5d48c6a070cd21f.
- Native Windows build 26200, nine actual Qt application window/dialog types queried
  DWM attribute 20 successfully (value 1), normal process exit. An initial direct
  call emitted COM reentrancy diagnostics; queued application passed the recheck.
  This is actual native attribute validation, not a full manual titlebar visual audit.

## Existing rule audit / decisions still required

No changes to correct_spelling_detailed, format_tag_name_details, DEFAULT_DICTIONARY,
DEFAULT_TYPO_CORRECTIONS or dictionary_rules.py correction policy.

| Input | Actual output | Special Loop |
| --- | --- | --- |
| attackEnd | AttackEnd | no |
| attack_end / Attack__End | Attack_End | no |
| attack01 | Attack01 | no |
| Idle(Loop) | Idle_(Loop) | yes |
| Idle_loop | Idle_Loop | no |
| backt / mutantl | Backt / Mutantl | no |
| deactive / ultskill / colorchange | Deactive / Ultskill / Colorchange | no |

The questionable words are protected exact dictionary entries, not fuzzy errors.
Whether to revise them requires user decisions and review of existing custom data
(removing a built-in alone may not remove the same word from the user dictionary).
AttackEnd vs Attack_End and broader Loop recognition also remain undecided.

Remaining: independent PC/manual input and titlebar visual acceptance, OS-native
picker themes, network-storage/real ACL/power-loss backup behavior, large real
resource performance and future packaged EXE/launcher verification. No ordinary
user data, original resources, existing backups or running user apps were changed.

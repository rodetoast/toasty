# Product identity and final UX — 2026-12-02

User approved **Aseprite Tag Tools** and the final PNG attachment after implementation fd2cf88.
Work continues on `codex/tagmaster-ui-refresh-20261201`, not the original dirty Desktop source.

## Identity and compatibility

`APP_NAME`, main header/title, introduction, About, user-facing VERSION.txt and rules help use
the new display name. QApplication's display name and default window icon propagate to dialogs
and standard Windows window/taskbar icons. Storage application name and AppUserModelID are
not changed. `tag-master`, `AsepriteTagMaster.exe`, repo, custom dictionary/settings/log paths,
backup mappings and update contracts remain. Historical records, staging marker and packaging
filenames are not globally renamed.

Approved source artwork/byte hash and conversion details are in
[design references](design-references/product-identity-20261202/README.md).
ICO9 sizes and launcher PNG are under `assets/product/`; the existing spec bundles assets and
now explicitly assigns the ICO to EXE. This is a tested source packaging contract, not a built
EXE verification. PE icon resources, Explorer/taskbar icon-cache behavior and launcher display
must be accepted when a future build is separately approved.

## UX

- Manual split hides the entire auto count row. Switching back preserves requested N and
  selected manual boundaries. Engine/ranges/failure handling are untouched.
- Settings default height480; content top-aligned, technical backup text collapsed, footer
  pinned outside the scroll body. Real long paths/expanded details remain scrollable.
- Save confirmation separates target/changed-tag counts, scrollable actual backup paths,
  change-location action, original protection and optional settings/failure details. It still
  validates settings before acceptance and writes no resources on cancel. Backup policy/Lua
  code is unchanged. Settings explicitly saved in a nested dialog persist even on outer cancel.
- Introduction explains the file -> review -> selected save flow and separate split outputs.
  Help starts with correction reasons and real before/after examples. Technical ordering,
  fuzzy thresholds/wordninja/coverage are collapsed, not removed. Naming and dictionary content
  are not changed. Suspicious dictionary words/Loop interpretation decisions remain pending.

## Verification

- 64 focused tests passed (identity7 + feedback10 + UI13 + polish11 + splitGUI23).
  After adding compact settings coverage, identity8 passed at 100% and 200%.
- Dependency/version check using the existing Desktop venv reports Aseprite Tag Tools v0.4.0,
  build dev. Compile, test_fuzz.py, test_bug.py, test_stability.py passed.
- Direct worktree `run_app.bat --check` could not create a local venv: installed `py -3` launcher
  has no registered interpreter. No script/launcher change or new environment was made. The
  existing Desktop UI_TEST shortcut already runs this worktree with the working Desktop venv;
  its equivalent dependency/main import check above passed. Do not report the batch as passed.
- Owned native Windows build26200 Qt main/report/split/dictionary/settings/introduction/rules/
  confirmation/backup dialogs all had DWM20=1 and nonzero WM_GETICON big/small handles; normal
  exit. Existing running user apps were not controlled. Not a manual taskbar visual acceptance.
- Approved original SHA/transparent corner, every ICO PNG entry dimensions/alpha, inherited
  dialog icons, unchanged EXE basename and spec asset inclusion checked without building.
- Earlier actual copy-only Aseprite split/backup/pixels/metadata results are reused because
  engine/backup/host-save and dictionary policy code did not change; no resource-save rerun.

Actual Qt synthetic captures and natural-size icon previews are in the linked gallery.
Independent physical input/DPI, real long-path/ACL/network backup, Explorer icon caches, future
EXE/launcher acceptance remain unverified. Version0.4.0, existing releases, ZIPs and catalogs
are unchanged. Source commits/push are not an operational product release.

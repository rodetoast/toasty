# (3) Aseprite TagMaster UI refresh

2026-12-01. Approved direction: `19bb6761309d3fbe5e4e62a1e8ebe164704f865d`.
This is source development, not a product release. Version remains 0.4.0.

## Source and preservation

Development branch: `codex/tagmaster-ui-refresh-20261201` in a separate worktree.
The original Desktop worktree remains on main/7263f8d with its dirty files intact.
Its main.py matched the approved checkpoint before implementation. Existing split
modules and tests were already preserved in that checkpoint; they were not replaced
with the old production source. No launcher source or operational catalog was edited.

## Decisions and scope

- PyQt6 retained. `ui_theme.py` defines the shared palette, widget roles, focus,
  checked/disabled states, system-font fallback and monochrome action icons.
  No product icon, app name, executable name or app_id changes.
- Main workspace prioritizes files; selection counts, file/folder picking and
  full-path tooltips retain whole-list analysis vs selected-file splitting.
  Replacement and diagnostics collapse independently. Recent status remains visible.
  Content scrolls on compact displays, while action buttons remain outside the scroll.
- Replacement examples use the same sequential replace and tag formatter as analysis.
  Duplicate source rules still use the first row; blank sources do nothing.
  Chain warnings describe existing behavior rather than changing it.
- Report keeps five read-only columns, copy and folder actions, live selection
  counts and batch check states. Fuzzy defaults OFF, explicit typos ON, collision
  rows disabled; pre-save collision checks and original confirmation are retained.
- Dictionary has searchable built-in/user words and explicit save/cancel.
  Built-in words cannot be deleted. Report registration selects an actual fuzzy
  source token, never blindly registers an entire tag, confirms saving, then
  re-evaluates entries and resets selection to safe defaults. Ignoring a suggestion
  lasts only for this report and performs no persistence.
- `settings.json` gains `typo_corrections` (object of source -> target) and optional
  `introduction_seen`. Existing keys and JSON list dictionary format are preserved.
  No new persistent file or launcher preserve-path requirement. Write operations
  stage both JSON documents; an ordinary write/replace failure rolls back replaced
  dictionary bytes. This is not a crash-atomic two-file filesystem transaction.
- Exact dictionary matches precede explicit user/default typo maps, then existing
  conservative fuzzy logic. Rules are one English token, case-insensitive source,
  no normal-word override, duplicate, conflicting default, self, chain or cycle.
  Explicit user targets need not already be normal words. Rules never cascade.
  Exact normal/ignored words bypass wordninja re-splitting to keep registration valid.
- Split engine is unchanged: 10,000,000 bytes, no overwrite, integrity verification,
  original protection and transactional publication. Manual splitting of <=10MB
  files remains unavailable in GUI. Per-file cuts and last-tag prohibition remain.
  Frame bars and cut lines describe frames, not predicted bytes. Plan and actual
  result tabs remain distinct. Closing during work is blocked, not cancelled.
- Introduction uses synthetic tag/boundary examples; first source/frozen entry
  without settings offers immediate work or settings, never forces configuration.
  Existing settings suppress the first-run prompt. Help reopens the introduction.
  Settings distinguish path existence from an explicit background --version probe.

## Verification

Windows development PC, Python 3.13 / existing PyQt6 environment, Qt offscreen.
Actual source widgets captured using `tools/capture_ui_refresh.py` with synthetic
data and temporary settings; captures are not HTML mockups or released EXE evidence.

- `test_ui_refresh.py`: 13 tests; persistence/legacy format, unrelated settings,
  cancellation, rollback, exact priority, unsafe rules, actual source-token
  registration and recheck, session ignore, batch click, copy, compact actions,
  manual small-file policy, worker probe and sequential replacements.
- `test_split_gui.py`: 23 tests; revised palette pixels, controls, per-file cuts,
  close guards and existing interactions. Qt scale 1 / 1.25 / 1.5 / 2 exercised.
- `test_split_engine.py`: 52 tests; unchanged engine baseline rechecked.
- `test_stability.py`, `test_fuzz.py`, `test_bug.py`, py_compile: passed.
- `test_split_gui.py --integration --sample <local sample>`: actual Aseprite CLI
  reopens and verifies temporary copies in automatic/manual modes, using the
  explicitly test-only 2MB cap. Production cap remains 10MB. Existing ApplyThread
  save regression changes two tags on another disposable copy, verifies its backup
  hash and saved tags. Source sample SHA-256 before/after identical.

No private resource, test output or user path is included in review images.
Physical DPI switching, OS caption/native file picker, independent PC keyboard and
mouse usability, crash/power-loss recovery of dictionary edits, packaged EXE and
launcher install/update have NOT been validated by this source-only work.

## Next acceptance

Use the source branch, not the old Desktop TEST launcher or production exe.
On a separate Windows PC: file/folder drop and multiselect; replacements including
empty/duplicate/chain rows; report long-tag copy and filters; register vs cancel,
session ignore and restart persistence; settings browse/probe/cancel; 55-tag manual
cuts and failure recovery on disposable samples; physical 100-200% narrow windows.
An actual >10MB sample is still required for new-release real-size acceptance.
Name/icon and formal version choice, build, packaging and production publication
remain a subsequent approval boundary.

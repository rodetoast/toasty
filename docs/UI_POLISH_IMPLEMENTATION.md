# (3) TagMaster second-pass UI polish

2026-12-01, approved direction `cc2ab0d2f9962565d5f5141f7f8983423d57ed6c`.
Continues `codex/tagmaster-ui-refresh-20261201`; no name, product icon, version,
release candidate build, package or operational publication changes.

## Resources and compatibility

- Bundled Pretendard Variable + OFL, byte-identical to PS2ASE's pinned resources.
  Runtime registration precedes installed/system fallback. No OS font installation.
- Lucide line SVGs with pinned upstream source and ISC/MIT notices. Check/minus
  indicator derivatives and disabled slash use shapes in addition to color.
- `assets/README.md` records provenance. Spec includes the complete assets subtree
  (font/license/icons/indicators); preflight uses mocked Analysis, not a real build.
  Existing executable name and external dictionary/settings preservation remain.
- No split_engine.py or dictionary_rules.py changes. Correction priorities, safe
  saves/backups, 10,000,000-byte cap and small-file manual policy are unchanged.

## Workflows

- File delegate shows name then parent directory but keeps full path as item text,
  tooltip and job identity. Same basenames in different directories remain distinct.
- Fold arrows, explicit selection count on split action, replacement input/output
  and a read-only conversion-test explanation. Main operation status survives long
  diagnostic details and shows analysis failures and partial save outcomes.
- Report separates title/key counts from collapsible detailed statistics, uses
  compact batch labels, adjusts file/issue columns and exposes suggestion actions.
  Repeat transitions use each analyzed entry's value; absent values are explicitly
  unknown, not assumed zero. Name-only copy actions avoid copying Repeat annotations.
- Dictionary includes all/built-in/user filters, result counts, disabled protected
  removal, readable built-in rules and on-request explanation of the four policies.
- Split plan is a read-only output table; provisional automatic plans and actual
  results remain separate. Detailed tag lists, cut lines and frame bar are retained.
  Duplicate visual row indexes are hidden, tag space expanded and footer protected.
- Introduction uses actual Qt-painted synthetic before/after and boundary/output
  diagrams. Existing first-run opt-in/settings behavior is unchanged.

## Session host state

`host_status.py` distinguishes unset, missing, existing/unverified, checking,
successful response and failure. Success is only --version response, not file-save
validation. State is session-only, bound to a normalized path and request generation.
Changing the path invalidates it (including away-and-back); delayed results are
discarded. Input/browse/check/save/cancel synchronize during a probe and window
closing stays blocked until completion. Cancel does not update main or settings.
Saving copies the matching state to main; reopening the same path in this session
can reuse it. Existing persistent settings format/keys and launcher contracts remain.

## Focused verification

- New `test_ui_polish.py`: 11 tests, 100/125/150/200% Qt scale. Bundled resources,
  font fallback, packaging preflight, four indicator pixel states, full-path identity,
  actual/unknown Repeat values, suggestion action availability, dictionary filters,
  all host states, stale result rejection, save/cancel/main propagation, stable
  failure status and a 55-tag structured manual plan without file creation.
- Existing `test_ui_refresh.py`: 13 passed under the new resources/controls.
- Existing `test_split_gui.py`: 23 passed at all four scales; expected split button
  text updated for the explicitly requested selection count, no safety weakening.
- `test_stability.py` and py_compile passed.
- Actual installed Aseprite 1.3.18.6-x64 --version success, isolated settings save and
  main state propagation captured. No animation file was opened or changed.
- Unchanged engine's 52 tests and original-protection/save/backup integration results
  from the first pass are reused, not claimed as rerun. No new source-only acceptance
  substitutes for a packaged EXE or physical Windows validation.

Remaining: physical native Windows input/DPI/file picker and independent PC review,
future actual packaging/font resource validation, >10MB sample acceptance. Build and
production remain outside this request. Source widgets are captured with isolated
settings and synthetic data; real host-probe screenshots are labeled separately.

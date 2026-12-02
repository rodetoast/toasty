# Visual help follow-up — 2026-12-02

Approved reference: [88667c7](https://github.com/rodetoast/toasty/tree/88667c7b6b0503d2b757470f740dcb22b43ed80a/docs/design-references/help-visual-20261202).
The local HTML browser-open attempt was blocked by the browser's file-URL security policy.
No alternate browser surface/server/security bypass was used. The HTML/CSS source was read,
but actual browser-rendered reference inspection is **not completed**. Qt implementation
captures below are actual rendered widgets and were inspected separately.

## Scope

- Replace the single basic QTextBrowser with a scrollable HelpContent widget and four independent
  RuleCards: naming, explicit typo, Loop/Repeat, current-work replacement. Every card has a number,
  heading, purpose, two background-separated before/after panels and a Lucide arrow.
- Comparison panels stack vertically below420px; labels wrap without horizontal scrolling.
  The close action stays outside the scroll. Technical RULES_HTML and its default collapsed
  disclosure remain, now at the bottom of the help flow.
- Selection status is separate: definite correction default on, spelling suggestion off,
  collisions blocked, combined-row caveat, normal-word protection and per-report ignore.
  Backup/after-save verification and replacement semantics are preserved in the explanation.
- Reuse the existing IntroductionDiagram's split illustration for the final help section;
  no resource or engine calls. Introduction keeps the original graphic and adds nearby naming,
  typo and repeating-rule purposes plus selection caveats inside its scroll body. No forced
  re-onboarding or settings writes were added.
- A missing-font collision glyph seen in a capture was replaced with the existing blocked SVG.
  No new fonts/icons or product identity changes were needed.

The previous BASIC_RULES_HTML constant remains for source compatibility, but no longer renders
the basic help. RULES_HTML is unchanged. Engine/default dictionary/main/backup/spec/theme code
has no diff from the approved reference. Existing source identity, settings, confirmation,
manual-split improvements, user data and release artifacts are untouched.

## Related validation

`python -m unittest test_help_visual test_product_identity -q`: 13 pass.
New help suite alone at Qt200%: 5 pass. Tests cover real formatter examples, independent cards,
selection/protection content, collapsed detail, stacking, no horizontal scrollbar, pinned close,
introduction purposes and no user data writes. Changed modules/tests/capture tool compile.

Actual Qt captures: top/selection/bottom/technical/narrow help, intro/intro purposes, at100/200%.
Source screenshots use isolated temporary settings and synthetic examples, never Aseprite files.
Existing unchanged storage/engine/host-save tests are reused rather than fully repeated.

Unverified: browser rendering of the HTML reference, independent PC physical input/DPI and
future EXE/launcher acceptance. Version0.4.0, product name/icon, builds and deployment unchanged.

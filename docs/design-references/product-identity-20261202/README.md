# Approved product identity — 2026-12-02

User decision: **Aseprite Tag Tools**. This replaces the user-visible Aseprite Tag Master name.
The attached user-edited PNG is the final product artwork, not a candidate or company symbol.

- `approved-icon.png`: exact original attachment bytes, 1254 x 1254, transparent RGBA.
- SHA-256: `63481348b80564bc1a197498c94c288f5ee6e859faae854384624a386a4f588d`.
- No redraw, recolor, crop, masking, sharpening or AI regeneration was applied.
- `assets/product/aseprite-tag-tools.ico`: PNG-encoded 32-bit ICO entries at
  16/20/24/32/40/48/64/128/256 px. Qt smooth proportional resampling only.
- `assets/product/launcher-icon.png`: transparent 256 px PNG for future launcher use.
- Reproduce with the project Python and `tools/prepare_product_icon.py <original-PNG>`.
  The script refuses to replace an existing approved original with different bytes.

`app_id=tag-master`, executable `AsepriteTagMaster.exe`, repository, settings/dictionary
paths and updater contracts stay unchanged. Application display name and icon are presentation
only; no new AppUserModelID, QSettings organization/application name or user-data relocation
is introduced. No launcher catalog is modified by adding these resources.

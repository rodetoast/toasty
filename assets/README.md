# UI resources (not product icons)

- `fonts/PretendardVariable.ttf` and `Pretendard-OFL.txt`: byte-identical resources
  from rodetoast/PS2ASE at ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/assets/fonts.
  Git blobs: 32b0811eae2cbfeb5f6ddaf34015ecaa726b006a / ae8d98d30b254c1895f2693ddc5cc8f9868407f5.
  The OFL is included in source and in the PyInstaller assets payload.
- `icons/*.svg`: Lucide Icons, commit 475eff753206023fb8ae9b85d0f6d23e29096825,
  from https://github.com/lucide-icons/lucide/tree/475eff753206023fb8ae9b85d0f6d23e29096825/icons.
  See `icons/LICENSE` for the upstream ISC/MIT notices. Runtime stroke colors
  are applied by the Qt theme, without modifying originals. `indicators/` holds
  color-fixed check/minus derivatives and a disabled slash, under the same notices.

Existing EXE/Windows product icons and application identity are not changed.

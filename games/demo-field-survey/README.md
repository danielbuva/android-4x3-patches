# Field Survey example patch

The original scene, Android source, runnable input and verification instructions live in [the demonstration directory](../../demo/README.md). The entire adapter is [patch_impl.py](patch_impl.py).

The manifest package selects this candidate adapter. The probe reads up to 1,025 bytes and accepts one complete version-1 CSS profile of at most 1,024 bytes. It recognizes named numeric declarations independent of whitespace and declaration order. It classifies duplicate targets as ambiguous, and missing fields, unknown values and mixed before/after states as unsupported.

| Target | Original | Patched |
| --- | --- | --- |
| Camera top, height | 60, 360 | 0, 480 |
| Lower HUD origin | 398 | 458 |

The horizontal view spans 640 world units in both cases. The HUD is 16 units high, leaving a six-unit bottom margin in either camera window. The adapter emits one replacement file into the nominated work directory. Calling it on patched content returns an empty mapping. The CLI rebuilds, aligns, signs and reopens the APK, then probes the shipped CSS again.

The version tag scopes the small grammar deliberately. Future revisions with new CSS syntax need a reviewed probe and test before they can be patched. The included [regression tests](../../tests/test_field_survey.py) cover reordered declarations, missing, ambiguous and incompatible targets, preservation of the source and the full SDK-backed workflow.

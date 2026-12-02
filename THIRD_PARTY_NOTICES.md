# Third-party notices

The project distributes its MIT-licensed patcher and original Field Survey example. The portable source ZIP contains the synthetic APK compiled from `demo/`. Game names and trademarks identify compatible inputs. The repository supplies no commercial game APKs or game artwork.

The following components are installed separately. The license links apply to their upstream code. Wheels and native releases may include additional components with their own notices. Preserve the notices and review the particular build's terms before redistributing any combined package.

| Component | Use and licensing |
| --- | --- |
| Python, Tcl/Tk | Python runs the utility. Tk supplies native desktop widgets. Use the distributions' license notices. [Python](https://docs.python.org/3/license.html) · [Tcl/Tk](https://www.tcl-lang.org/software/tcltk/license.html) |
| tkinterdnd2 and tkdnd | Optional OS file drops. The Python wrapper uses MIT. The separately installed wheel includes native tkdnd libraries. tkdnd requires retention of copyright notices and inclusion of its notice verbatim on redistribution. [Wrapper license](https://github.com/Eliav2/tkinterdnd2/blob/master/LICENSE) · [tkdnd license](https://github.com/petasis/tkdnd/blob/master/license.terms) |
| UnityPy | MIT. Reads and rewrites Unity serialized resources. [License](https://github.com/K0lb3/UnityPy/blob/master/LICENSE) |
| Pillow | MIT-CMU. Image inspection and proportional image edits. [License](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| python-lz4 | BSD-3-Clause. Compressed managed-assembly resources. [License](https://github.com/python-lz4/python-lz4/blob/master/LICENSE) |
| dnfile and dncil | MIT and Apache-2.0 respectively. Inspect .NET metadata and read managed method bodies for applicable builds. [dnfile](https://github.com/malwarefrank/dnfile) · [dncil](https://github.com/mandiant/dncil) |
| UndertaleModTool | GPL-3.0. The patcher invokes the user's UndertaleModCli with repository-supplied transformation scripts. [Upstream license](https://github.com/UnderminersTeam/UndertaleModTool/blob/master/LICENSE.txt) |
| GDRE Tools | MIT, with notices for Godot and bundled libraries. A user-installed executable converts Godot bytecode. CI downloads the pinned upstream test build. [Source and notices](https://github.com/GDRETools/gdsdecomp/tree/v2.6.4) |
| FFmpeg, ffprobe and x264 | External video inspection and conversion. Licenses depend on the configuration and libraries in the chosen build. [FFmpeg licensing](https://ffmpeg.org/legal.html) · [x264](https://www.videolan.org/developers/x264.html) |
| Android SDK Build Tools and Platform Tools | Google's SDK agreement covers separately installed tools for aligning, signing, verifying and optionally installing APKs. [SDK terms](https://developer.android.com/studio/terms) |
| JDK | Runs apksigner and generates local keys with keytool. Redistribution terms depend on the vendor and build. [Temurin](https://adoptium.net/about/) |

Developer-only test and recording dependencies are listed in the corresponding tools and guides. Users can inspect their installed distributions and license metadata with `python -m pip inspect`. The resolved audit and its scope are recorded in the [audit report](docs/audit.md).

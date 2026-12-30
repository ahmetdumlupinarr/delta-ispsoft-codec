# delta-ispsoft-codec

Delta ISPSoft keeps a whole PLC project in one binary `.isp` file, so you can't diff it or open it in a normal editor. These two Python scripts unpack it into plain text files and pack it back.

I worked out the file layout from ISPSoft 3.24 projects. Other versions may differ. If the header doesn't look right, the scripts stop instead of writing.

It only works on projects without a password. It doesn't remove passwords or open locked POUs.

## Setup

You need Python 3.9 or newer on Windows. There is nothing to install with pip.

```powershell
git clone https://github.com/ahmetdumlupinarr/delta-ispsoft-codec
cd delta-ispsoft-codec
python .\tools\ispsoft_codec.py inspect ".\project.isp"
```

`inspect` only reads the file. It lists the POUs and the text encoding.

## Unpack, edit, pack

```powershell
python .\tools\ispsoft_codec.py extract ".\project.isp" ".\work"
# edit the files in .\work
python .\tools\ispsoft_codec.py build ".\work" ".\project-new.isp"
```

What you get in `work`:

- `pous/`: code (`.st`) and local variables (`.vars.txt`) of each POU
- `sections/`: tasks, global variables and similar project sections
- `data-types/`: your DUTs
- `project-source.txt`: the full source, for reading only. `build` ignores changes in it.

Leave `_internal` and `manifest.json` alone, `build` needs them. It won't overwrite the original project.

To open the result in ISPSoft you usually want the hardware config files next to it. `bundle` builds the project and copies those too:

```powershell
python .\tools\ispsoft_codec.py bundle ".\work" ".\output" "test-project"
```

## Change a single POU

```powershell
python .\tools\ispsoft_pou_patch.py ".\project.isp" --pou "MyBlock" --code ".\MyBlock.st" --output ".\project-new.isp"
```

Add `--vars` to replace the local variables as well. `--in-place` instead of `--output` changes the original file. It refuses to run while ISPSoft is open, and it doesn't make a backup, so keep a copy.

## Library packages

This works for `.FBU`, `.MPU`, `.FCU` and `.CLU`:

```powershell
python .\tools\ispsoft_codec.py extract-package ".\block.FBU" ".\block"
python .\tools\ispsoft_codec.py build-package ".\block" ".\block-new.FBU"
```

Building a package needs 7-Zip. A copy is in `vendor/7zip`.

## Limits

- You can edit existing POUs, but not add or delete them.
- It doesn't compile or download anything. Open the new file in ISPSoft and compile it there before it goes near a PLC.

The byte layout and the "Please upgrade your ISPSoft" error are explained in [the guide](docs/ISPSoft_Codec_Decode_Guide.md).

If a project from another ISPSoft version doesn't open, please open an issue with the error message. Don't attach the project itself if it isn't yours to share.

MIT license. 7-Zip has [its own license](vendor/7zip/License.txt).

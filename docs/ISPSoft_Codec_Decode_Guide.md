# Delta ISPSoft Codec, Decode, and Edit Guide

This document explains how to inspect, decode, edit, and rebuild unprotected Delta ISPSoft project files (`.isp` and `.bak`) on any computer under any project name.

The method was verified against unprotected files created with ISPSoft 3.x. Because format fields may vary across versions, the tools always validate container headers before attempting to write; they will never write to an unrecognized container layout.

---

## 1. Requirements

For standard `.isp` and `.bak` operations:

- Windows OS
- Python 3.9 or higher
- `tools/ispsoft_codec.py` (included)
- `tools/ispsoft_pou_patch.py` for targeted POU edits (included)

No external Python package installation is required; all tools strictly use Python standard library modules (`zlib`, `struct`, `re`, `argparse`, etc.).

To **rebuild** `.FBU`, `.MPU`, `.FCU`, and `.CLU` library packages, 7-Zip is required. Portable 7-Zip binaries are bundled under `vendor/7zip` alongside their original license file.

---

## 2. Package Structure

```text
ISPSoft_Codec_Paylasim/
├─ README.md
├─ README_TR.md
├─ LICENSE
├─ requirements.txt
├─ docs/
│  ├─ ISPSoft_Codec_Decode_Guide.md
│  └─ ISPSoft_Codec_Decode_Rehberi.md
├─ examples/
│  ├─ POU_Kodu_Ornek.st
│  └─ POU_Degiskenleri_Ornek.txt
├─ scripts/
│  └─ Ortam_Kontrolu.ps1
├─ tools/
│  ├─ ispsoft_codec.py
│  └─ ispsoft_pou_patch.py
└─ vendor/
   └─ 7zip/
      ├─ 7z.exe
      ├─ 7z.dll
      └─ License.txt
```

---

## 3. `.isp` Container Layout

In an unprotected `.isp` container, the source payload is unencrypted raw DEFLATE data located immediately after the vendor header.

| Offset Range | Length | Content Description |
|---|---:|---|
| `0x0000..0x00A3` | 164 bytes | ISPSoft container header |
| `0x00A4` | 2 bytes | Compression method (Little-endian; expected `8`) |
| `0x00A6` | 4 bytes | CRC-32 checksum of uncompressed source payload |
| `0x00AA..EOF` | Variable | Raw DEFLATE stream (zlib headerless `wbits=-15`) |

Validated Header Fields:

| Offset | Type | Description |
|---|---|---|
| `0x0C` | `uint32 LE` | File/Version signature field |
| `0x10` | `uint32 LE` | Format/Compatibility signature field |
| `0x7C` | `uint32 LE` | Uncompressed source payload byte size |
| `0x94` | `uint32 LE` | Stored payload size: `len(file) - 0xA4` |
| `0x98` | `uint32 LE` | Payload descriptor offset; expected `0xA4` |

Decompressing Raw DEFLATE Stream:

```python
source = zlib.decompress(data[0xAA:], wbits=-15)
```

Compressing Raw DEFLATE Stream:

```python
compressor = zlib.compressobj(
    level=9,
    method=zlib.DEFLATED,
    wbits=-15,
    memLevel=9,
)
compressed = compressor.compress(source) + compressor.flush()
```

The source encoding is determined from the `Active_CodePage=<number>` string inside the project text. In Turkish projects, `cp1254` is most common; the tools dynamically detect code pages instead of hardcoding assumptions. Original line endings are preserved.

---

## 4. Do Not Write to Files While ISPSoft is Open

If an ISPSoft project is currently open:

1. The open ISPSoft application session may overwrite external file modifications upon saving.
2. The application writes an active file-lock overlay in the `4..31` byte range of the `.isp` header.
3. This lock overlay alters the `0x0C` and `0x10` version fields, causing version warnings when re-opened.

To check for running ISPSoft processes:

```powershell
Get-CimInstance Win32_Process -Filter "Name='NewISPSoft.exe'"
```

If running, close ISPSoft first. `ispsoft_pou_patch.py` automatically checks for active ISPSoft processes on Windows and refuses in-place modifications if the process is running.

### Resolving Version Upgrade Warnings

If ISPSoft displays the following error:

```text
Please upgrade your ISPSoft, this version can not open the file normally!
```

It indicates an invalid or locked container header. The tools automatically attempt to pull a clean header from a sibling `.bak` file in the same directory (e.g., `project.bak` alongside `project.isp`).

---

## 5. Source Text and POU Structure

The uncompressed payload resembles XML but contains vendor-specific markup:

```text
<POU>
P_Name=SampleFunctionBlock
P_type=1
P_Lang=4
...
<LOCAL_VAR>
<VAR>
...
</VAR>
</LOCAL_VAR>
<IL_ST_CODE>
...
</IL_ST_CODE>
</POU>
```

Note: `P_Name` is a property line rather than an XML tag. Locate target POUs via regex:

```python
for match in re.finditer(r"<POU>.*?</POU>", text, flags=re.S):
    block = match.group(0)
    if re.search(r"(?m)^P_Name=SampleFunctionBlock\s*$", block):
        ...
```

Target POU matches must equal exactly `1`.

---

## 6. Environment Verification

Run from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Ortam_Kontrolu.ps1
```

The script reports Python version, codec script availability, active ISPSoft process status, and portable/system 7-Zip installation.

---

## 7. Inspecting a `.isp` Container

```powershell
python .\tools\ispsoft_codec.py inspect ".\input\project.isp"
```

Inspection provides:
- Container & uncompressed source length
- Detected source encoding (CodePage)
- SHA-256 hash of the uncompressed source
- Inventory of POU names, types, and programming languages

`inspect` is strictly read-only.

---

## 8. Recommended Workflow: Extract → Edit → Rebuild

### Extract Source

```powershell
python .\tools\ispsoft_codec.py extract `
  ".\input\project.isp" `
  ".\work\project-source"
```

Extracted structure:

```text
project-source/
├─ manifest.json
├─ project-source.txt
├─ _internal/
│  ├─ original_header.bin
│  └─ original_source.bin
├─ pous/
│  ├─ POU_Name.st
│  └─ POU_Name.vars.txt
├─ sections/
└─ data-types/
```

- `pous/*.st`: POU Structured Text code
- `pous/*.vars.txt`: POU local variables
- `sections/*.txt`: Task, global, and system configurations
- `data-types/*.st`: User-defined data types (DUT)
- `_internal/*`: Original skeleton files used for round-trip integrity

### Edit

Edit `.st` and `.vars.txt` files in UTF-8. The codec automatically converts them back to the project's original CodePage and line endings during rebuild.

### Rebuild `.isp`

```powershell
python .\tools\ispsoft_codec.py build `
  ".\work\project-source" `
  ".\output\project-modified.isp"
```

---

## 9. Direct POU Patching

`ispsoft_pou_patch.py` replaces an existing POU's code or local variables directly in a `.isp` file.

**Create a New File:**
```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\input\project.isp" `
  --pou "SampleFunctionBlock" `
  --code ".\edit\SampleFunctionBlock.st" `
  --vars ".\edit\SampleFunctionBlock.vars.txt" `
  --output ".\output\project-modified.isp"
```

**In-Place Patching:**
```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\input\project.isp" `
  --pou "SampleFunctionBlock" `
  --code ".\edit\SampleFunctionBlock.st" `
  --vars ".\edit\SampleFunctionBlock.vars.txt" `
  --in-place
```

---

## 10. FBU / MPU / FCU / CLU Library Packages

**Extract Package:**
```powershell
python .\tools\ispsoft_codec.py extract-package `
  ".\input\block.FBU" `
  ".\work\block-package"
```

**Rebuild Package:**
```powershell
python .\tools\ispsoft_codec.py build-package `
  ".\work\block-package" `
  ".\output\block-modified.FBU"
```

Packages contain ZIP archives behind a vendor header, encrypted with traditional ZipCrypto for ISPSoft 3.x compatibility. Rebuilding requires 7-Zip.

---

## 11. Limitations

- Only unprotected, password-free Delta ISPSoft container formats are supported.
- Does NOT crack passwords or decrypt locked source files.
- Modifying existing POUs, DUTs, and sections is supported; adding/deleting POUs is not automated.
- Downloading to PLCs is outside the scope of this toolset.

---

## 12. License

Licensed under the [MIT License](../LICENSE).

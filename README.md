# Delta ISPSoft Codec & Source Tool 🚀

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-windows-lightgrey.svg)]()
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/ahmetdumlupinarr/delta-ispsoft-codec/pulls)

[ **English** | [🇹🇷 Türkçe](README_TR.md) ]

**Delta ISPSoft Codec** is a lightweight, portable Python toolset designed to inspect, extract, edit, version-control (via Git), and rebuild unprotected **Delta ISPSoft** PLC project containers (`.isp` / `.bak`) and library packages (`.FBU`, `.MPU`, `.FCU`, `.CLU`).

---

> [!IMPORTANT]
> ### 🔒 Prerequisite: Unprotected / Unencrypted Projects Only
> This tool only operates on **unprotected and password-free** Delta ISPSoft project files.
> - **It does NOT crack passwords or bypass encrypted/locked POU sources.**
> - It decodes the raw DEFLATE stream of unencrypted `.isp` / `.bak` containers and re-packs them cleanly according to Delta ISPSoft container specifications.
> - Always close ISPSoft before performing in-place edits to prevent process lock overrides.

---

## 🌟 Key Features

- 📦 **Zero External Dependencies**: Core `.isp` extraction, inspection, and rebuilding rely strictly on Python's standard library (`zlib`, `struct`, `re`, etc.).
- 🔄 **Lossless Round-Trip Integrity**: Automatically detects and preserves project CodePages (e.g. `CP1254`, `CP1252`), line endings (`CRLF`/`LF`), CRC-32 checksums, and container header structure.
- 🎯 **Targeted POU Patching**: Inject Structured Text (ST) code or local variable tables (`LOCAL_VAR`) directly into individual POUs without extracting or recompiling the entire project structure.
- 🛡️ **Safety & Verification First**:
  - Checks for active `NewISPSoft.exe` processes to prevent file locking conflicts.
  - Automatically falls back to sibling `.bak` container headers if the `.isp` header contains active lock overlays.
  - Verifies CRC-32 and DEFLATE stream validity on temporary buffers before touching target files.
- 📦 **Package Support**: Extract and rebuild `.FBU`, `.MPU`, `.FCU`, and `.CLU` library packages using embedded portable 7-Zip components.

---

## 📁 Repository Structure

```text
ISPSoft_Codec_Paylasim/
├── README.md                          # Primary project documentation (English)
├── README_TR.md                       # Kullanım rehberi (Türkçe)
├── LICENSE                            # MIT License
├── requirements.txt                   # Dependency notice (Python stdlib)
├── docs/
│   ├── ISPSoft_Codec_Decode_Guide.md  # Comprehensive container & byte-format specification (English)
│   └── ISPSoft_Codec_Decode_Rehberi.md# Kapsamlı konteyner & bayt format rehberi (Türkçe)
├── examples/
│   ├── POU_Kodu_Ornek.st              # Sample Structured Text POU code
│   └── POU_Degiskenleri_Ornek.txt     # Sample local variable section
├── scripts/
│   └── Ortam_Kontrolu.ps1             # Environment, Python, and 7-Zip verification script
├── tools/
│   ├── ispsoft_codec.py               # Main inspect, extract, build, and bundle CLI
│   └── ispsoft_pou_patch.py           # Targeted POU patching CLI
└── vendor/
    └── 7zip/                          # Portable 7-Zip binaries (for package rebuilding)
```

---

## ⚡ Quick Start

### 1. Environment Check

Run the environment verification script in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Ortam_Kontrolu.ps1
```

### 2. Inspect a Container (Read-Only)

View container headers, detected code page, source length, and POU inventory without modifying the file:

```powershell
python .\tools\ispsoft_codec.py inspect ".\input\project.isp"
```

---

## 🛠️ Common Usage Workflows

### Workflow A: Extract → Edit → Rebuild

#### 1. Extract Project Source
```powershell
python .\tools\ispsoft_codec.py extract `
  ".\input\project.isp" `
  ".\work\project-source"
```
This extracts POUs as `.st` and `.vars.txt` files into `pous/` in UTF-8 format.

#### 2. Edit Source Code
Edit POU code or variable declarations using any IDE (VS Code, Notepad++, etc.).

#### 3. Rebuild `.isp` File
```powershell
python .\tools\ispsoft_codec.py build `
  ".\work\project-source" `
  ".\output\project-modified.isp"
```

#### 4. Bundle with Associated Sidecar Files for Testing
```powershell
python .\tools\ispsoft_codec.py bundle `
  ".\work\project-source" `
  ".\output\test-project" `
  "test-project"
```

---

### Workflow B: Targeted POU Patching (`pou_patch`)

Update a single POU's code or local variables directly in an existing project:

**Create a New Output File:**
```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\input\project.isp" `
  --pou "SampleFunctionBlock" `
  --code ".\edit\SampleFunctionBlock.st" `
  --vars ".\edit\SampleFunctionBlock.vars.txt" `
  --output ".\output\project-modified.isp"
```

**Atomic In-Place Patching:**
```powershell
python .\tools\ispsoft_pou_patch.py `
  ".\input\project.isp" `
  --pou "SampleFunctionBlock" `
  --code ".\edit\SampleFunctionBlock.st" `
  --in-place
```

---

### Workflow C: Library Packages (.FBU / .MPU / .FCU / .CLU)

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

---

## 📖 Container Byte Layout Specification

In an unprotected `.isp` container, the source payload is stored as raw DEFLATE data immediately after the container header:

| Offset | Length | Description |
|---|---:|---|
| `0x0000..0x00A3` | 164 bytes | ISPSoft Container Header |
| `0x00A4` | 2 bytes | Compression Method (`8` = DEFLATE) |
| `0x00A6` | 4 bytes | Uncompressed Source CRC-32 Checksum |
| `0x00AA..EOF` | Variable | Headerless Raw DEFLATE Stream (zlib `wbits=-15`) |

For the complete technical breakdown, header fields, and version warning resolutions, see [docs/ISPSoft_Codec_Decode_Guide.md](file:///docs/ISPSoft_Codec_Decode_Guide.md) or [docs/ISPSoft_Codec_Decode_Rehberi.md](file:///docs/ISPSoft_Codec_Decode_Rehberi.md).

---

## 🤝 Contributing

Contributions are welcome! Please feel free to open issues or submit Pull Requests.

1. Fork the Repository
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📜 License

Distributed under the [MIT License](LICENSE). Embedded portable 7-Zip binaries are redistributed under their respective license (`vendor/7zip/License.txt`).

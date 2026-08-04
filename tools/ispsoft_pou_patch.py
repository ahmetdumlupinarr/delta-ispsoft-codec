#!/usr/bin/env python3
"""Safely replace an existing POU's code and/or local variables in an ISP file."""

from __future__ import annotations

import argparse
import os
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
import ispsoft_codec as codec


def ensure_ispsoft_closed() -> None:
    """Refuse in-place writes while ISPSoft is open on Windows."""

    if os.name != "nt":
        return
    try:
        result = subprocess.run(
            [
                "tasklist",
                "/FI",
                "IMAGENAME eq NewISPSoft.exe",
                "/FO",
                "CSV",
                "/NH",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise codec.CodecError(f"Cannot check the ISPSoft process: {exc}") from exc
    if '"newispsoft.exe"' in result.stdout.lower():
        raise codec.CodecError(
            "ISPSoft is open. Close the project before an in-place update."
        )


def replace_selected_pou_parts(
    text: str,
    name: str,
    *,
    new_code: str | None,
    new_local_vars: str | None,
) -> str:
    matches = [
        match
        for match in codec.section_inner(text, "POU")
        if codec.property_value(match.group(1), "P_Name") == name
    ]
    if len(matches) != 1:
        raise codec.CodecError(
            f"Expected one POU named {name!r}, found {len(matches)}"
        )

    match = matches[0]
    body = match.group(1)
    if new_local_vars is not None:
        body = codec.replace_nth_section(body, "LOCAL_VAR", 0, new_local_vars)
    if new_code is not None:
        body = codec.replace_nth_section(body, "IL_ST_CODE", 0, new_code)
    return text[: match.start(1)] + body + text[match.end(1) :]


def build_patched_container(
    input_path: Path,
    pou_name: str,
    code_path: Path | None,
    vars_path: Path | None,
) -> tuple[bytes, bytes]:
    container = codec.read_isp(input_path)
    text = container.source.decode(container.encoding)

    new_code = None
    if code_path is not None:
        new_code = codec.restore_newlines(
            codec.read_utf8(code_path),
            container.newline,
        )

    new_vars = None
    if vars_path is not None:
        new_vars = codec.restore_newlines(
            codec.read_utf8(vars_path),
            container.newline,
        )

    text = replace_selected_pou_parts(
        text,
        pou_name,
        new_code=new_code,
        new_local_vars=new_vars,
    )
    try:
        source = text.encode(container.encoding)
    except UnicodeEncodeError as exc:
        raise codec.CodecError(
            f"Edited text contains a character unsupported by "
            f"{container.encoding}: {exc}"
        ) from exc

    header = bytearray(codec.unlocked_header(container))
    compressor = zlib.compressobj(
        level=9,
        method=zlib.DEFLATED,
        wbits=-15,
        memLevel=9,
    )
    compressed = compressor.compress(source) + compressor.flush()

    struct.pack_into("<I", header, 0x7C, len(source))
    struct.pack_into("<I", header, 0x94, 6 + len(compressed))
    struct.pack_into("<I", header, 0x98, codec.HEADER_SIZE)

    output = (
        bytes(header)
        + struct.pack("<HI", 8, zlib.crc32(source) & 0xFFFFFFFF)
        + compressed
    )
    return output, source


def write_atomically(output_path: Path, data: bytes, expected_source: bytes) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            dir=output_path.parent,
            delete=False,
        ) as stream:
            temp_path = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())

        check = codec.read_isp(temp_path)
        if check.source != expected_source:
            raise codec.CodecError("Round-trip verification failed")
        os.replace(temp_path, output_path)
        temp_path = None
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Replace an existing ISPSoft POU's code and/or local variables."
        )
    )
    parser.add_argument("input", type=Path, help="input .isp or .bak file")
    parser.add_argument("--pou", required=True, help="exact P_Name value")
    parser.add_argument(
        "--code",
        type=Path,
        help="UTF-8 file containing the IL_ST_CODE inner text",
    )
    parser.add_argument(
        "--vars",
        dest="vars_path",
        type=Path,
        help="UTF-8 file containing the LOCAL_VAR inner text",
    )
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--output", type=Path, help="new output .isp path")
    destination.add_argument(
        "--in-place",
        action="store_true",
        help="atomically replace the input after verification",
    )
    return parser


def main() -> int:
    parser = make_parser()
    args = parser.parse_args()
    if args.code is None and args.vars_path is None:
        parser.error("at least one of --code or --vars is required")

    input_path = args.input.resolve()
    try:
        if args.in_place:
            ensure_ispsoft_closed()
            output_path = input_path
        else:
            output_path = args.output.resolve()
            if output_path == input_path:
                raise codec.CodecError(
                    "Use --in-place explicitly to replace the input file"
                )

        output, source = build_patched_container(
            input_path,
            args.pou,
            args.code,
            args.vars_path,
        )
        write_atomically(output_path, output, source)
        check = codec.read_isp(output_path)
        print(f"written: {output_path}")
        print(f"source bytes: {len(check.source)}")
        print(f"encoding: {check.encoding}")
        print(f"source sha256: {codec.sha256(check.source)}")
    except (codec.CodecError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
# -*- coding: UTF-8 -*-
# -----------------------------------------------------------------------------------------------------------
# Copyright (c) 2026 Huawei Technologies Co., Ltd.
# This program is free software, you can redistribute it and/or modify it under the terms and conditions of
# CANN Open Software License Agreement Version 2.0 (the "License").
# Please refer to the License for details. You may not use this file except in compliance with the License.
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND, EITHER EXPRESS OR IMPLIED,
# INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT, MERCHANTABILITY, OR FITNESS FOR A PARTICULAR PURPOSE.
# See LICENSE in the root of the software repository for the full text of the License.
# -----------------------------------------------------------------------------------------------------------

"""验证 -position before_header 模式下 write_extern 的 code_len 索引与 sm 参数传入 False。"""

import importlib.util
import io
import struct
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

IMAGE_PACK = Path(__file__).resolve().parents[1]
if str(IMAGE_PACK) not in sys.path:
    sys.path.insert(0, str(IMAGE_PACK))

_spec = importlib.util.spec_from_file_location(
    "esbc_platform_before_header_test", IMAGE_PACK / "hi_platform" / "platform.py"
)
esbc_platform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(esbc_platform)


def test_write_extern_before_header_uses_code_len_and_passes_false_sm():
    """write_extern 应从 [hash_buf, code_len] 取索引 1，且向 __write_header_hash 传入 False。"""
    code_len = 0x400
    hash_buf = b"\xab" * 32
    args = Namespace(
        position="before_header",
        S=False,
        addcms=False,
        nvcnt=None,
    )
    buf = io.BytesIO(b"\x00" * (code_len + 0x600))

    esbc_platform.write_extern(args, buf, [hash_buf, code_len])

    buf.seek(code_len + 0x4E0)
    assert int.from_bytes(buf.read(8), "little") == code_len

    buf.seek(code_len + 0x580)
    magic, file_size = struct.unpack("QI", buf.read(12))
    assert magic == 0
    assert file_size == code_len + 0x600


def test_image_pack_cli_before_header_succeeds(tmp_path):
    """通过 CLI 传入 -position before_header 时应正常打包并写入尾部扩展字段。"""
    raw_img = tmp_path / "raw.bin"
    out_img = tmp_path / "out.bin"
    payload = b"A" * 0x400
    raw_img.write_bytes(payload)

    result = subprocess.run(
        [
            sys.executable,
            str(IMAGE_PACK / "image_pack.py"),
            "-raw_img",
            str(raw_img),
            "-out_img",
            str(out_img),
            "-version",
            "1.0.0",
            "-tag",
            "test_tag",
            "-position",
            "before_header",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert out_img.is_file()
    data = out_img.read_bytes()
    code_len = len(payload)
    assert (
        int.from_bytes(data[code_len + 0x4E0 : code_len + 0x4E8], "little") == code_len
    )

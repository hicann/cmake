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

"""Exercise asan linker script in a standalone CMake consumer."""

import subprocess
from pathlib import Path

import pytest


CMAKE_ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("space", [" ", "\n", "\r\n"])
def test_asan_linker_script(tmp_path, space):
    library = tmp_path / "libasan.so.8"
    library.touch()
    script = tmp_path / "libasan.so"
    script.write_text(f"INPUT{space}({space}{library.name}{space})\n", encoding="utf-8")
    probe = tmp_path / "probe.cmake"
    probe.write_text(
        f'execute_process(COMMAND "${{CMAKE_COMMAND}}" -E echo "{script.as_posix()}")\n',
        encoding="utf-8",
    )
    (tmp_path / "CMakeLists.txt").write_text(
        f"""cmake_minimum_required(VERSION 3.16)
project(Probe NONE)
list(PREPEND CMAKE_MODULE_PATH "{CMAKE_ROOT.as_posix()}/modules")
set(CMAKE_FIND_USE_CMAKE_ENVIRONMENT_PATH FALSE)
set(CMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH FALSE)
include("{CMAKE_ROOT.as_posix()}/function/prepare.cmake")
set(CMAKE_C_COMPILER "${{CMAKE_COMMAND}}" -P "{probe.as_posix()}" --)
cann_get_asan_real_path(location)
if(NOT location STREQUAL "{library.as_posix()}")
    message(FATAL_ERROR "Expected actual library, got ${{location}}")
endif()
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        ["cmake", "-S", str(tmp_path), "-B", str(tmp_path / "build")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

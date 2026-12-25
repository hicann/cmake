# Copyright (c) 2026 Huawei Technologies Co., Ltd.
# This program is free software, you can redistribute it and/or modify it under the terms and conditions of
# CANN Open Software License Agreement Version 2.0 (the "License").
# Please refer to the License for details. You may not use this file except in compliance with the License.
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND, EITHER EXPRESS OR IMPLIED,
# INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT, MERCHANTABILITY, OR FITNESS FOR A PARTICULAR PURPOSE.
# See LICENSE in the root of the software repository for the full text of the License.

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def test_shared_stub_directory(tmp_path):
    cmake = shutil.which("cmake") or pytest.skip("cmake is required")
    if not any(shutil.which(tool) for tool in ("cc", "gcc", "clang")):
        pytest.skip("C compiler is required")
    if not any(shutil.which(tool) for tool in ("c++", "g++", "clang++")):
        pytest.skip("C++ compiler is required")
    if not any(shutil.which(tool) for tool in ("make", "gmake", "ninja")):
        pytest.skip("build tool is required")
    build = tmp_path / "build"
    (tmp_path / "CMakeLists.txt").write_text(
        r"""cmake_minimum_required(VERSION 3.16)
project(probe C CXX)
include("${FRAMEWORK}/function/prepare.cmake")
foreach(name first second)
    file(MAKE_DIRECTORY "${name}")
    file(WRITE "${name}/CMakeLists.txt"
        "generate_cann_stub_library(${name}_api OUTPUT_NAME shared_impl)\n")
    add_subdirectory("${name}")
endforeach()
file(WRITE main.cpp "int main() { return 0; }\n")
add_executable(consumer main.cpp)
target_link_libraries(consumer PRIVATE second_api)
""",
        encoding="utf-8",
    )
    subprocess.run(
        [cmake, "-S", str(tmp_path), "-B", str(build), f"-DFRAMEWORK={ROOT}"],
        check=True,
        timeout=30,
    )
    subprocess.run(
        [cmake, "--build", str(build), "--target", "consumer"],
        check=True,
        timeout=60,
    )

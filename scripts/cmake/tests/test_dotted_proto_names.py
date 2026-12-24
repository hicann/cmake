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


def test_dotted_proto_names(tmp_path):
    cmake = shutil.which("cmake") or pytest.skip("cmake is required")
    build = tmp_path / "build"
    (tmp_path / "CMakeLists.txt").write_text(
        r"""cmake_minimum_required(VERSION 3.16)
project(probe NONE)
include("${FRAMEWORK}/function/prepare.cmake")
add_executable(host_protoc IMPORTED)
add_executable(grpc_cpp_plugin IMPORTED)
set_target_properties(host_protoc grpc_cpp_plugin PROPERTIES IMPORTED_LOCATION "${CMAKE_COMMAND}")
file(MAKE_DIRECTORY proto)
file(TOUCH proto/api.v1.proto proto/api.v2.proto)
generate_cann_protobuf(api sources headers TARGET TYPE grpc proto/api.v1.proto proto/api.v2.proto)
foreach(version v1 v2)
    foreach(suffix pb grpc.pb)
        set(stem "${CMAKE_BINARY_DIR}/proto_grpc/api/proto/api.${version}.${suffix}")
        if(NOT "${stem}.cc" IN_LIST sources OR NOT "${stem}.h" IN_LIST headers)
            message(FATAL_ERROR "Incorrect protocol outputs: ${sources} / ${headers}")
        endif()
    endforeach()
endforeach()
""",
        encoding="utf-8",
    )
    subprocess.run(
        [cmake, "-S", str(tmp_path), "-B", str(build), f"-DFRAMEWORK={ROOT}"],
        check=True,
        timeout=30,
    )

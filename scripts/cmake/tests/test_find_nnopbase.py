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

"""Configuration checks for Findnnopbase."""

import subprocess
from pathlib import Path


def test_nnopbase_retry_with_missing_opdev(tmp_path):
    modules = Path(__file__).resolve().parents[3] / "modules"
    (tmp_path / "CMakeLists.txt").write_text(
        f"""cmake_minimum_required(VERSION 3.16)
project(RetryNnopbase NONE)
list(PREPEND CMAKE_MODULE_PATH "{modules.as_posix()}")
set(CMAKE_FIND_USE_CMAKE_SYSTEM_PATH FALSE)
set(CMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH FALSE)
set(CMAKE_FIND_USE_CMAKE_ENVIRONMENT_PATH FALSE)
set(TOP_DIR "${{CMAKE_CURRENT_SOURCE_DIR}}")
set(ASCEND_DIR "${{TOP_DIR}}/sdk")
set(SYSTEM_PREFIX host)
set(inc "${{ASCEND_DIR}}/host/include/aclnn")
file(MAKE_DIRECTORY "${{inc}}/opdev")
file(TOUCH "${{inc}}/aclnn_base.h")
set(NNOPBASE_LIB_DIR "${{TOP_DIR}}/libnnopbase.so")
file(TOUCH "${{NNOPBASE_LIB_DIR}}")
find_package(nnopbase QUIET MODULE)
if(nnopbase_FOUND OR TARGET nnopbase OR TARGET nnopbase_headers)
    message(FATAL_ERROR "Missing opdev header must not create targets")
endif()
file(TOUCH "${{inc}}/opdev/op_errno.h")
find_package(nnopbase REQUIRED MODULE)
if(NOT TARGET nnopbase OR NOT TARGET nnopbase_headers)
    message(FATAL_ERROR "Failed to retry after adding the missing header")
endif()
""",
        encoding="utf-8",
    )
    subprocess.run(
        ["cmake", "-S", str(tmp_path), "-B", str(tmp_path / "build")], check=True
    )

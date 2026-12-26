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

"""Test superbuild's binary package to component lookup."""

import subprocess
from pathlib import Path

import pytest


CMAKE_ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("packages", "expected_packages", "expected_components", "expected_all"),
    [
        ("hcomm;asc-devkit", "hcomm;asc-devkit", "hcomm;acl_rtc", False),
        ("HCOMM;Asc-DevKit", "hcomm;asc-devkit", "hcomm;acl_rtc", False),
        ("AlL", "all", "", True),
    ],
)
def test_binary_package_components(
    tmp_path, packages, expected_packages, expected_components, expected_all
):
    script = tmp_path / "binary_components.cmake"
    script.write_text(
        f"""cmake_minimum_required(VERSION 3.16.3)
include("{CMAKE_ROOT}/function/function.cmake")
set(CANN_CMAKE_DIR "{CMAKE_ROOT}")
load_superbuild_config()
calc_cann_binary_components()

if(NOT CANN_BINARY_PACKAGES STREQUAL "{expected_packages}")
    message(FATAL_ERROR "Unexpected packages: ${{CANN_BINARY_PACKAGES}}")
endif()
foreach(component IN ITEMS {expected_components})
    if(NOT component IN_LIST CANN_BINARY_COMPONENTS)
        message(FATAL_ERROR "Missing binary component: ${{component}}")
    endif()
endforeach()
if(NOT CANN_BINARY_COMPONENTS_ALL STREQUAL "{str(expected_all).upper()}")
    message(FATAL_ERROR "Unexpected all flag: ${{CANN_BINARY_COMPONENTS_ALL}}")
endif()
""",
        encoding="utf-8",
    )

    result = subprocess.run(
        ["cmake", f"-DCANN_BINARY_PACKAGES={packages}", "-P", str(script)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr

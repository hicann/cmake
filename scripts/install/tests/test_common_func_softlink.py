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

"""common_func.inc 的软链接函数在含空格路径、通配符多匹配时必须正常工作。"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

INC_PATH = Path(__file__).resolve().parents[1] / "common_func.inc"


def _run_bash(tmp_path: Path, body: str) -> subprocess.CompletedProcess:
    """source common_func.inc 后执行 body；INC、ROOT 经环境变量传入。"""
    if not shutil.which("bash"):
        pytest.skip("bash is required")

    script = tmp_path / "case.sh"
    script.write_text('\n. "${INC}"\nlog() { :; }\n' + body, encoding="utf-8")
    return subprocess.run(
        ["bash", str(script)],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "INC": str(INC_PATH), "ROOT": str(tmp_path)},
    )


def _touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()


def _read_calls_log(tmp_path: Path) -> str:
    return (tmp_path / "calls.log").read_text(encoding="utf-8")


def test_create_softlink_if_exists_dir_with_space(tmp_path: Path):
    """目录含空格时不得因参数拆分报错而被 if 判为假，静默跳过软链接创建。"""
    _touch(tmp_path / "src dir" / "liba.so")

    completed = _run_bash(
        tmp_path,
        'create_softlink() { printf "CALLED:%s\\n" "$#" >> "${ROOT}/calls.log"; }\n'
        'create_softlink_if_exists "${ROOT}/src dir" "${ROOT}/dst" "liba.so" ""\n',
    )

    assert completed.returncode == 0, completed.stderr
    assert "too many arguments" not in completed.stderr
    assert "binary operator expected" not in completed.stderr
    assert _read_calls_log(tmp_path) == "CALLED:4\n"


def test_create_softlink_if_exists_wildcard_multiple_matches(tmp_path: Path):
    """通配符命中多个文件时仍应调用 create_softlink，由其逐个创建软链接。"""
    _touch(tmp_path / "multi" / "foo1.so")
    _touch(tmp_path / "multi" / "foo2.so")

    completed = _run_bash(
        tmp_path,
        'create_softlink() { printf "CALLED:%s\\n" "$#" >> "${ROOT}/calls.log"; }\n'
        'create_softlink_if_exists "${ROOT}/multi" "${ROOT}/dst" "foo*.so" ""\n',
    )

    assert completed.returncode == 0, completed.stderr
    assert "too many arguments" not in completed.stderr
    assert "binary operator expected" not in completed.stderr
    assert _read_calls_log(tmp_path) == "CALLED:4\n"


def test_create_softlink_if_exists_no_match_does_nothing(tmp_path: Path):
    """通配符无任何匹配时保持原行为：不调用 create_softlink，返回 0。"""
    _touch(tmp_path / "multi" / "foo1.so")

    completed = _run_bash(
        tmp_path,
        'create_softlink() { printf "CALLED:%s\\n" "$#" >> "${ROOT}/calls.log"; }\n'
        'create_softlink_if_exists "${ROOT}/multi" "${ROOT}/dst" "bar*.so" ""\n'
        'printf "RC:%s\\n" "$?"\n',
    )

    assert completed.returncode == 0, completed.stderr
    assert not (tmp_path / "calls.log").exists()
    assert completed.stdout == "RC:0\n"


def _readlink_f_accepts_missing_last_component() -> bool:
    """create_softlink 会对尚未创建的软链接路径执行 readlink -f，需 GNU 语义。"""
    probe = subprocess.run(
        ["readlink", "-f", str(INC_PATH.parent / ".readlink_probe_missing")],
        capture_output=True,
        text=True,
        check=False,
    )
    return probe.returncode == 0 and probe.stdout.strip() != ""


@pytest.mark.skipif(
    not _readlink_f_accepts_missing_last_component(),
    reason="create_softlink 依赖 GNU readlink -f 处理不存在的末级路径",
)
def test_create_softlink_if_exists_creates_relative_links(tmp_path: Path):
    """端到端：含空格目录与通配符多匹配下，软链接全部创建且为相对路径。"""
    sources = [
        (tmp_path / "src dir" / "liba.so", "liba.so"),
        (tmp_path / "multi" / "foo1.so", "foo1.so"),
        (tmp_path / "multi" / "foo2.so", "foo2.so"),
    ]
    for source, _ in sources:
        _touch(source)
    (tmp_path / "dst").mkdir()

    completed = _run_bash(
        tmp_path,
        'create_softlink_if_exists "${ROOT}/src dir" "${ROOT}/dst" "liba.so" ""\n'
        'create_softlink_if_exists "${ROOT}/multi" "${ROOT}/dst" "foo*.so" ""\n',
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    for source, name in sources:
        link = tmp_path / "dst" / name
        assert link.is_symlink(), name
        assert not os.path.isabs(os.readlink(link)), name
        assert link.resolve() == source.resolve(), name


def test_create_softlink_by_relative_ln_quotes_each_source(tmp_path: Path):
    """未指定目标名时，每个匹配的源文件以完整路径单独调用一次 ln -sr。"""
    _touch(tmp_path / "src dir" / "a.so")
    _touch(tmp_path / "src dir" / "b.so")

    completed = _run_bash(
        tmp_path,
        'ln() { printf "ARG:%s\\n" "$@" >> "${ROOT}/ln.log"; }\n'
        'create_softlink_by_relative_ln "${ROOT}/src dir" "${ROOT}/dst dir" "*.so" ""\n',
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    assert (tmp_path / "ln.log").read_text(encoding="utf-8").splitlines() == [
        "ARG:-sr",
        f"ARG:{tmp_path}/src dir/a.so",
        f"ARG:{tmp_path}/dst dir/a.so",
        "ARG:-sr",
        f"ARG:{tmp_path}/src dir/b.so",
        f"ARG:{tmp_path}/dst dir/b.so",
    ]


def test_create_softlink_by_relative_ln_keeps_multi_source_target(tmp_path: Path):
    """指定目标名时保持原调用形态：所有源文件与目标一次性传给 ln -sr。"""
    _touch(tmp_path / "src dir" / "a.so")
    _touch(tmp_path / "src dir" / "b.so")

    completed = _run_bash(
        tmp_path,
        'ln() { printf "ARG:%s\\n" "$@" >> "${ROOT}/ln.log"; }\n'
        'create_softlink_by_relative_ln "${ROOT}/src dir" "${ROOT}/dst dir" "*.so" "."\n',
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    assert (tmp_path / "ln.log").read_text(encoding="utf-8").splitlines() == [
        "ARG:-sr",
        f"ARG:{tmp_path}/src dir/a.so",
        f"ARG:{tmp_path}/src dir/b.so",
        f"ARG:{tmp_path}/dst dir/.",
    ]

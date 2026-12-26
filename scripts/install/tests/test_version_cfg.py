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


@pytest.mark.parametrize("shell_name", ["sh", "dash", "bash"])
def test_set_upgrade_package_version_is_posix_compatible(tmp_path, shell_name):
    shell = shutil.which(shell_name)
    if shell is None:
        pytest.skip(f"{shell_name} is required")
    install_dir = tmp_path / "pkg"
    install_dir.mkdir()
    cfg = install_dir / "version.cfg"
    cfg.write_text(
        "# version: 1.0\n"
        "runtime_running_version=[1.80:CANN-1.80]\n"
        "compiler_upgrade_version=[1.80:CANN-1.80]\n"
        "runtime_installed_version=[1.80:CANN-1.80]\n",
        encoding="utf-8",
    )
    script = (
        f'. "{(ROOT / "scripts/install/common_func_v2.inc").as_posix()}"\n'
        f'. "{(ROOT / "scripts/install/version_cfg.inc").as_posix()}"\n'
        f'set_upgrade_package_version "{install_dir.as_posix()}" "runtime" "1.81" "CANN-1.81"\n'
        f'set_upgrade_package_version "{install_dir.as_posix()}" "runtime" "1.82" "CANN-1.82"\n'
    )
    result = subprocess.run(
        [shell, "-e", "-c", script],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "bad variable name" not in result.stderr
    assert cfg.read_text(encoding="utf-8").splitlines() == [
        "# version: 1.0",
        "runtime_running_version=[1.80:CANN-1.80]",
        "compiler_upgrade_version=[1.80:CANN-1.80]",
        "runtime_upgrade_version=[1.82:CANN-1.82]",
        "runtime_installed_version=[1.80:CANN-1.80]",
    ]

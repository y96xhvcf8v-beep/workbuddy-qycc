#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QYCC 一键安装脚本 v1.0 (GStack 风格)

功能：
  1. 检查 Python 版本（需 ≥ 3.8）
  2. 自动安装/升级必要依赖
  3. 验证 chanlun_python 项目路径
  4. 将项目路径写入 sys.path 配置
  5. 运行快速自检（导入验证）
  6. 输出安装状态报告

用法：
  python scripts/install.py
  python scripts/install.py --check-only     # 只检查不安装
  python scripts/install.py --verbose        # 显示详细安装日志
  python scripts/install.py --chanlun-path C:\\path\\to\\chanlun_python
"""

import argparse
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path


# ─────────────────────────────────────────────
#  配置
# ─────────────────────────────────────────────
MIN_PYTHON = (3, 8)

REQUIRED_PACKAGES = {
    "pandas":     ">=1.5.0",
    "numpy":      ">=1.23.0",
    "akshare":    ">=1.10.0",
    "matplotlib": ">=3.6.0",
    "scipy":      ">=1.10.0",
}

OPTIONAL_PACKAGES = {
    "plotly":   ">=5.14.0",
    "openpyxl": ">=3.0.0",
}

DEFAULT_CHANLUN_PATH = r"C:\Users\52234\CodeBuddy\20260315183048\chanlun_python"

# 路径配置文件（存储 chanlun_python 路径）
QYCC_SKILL_DIR = Path(__file__).parent.parent
CONFIG_FILE    = QYCC_SKILL_DIR / ".qycc_config.json"


# ─────────────────────────────────────────────
#  工具函数
# ─────────────────────────────────────────────
GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def _ok(msg):    print(f"  {GREEN}✓{RESET} {msg}")
def _warn(msg):  print(f"  {YELLOW}⚠{RESET} {msg}")
def _fail(msg):  print(f"  {RED}✗{RESET} {msg}")
def _info(msg):  print(f"  → {msg}")
def _header(msg): print(f"\n{BOLD}{msg}{RESET}")


# ─────────────────────────────────────────────
#  步骤1：Python 版本检查
# ─────────────────────────────────────────────
def check_python_version() -> bool:
    _header("Step 1/5  Python 版本检查")
    ver = sys.version_info[:2]
    if ver >= MIN_PYTHON:
        _ok(f"Python {sys.version.split()[0]}  (要求 ≥ {'.'.join(map(str, MIN_PYTHON))})")
        return True
    else:
        _fail(f"Python {sys.version.split()[0]} 版本过低，需要 ≥ {'.'.join(map(str, MIN_PYTHON))}")
        _info("请升级 Python：https://www.python.org/downloads/")
        return False


# ─────────────────────────────────────────────
#  步骤2：依赖包检查与安装
# ─────────────────────────────────────────────
def check_and_install_packages(check_only: bool, verbose: bool) -> dict:
    _header("Step 2/5  依赖包检查")

    results = {"installed": [], "updated": [], "failed": [], "skipped": []}

    for pkg, version_req in REQUIRED_PACKAGES.items():
        try:
            mod = importlib.import_module(pkg)
            pkg_version = getattr(mod, "__version__", "unknown")
            _ok(f"{pkg} {pkg_version}")
            results["installed"].append(pkg)
        except ImportError:
            if check_only:
                _fail(f"{pkg} 未安装（需要 {version_req}）")
                results["failed"].append(pkg)
            else:
                _info(f"安装 {pkg}{version_req} ...")
                success = _pip_install(f"{pkg}{version_req}", verbose)
                if success:
                    _ok(f"{pkg} 安装成功")
                    results["updated"].append(pkg)
                else:
                    _fail(f"{pkg} 安装失败")
                    results["failed"].append(pkg)

    _header("  可选依赖")
    for pkg, version_req in OPTIONAL_PACKAGES.items():
        try:
            importlib.import_module(pkg)
            _ok(f"{pkg} (已安装)")
        except ImportError:
            _warn(f"{pkg} 未安装（可选，部分功能不可用）")
            if not check_only:
                _info(f"  安装可选依赖：pip install {pkg}{version_req}")
            results["skipped"].append(pkg)

    return results


def _pip_install(package: str, verbose: bool) -> bool:
    cmd = [sys.executable, "-m", "pip", "install", package, "--quiet"]
    if verbose:
        cmd.remove("--quiet")
    try:
        result = subprocess.run(cmd, capture_output=not verbose, text=True, timeout=120)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception:
        return False


# ─────────────────────────────────────────────
#  步骤3：chanlun_python 路径验证
# ─────────────────────────────────────────────
def verify_chanlun_path(custom_path: str = "") -> str | None:
    _header("Step 3/5  chanlun_python 路径验证")

    # 优先级：命令行参数 > 配置文件 > 默认路径
    candidates = []
    if custom_path:
        candidates.append(Path(custom_path))
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            candidates.append(Path(cfg.get("chanlun_path", "")))
        except Exception:
            pass
    candidates.append(Path(DEFAULT_CHANLUN_PATH))

    for path in candidates:
        if not path or not path.exists():
            continue
        # 验证核心文件存在
        core_file = path / "chanlun" / "__init__.py"
        if core_file.exists():
            _ok(f"chanlun_python 路径有效：{path}")
            # 检查核心模块可导入
            try:
                sys.path.insert(0, str(path))
                import chanlun
                _ok(f"chanlun 模块导入成功（v{getattr(chanlun, '__version__', 'unknown')}）")
                return str(path)
            except ImportError as e:
                _warn(f"路径存在但模块导入失败：{e}")
                sys.path.pop(0)
        else:
            _warn(f"路径存在但未找到 chanlun/__init__.py：{path}")

    _fail("未找到有效的 chanlun_python 路径")
    _info(f"  默认路径：{DEFAULT_CHANLUN_PATH}")
    _info(f"  指定路径：python install.py --chanlun-path /your/path/to/chanlun_python")
    return None


# ─────────────────────────────────────────────
#  步骤4：保存配置
# ─────────────────────────────────────────────
def save_config(chanlun_path: str) -> None:
    _header("Step 4/5  保存路径配置")
    config = {
        "chanlun_path": chanlun_path,
        "installed_at": __import__("datetime").datetime.now().isoformat(),
        "python_version": sys.version,
    }
    try:
        CONFIG_FILE.write_text(
            json.dumps(config, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        _ok(f"配置已写入：{CONFIG_FILE}")
    except Exception as e:
        _warn(f"配置保存失败（{e}），但不影响使用")


# ─────────────────────────────────────────────
#  步骤5：运行快速自检
# ─────────────────────────────────────────────
def run_quick_selftest(chanlun_path: str | None) -> bool:
    _header("Step 5/5  快速自检")

    # 测试基础依赖
    passed = 0
    total  = len(REQUIRED_PACKAGES)
    for pkg in REQUIRED_PACKAGES:
        try:
            importlib.import_module(pkg)
            passed += 1
        except ImportError:
            _fail(f"自检失败：{pkg} 不可导入")

    # 测试 chanlun 核心模块
    if chanlun_path:
        if chanlun_path not in sys.path:
            sys.path.insert(0, chanlun_path)
        try:
            from chanlun import ChanLunAnalyzer
            _ok("chanlun.ChanLunAnalyzer 导入成功")
            passed += 1
        except ImportError as e:
            _fail(f"chanlun 核心模块导入失败：{e}")
        total += 1

        try:
            from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer
            _ok("chanlun.FibonacciBSPAnalyzer (v2.1 新模块) 导入成功")
        except ImportError:
            _warn("FibonacciBSPAnalyzer 不可用（v2.1 功能降级）")

        try:
            from chanlun.adaptive_period_selector import AdaptivePeriodSelector
            _ok("chanlun.AdaptivePeriodSelector (v2.1 新模块) 导入成功")
        except ImportError:
            _warn("AdaptivePeriodSelector 不可用（v2.1 功能降级）")

    # 测试 logger 模块
    try:
        from logger import Logger, Level
        _ok("QYCC Logger (GStack 风格) 导入成功")
    except ImportError:
        _warn("Logger 模块不可用（使用降级 print 输出）")

    success_rate = passed / total if total > 0 else 0
    if success_rate >= 1.0:
        _ok(f"自检全部通过（{passed}/{total}）")
        return True
    elif success_rate >= 0.8:
        _warn(f"自检部分通过（{passed}/{total}），部分功能可能受限")
        return True
    else:
        _fail(f"自检失败（{passed}/{total}），请检查安装日志")
        return False


# ─────────────────────────────────────────────
#  安装报告
# ─────────────────────────────────────────────
def print_install_report(pkg_results: dict, chanlun_path: str | None, success: bool):
    sep = "─" * 60
    print(f"\n{sep}")
    print(f"  QYCC 安装{'报告' if success else '失败报告'}")
    print(f"{sep}")

    if chanlun_path:
        print(f"  chanlun_python: {chanlun_path}")
    else:
        print(f"  chanlun_python: ❌ 未找到（部分功能不可用）")

    installed = pkg_results.get("installed", []) + pkg_results.get("updated", [])
    failed    = pkg_results.get("failed", [])
    skipped   = pkg_results.get("skipped", [])

    print(f"  已安装依赖:  {len(installed)}/{len(REQUIRED_PACKAGES)} 个必需包")
    if failed:
        print(f"  安装失败:    {', '.join(failed)}")
        print(f"  修复方法:    pip install {' '.join(failed)}")
    if skipped:
        print(f"  可选（跳过）: {', '.join(skipped)}")

    print(f"\n  {'✅ 安装完成！' if success else '❌ 安装未完成，请解决上述问题'}")

    if success:
        print(f"\n  快速开始：")
        print(f"  python scripts/quick_analyze.py --symbol 000001 --market A --no-plot")
        print(f"  python scripts/quick_analyze.py --symbol 600519 --market A --adaptive")
    print(f"{sep}\n")


# ─────────────────────────────────────────────
#  命令行解析
# ─────────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(description="QYCC 一键安装脚本")
    p.add_argument("--check-only",     action="store_true", help="只检查环境，不安装")
    p.add_argument("--verbose",        action="store_true", help="显示详细安装日志")
    p.add_argument("--chanlun-path",   default="",          help="chanlun_python 路径")
    return p.parse_args()


# ─────────────────────────────────────────────
#  主入口
# ─────────────────────────────────────────────
def main():
    # Windows 编码修复
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    print(f"\n{'='*60}")
    print(f"  QYCC 安装程序 v1.0 (GStack 风格)")
    print(f"  基于 chanlun_python 缠论量化分析框架")
    print(f"{'='*60}")

    args = parse_args()

    # Step 1: Python 版本
    if not check_python_version():
        sys.exit(1)

    # Step 2: 依赖包
    pkg_results = check_and_install_packages(args.check_only, args.verbose)

    # Step 3: chanlun 路径
    chanlun_path = verify_chanlun_path(args.chanlun_path)

    # Step 4: 保存配置
    if chanlun_path and not args.check_only:
        save_config(chanlun_path)

    # Step 5: 自检
    success = run_quick_selftest(chanlun_path)

    # 安装报告
    print_install_report(pkg_results, chanlun_path, success)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

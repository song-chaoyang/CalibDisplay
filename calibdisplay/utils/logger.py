"""
日志配置模块

提供统一的日志管理功能，支持彩色控制台输出和文件日志轮转。

Usage:
    from calibdisplay.utils.logger import get_logger

    logger = get_logger("my_module")
    logger.info("这是一条信息日志")
    logger.warning("这是一条警告日志")
    logger.error("这是一条错误日志")
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional


# ---------------------------------------------------------------------------
# 控制台彩色日志格式化器
# ---------------------------------------------------------------------------

class ColoredFormatter(logging.Formatter):
    """彩色控制台日志格式化器

    为不同日志级别添加 ANSI 颜色代码，使控制台输出更加直观。
    """

    # ANSI 颜色代码
    COLORS = {
        "DEBUG": "\033[36m",      # 青色
        "INFO": "\033[32m",       # 绿色
        "WARNING": "\033[33m",    # 黄色
        "ERROR": "\033[31m",      # 红色
        "CRITICAL": "\033[35m",   # 紫色
    }
    RESET = "\033[0m"

    def __init__(self, fmt: Optional[str] = None, datefmt: Optional[str] = None):
        """初始化格式化器

        Args:
            fmt: 日志格式字符串
            datefmt: 日期格式字符串
        """
        if fmt is None:
            fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        if datefmt is None:
            datefmt = "%Y-%m-%d %H:%M:%S"
        super().__init__(fmt=fmt, datefmt=datefmt)

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录，添加颜色

        Args:
            record: 日志记录对象

        Returns:
            带颜色代码的格式化日志字符串
        """
        # 检查是否支持颜色输出
        if not hasattr(sys.stderr, "isatty") or not sys.stderr.isatty():
            return super().format(record)

        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[levelname]}{levelname}{self.RESET}"
            )
        result = super().format(record)
        # 恢复原始 levelname
        record.levelname = levelname
        return result


# ---------------------------------------------------------------------------
# 日志管理器
# ---------------------------------------------------------------------------

_loggers: dict = {}
_root_configured: bool = False


def _configure_root_logger(
    log_dir: Optional[str] = None,
    console_level: int = logging.INFO,
    file_level: int = logging.DEBUG,
    max_file_size: int = 5 * 1024 * 1024,
    backup_count: int = 5,
) -> None:
    """配置根日志记录器

    设置控制台和文件日志处理器，只需调用一次。

    Args:
        log_dir: 日志文件目录，默认为用户目录下的 .calibdisplay/logs
        console_level: 控制台日志级别
        file_level: 文件日志级别
        max_file_size: 单个日志文件最大大小（字节）
        backup_count: 保留的日志备份文件数量
    """
    global _root_configured
    if _root_configured:
        return

    root_logger = logging.getLogger("calibdisplay")
    root_logger.setLevel(logging.DEBUG)

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(console_level)
    console_formatter = ColoredFormatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # 文件处理器（带轮转）
    if log_dir is None:
        log_dir = os.path.join(
            os.path.expanduser("~"), ".calibdisplay", "logs"
        )
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, "calibdisplay.log")
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=max_file_size,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(file_level)
    file_formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s "
            "[%(filename)s:%(lineno)d]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)

    _root_configured = True


def get_logger(
    name: str,
    log_dir: Optional[str] = None,
    console_level: int = logging.INFO,
) -> logging.Logger:
    """获取命名的日志记录器

    首次调用时自动配置根日志记录器。

    Args:
        name: 日志记录器名称，通常使用模块名
        log_dir: 日志文件目录（仅首次调用时生效）
        console_level: 控制台日志级别（仅首次调用时生效）

    Returns:
        配置好的日志记录器实例
    """
    _configure_root_logger(log_dir=log_dir, console_level=console_level)

    full_name = f"calibdisplay.{name}" if not name.startswith("calibdisplay") else name
    if full_name not in _loggers:
        _loggers[full_name] = logging.getLogger(full_name)

    return _loggers[full_name]

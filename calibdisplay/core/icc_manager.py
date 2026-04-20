"""
ICC Profile 系统管理模块。

提供操作系统级别的 ICC Profile 管理功能，包括：
- ICCManager 类：跨平台的 ICC Profile 系统管理器
- Windows: 使用 ctypes 调用 Windows API (mscms.dll)
- macOS: 使用 subprocess 调用 ColorSync 工具
- Linux: 使用 subprocess 调用 xrandr/colord
- 检测当前显示器的 ICC Profile
- 安装/卸载 ICC Profile 到系统
- 将 ICC Profile 分配到指定显示器
- 列出所有已安装的 ICC Profile
- 跨平台抽象层

本模块自动检测当前操作系统并选择适当的实现。
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ══════════════════════════════════════════════
# 平台检测
# ══════════════════════════════════════════════

class Platform(Enum):
    """操作系统平台枚举。"""
    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"
    UNKNOWN = "unknown"


def _detect_platform() -> Platform:
    """检测当前操作系统平台。

    Returns:
        当前平台枚举值。
    """
    system = platform.system().lower()
    if system == "windows":
        return Platform.WINDOWS
    elif system == "darwin":
        return Platform.MACOS
    elif system == "linux":
        return Platform.LINUX
    else:
        return Platform.UNKNOWN


CURRENT_PLATFORM = _detect_platform()
"""当前操作系统平台。"""


# ══════════════════════════════════════════════
# 数据类型
# ══════════════════════════════════════════════

@dataclass
class ProfileInfo:
    """已安装 ICC Profile 的信息。

    Attributes:
        name: Profile 文件名。
        path: Profile 文件的完整路径。
        description: Profile 描述信息（如果可读取）。
        is_default: 是否为系统默认 Profile。
    """

    name: str
    path: str
    description: str = ""
    is_default: bool = False

    def __repr__(self) -> str:
        return f"ProfileInfo(name={self.name!r}, path={self.path!r})"


@dataclass
class DisplayProfileInfo:
    """显示器与 ICC Profile 的关联信息。

    Attributes:
        display_name: 显示器名称。
        display_id: 显示器标识符。
        profile_path: 当前分配的 ICC Profile 路径。
        profile_description: Profile 描述信息。
    """

    display_name: str
    display_id: str
    profile_path: Optional[str] = None
    profile_description: str = ""

    def __repr__(self) -> str:
        return (
            f"DisplayProfileInfo(display={self.display_name!r}, "
            f"profile={self.profile_path!r})"
        )


# ══════════════════════════════════════════════
# Windows 实现
# ══════════════════════════════════════════════

class _WindowsICCManager:
    """Windows 平台的 ICC Profile 管理实现。

    使用 ctypes 调用 Windows mscms.dll 中的 API 函数。

    使用的 API:
    - InstallColorProfileW: 安装 ICC Profile
    - UninstallColorProfileW: 卸载 ICC Profile
    - AssociateColorProfileWithDeviceW: 将 Profile 关联到设备
    - DisassociateColorProfileFromDeviceW: 取消 Profile 与设备的关联
    - EnumColorProfilesW: 枚举已安装的 Profile
    - GetICMProfileW: 获取设备的当前 Profile
    """

    def __init__(self) -> None:
        """初始化 Windows ICC 管理器。"""
        try:
            import ctypes
            from ctypes import wintypes

            self._ctypes = ctypes
            self._wintypes = wintypes

            # 加载 mscms.dll
            self._mscms = ctypes.windll.mscms  # type: ignore[attr-defined]

            # 定义函数原型
            self._mscms.InstallColorProfileW.argtypes = [
                wintypes.LPCWSTR,  # machine name (NULL for local)
                wintypes.LPCWSTR,  # profile path
            ]
            self._mscms.InstallColorProfileW.restype = wintypes.BOOL

            self._mscms.UninstallColorProfileW.argtypes = [
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
                wintypes.BOOL,     # delete file
            ]
            self._mscms.UninstallColorProfileW.restype = wintypes.BOOL

            self._mscms.AssociateColorProfileWithDeviceW.argtypes = [
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
            ]
            self._mscms.AssociateColorProfileWithDeviceW.restype = wintypes.BOOL

            self._mscms.DisassociateColorProfileFromDeviceW.argtypes = [
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
            ]
            self._mscms.DisassociateColorProfileFromDeviceW.restype = wintypes.BOOL

            self._mscms.GetICMProfileW.argtypes = [
                wintypes.HDC,
                wintypes.LPDWORD,
                wintypes.LPWSTR,
            ]
            self._mscms.GetICMProfileW.restype = wintypes.BOOL

            self._available = True
        except (ImportError, OSError, AttributeError) as e:
            self._available = False
            self._error = str(e)

    @property
    def available(self) -> bool:
        """检查 Windows API 是否可用。"""
        return self._available

    def get_system_profile_directory(self) -> str:
        """获取 Windows 系统 ICC Profile 目录。

        Returns:
            系统 ICC Profile 目录路径。

        Raises:
            RuntimeError: 如果无法获取目录路径。
        """
        import ctypes
        from ctypes import wintypes

        # 使用 GetColorDirectoryW API
        try:
            buf_size = wintypes.DWORD(0)
            self._mscms.GetColorDirectoryW(
                None,  # machine name
                None,  # buffer
                ctypes.byref(buf_size),
            )

            buf = ctypes.create_unicode_buffer(buf_size.value)
            if not self._mscms.GetColorDirectoryW(
                None,
                buf,
                ctypes.byref(buf_size),
            ):
                raise RuntimeError("GetColorDirectoryW 调用失败")

            return buf.value
        except Exception as e:
            # 回退到默认路径
            system_root = os.environ.get("SystemRoot", r"C:\Windows")
            default_path = os.path.join(system_root, "System32", "spool", "drivers", "color")
            if os.path.isdir(default_path):
                return default_path
            raise RuntimeError(f"无法获取系统 ICC Profile 目录: {e}")

    def install_profile(self, profile_path: str) -> bool:
        """安装 ICC Profile 到系统。

        Args:
            profile_path: ICC Profile 文件路径。

        Returns:
            是否安装成功。

        Raises:
            RuntimeError: 如果 Windows API 不可用。
        """
        if not self._available:
            raise RuntimeError(f"Windows ICC API 不可用: {self._error}")

        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        result = self._mscms.InstallColorProfileW(None, abs_path)
        if not result:
            error_code = self._ctypes.GetLastError()
            raise RuntimeError(
                f"安装 ICC Profile 失败 (错误码: {error_code}): {abs_path}"
            )

        return True

    def uninstall_profile(self, profile_path: str, delete_file: bool = False) -> bool:
        """卸载系统中的 ICC Profile。

        Args:
            profile_path: ICC Profile 文件路径。
            delete_file: 是否同时删除文件。

        Returns:
            是否卸载成功。
        """
        if not self._available:
            raise RuntimeError(f"Windows ICC API 不可用: {self._error}")

        abs_path = os.path.abspath(profile_path)
        result = self._mscms.UninstallColorProfileW(None, abs_path, delete_file)
        if not result:
            error_code = self._ctypes.GetLastError()
            raise RuntimeError(
                f"卸载 ICC Profile 失败 (错误码: {error_code}): {abs_path}"
            )

        return True

    def assign_profile_to_display(
        self,
        profile_path: str,
        display_name: str,
    ) -> bool:
        """将 ICC Profile 分配到指定显示器。

        Args:
            profile_path: ICC Profile 文件路径。
            display_name: 显示器设备名称（如 "\\\\.\\DISPLAY1"）。

        Returns:
            是否分配成功。
        """
        if not self._available:
            raise RuntimeError(f"Windows ICC API 不可用: {self._error}")

        abs_path = os.path.abspath(profile_path)
        result = self._mscms.AssociateColorProfileWithDeviceW(
            None, abs_path, display_name
        )
        if not result:
            error_code = self._ctypes.GetLastError()
            raise RuntimeError(
                f"分配 ICC Profile 到显示器失败 (错误码: {error_code}): "
                f"display={display_name}, profile={abs_path}"
            )

        return True

    def disassociate_profile_from_display(
        self,
        profile_path: str,
        display_name: str,
    ) -> bool:
        """取消 ICC Profile 与显示器的关联。

        Args:
            profile_path: ICC Profile 文件路径。
            display_name: 显示器设备名称。

        Returns:
            是否取消成功。
        """
        if not self._available:
            raise RuntimeError(f"Windows ICC API 不可用: {self._error}")

        abs_path = os.path.abspath(profile_path)
        result = self._mscms.DisassociateColorProfileFromDeviceW(
            None, abs_path, display_name
        )
        if not result:
            error_code = self._ctypes.GetLastError()
            raise RuntimeError(
                f"取消 ICC Profile 关联失败 (错误码: {error_code}): "
                f"display={display_name}, profile={abs_path}"
            )

        return True

    def list_installed_profiles(self) -> List[ProfileInfo]:
        """列出所有已安装的 ICC Profile。

        Returns:
            已安装 Profile 的信息列表。
        """
        profiles: List[ProfileInfo] = []
        if not self._available:
            return profiles

        try:
            profile_dir = self.get_system_profile_directory()
        except RuntimeError:
            return profiles

        # 扫描系统 Profile 目录
        if os.path.isdir(profile_dir):
            for filename in os.listdir(profile_dir):
                if filename.lower().endswith(('.icc', '.icm')):
                    filepath = os.path.join(profile_dir, filename)
                    profiles.append(ProfileInfo(
                        name=filename,
                        path=filepath,
                    ))

        # 扫描用户 Profile 目录
        user_color_dir = os.path.join(
            os.environ.get("USERPROFILE", ""),
            "AppData", "Local", "Microsoft", "Windows", "ICM",
        )
        if os.path.isdir(user_color_dir):
            for filename in os.listdir(user_color_dir):
                if filename.lower().endswith(('.icc', '.icm')):
                    filepath = os.path.join(user_color_dir, filename)
                    profiles.append(ProfileInfo(
                        name=filename,
                        path=filepath,
                    ))

        return profiles

    def get_display_profiles(self) -> List[DisplayProfileInfo]:
        """获取所有显示器的当前 ICC Profile 信息。

        Returns:
            显示器 Profile 信息列表。
        """
        results: List[DisplayProfileInfo] = []

        if not self._available:
            return results

        try:
            import ctypes
            from ctypes import wintypes

            # 枚举显示设备
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]

            def _enum_display_monitors():
                """枚举所有显示设备。"""
                monitors = []
                monitor_info = self._wintypes.MONITORINFOEX()
                monitor_info.cbSize = ctypes.sizeof(self._wintypes.MONITORINFOEX)

                def callback(hMonitor, hDC, rect, lParam):
                    if user32.GetMonitorInfoW(hMonitor, ctypes.byref(monitor_info)):
                        monitors.append(monitor_info.szDevice)
                    return 1

                CMPFUNC = ctypes.WINFUNCTYPE(
                    ctypes.c_int,
                    ctypes.c_ulong,
                    ctypes.c_ulong,
                    ctypes.POINTER(self._wintypes.RECT),
                    ctypes.c_long,
                )
                user32.EnumDisplayMonitors(
                    None, None, CMPFUNC(callback), 0
                )
                return monitors

            display_devices = _enum_display_monitors()

            for device_name in display_devices:
                # 创建 DC
                hdc = user32.CreateDCW(device_name, device_name, None, None)
                if not hdc:
                    continue

                try:
                    # 获取 Profile 路径
                    buf_size = self._wintypes.DWORD(0)
                    self._mscms.GetICMProfileW(
                        hdc,
                        ctypes.byref(buf_size),
                        None,
                    )

                    if buf_size.value > 0:
                        buf = ctypes.create_unicode_buffer(buf_size.value)
                        if self._mscms.GetICMProfileW(
                            hdc,
                            ctypes.byref(buf_size),
                            buf,
                        ):
                            results.append(DisplayProfileInfo(
                                display_name=device_name,
                                display_id=device_name,
                                profile_path=buf.value,
                            ))
                        else:
                            results.append(DisplayProfileInfo(
                                display_name=device_name,
                                display_id=device_name,
                                profile_path=None,
                            ))
                    else:
                        results.append(DisplayProfileInfo(
                            display_name=device_name,
                            display_id=device_name,
                            profile_path=None,
                        ))
                finally:
                    user32.DeleteDC(hdc)

        except Exception:
            pass

        return results


# ══════════════════════════════════════════════
# macOS 实现
# ══════════════════════════════════════════════

class _MacOSICCManager:
    """macOS 平台的 ICC Profile 管理实现。

    使用 subprocess 调用系统工具：
    - ColorSync Scripting Bridge / colorsync 命令
    - system_profiler 获取显示器信息
    - defaults 读取系统偏好设置
    """

    def __init__(self) -> None:
        """初始化 macOS ICC 管理器。"""
        self._colorsync_available = shutil.which('colorsync') is not None
        self._system_profiler_available = shutil.which('system_profiler') is not None

    @property
    def available(self) -> bool:
        """检查 macOS 工具是否可用。"""
        return True  # macOS 始终支持基本的文件系统操作

    def get_system_profile_directory(self) -> str:
        """获取 macOS 系统 ICC Profile 目录。

        Returns:
            系统 ICC Profile 目录路径。
        """
        return "/Library/ColorSync/Profiles"

    def get_user_profile_directory(self) -> str:
        """获取用户 ICC Profile 目录。

        Returns:
            用户 ICC Profile 目录路径。
        """
        home = os.path.expanduser("~")
        return os.path.join(home, "Library", "ColorSync", "Profiles")

    def install_profile(self, profile_path: str) -> bool:
        """安装 ICC Profile 到系统。

        将 Profile 复制到系统或用户的 ColorSync Profiles 目录。
        优先安装到用户目录（不需要管理员权限）。

        Args:
            profile_path: ICC Profile 文件路径。

        Returns:
            是否安装成功。
        """
        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        filename = os.path.basename(abs_path)

        # 优先安装到用户目录
        user_dir = self.get_user_profile_directory()
        os.makedirs(user_dir, exist_ok=True)
        dest = os.path.join(user_dir, filename)

        if os.path.exists(dest):
            os.remove(dest)

        shutil.copy2(abs_path, dest)
        return True

    def install_profile_system(self, profile_path: str) -> bool:
        """安装 ICC Profile 到系统目录（需要管理员权限）。

        Args:
            profile_path: ICC Profile 文件路径。

        Returns:
            是否安装成功。
        """
        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        filename = os.path.basename(abs_path)
        system_dir = self.get_system_profile_directory()
        dest = os.path.join(system_dir, filename)

        # 使用 cp 命令（可能需要 sudo）
        try:
            subprocess.run(
                ["sudo", "cp", abs_path, dest],
                check=True,
                capture_output=True,
                text=True,
            )
            return True
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                f"安装 ICC Profile 到系统目录失败: {e.stderr}"
            )

    def uninstall_profile(self, profile_path: str, delete_file: bool = False) -> bool:
        """卸载 ICC Profile。

        Args:
            profile_path: ICC Profile 文件路径。
            delete_file: 是否删除文件。

        Returns:
            是否卸载成功。
        """
        abs_path = os.path.abspath(profile_path)

        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        if delete_file:
            os.remove(abs_path)

        return True

    def assign_profile_to_display(
        self,
        profile_path: str,
        display_name: str,
    ) -> bool:
        """将 ICC Profile 分配到指定显示器。

        使用 ColorSync 命令行工具或 NVRAM 设置。

        Args:
            profile_path: ICC Profile 文件路径。
            display_name: 显示器名称或 UUID。

        Returns:
            是否分配成功。
        """
        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        # 尝试使用 ColorSync 命令
        if self._colorsync_available:
            try:
                result = subprocess.run(
                    [
                        "colorsync", "profile", "assign",
                        abs_path,
                        "--display", display_name,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                return result.returncode == 0
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

        # 回退：使用 defaults 命令
        try:
            # 获取显示器的 UUID
            uuid = self._get_display_uuid(display_name)
            if uuid:
                subprocess.run(
                    [
                        "sudo", "nvram", f"boot-args=-v",
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                # 使用 ColorSyncScripting
                script = f"""
                tell application "ColorSyncScripting"
                    set display profile of display "{display_name}" to POSIX file "{abs_path}"
                end tell
                """
                result = subprocess.run(
                    ["osascript", "-e", script],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                return result.returncode == 0
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        raise RuntimeError(
            f"无法将 ICC Profile 分配到显示器 '{display_name}'。"
            f"请手动在系统偏好设置 > 显示器 > 颜色中设置。"
        )

    def _get_display_uuid(self, display_name: str) -> Optional[str]:
        """获取显示器的 UUID。"""
        try:
            result = subprocess.run(
                ["ioreg", "-lw0", "-r", "-c", "IODisplayConnect"],
                check=True,
                capture_output=True,
                text=True,
            )
            # 解析 ioreg 输出获取 UUID
            for line in result.stdout.split('\n'):
                if 'IODisplayEDID' in line or display_name in line:
                    # 简化：返回显示器名称作为标识
                    return display_name
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
        return None

    def list_installed_profiles(self) -> List[ProfileInfo]:
        """列出所有已安装的 ICC Profile。

        Returns:
            已安装 Profile 的信息列表。
        """
        profiles: List[ProfileInfo] = []

        # 扫描系统目录
        system_dir = self.get_system_profile_directory()
        if os.path.isdir(system_dir):
            self._scan_directory(system_dir, profiles)

        # 扫描用户目录
        user_dir = self.get_user_profile_directory()
        if os.path.isdir(user_dir):
            self._scan_directory(user_dir, profiles)

        return profiles

    def _scan_directory(self, directory: str, profiles: List[ProfileInfo]) -> None:
        """扫描目录中的 ICC Profile 文件。"""
        for root, _dirs, files in os.walk(directory):
            for filename in files:
                if filename.lower().endswith(('.icc', '.icm')):
                    filepath = os.path.join(root, filename)
                    profiles.append(ProfileInfo(
                        name=filename,
                        path=filepath,
                    ))

    def get_display_profiles(self) -> List[DisplayProfileInfo]:
        """获取所有显示器的当前 ICC Profile 信息。

        Returns:
            显示器 Profile 信息列表。
        """
        results: List[DisplayProfileInfo] = []

        try:
            # 使用 system_profiler 获取显示器信息
            result = subprocess.run(
                ["system_profiler", "SPDisplaysDataType"],
                check=True,
                capture_output=True,
                text=True,
            )

            current_display: Optional[str] = None
            current_profile: Optional[str] = None

            for line in result.stdout.split('\n'):
                line = line.strip()
                if line.startswith("Display Type:") or line.startswith("Vendor:"):
                    if current_display is not None:
                        results.append(DisplayProfileInfo(
                            display_name=current_display or "Unknown",
                            display_id=current_display or "Unknown",
                            profile_path=current_profile,
                        ))
                    current_display = line.split(":", 1)[1].strip()
                    current_profile = None
                elif line.startswith("Color Profile:") or line.startswith("Display Profile:"):
                    current_profile = line.split(":", 1)[1].strip()

            # 添加最后一个显示器
            if current_display is not None:
                results.append(DisplayProfileInfo(
                    display_name=current_display,
                    display_id=current_display,
                    profile_path=current_profile,
                ))

        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        return results


# ══════════════════════════════════════════════
# Linux 实现
# ══════════════════════════════════════════════

class _LinuxICCManager:
    """Linux 平台的 ICC Profile 管理实现。

    使用 subprocess 调用以下工具：
    - xrandr: 显示器管理和 ICC Profile 分配
    - colord: 系统级色彩管理守护进程
    - edid-decode: EDID 数据解析
    """

    def __init__(self) -> None:
        """初始化 Linux ICC 管理器。"""
        self._xrandr_available = shutil.which('xrandr') is not None
        self._colord_available = shutil.which('colormgr') is not None
        self._colormgr_available = self._colord_available

    @property
    def available(self) -> bool:
        """检查 Linux 工具是否可用。"""
        return self._xrandr_available or self._colord_available

    def get_system_profile_directory(self) -> str:
        """获取 Linux 系统 ICC Profile 目录。

        Returns:
            系统 ICC Profile 目录路径。
        """
        return "/usr/share/color/icc"

    def get_user_profile_directory(self) -> str:
        """获取用户 ICC Profile 目录。

        Returns:
            用户 ICC Profile 目录路径。
        """
        config_dir = os.environ.get(
            "XDG_CONFIG_HOME",
            os.path.expanduser("~/.config"),
        )
        return os.path.join(config_dir, "icc")

    def install_profile(self, profile_path: str) -> bool:
        """安装 ICC Profile 到系统。

        优先使用 colord，回退到手动复制。

        Args:
            profile_path: ICC Profile 文件路径。

        Returns:
            是否安装成功。
        """
        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        # 尝试使用 colord (colormgr)
        if self._colormgr_available:
            try:
                result = subprocess.run(
                    ["colormgr", "import-profile", abs_path],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                return result.returncode == 0
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

        # 回退：复制到用户目录
        user_dir = self.get_user_profile_directory()
        os.makedirs(user_dir, exist_ok=True)
        filename = os.path.basename(abs_path)
        dest = os.path.join(user_dir, filename)

        if os.path.exists(dest):
            os.remove(dest)

        shutil.copy2(abs_path, dest)
        return True

    def install_profile_system(self, profile_path: str) -> bool:
        """安装 ICC Profile 到系统目录（需要 root 权限）。

        Args:
            profile_path: ICC Profile 文件路径。

        Returns:
            是否安装成功。
        """
        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        system_dir = self.get_system_profile_directory()
        filename = os.path.basename(abs_path)
        dest = os.path.join(system_dir, filename)

        try:
            subprocess.run(
                ["sudo", "cp", abs_path, dest],
                check=True,
                capture_output=True,
                text=True,
            )
            return True
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                f"安装 ICC Profile 到系统目录失败: {e.stderr}"
            )

    def uninstall_profile(self, profile_path: str, delete_file: bool = False) -> bool:
        """卸载 ICC Profile。

        Args:
            profile_path: ICC Profile 文件路径。
            delete_file: 是否删除文件。

        Returns:
            是否卸载成功。
        """
        abs_path = os.path.abspath(profile_path)

        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        # 尝试使用 colord
        if self._colormgr_available:
            try:
                subprocess.run(
                    ["colormgr", "remove-profile", abs_path],
                    check=False,
                    capture_output=True,
                    text=True,
                )
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

        if delete_file:
            os.remove(abs_path)

        return True

    def assign_profile_to_display(
        self,
        profile_path: str,
        display_name: str,
    ) -> bool:
        """将 ICC Profile 分配到指定显示器。

        优先使用 xrandr，回退到 colord。

        Args:
            profile_path: ICC Profile 文件路径。
            display_name: 显示器名称（xrandr 输出中的名称，如 "DP-1"）。

        Returns:
            是否分配成功。
        """
        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        # 方法 1：使用 xrandr
        if self._xrandr_available:
            try:
                result = subprocess.run(
                    [
                        "xrandr", "--output", display_name,
                        "--icc-profile", abs_path,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                return result.returncode == 0
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

        # 方法 2：使用 colord
        if self._colormgr_available:
            try:
                # 获取设备和 Profile 的对象路径
                result = subprocess.run(
                    ["colormgr", "get-devices-by-kind", "display"],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                # 简化处理：直接尝试设置
                subprocess.run(
                    [
                        "colormgr", "device-add-profile",
                        display_name, abs_path,
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                return True
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

        raise RuntimeError(
            f"无法将 ICC Profile 分配到显示器 '{display_name}'。"
            f"请确保已安装 xrandr 或 colord。"
        )

    def list_installed_profiles(self) -> List[ProfileInfo]:
        """列出所有已安装的 ICC Profile。

        Returns:
            已安装 Profile 的信息列表。
        """
        profiles: List[ProfileInfo] = []

        # 扫描系统目录
        system_dir = self.get_system_profile_directory()
        if os.path.isdir(system_dir):
            self._scan_directory(system_dir, profiles)

        # 扫描用户目录
        user_dir = self.get_user_profile_directory()
        if os.path.isdir(user_dir):
            self._scan_directory(user_dir, profiles)

        # 扫描标准位置
        standard_dirs = [
            "/usr/local/share/color/icc",
            "/var/lib/colord/icc",
        ]
        for d in standard_dirs:
            if os.path.isdir(d):
                self._scan_directory(d, profiles)

        return profiles

    def _scan_directory(self, directory: str, profiles: List[ProfileInfo]) -> None:
        """扫描目录中的 ICC Profile 文件。"""
        for root, _dirs, files in os.walk(directory):
            for filename in files:
                if filename.lower().endswith(('.icc', '.icm')):
                    filepath = os.path.join(root, filename)
                    profiles.append(ProfileInfo(
                        name=filename,
                        path=filepath,
                    ))

    def get_display_profiles(self) -> List[DisplayProfileInfo]:
        """获取所有显示器的当前 ICC Profile 信息。

        Returns:
            显示器 Profile 信息列表。
        """
        results: List[DisplayProfileInfo] = []

        if not self._xrandr_available:
            return results

        try:
            result = subprocess.run(
                ["xrandr", "--verbose"],
                check=True,
                capture_output=True,
                text=True,
            )

            current_output: Optional[str] = None
            current_profile: Optional[str] = None

            for line in result.stdout.split('\n'):
                stripped = line.strip()

                # 检测显示器输出行
                if stripped and not stripped.startswith(' ') and ' connected' in stripped:
                    if current_output is not None:
                        results.append(DisplayProfileInfo(
                            display_name=current_output,
                            display_id=current_output,
                            profile_path=current_profile,
                        ))
                    current_output = stripped.split()[0]
                    current_profile = None

                # 检测 ICC Profile 信息
                elif 'icc profile' in stripped.lower():
                    # xrandr --verbose 中可能包含 Profile 信息
                    pass

            # 添加最后一个显示器
            if current_output is not None:
                results.append(DisplayProfileInfo(
                    display_name=current_output,
                    display_id=current_output,
                    profile_path=current_profile,
                ))

        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        return results


# ══════════════════════════════════════════════
# 跨平台 ICC 管理器
# ══════════════════════════════════════════════

class ICCManager:
    """跨平台 ICC Profile 系统管理器。

    提供统一的 API 来管理操作系统级别的 ICC Profile，
    自动适配 Windows、macOS 和 Linux 平台。

    使用示例::

        manager = ICCManager()

        # 列出所有已安装的 Profile
        profiles = manager.list_installed_profiles()
        for p in profiles:
            print(f"{p.name}: {p.path}")

        # 安装 Profile
        manager.install_profile("my_profile.icc")

        # 分配 Profile 到显示器
        manager.assign_profile("my_profile.icc", "DISPLAY1")

        # 获取显示器 Profile 信息
        display_profiles = manager.get_display_profiles()
        for dp in display_profiles:
            print(f"{dp.display_name}: {dp.profile_path}")

    Attributes:
        platform: 当前操作系统平台。
    """

    def __init__(self) -> None:
        """初始化 ICC 管理器。

        自动检测操作系统并创建对应的平台实现。

        Raises:
            RuntimeError: 如果当前平台不受支持。
        """
        self.platform = CURRENT_PLATFORM

        if self.platform == Platform.WINDOWS:
            self._impl = _WindowsICCManager()
        elif self.platform == Platform.MACOS:
            self._impl = _MacOSICCManager()
        elif self.platform == Platform.LINUX:
            self._impl = _LinuxICCManager()
        else:
            self._impl = None

    @property
    def is_available(self) -> bool:
        """检查平台实现是否可用。"""
        if self._impl is None:
            return False
        return getattr(self._impl, 'available', True)

    def get_system_profile_directory(self) -> str:
        """获取系统 ICC Profile 目录路径。

        Returns:
            系统 ICC Profile 目录路径。

        Raises:
            RuntimeError: 如果平台不受支持或无法获取目录。
        """
        if self._impl is None:
            raise RuntimeError(
                f"平台 {self.platform.value} 不受支持"
            )
        return self._impl.get_system_profile_directory()

    def get_user_profile_directory(self) -> str:
        """获取用户 ICC Profile 目录路径。

        Returns:
            用户 ICC Profile 目录路径。

        Raises:
            RuntimeError: 如果平台不受支持。
        """
        if self._impl is None:
            raise RuntimeError(
                f"平台 {self.platform.value} 不受支持"
            )
        if hasattr(self._impl, 'get_user_profile_directory'):
            return self._impl.get_user_profile_directory()
        return self._impl.get_system_profile_directory()

    def install_profile(self, profile_path: str) -> bool:
        """安装 ICC Profile 到系统。

        将 ICC Profile 安装到操作系统的色彩管理系统中。
        在大多数平台上，这会将 Profile 复制到系统目录。

        Args:
            profile_path: ICC Profile 文件路径。

        Returns:
            是否安装成功。

        Raises:
            FileNotFoundError: 如果 Profile 文件不存在。
            RuntimeError: 如果安装失败或平台不受支持。
        """
        if self._impl is None:
            raise RuntimeError(
                f"平台 {self.platform.value} 不受支持"
            )
        return self._impl.install_profile(profile_path)

    def install_profile_system(self, profile_path: str) -> bool:
        """安装 ICC Profile 到系统目录（需要管理员权限）。

        Args:
            profile_path: ICC Profile 文件路径。

        Returns:
            是否安装成功。
        """
        if self._impl is None:
            raise RuntimeError(
                f"平台 {self.platform.value} 不受支持"
            )
        if hasattr(self._impl, 'install_profile_system'):
            return self._impl.install_profile_system(profile_path)
        raise RuntimeError(
            f"平台 {self.platform.value} 不支持系统级安装"
        )

    def uninstall_profile(
        self,
        profile_path: str,
        delete_file: bool = False,
    ) -> bool:
        """卸载 ICC Profile。

        Args:
            profile_path: ICC Profile 文件路径。
            delete_file: 是否同时删除文件。

        Returns:
            是否卸载成功。

        Raises:
            FileNotFoundError: 如果 Profile 文件不存在。
            RuntimeError: 如果卸载失败或平台不受支持。
        """
        if self._impl is None:
            raise RuntimeError(
                f"平台 {self.platform.value} 不受支持"
            )
        return self._impl.uninstall_profile(profile_path, delete_file)

    def assign_profile(
        self,
        profile_path: str,
        display_name: str,
    ) -> bool:
        """将 ICC Profile 分配到指定显示器。

        Args:
            profile_path: ICC Profile 文件路径。
            display_name: 显示器名称或标识符。
                - Windows: "\\\\.\\DISPLAY1" 等设备名称
                - macOS: 显示器名称或 UUID
                - Linux: xrandr 输出名称（如 "DP-1"、"HDMI-0"）

        Returns:
            是否分配成功。

        Raises:
            RuntimeError: 如果分配失败或平台不受支持。
        """
        if self._impl is None:
            raise RuntimeError(
                f"平台 {self.platform.value} 不受支持"
            )
        return self._impl.assign_profile_to_display(profile_path, display_name)

    def list_installed_profiles(self) -> List[ProfileInfo]:
        """列出所有已安装的 ICC Profile。

        扫描系统 ICC Profile 目录和用户 ICC Profile 目录。

        Returns:
            已安装 Profile 的信息列表。
        """
        if self._impl is None:
            return []
        return self._impl.list_installed_profiles()

    def get_display_profiles(self) -> List[DisplayProfileInfo]:
        """获取所有显示器的当前 ICC Profile 信息。

        Returns:
            显示器 Profile 信息列表。
        """
        if self._impl is None:
            return []
        return self._impl.get_display_profiles()

    def find_profile_by_name(self, name: str) -> Optional[ProfileInfo]:
        """按名称查找已安装的 ICC Profile。

        执行不区分大小写的搜索。

        Args:
            name: Profile 名称或部分名称。

        Returns:
            匹配的 ProfileInfo，如果没有找到则返回 None。
        """
        name_lower = name.lower()
        for profile in self.list_installed_profiles():
            if name_lower in profile.name.lower():
                return profile
        return None

    def copy_profile_to_user_directory(self, profile_path: str) -> str:
        """将 ICC Profile 复制到用户目录。

        Args:
            profile_path: 源 Profile 文件路径。

        Returns:
            目标文件路径。

        Raises:
            FileNotFoundError: 如果源文件不存在。
            RuntimeError: 如果复制失败。
        """
        abs_path = os.path.abspath(profile_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"ICC Profile 文件不存在: {abs_path}")

        user_dir = self.get_user_profile_directory()
        os.makedirs(user_dir, exist_ok=True)

        filename = os.path.basename(abs_path)
        dest = os.path.join(user_dir, filename)

        if os.path.exists(dest):
            os.remove(dest)

        shutil.copy2(abs_path, dest)
        return dest

    def __repr__(self) -> str:
        return f"ICCManager(platform={self.platform.value}, available={self.is_available})"

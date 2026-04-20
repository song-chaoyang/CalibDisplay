# 🖥️ CalibDisplay

<p align="center">
  <strong>专业显示器校准工具</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-blue.svg" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/PyQt6-6.4%2B-green.svg" alt="PyQt6" />
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="跨平台" />
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Version-0.1.0-orange.svg" alt="版本" />
</p>

<p align="center">
  <b>简体中文</b> | <a href="#">English</a>
</p>

---

## 📖 项目简介

CalibDisplay 是一款开源的显示器校准工具，旨在帮助用户通过视觉测试图案和 ICC 配置文件管理，实现显示器的精准色彩校准。无论您是专业摄影师、设计师还是普通用户，CalibDisplay 都能帮助您获得更准确的屏幕色彩表现。

### ✨ 核心功能

- 🎨 **ICC 配置文件管理** - 创建、编辑、导入和导出 ICC 色彩配置文件
- 📊 **测试图案显示** - 提供丰富的全屏测试图案，用于视觉校准
- 🖥️ **多显示器支持** - 独立校准每个连接的显示器
- 📐 **预设配置文件** - 内置 30+ 主流显示器预设 ICC 配置文件
- 🎯 **伽马校准** - 支持 sRGB、2.2、2.4 等多种伽马曲线
- 🌡️ **白点调节** - 支持 D50、D65、D93 等标准白点色温
- 💾 **配置持久化** - 自动保存校准设置和最近文件
- 🌙 **深色主题** - 支持亮色/暗色/跟随系统主题切换

---

## 📸 截图预览

> 🚧 项目开发中，截图即将添加...

| 主界面 | 测试图案 | 配置文件管理 |
|--------|---------|-------------|
| *即将添加* | *即将添加* | *即将添加* |

---

## 🚀 安装

### 从 PyPI 安装（推荐）

```bash
pip install calibdisplay
```

### 从源码安装

```bash
# 克隆仓库
git clone https://github.com/calibdisplay/calibdisplay.git
cd calibdisplay

# 安装（推荐使用虚拟环境）
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或 venv\Scripts\activate  # Windows

pip install -e .

# 可选：安装测试图案保存功能
pip install -e ".[pattern]"
```

### 系统要求

- Python 3.9 或更高版本
- PyQt6 6.4 或更高版本
- numpy 1.21 或更高版本
- 支持的操作系统：Windows 10+、macOS 11+、Linux (X11/Wayland)

---

## 🏁 快速开始

### 启动应用

```bash
# 命令行启动
calibdisplay

# 或直接运行模块
python -m calibdisplay.app
```

### 基本使用流程

1. **选择显示器** - 在多显示器环境中选择要校准的目标显示器
2. **选择预设或创建配置** - 从内置预设中选择或创建自定义 ICC 配置文件
3. **显示测试图案** - 使用全屏测试图案进行视觉校准
4. **调整参数** - 根据测试图案调整亮度、对比度、色温等参数
5. **生成 ICC 文件** - 保存校准结果为 ICC 配置文件
6. **应用配置** - 将 ICC 配置文件应用到操作系统

---

## 🔧 校准工作流程

### 第一步：环境准备

1. 将显示器预热至少 30 分钟
2. 确保环境光线稳定（建议使用恒定光源）
3. 将显示器恢复到出厂默认设置
4. 关闭所有自动亮度/对比度调节功能

### 第二步：基础调节

1. 使用**亮度/对比度图案**调节显示器亮度和对比度
2. 使用**灰阶图案**检查灰阶过渡是否均匀
3. 使用**黑白图案**确认黑色水平和白色饱和度

### 第三步：色彩校准

1. 使用**色阶图案**检查 RGB 各通道的色阶表现
2. 使用**色域覆盖图案**验证显示器的色域覆盖范围
3. 使用**渐变图案**检查色彩过渡是否平滑，是否有色带

### 第四步：生成和应用

1. 根据校准结果生成 ICC 配置文件
2. 将 ICC 文件安装到系统
3. 验证校准效果

---

## 🖥️ 多显示器校正

CalibDisplay 支持多显示器环境下的独立校准：

- **显示器检测** - 自动检测所有连接的显示器及其分辨率
- **独立校准** - 每个显示器可以有不同的 ICC 配置文件
- **全屏图案** - 测试图案可以精确显示在指定显示器上
- **配置对比** - 支持不同显示器之间的配置文件对比

### 多显示器使用建议

1. 确保所有显示器都已预热
2. 逐个显示器进行校准，避免同时操作
3. 记录每个显示器的校准参数
4. 为不同显示器使用不同的 ICC 配置文件

---

## 📋 预设配置文件列表

CalibDisplay 内置了 30+ 主流显示器的预设 ICC 配置文件：

### Dell
| 型号 | 色彩空间 | sRGB 覆盖率 | Adobe RGB 覆盖率 |
|------|---------|------------|-----------------|
| U2720Q | sRGB | 99% | 70% |
| U2723QE | sRGB | 100% | 95% |
| S2721QS | sRGB | 99% | 72% |
| S2419H | sRGB | 99% | 72% |
| AW3423DW | DCI-P3 | 100% | 97% |
| U3223QE | sRGB | 100% | 95% |

### LG
| 型号 | 色彩空间 | sRGB 覆盖率 | Adobe RGB 覆盖率 |
|------|---------|------------|-----------------|
| 27UK850-W | sRGB | 99% | 78% |
| 27GP950-B | DCI-P3 | 100% | 95% |
| 27UL850-W | sRGB | 99% | 78% |
| 32UN880-B | sRGB | 100% | 90% |
| 27GN950-B | DCI-P3 | 100% | 95% |

### Samsung
| 型号 | 色彩空间 | sRGB 覆盖率 | Adobe RGB 覆盖率 |
|------|---------|------------|-----------------|
| Odyssey G7 | DCI-P3 | 100% | 90% |
| S34J55W | sRGB | 99% | 75% |
| C27F591 | sRGB | 115% | 82% |
| UH750 | DCI-P3 | 100% | 90% |
| S27A600U | sRGB | 99% | 72% |

### ASUS
| 型号 | 色彩空间 | sRGB 覆盖率 | Adobe RGB 覆盖率 |
|------|---------|------------|-----------------|
| PA278QV | sRGB | 100% | 80% |
| ProArt PA32UCG | DCI-P3 | 100% | 99% |
| VG27AQ | sRGB | 130% | 85% |
| MG279Q | sRGB | 100% | 82% |

### BenQ
| 型号 | 色彩空间 | sRGB 覆盖率 | Adobe RGB 覆盖率 |
|------|---------|------------|-----------------|
| PD2700U | sRGB | 100% | 80% |
| SW2700PT | Adobe RGB | 100% | 99% |
| EW3270U | DCI-P3 | 100% | 90% |

### Apple
| 型号 | 色彩空间 | sRGB 覆盖率 | Adobe RGB 覆盖率 |
|------|---------|------------|-----------------|
| Studio Display | DCI-P3 | 100% | 97% |
| Thunderbolt Display | sRGB | 99% | 72% |
| iMac 24" | DCI-P3 | 100% | 97% |
| MacBook Pro 16" | DCI-P3 | 100% | 99% |

### Acer / ViewSonic / HP / AOC
| 型号 | 色彩空间 | sRGB 覆盖率 | Adobe RGB 覆盖率 |
|------|---------|------------|-----------------|
| Predator X27 | DCI-P3 | 100% | 95% |
| Nitro XV272U | sRGB | 130% | 85% |
| VP2768a | sRGB | 100% | 82% |
| VX2758-2KP-MHD | sRGB | 115% | 80% |
| Z27k G3 | sRGB | 100% | 80% |
| DreamColor Z31x | DCI-P3 | 100% | 99% |
| Q27G2U | sRGB | 115% | 80% |
| AG273QCX | sRGB | 115% | 82% |

### 通用参考配置
| 名称 | 色彩空间 | 伽马 | 白点 |
|------|---------|------|------|
| sRGB 参考配置 | sRGB | sRGB | D65 |
| Adobe RGB 参考配置 | Adobe RGB | 2.2 | D65 |
| DCI-P3 参考配置 | DCI-P3 | 2.6 | D65 |
| 自定义广色域配置 | DCI-P3 | 2.2 | D65 |

---

## 🏗️ 项目架构

```
calibdisplay/
├── __init__.py              # 包初始化
├── app.py                   # 应用程序入口
├── profiles/                # ICC 配置文件模块
│   ├── __init__.py
│   ├── icc_profile.py       # ICC 配置文件核心类
│   ├── presets/             # 预设配置文件
│   │   ├── __init__.py
│   │   ├── registry.py      # 预设注册表（30+ 显示器）
│   │   └── generator.py     # ICC 文件生成器
│   └── generated/           # 用户生成的配置文件
│       └── __init__.py
├── calibration/             # 校准模块
│   ├── __init__.py
│   ├── engine.py            # 校准引擎
│   └── patterns.py          # 测试图案
├── ui/                      # 用户界面
│   ├── __init__.py
│   ├── main_window.py       # 主窗口
│   ├── calibration_view.py  # 校准视图
│   ├── profile_manager.py   # 配置文件管理器
│   └── settings_dialog.py   # 设置对话框
└── utils/                   # 工具模块
    ├── __init__.py
    ├── logger.py            # 日志配置
    └── config.py            # 应用配置
```

---

## 🤝 参与贡献

我们欢迎各种形式的贡献！如果您想参与 CalibDisplay 的开发，请遵循以下步骤：

### 开发环境设置

```bash
git clone https://github.com/calibdisplay/calibdisplay.git
cd calibdisplay
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

### 贡献流程

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m '添加某个功能'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

### 代码规范

- 遵循 PEP 8 代码风格
- 使用 Black 进行代码格式化
- 使用 isort 进行导入排序
- 添加适当的中文文档字符串和注释
- 确保所有测试通过

---

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

```
MIT License

Copyright (c) 2024 CalibDisplay Team

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

---

## 📮 联系方式

- 问题反馈：[GitHub Issues](https://github.com/calibdisplay/calibdisplay/issues)
- 功能建议：[GitHub Discussions](https://github.com/calibdisplay/calibdisplay/discussions)

---

<p align="center">
  使用 ❤️ 和 Python 构建
</p>

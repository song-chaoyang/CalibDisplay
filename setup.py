"""
CalibDisplay - setup.py (兼容旧版 pip 的回退安装脚本)

推荐使用 pyproject.toml 进行安装：
    pip install .

如需使用 setup.py：
    python setup.py install
"""

from setuptools import setup, find_packages

setup(
    name="calibdisplay",
    version="0.1.0",
    description="CalibDisplay - 专业显示器校准工具",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="CalibDisplay Team",
    license="MIT",
    python_requires=">=3.9",
    packages=find_packages(include=["calibdisplay*"]),
    package_data={
        "calibdisplay": ["**/*.icc", "**/*.icm"],
    },
    install_requires=[
        "numpy>=1.21.0",
        "PyQt6>=6.4.0",
    ],
    extras_require={
        "pattern": ["Pillow>=9.0.0"],
        "dev": [
            "pytest>=7.0.0",
            "pytest-qt>=4.2.0",
            "black>=23.0.0",
            "isort>=5.12.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "calibdisplay=calibdisplay.app:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Multimedia :: Graphics",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
)

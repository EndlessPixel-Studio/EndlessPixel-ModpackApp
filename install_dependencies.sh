#!/bin/bash
# 安装 Minecraft 整合包下载器（Flet 桌面版）依赖

set -e

echo "开始安装 Minecraft 整合包下载器依赖..."

if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 Python3。请先安装 Python 3.9 或更高版本。"
    exit 1
fi

if [ ! -d .venv ]; then
    echo "正在创建虚拟环境 .venv ..."
    python3 -m venv .venv
fi

echo "正在安装 Flet 等依赖..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

echo "依赖安装成功！"
echo "启动桌面客户端: .venv/bin/python main.py"
echo "提示: Linux 下文件对话框需要 Zenity（sudo apt-get install zenity）。"

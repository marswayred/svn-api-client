#!/bin/bash
# SVN API Client Tool 安装脚本

set -e

echo "开始安装 SVN API Client Tool..."

# 检查Python版本
python_version=$(python3 -c "import sys; print(sys.version_info[:2])")
if [[ "$python_version" < "(3, 8)" ]]; then
    echo "错误: 需要Python 3.8或更高版本"
    exit 1
fi

# 安装项目
echo "正在安装项目..."
pip install -e .

# 检查安装
echo "验证安装..."
if command -v svntool >/dev/null 2>&1; then
    echo "✅ SVN API Client Tool 安装成功！"
    echo ""
    echo "使用方法："
    echo "  svntool --help                    # 查看帮助"
    echo "  svntool config add-server <alias> <url>  # 添加服务器"
    echo "  svntool interactive               # 进入交互模式"
    echo ""
    echo "配置文件位置："
    echo "  ~/.svn-api-client/config.yaml"
    echo ""
else
    echo "❌ 安装失败，请检查错误信息"
    exit 1
fi

echo "安装完成！" 
#!/usr/bin/env python3
"""批量创建 NewAPI 令牌脚本"""

import subprocess
import sys
import json
from pathlib import Path

# 配置参数
API_URL = "https://api.ai-native-x.site"
USER_TOKEN = "TYjGK93NU6FlK9WrL/ZG1EqYnXe2"
USER_ID = "4"

# 要创建的 19 个令牌名称列表
TOKEN_NAMES = [
    "朱海俊(31874)",
    "韦体东(29219)",
    "郑柏春(91868)",
    "张坤(91535)",
    "杨航锋(14109)",
    "鄢桥志(23996)",
    "熊文龙(87132)",
    "谢黎明(18169)",
    "谢惠琳(72789)",
    "奚兴(28595)",
    "年欣阳(69391)",
    "刘维(79229)",
    "林凯(90331)",
    "李金榜(53613)",
    "黄智(62238)",
    "黄云(78762)",
    "邓彬(84569)",
    "陈泽佳(44602)",
    "陈烜(42766)",
]

SCRIPT_PATH = Path(__file__).parent / "create-newapi-token" / "scripts" / "create_token.py"

def create_token(name: str, index: int, total: int) -> bool:
    """创建单个令牌"""
    print(f"\n[{index}/{total}] 正在创建令牌: {name}")

    cmd = [
        sys.executable,
        str(SCRIPT_PATH),
        "--url", API_URL,
        "--user-token", USER_TOKEN,
        "--user-id", USER_ID,
        "--name", name,
        "--group", "default",
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode == 0:
            print(f"  ✅ 成功创建: {name}")
            if result.stdout:
                print(f"  输出: {result.stdout.strip()[:100]}")
            return True
        else:
            print(f"  ❌ 失败: {name}")
            if result.stderr:
                print(f"  错误: {result.stderr.strip()[:200]}")
            if result.stdout:
                print(f"  输出: {result.stdout.strip()[:200]}")
            return False
    except subprocess.TimeoutExpired:
        print(f"  ⏱️ 超时: {name}")
        return False
    except Exception as e:
        print(f"  ❌ 异常: {name} - {str(e)}")
        return False

def main():
    """主函数"""
    print("=" * 80)
    print("NewAPI 令牌批量创建工具")
    print("=" * 80)
    print(f"API 地址: {API_URL}")
    print(f"用户 ID: {USER_ID}")
    print(f"要创建的令牌数: {len(TOKEN_NAMES)}")
    print("=" * 80)

    success_count = 0
    failed_count = 0
    failed_tokens = []

    for index, name in enumerate(TOKEN_NAMES, 1):
        if create_token(name, index, len(TOKEN_NAMES)):
            success_count += 1
        else:
            failed_count += 1
            failed_tokens.append(name)

    print("\n" + "=" * 80)
    print("批量创建完成！")
    print("=" * 80)
    print(f"✅ 成功: {success_count}/{len(TOKEN_NAMES)}")
    print(f"❌ 失败: {failed_count}/{len(TOKEN_NAMES)}")

    if failed_tokens:
        print("\n失败的令牌:")
        for token in failed_tokens:
            print(f"  - {token}")

    print("=" * 80)

    return 0 if failed_count == 0 else 1

if __name__ == "__main__":
    sys.exit(main())

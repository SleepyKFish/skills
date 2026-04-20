"""批量充值脚本 - 读取充值名单，逐个调用 recharge_token.py 为每人充值，间隔 5 秒。"""

import subprocess
import sys
import time
import os

# 配置
URL = "https://api.sales-data-analyst.site"
USER_TOKEN = "rpe6yE1ssEMQv5e3jJ7cYBj7AIpykA=="
USER_ID = "7"
AMOUNT = "200"
INTERVAL = 5  # 每次充值间隔秒数

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RECHARGE_SCRIPT = os.path.join(SCRIPT_DIR, "recharge_token.py")
NAME_LIST_FILE = os.path.join(SCRIPT_DIR, "..", "充值名单.txt")


def main():
    with open(NAME_LIST_FILE, "r", encoding="utf-8") as f:
        names = [line.strip() for line in f if line.strip()]

    total = len(names)
    print(f"共 {total} 人待充值，每人 ¥{AMOUNT}，间隔 {INTERVAL}s\n")

    success = 0
    fail = 0

    for i, name in enumerate(names, 1):
        print(f"[{i}/{total}] 正在为 {name} 充值 ¥{AMOUNT} ...")
        cmd = [
            sys.executable, RECHARGE_SCRIPT,
            "--url", URL,
            "--user-token", USER_TOKEN,
            "--user-id", USER_ID,
            "--token-name", name,
            "--amount", AMOUNT,
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        print(result.stdout)
        if result.returncode != 0:
            print(f"  FAIL: {result.stderr.strip()}")
            fail += 1
        else:
            success += 1

        if i < total:
            print(f"  等待 {INTERVAL}s ...\n")
            time.sleep(INTERVAL)

    print(f"\n全部完成: 成功 {success}, 失败 {fail}, 共 {total}")


if __name__ == "__main__":
    main()

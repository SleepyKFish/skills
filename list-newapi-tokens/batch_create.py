import csv
import sys
import os

sys.path.insert(0, "D:/codeWorkspace/myskills/create-newapi-token/scripts")
from create_token import create_token

URL = "https://api.ai-native-x.site"
USER_TOKEN = "0auk8H+8VzQUkl6k++YcVZrupMYMAw=="
USER_ID = "6"
GROUP = "all-in-one"
CSV_FILE = "D:/codeWorkspace/myskills/list-newapi-tokens/user7_tokens.csv"

# 已成功创建的（第一次运行成功的整数额度）
already_created = {"刘烁(28685)", "刘鹏(44468)", "王辰Chen(15082)", "张建华(17482)",
                   "周旭(79729)", "曹韦(19164)", "关龙(38293)", "张元涛(43115)",
                   "田超(59556)", "卢贵林(11016)", "韦体东(29219)", "张士峰(73940)",
                   "仇颂清Tank(96774)", "黄伟佳(60119)", "吴国才Ryan(55013)",
                   "汪建斌(26776)", "杨攀alex(39341)", "周运金(74628)"}

with open(CSV_FILE, encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

total = len(rows)
ok = 0
skip = 0
fail = 0

for i, row in enumerate(rows, 1):
    name = row["名称"].strip()
    quota_str = row["余额(元)"].strip()

    if name in already_created:
        skip += 1
        print(f"[{i}/{total}] SKIP {name}（已创建）")
        continue

    remain_quota = int(float(quota_str) * 500000)

    result = create_token(
        base_url=URL,
        user_token=USER_TOKEN,
        user_id=USER_ID,
        name=name,
        expired_time=-1,
        remain_quota=remain_quota,
        unlimited_quota=False,
        model_limits_enabled=False,
        model_limits="",
        allow_ips="",
        group=GROUP,
    )

    if result.get("success"):
        ok += 1
        print(f"[{i}/{total}] OK  {name} ¥{quota_str}")
    else:
        fail += 1
        msg = result.get("message", "未知错误")
        print(f"[{i}/{total}] FAIL {name}: {msg}")

print(f"\n完成：新建 {ok} / 跳过 {skip} / 失败 {fail} / 共 {total}")

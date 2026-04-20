import json

with open("D:/codeWorkspace/myskills/list-newapi-tokens/user7_tokens.json", encoding="utf-8") as f:
    data = json.load(f)

items = data["data"]["items"]

lines = ["ID,名称,分组,余额(元),状态,已用额度(元)"]
for item in items:
    if item.get("unlimited_quota"):
        balance = "无限"
        used = "无限"
    else:
        balance = f"{item['remain_quota'] / 500000:.2f}"
        used = f"{item['used_quota'] / 500000:.2f}"
    status = "启用" if item["status"] == 1 else "禁用"
    lines.append(f"{item['id']},{item['name']},{item['group']},{balance},{status},{used}")

out = "\n".join(lines)
with open("D:/codeWorkspace/myskills/list-newapi-tokens/user7_tokens.csv", "w", encoding="utf-8-sig") as f:
    f.write(out)
print(f"已写入 {len(items)} 条记录")

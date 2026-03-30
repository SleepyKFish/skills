---
name: list-newapi-tokens
description: >
  查询 NewAPI 平台的 API Token 列表。当用户需要查看、列出、导出 NewAPI 系统中的 Token，
  或提到"查看 token"、"列出 API Key"、"token 列表"、"导出 token"、"有哪些 token"时，
  必须使用本技能。即使用户只是说"看看现在有哪些接口权限"或"帮我查一下 token"，
  只要上下文涉及 NewAPI 平台，都应触发本技能。
---

# NewAPI Token 列表查询技能

本技能调用内置脚本 `scripts/list_tokens.py`（纯 Python 标准库，无需安装依赖），
向 NewAPI 平台的 `/api/token/` 接口查询 Token 列表，支持分页和 JSON 文件导出。

## 脚本位置

```
<此 SKILL.md 所在目录>/scripts/list_tokens.py
```

用 Python 直接运行：`python <路径>/scripts/list_tokens.py [参数...]`

---

## 必填参数

| 参数 | 说明 |
|------|------|
| `--url` | API 基础地址，例如 `https://api.example.com` |
| `--user-token` | 管理员或用户的认证 Token（Bearer 鉴权） |
| `--user-id` | 用户 ID（数字字符串） |

## 可选参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--page` | `1` | 页码 |
| `--size` | `10` | 每页条数 |
| `--json [FILE]` | 不输出文件 | 将结果写入 JSON 文件，不指定文件名则默认写入 `tokens.json` |

---

## 输出说明

**默认（表格格式）：**

```
共 35 条，当前第 1 页（每页 10 条），本页 10 条

ID     名称                             分组                   额度             状态     模型限制
----------------------------------------------------------------------------------------------------
181    SCP及解决方案研发部                    rookie-competition   ¥1971.51       启用     MiniMax-M2.5,...
```

字段说明：
- **额度**：`无限` 表示 `unlimited_quota: true`；否则将 `remain_quota ÷ 500000` 换算为人民币
- **状态**：`启用`（status=1）/ `禁用`（其他值）

**JSON 文件格式**（参考 `a.json`）：

```json
{
  "data": {
    "page": 1,
    "page_size": 10,
    "total": 35,
    "items": [ { "id": 181, "name": "...", "key": "...", ... } ]
  },
  "success": true
}
```

---

## 典型用法示例

```bash
# 查看第 1 页，每页 10 条（表格输出）
python scripts/list_tokens.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1

# 查看全部（假设共 35 条）
python scripts/list_tokens.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 --size 100

# 导出到默认文件 tokens.json
python scripts/list_tokens.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 --size 100 --json

# 导出到指定文件
python scripts/list_tokens.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 --size 100 --json my_tokens.json
```

---

## 与用户交互的流程

1. **收集必填信息**：如果用户未提供 `--url`、`--user-token`、`--user-id`，先询问再执行。
2. **确认分页需求**：询问是否要一次取全部，还是分页查看。
3. **确认输出格式**：是打印表格，还是导出 JSON 文件（以及文件名）。
4. **执行并解读**：运行脚本后，汇总总条数、各分组分布等关键信息。

---

## 错误排查

| 现象 | 可能原因 |
|------|---------|
| `HTTP 401` | `--user-token` 无效或已过期 |
| `HTTP 403` | 该用户无查询权限 |
| `HTTP 404` | `--url` 地址错误 |
| 列表为空 | 该用户下暂无 Token，或 `--user-id` 有误 |
| 连接超时 | 网络问题或服务器地址不可达 |

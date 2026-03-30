---
name: create-newapi-token
description: >
  创建 NewAPI 平台的 API Token。当用户需要在 NewAPI 系统中创建、分配 API 令牌，
  或提到"创建 token"、"新建 API Key"、"分配额度"、"给用户创建令牌"、"NewAPI token"时，
  必须使用本技能。即使用户只是说"帮我建个 token"或"给他开个接口权限"，
  只要上下文涉及 NewAPI 平台，都应触发本技能。
---

# NewAPI Token 创建技能

本技能调用内置脚本 `scripts/create_token.py`（纯 Python 标准库，无需安装依赖），
向 NewAPI 平台的 `/api/token/` 接口创建 API 令牌。

## 脚本位置

```
<此 SKILL.md 所在目录>/scripts/create_token.py
```

用 Python 直接运行：`python <路径>/scripts/create_token.py [参数...]`

---

## 必填参数

| 参数 | 说明 |
|------|------|
| `--url` | API 基础地址，例如 `https://api.example.com` |
| `--user-token` | 管理员或用户的认证 Token（Bearer 鉴权） |
| `--user-id` | 用户 ID（数字字符串） |
| `--name` | Token 名称，最多 30 字符，超出自动截断 |
| `--group` | Token 所属分组，例如 `vip`、`default` |

## 可选参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--expiry` | `never` | 过期时间，见下方格式说明 |
| `--quota` | 无限额度 | 分配金额（单位：¥），内部自动 × 500000 |
| `--models` | 空（不限制） | 允许的模型，逗号分隔，如 `gpt-4,claude-3-5-sonnet` |
| `--allow-ips` | 空（不限制） | 允许的 IP，逗号分隔 |
| `--json` | 不加 | 加上后输出原始 JSON 响应，方便调试 |

### 过期时间格式（`--expiry`）

- `never` 或 `-1`：永不过期
- `30d`、`7d`、`1d`：从现在起 N 天后过期
- `12h`、`24h`：从现在起 N 小时后过期
- Unix 时间戳（整数）：精确时间点
- ISO 日期字符串：`2025-12-31` 或 `2025-12-31T23:59:59`

### 额度说明（`--quota`）

- 输入单位为人民币（¥），例如 `--quota 500` 表示分配 ¥500
- 脚本内部自动换算：实际 quota = 输入值 × 500,000
- 不传 `--quota` 则默认为**无限额度**（`unlimited_quota: true`）

---

## 典型用法示例

```bash
# 最简单：无限额度、永不过期
python scripts/create_token.py \
  --url https://api.example.com \
  --user-token YOUR_ADMIN_TOKEN \
  --user-id 123 \
  --name "默认令牌" \
  --group default

# 限额 ¥500、30 天有效期
python scripts/create_token.py \
  --url https://api.example.com \
  --user-token YOUR_ADMIN_TOKEN \
  --user-id 123 \
  --name "Limited Token" \
  --expiry 30d \
  --quota 500 \
  --group vip

# 只允许 GPT-4 和 Claude，限制 IP
python scripts/create_token.py \
  --url https://api.example.com \
  --user-token YOUR_ADMIN_TOKEN \
  --user-id 123 \
  --name "Restricted Token" \
  --models gpt-4,claude-3-5-sonnet-20241022 \
  --allow-ips 192.168.1.100,10.0.0.1 \
  --group enterprise

# 输出原始 JSON 便于调试
python scripts/create_token.py ... --json
```

---

## 与用户交互的流程

1. **收集必填信息**：如果用户没有提供 `--url`、`--user-token`、`--user-id`、`--name`、`--group`，先询问这些信息，再执行。
2. **确认可选配置**：询问是否需要设置过期时间、额度限制、模型限制等。
3. **构造并执行命令**：将收集到的参数拼成完整命令并运行。
4. **解读结果**：
   - 成功时显示 Token 名称及关键配置摘要
   - 失败时将错误信息翻译成中文并给出可能的原因

---

## 错误排查

| 现象 | 可能原因 |
|------|---------|
| `HTTP 401` | `--user-token` 无效或已过期 |
| `HTTP 403` | 该用户无创建 Token 权限 |
| `HTTP 404` | `--url` 地址错误，或 `/api/token/` 路径不存在 |
| `success: false` + 业务错误 | 检查 `message` 字段，常见：额度超限、名称重复 |
| 连接超时 | 网络问题或服务器地址不可达 |

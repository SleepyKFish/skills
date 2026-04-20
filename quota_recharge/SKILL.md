---
name: quota-recharge
description: >
  NewAPI 令牌额度查询与充值。当用户需要查看某个令牌的当前额度、给令牌充值、
  或提到"充值"、"recharge"、"加额度"、"查看额度"、"令牌余额"时，
  必须使用本技能。即使用户只是说"给 XXX 加点额度"或"看看还剩多少钱"，
  只要上下文涉及 NewAPI 平台的令牌额度，都应触发本技能。
---

# NewAPI 令牌额度查询与充值技能

本技能调用内置脚本 `scripts/recharge_token.py`（纯 Python 标准库，无需安装依赖），
先通过 GET `/api/token/` 查询令牌当前额度，再通过 PUT `/api/token/` 充值。

## 脚本位置

```
<此 SKILL.md 所在目录>/scripts/recharge_token.py
```

用 Python 直接运行：`python <路径>/scripts/recharge_token.py [参数...]`

---

## 必填参数

| 参数 | 说明 |
|------|------|
| `--url` | API 基础地址，例如 `https://api.example.com` |
| `--user-token` | 管理员或用户的认证 Token（Bearer 鉴权） |
| `--user-id` | 用户 ID（数字字符串） |

还需提供以下之一来定位令牌：

| 参数 | 说明 |
|------|------|
| `--token-id` | 令牌 ID（数字） |
| `--token-name` | 令牌名称（支持模糊匹配） |

## 可选参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--amount` | 不充值 | 充值金额（单位：¥），内部自动 × 500000。不传则仅查询当前额度 |
| `--set` | 不启用 | 将额度设为指定值，而非在当前额度上累加 |
| `--json` | 不启用 | 输出原始 JSON 响应 |

---

## 工作流程

1. **获取令牌列表**：遍历所有分页，获取全部令牌
2. **查找目标令牌**：通过 ID 精确匹配或名称模糊匹配
3. **显示当前额度**：展示令牌的当前额度、已用额度等信息
4. **计算新额度**：当前额度 + 充值金额（或直接设为指定值）
5. **执行充值**：通过 PUT 接口更新令牌额度
6. **确认结果**：显示充值后的最终额度

---

## 额度说明

- 输入单位为人民币（¥），例如 `--amount 500` 表示充值 ¥500
- 脚本内部自动换算：实际 quota = 输入值 × 500,000
- 默认模式为**累加**：新额度 = 当前额度 + 充值金额
- 使用 `--set` 可改为**设置**模式：新额度 = 指定金额

---

## 典型用法示例

```bash
# 仅查询令牌 ID=108 的当前额度
python scripts/recharge_token.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-id 108

# 按名称查询额度
python scripts/recharge_token.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-name "安全蓝军"

# 给令牌 ID=108 充值 ¥500（累加到当前额度）
python scripts/recharge_token.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-id 108 \
  --amount 500

# 将令牌额度直接设为 ¥1000
python scripts/recharge_token.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-id 108 \
  --amount 1000 --set

# 输出原始 JSON
python scripts/recharge_token.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-id 108 \
  --amount 500 --json
```

---

## 与用户交互的流程

1. **收集必填信息**：如果用户未提供 `--url`、`--user-token`、`--user-id`，先询问再执行。
2. **确认目标令牌**：询问通过 ID 还是名称查找，如果用户不确定 ID，先帮查列表。
3. **确认充值金额**：询问充值多少、是累加还是设为固定值。
4. **执行并报告**：运行脚本，汇总充值前后额度变化。

---

## 错误排查

| 现象 | 可能原因 |
|------|---------|
| `HTTP 401` | `--user-token` 无效或已过期 |
| `HTTP 403` | 该用户无修改权限 |
| `HTTP 404` | `--url` 地址错误 |
| `token not found` | `--token-id` 或 `--token-name` 不匹配任何令牌 |
| 充值后额度不变 | 检查 PUT 请求是否成功、`remain_quota` 计算是否正确 |
| 连接超时 | 网络问题或服务器地址不可达 |

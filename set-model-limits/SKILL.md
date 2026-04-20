---
name: set-model-limits
description: >
  设置 NewAPI 令牌的模型限制。当用户需要限制某个令牌只能访问指定的模型、
  追加或移除模型权限、查看当前模型限制，或提到"模型限制"、"限制模型"、
  "只允许某些模型"、"model limits"、"设置可用模型"、"禁止某个模型"时，
  必须使用本技能。即使用户说"给 XXX 令牌只开放 GPT-4"或"把 Claude 加到允许列表"，
  只要上下文涉及 NewAPI 令牌的模型访问权限，都应触发本技能。
---

# NewAPI 令牌模型限制设置技能

本技能调用内置脚本 `scripts/set_model_limits.py`（纯 Python 标准库，无需安装依赖），
先通过 GET `/api/token/` 查询令牌当前状态，再通过 PUT `/api/token/` 更新模型限制。

## 脚本位置

```
<此 SKILL.md 所在目录>/scripts/set_model_limits.py
```

用 Python 直接运行：`python <路径>/scripts/set_model_limits.py [参数...]`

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

## 操作参数（三选一）

| 参数 | 说明 |
|------|------|
| `--models <列表>` | 设置允许的模型，逗号分隔。**替换**现有列表并启用限制 |
| `--models <列表> --append` | **追加**模型到现有限制列表（不清空现有项） |
| `--clear` | 清除所有模型限制，允许访问全部模型 |

不传任何操作参数则**仅查询**当前模型限制，不做修改。

## 可选参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--json` | 不启用 | 输出原始 JSON 响应，方便调试 |

---

## 工作流程

1. **获取令牌列表**：遍历所有分页，获取全部令牌
2. **查找目标令牌**：通过 ID 精确匹配或名称模糊匹配
3. **显示当前状态**：展示令牌当前的模型限制配置
4. **计算新配置**：根据操作模式（替换/追加/清除）生成新的模型列表
5. **执行更新**：通过 PUT 接口更新令牌配置（保留其他字段不变）
6. **确认结果**：显示更新后的模型限制状态

---

## 典型用法示例

```bash
# 仅查询令牌当前的模型限制
python scripts/set_model_limits.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-name "安全蓝军"

# 设置模型限制（替换整个列表）
python scripts/set_model_limits.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-name "安全蓝军" \
  --models "gpt-4o,gpt-4o-mini,claude-3-5-sonnet-20241022"

# 追加模型到现有限制列表
python scripts/set_model_limits.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-name "安全蓝军" \
  --models "gemini-2.0-flash,deepseek-r1" \
  --append

# 清除限制，允许所有模型
python scripts/set_model_limits.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-name "安全蓝军" \
  --clear

# 通过 token-id 操作，输出原始 JSON
python scripts/set_model_limits.py \
  --url https://api.example.com \
  --user-token YOUR_TOKEN \
  --user-id 1 \
  --token-id 108 \
  --models "gpt-4o,claude-sonnet-4-5" \
  --json
```

---

## 与用户交互的流程

1. **收集必填信息**：如果用户未提供 `--url`、`--user-token`、`--user-id`，先询问再执行。
2. **确认目标令牌**：询问通过 ID 还是名称查找，先帮查当前配置。
3. **确认操作模式**：
   - 要**设置**模型列表 → 询问具体哪些模型，是替换还是追加
   - 要**清除**限制 → 确认后执行 `--clear`
   - 仅**查询** → 不传操作参数直接运行
4. **执行并报告**：运行脚本，展示变更前后的模型限制对比。

---

## 模型名称参考

常用模型名称格式（以 NewAPI 平台配置为准）：

| 系列 | 示例 |
|------|------|
| OpenAI GPT | `gpt-4o`, `gpt-4o-mini`, `gpt-4-turbo`, `o1`, `o3-mini` |
| Claude | `claude-3-5-sonnet-20241022`, `claude-3-5-haiku-20241022`, `claude-opus-4-6` |
| Gemini | `gemini-2.0-flash`, `gemini-1.5-pro`, `gemini-2.5-pro` |
| DeepSeek | `deepseek-chat`, `deepseek-r1`, `deepseek-v3` |

> 模型名称须与 NewAPI 平台中配置的**渠道模型名称**完全一致，否则限制不生效。

---

## 错误排查

| 现象 | 可能原因 |
|------|---------|
| `HTTP 401` | `--user-token` 无效或已过期 |
| `HTTP 403` | 该用户无修改权限 |
| `HTTP 404` | `--url` 地址错误 |
| `token not found` | `--token-id` 或 `--token-name` 不匹配任何令牌 |
| 限制设置后仍可访问其他模型 | 检查模型名称是否与平台配置完全一致（区分大小写） |
| `--clear 与 --models 不能同时使用` | 二者互斥，选择其一 |
| 连接超时 | 网络问题或服务器地址不可达 |

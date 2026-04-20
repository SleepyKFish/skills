"""NewAPI Token Model Limits Setter - Set or clear model restrictions for a token."""

import argparse
import json
import sys
import urllib.request
import urllib.error


def list_all_tokens(base_url: str, user_token: str, user_id: str) -> list:
    """Fetch all tokens across all pages."""
    all_items = []
    page = 1
    size = 50
    while True:
        url = f"{base_url.rstrip('/')}/api/token/?p={page}&size={size}"
        req = urllib.request.Request(url, method="GET")
        req.add_header("Authorization", f"Bearer {user_token}")
        req.add_header("New-Api-User", user_id)

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
        except urllib.error.HTTPError as e:
            body = e.read()
            print(f"HTTP {e.code}: {body.decode()}", file=sys.stderr)
            sys.exit(1)

        if not result.get("success"):
            print(f"Failed: {result.get('message', 'Unknown error')}", file=sys.stderr)
            sys.exit(1)

        data = result.get("data", {})
        items = data.get("items") or []
        all_items.extend(items)

        total = data.get("total", 0)
        if len(all_items) >= total or not items:
            break
        page += 1

    return all_items


def find_token(tokens: list, token_id: int = None, token_name: str = None) -> dict:
    """Find a token by ID or name (with fuzzy fallback)."""
    for item in tokens:
        if token_id is not None and item.get("id") == token_id:
            return item
        if token_name is not None and item.get("name") == token_name:
            return item
    # Fuzzy match by name
    if token_name:
        for item in tokens:
            if token_name in item.get("name", ""):
                return item
    return {}


def update_token(base_url: str, user_token: str, user_id: str, payload: dict) -> dict:
    """PUT /api/token/ to update token."""
    url = base_url.rstrip("/") + "/api/token/"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="PUT")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {user_token}")
    req.add_header("New-Api-User", user_id)

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            return json.loads(body)
        except Exception:
            return {"success": False, "message": f"HTTP {e.code}: {body.decode()}"}

    try:
        return json.loads(body)
    except Exception:
        return {"success": False, "message": body.decode()}


def parse_models(models_str: str) -> list:
    """Parse comma-separated model list, strip whitespace."""
    return [m.strip() for m in models_str.split(",") if m.strip()]


def main():
    parser = argparse.ArgumentParser(
        prog="set_model_limits",
        description="Set or clear model restrictions for a NewAPI token",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # 查询令牌当前的模型限制（不修改）
  python set_model_limits.py --url https://api.example.com --user-token xxx --user-id 1 --token-name "安全蓝军"

  # 设置模型限制（启用限制并指定允许的模型）
  python set_model_limits.py --url https://api.example.com --user-token xxx --user-id 1 \\
    --token-name "安全蓝军" --models "gpt-4o,gpt-4o-mini,claude-3-5-sonnet-20241022"

  # 追加模型到现有限制列表
  python set_model_limits.py --url https://api.example.com --user-token xxx --user-id 1 \\
    --token-name "安全蓝军" --models "gemini-2.0-flash" --append

  # 移除限制（允许所有模型）
  python set_model_limits.py --url https://api.example.com --user-token xxx --user-id 1 \\
    --token-name "安全蓝军" --clear

  # 通过 token-id 操作
  python set_model_limits.py --url https://api.example.com --user-token xxx --user-id 1 \\
    --token-id 108 --models "gpt-4o,claude-3-5-sonnet-20241022"
""",
    )

    parser.add_argument("--url", required=True, help="API 基础地址")
    parser.add_argument("--user-token", required=True, help="用户认证 Token（Bearer 鉴权）")
    parser.add_argument("--user-id", required=True, help="用户 ID")
    parser.add_argument("--token-id", type=int, default=None, help="令牌 ID")
    parser.add_argument("--token-name", default=None, help="令牌名称（支持模糊匹配）")
    parser.add_argument(
        "--models", default=None,
        help="允许的模型列表，逗号分隔，例如：gpt-4o,claude-3-5-sonnet-20241022"
    )
    parser.add_argument(
        "--append", action="store_true",
        help="追加模式：将 --models 中的模型加入现有列表，而非替换"
    )
    parser.add_argument(
        "--clear", action="store_true",
        help="清除模型限制，允许访问所有模型（model_limits_enabled=false）"
    )
    parser.add_argument("--json", dest="output_json", action="store_true", help="输出原始 JSON 响应")

    args = parser.parse_args()

    if args.token_id is None and args.token_name is None:
        print("Error: 必须提供 --token-id 或 --token-name", file=sys.stderr)
        sys.exit(1)

    if args.clear and args.models:
        print("Error: --clear 与 --models 不能同时使用", file=sys.stderr)
        sys.exit(1)

    # Step 1: fetch all tokens
    print("正在获取令牌列表...")
    tokens = list_all_tokens(args.url, args.user_token, args.user_id)

    # Step 2: find the target token
    token = find_token(tokens, token_id=args.token_id, token_name=args.token_name)
    if not token:
        identifier = args.token_id if args.token_id is not None else args.token_name
        print(f"Error: 未找到令牌: {identifier}", file=sys.stderr)
        sys.exit(1)

    # Step 3: display current state
    current_limits_enabled = token.get("model_limits_enabled", False)
    current_limits_str = token.get("model_limits", "") or ""
    current_models = parse_models(current_limits_str) if current_limits_str else []

    print(f"\n令牌信息:")
    print(f"  ID:       {token['id']}")
    print(f"  名称:     {token['name']}")
    print(f"  分组:     {token.get('group', '')}")
    print(f"  状态:     {'启用' if token.get('status') == 1 else '禁用'}")
    print(f"\n当前模型限制:")
    print(f"  限制已启用: {'是' if current_limits_enabled else '否'}")
    if current_models:
        print(f"  允许的模型:")
        for m in current_models:
            print(f"    - {m}")
    else:
        print(f"  允许的模型: 无限制（所有模型）")

    # If no action specified, just query
    if not args.clear and not args.models:
        print("\n未指定操作，仅查询。使用 --models 设置限制，或 --clear 清除限制。")
        return

    # Step 4: compute new model limits
    if args.clear:
        new_limits_enabled = False
        new_limits_str = ""
        new_models = []
        print(f"\n操作: 清除模型限制（允许所有模型）")
    else:
        new_models_input = parse_models(args.models)
        if args.append:
            # Merge with existing, deduplicate while preserving order
            merged = list(current_models)
            for m in new_models_input:
                if m not in merged:
                    merged.append(m)
            new_models = merged
            print(f"\n操作: 追加模型到现有限制列表")
            print(f"  新增模型: {', '.join(new_models_input)}")
        else:
            new_models = new_models_input
            print(f"\n操作: 替换模型限制列表")

        new_limits_enabled = True
        new_limits_str = ",".join(new_models)
        print(f"  最终允许模型列表:")
        for m in new_models:
            print(f"    - {m}")

    # Step 5: build PUT payload (preserve all existing fields)
    payload = {
        "id": token["id"],
        "name": token["name"],
        "remain_quota": token.get("remain_quota", 0),
        "expired_time": token.get("expired_time", -1),
        "unlimited_quota": token.get("unlimited_quota", False),
        "model_limits_enabled": new_limits_enabled,
        "model_limits": new_limits_str,
        "cross_group_retry": token.get("cross_group_retry", False),
        "group": token.get("group", ""),
        "allow_ips": token.get("allow_ips", ""),
    }

    # Step 6: execute PUT
    print("\n正在更新令牌...")
    result = update_token(args.url, args.user_token, args.user_id, payload)

    if args.output_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if result.get("success"):
        new_data = result.get("data", {})
        print(f"\n更新成功!")
        print(f"  令牌:           {token['name']}")
        print(f"  模型限制已启用: {'是' if new_data.get('model_limits_enabled') else '否'}")
        final_limits = new_data.get("model_limits", "") or ""
        final_models = parse_models(final_limits) if final_limits else []
        if final_models:
            print(f"  允许的模型:")
            for m in final_models:
                print(f"    - {m}")
        else:
            print(f"  允许的模型:     无限制（所有模型）")
    else:
        msg = result.get("message") or "Unknown error"
        print(f"更新失败: {msg}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

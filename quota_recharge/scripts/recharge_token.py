"""NewAPI Token Recharger - Query token quota and recharge via PUT API."""

import argparse
import json
import math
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
    """Find a token by ID or name."""
    for item in tokens:
        if token_id is not None and item.get("id") == token_id:
            return item
        if token_name is not None and item.get("name") == token_name:
            return item
    return {}


def update_token(base_url: str, user_token: str, user_id: str, payload: dict) -> dict:
    """PUT /api/token to update token."""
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


def format_quota(quota: int, unlimited: bool) -> str:
    if unlimited:
        return "无限"
    yuan = quota / 500000
    return f"¥{yuan:.2f}"


def main():
    parser = argparse.ArgumentParser(
        prog="recharge_token",
        description="Query token quota and recharge",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Recharge token ID=108 with ¥500
  python recharge_token.py --url https://api.example.com --user-token xxx --user-id 1 --token-id 108 --amount 500

  # Recharge by token name
  python recharge_token.py --url https://api.example.com --user-token xxx --user-id 1 --token-name "安全蓝军" --amount 500

  # Query only (no recharge)
  python recharge_token.py --url https://api.example.com --user-token xxx --user-id 1 --token-id 108

  # Set quota to exact value instead of adding
  python recharge_token.py --url https://api.example.com --user-token xxx --user-id 1 --token-id 108 --amount 1000 --set
""",
    )

    parser.add_argument("--url", required=True, help="API base URL")
    parser.add_argument("--user-token", required=True, help="User authentication token")
    parser.add_argument("--user-id", required=True, help="User ID")
    parser.add_argument("--token-id", type=int, default=None, help="Token ID to recharge")
    parser.add_argument("--token-name", default=None, help="Token name to recharge (fuzzy match)")
    parser.add_argument("--amount", type=float, default=None,
                        help="Recharge amount in ¥ (internally multiplied by 500000). Omit to query only.")
    parser.add_argument("--set", dest="set_mode", action="store_true",
                        help="Set quota to exact amount instead of adding to current quota")
    parser.add_argument("--json", dest="output_json", action="store_true", help="Output raw JSON response")

    args = parser.parse_args()

    if args.token_id is None and args.token_name is None:
        print("Error: must provide --token-id or --token-name", file=sys.stderr)
        sys.exit(1)

    # Step 1: fetch all tokens
    print("正在获取令牌列表...")
    tokens = list_all_tokens(args.url, args.user_token, args.user_id)

    # Step 2: find the target token
    token = find_token(tokens, token_id=args.token_id, token_name=args.token_name)
    if not token:
        # Try fuzzy match by name
        if args.token_name:
            for item in tokens:
                if args.token_name in item.get("name", ""):
                    token = item
                    break
        if not token:
            identifier = args.token_id if args.token_id is not None else args.token_name
            print(f"Error: token not found: {identifier}", file=sys.stderr)
            sys.exit(1)

    # Step 3: display current quota
    current_quota = token.get("remain_quota", 0)
    used_quota = token.get("used_quota", 0)
    unlimited = token.get("unlimited_quota", False)

    print(f"\n令牌信息:")
    print(f"  ID:       {token['id']}")
    print(f"  名称:     {token['name']}")
    print(f"  分组:     {token.get('group', '')}")
    print(f"  当前额度: {format_quota(current_quota, unlimited)}")
    print(f"  已用额度: {format_quota(used_quota, False)}")
    print(f"  状态:     {'启用' if token.get('status') == 1 else '禁用'}")

    # If no amount specified, just query
    if args.amount is None:
        print("\n未指定充值金额，仅查询。使用 --amount <¥> 进行充值。")
        return

    # Step 4: calculate new quota
    recharge_raw = int(args.amount * 500000)
    if args.set_mode:
        new_quota = recharge_raw
    else:
        new_quota = current_quota + recharge_raw

    print(f"\n充值计划:")
    if args.set_mode:
        print(f"  设置额度为: ¥{args.amount:.2f}")
    else:
        print(f"  充值金额:   ¥{args.amount:.2f}")
        print(f"  当前额度:   {format_quota(current_quota, unlimited)}")
        print(f"  充值后额度: ¥{new_quota / 500000:.2f}")

    # Step 5: build PUT payload
    payload = {
        "id": token["id"],
        "name": token["name"],
        "remain_quota": new_quota,
        "expired_time": token.get("expired_time", -1),
        "unlimited_quota": False,
        "model_limits_enabled": token.get("model_limits_enabled", False),
        "model_limits": token.get("model_limits", ""),
        "cross_group_retry": token.get("cross_group_retry", False),
        "group": token.get("group", ""),
        "allow_ips": token.get("allow_ips", ""),
    }

    # Step 6: execute PUT
    print("\n正在充值...")
    result = update_token(args.url, args.user_token, args.user_id, payload)

    if args.output_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if result.get("success"):
        new_data = result.get("data", {})
        final_quota = new_data.get("remain_quota", new_quota)
        print(f"充值成功!")
        print(f"  令牌:     {token['name']}")
        print(f"  最终额度: ¥{final_quota / 500000:.2f}")
    else:
        msg = result.get("message") or "Unknown error"
        print(f"充值失败: {msg}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

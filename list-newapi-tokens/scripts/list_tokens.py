"""NewAPI Token Lister - List API tokens via NewAPI token management API."""

import argparse
import json
import sys
import urllib.request
import urllib.error


def list_tokens(
    base_url: str,
    user_token: str,
    user_id: str,
    page: int = 1,
    size: int = 10,
) -> dict:
    url = f"{base_url.rstrip('/')}/api/token/?p={page}&size={size}"
    req = urllib.request.Request(url, method="GET")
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
        prog="list_tokens",
        description="List NewAPI Tokens",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List first page (10 per page)
  python list_tokens.py --url https://api.example.com --user-token xxx --user-id 1

  # List page 2, 20 per page
  python list_tokens.py --url https://api.example.com --user-token xxx --user-id 1 --page 2 --size 20

  # Output JSON to default file (tokens.json)
  python list_tokens.py --url https://api.example.com --user-token xxx --user-id 1 --json

  # Output JSON to custom file
  python list_tokens.py --url https://api.example.com --user-token xxx --user-id 1 --json output.json
""",
    )

    parser.add_argument("--url", required=True, help="API base URL (required)")
    parser.add_argument("--user-token", required=True, help="User authentication token (required)")
    parser.add_argument("--user-id", required=True, help="User ID (required)")
    parser.add_argument("--page", type=int, default=1, help="Page number (default: 1)")
    parser.add_argument("--size", type=int, default=10, help="Page size (default: 10)")
    parser.add_argument("--json", dest="output_json", metavar="FILE", nargs="?", const="tokens.json",
                        help="Write raw JSON response to file (default: tokens.json)")

    args = parser.parse_args()

    result = list_tokens(
        base_url=args.url,
        user_token=args.user_token,
        user_id=args.user_id,
        page=args.page,
        size=args.size,
    )

    if args.output_json:
        with open(args.output_json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"JSON 已写入 {args.output_json}")
        return

    if not result.get("success", True) and "message" in result:
        print(f"Failed: {result['message']}", file=sys.stderr)
        sys.exit(1)

    data = result.get("data", {})
    items = data.get("items") or []
    total = data.get("total", 0)
    page = data.get("page", args.page)
    page_size = data.get("page_size", args.size)

    print(f"共 {total} 条，当前第 {page} 页（每页 {page_size} 条），本页 {len(items)} 条\n")
    print(f"{'ID':<6} {'名称':<30} {'分组':<20} {'额度':<14} {'状态':<6} {'模型限制'}")
    print("-" * 100)
    for item in items:
        status = "启用" if item.get("status") == 1 else "禁用"
        quota_str = format_quota(item.get("remain_quota", 0), item.get("unlimited_quota", False))
        models = item.get("model_limits") or "不限"
        name = item.get("name", "")[:28]
        group = item.get("group", "")[:18]
        print(f"{item['id']:<6} {name:<30} {group:<20} {quota_str:<14} {status:<6} {models}")


if __name__ == "__main__":
    main()

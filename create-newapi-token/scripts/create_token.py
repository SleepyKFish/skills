"""NewAPI Token Creator - Create API tokens via NewAPI token management API."""

import argparse
import json
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone


def parse_expiry(expiry: str) -> int:
    """Parse expiry string to Unix timestamp.

    Accepts:
      - "never" or "-1"  : never expire
      - "30d", "7d", "1d": days from now
      - "12h", "24h"     : hours from now
      - Unix timestamp   : directly
      - ISO date string  : YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS
    """
    if expiry in ("never", "-1"):
        return -1

    if expiry.endswith("d"):
        days = int(expiry[:-1])
        return int((datetime.now() + timedelta(days=days)).timestamp())

    if expiry.endswith("h"):
        hours = int(expiry[:-1])
        return int((datetime.now() + timedelta(hours=hours)).timestamp())

    try:
        return int(expiry)
    except ValueError:
        pass

    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return int(datetime.strptime(expiry, fmt).timestamp())
        except ValueError:
            continue

    raise ValueError(f"invalid expiry format: {expiry}")


def fetch_token_key(base_url: str, user_token: str, user_id: str, name: str) -> str:
    """Query token list and find the key of the token matching the given name."""
    url = base_url.rstrip("/") + "/api/token/?p=1&size=20"
    req = urllib.request.Request(url, method="GET")
    req.add_header("Authorization", f"Bearer {user_token}")
    req.add_header("New-Api-User", user_id)

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
    except Exception:
        return ""

    items = (data.get("data") or {}).get("items") or []
    for item in items:
        if item.get("name") == name:
            return item.get("key", "")
    return ""


def create_token(
    base_url: str,
    user_token: str,
    user_id: str,
    name: str,
    expired_time: int,
    remain_quota: int,
    unlimited_quota: bool,
    model_limits_enabled: bool,
    model_limits: str,
    allow_ips: str,
    group: str,
) -> dict:
    name = name[:30]

    url = base_url.rstrip("/") + "/api/token/"
    payload = {
        "name": name,
        "expired_time": expired_time,
        "remain_quota": remain_quota,
        "unlimited_quota": unlimited_quota,
        "model_limits_enabled": model_limits_enabled,
        "model_limits": model_limits,
        "allow_ips": allow_ips,
        "group": group,
    }

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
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


def main():
    parser = argparse.ArgumentParser(
        prog="create_token",
        description="Create NewAPI Token",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic token creation
  python main.py --url https://api.example.com --user-token xxx --user-id 123 --name "My Token"

  # Token with 30-day expiry and quota (--quota 为实际分配金额（¥），如 --quota 500 表示分配 ¥500)
  python main.py --url https://api.example.com --user-token xxx --user-id 123 \\
    --name "Limited Token" --expiry 30d --quota 500

  # Token with model restrictions
  python main.py --url https://api.example.com --user-token xxx --user-id 123 \\
    --name "GPT Only" --models gpt-3.5-turbo,gpt-4

  # Token with group
  python main.py --url https://api.example.com --user-token xxx --user-id 123 \\
    --name "VIP Token" --group vip
""",
    )

    parser.add_argument("--url", required=True, help="API base URL (required)")
    parser.add_argument("--user-token", required=True, help="User authentication token (required)")
    parser.add_argument("--user-id", required=True, help="User ID (required)")
    parser.add_argument("--name", required=True, help="Token name (max 30 chars) (required)")
    parser.add_argument("--expiry", default="never", help="Expiry: 'never', '30d', '7d', '24h', timestamp, or ISO date")
    parser.add_argument("--quota", type=int, default=None, help="分配金额（¥），实际 quota = 输入值 * 500000；不传则默认无限额度")
    parser.add_argument("--unlimited-quota", action="store_true", default=True, help="Enable unlimited quota (default: True)")
    parser.add_argument("--models", default="", help="Comma-separated list of allowed models")
    parser.add_argument("--allow-ips", default="", help="Comma-separated allowed IPs")
    parser.add_argument("--group", required=True, help="Token 分组（必填）")
    parser.add_argument("--json", dest="output_json", action="store_true", help="Output raw JSON response")

    args = parser.parse_args()

    try:
        expired_time = parse_expiry(args.expiry)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    actual_quota = args.quota * 500000 if args.quota is not None else 0
    unlimited_quota = args.quota is None
    model_limits_enabled = bool(args.models)

    result = create_token(
        base_url=args.url,
        user_token=args.user_token,
        user_id=args.user_id,
        name=args.name,
        expired_time=expired_time,
        remain_quota=actual_quota,
        unlimited_quota=unlimited_quota,
        model_limits_enabled=model_limits_enabled,
        model_limits=args.models,
        allow_ips=args.allow_ips,
        group=args.group,
    )

    if args.output_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if result.get("success"):
        print(f"Token '{args.name}' created successfully!")
        key = fetch_token_key(args.url, args.user_token, args.user_id, args.name[:30])
        if key:
            print(f"sk-{key}")
    else:
        msg = result.get("message") or "Unknown error"
        print(f"Failed to create token: {msg}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

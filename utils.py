import json
from os import environ
from urllib.parse import unquote, urlparse
from urllib.request import urlopen, Request
from parsers import get_parser

DEFAULT_IPSET_NAME = environ.get("DEFAULT_IPSET_NAME", "allowedBots")
DEFAULT_MINIMUM_ITEMS = environ.get("DEFAULT_MINIMUM_ITEMS", 1)

# S3 URL を (bucket, key) に分離する。
def chop_s3url(url: str) -> tuple[str, str]:
    """s3://bucket/key 形式の URL を (bucket, key) に分離する。"""
    parsed = urlparse(url)
    if parsed.scheme != "s3" or not parsed.netloc:
        raise ValueError(f"Invalid S3 URL: {url}")

    key = unquote(parsed.path.lstrip("/"))
    if not key:
        raise ValueError(f"S3 URL has no key: {url}")

    return parsed.netloc, key

def find_key(type: str) -> str:
    types = {
        "ipv4": {"topLevelKey": "prefixes", "subLevelKey": "ipv4Prefix"},
        "hybrid": {"topLevelKey": "prefixes", "subLevelKey": ["ipv4Prefix", "ipv6Prefix"]},
        "ipv6": {"topLevelKey": "prefixes", "subLevelKey": "ipv6Prefix"},
    }
    return types[type]["topLevelKey"], types[type]["subLevelKey"]


# JSON ファイルを読み込む
def load_json(path: str) -> dict:
    with open(path, "r") as f:
        return json.load(f)

def fetch_json(url: str | list[dict]) -> dict | list[dict]:
    if isinstance(url, list):
        return [fetch_json(u["url"]) for u in url]
    elif isinstance(url, str):
        request = Request(url, headers={
            "Accept": "application/json",
            "User-Agent": "curl/8.0.1"}, method="GET")
        with urlopen(request) as response:
            return json.load(response)


# プレフィックスを収集する
def collect_prefixes(urls: dict) -> dict:
    results = {}
    list_type = None
    for name, url in urls.items():
        list_type = url['type']
        minium_prefix_length = url.get('minium_prefix_length', 1)
        print(f"Fetching {name} from {url['url']}")
        topLevelKey, subLevelKey = find_key(list_type)
        items = fetch_json(url['url'])[topLevelKey]
        if len(items) < minium_prefix_length:
            print(f" 最低プレフィックス数 {minium_prefix_length} に満たないため{name}をスキップします")
            continue
        if list_type == "hybrid":
            ipv4_items = [item[subLevelKey[0]] for item in items if item.get('ipv4Prefix') is not None]
            ipv6_items = [item[subLevelKey[1]] for item in items if item.get('ipv6Prefix') is not None]
            items = {
                "ipv4": ipv4_items,
                "ipv6": ipv6_items
            }
        else:
            items = [item.get(subLevelKey) for item in items if item.get(subLevelKey) is not None]
        results[name] = items
    return results


# JSON ファイルを保存する
def save_json(data: dict | list[dict], path: str):
    try:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error saving JSON to {path}: {e}")
        raise e


# URL 定義を平坦化する。
# 値は {"url": "..."} または [{"url": "...", "parser": "..."}, ...] のどちらでもよい。
def flatten_urls(urls: dict) -> list[dict]:
    flattened = []
    for name, entry in urls.items():
        items = entry if isinstance(entry, list) else [entry]
        for item in items:
            flattened.append({"name": name, **item})
    return flattened
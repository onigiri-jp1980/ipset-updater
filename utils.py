import json
from os import environ
from urllib.parse import unquote, urlparse
from urllib.request import urlopen, Request
from boto3 import Session
from logging import getLogger, basicConfig, INFO, ERROR

basicConfig(
    level=INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# ロガーを取得する
logger = getLogger(__name__)

# 環境変数を取得する
AWS_REGION = environ.get("AWS_REGION", "ap-northeast-1")
AWS_PROFILE = environ.get("AWS_PROFILE", "default")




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
    if path.startswith("s3://"):
        logger.info(f"Loading JSON from S3: {path}")
        bucket, key = chop_s3url(path)
        client = get_aws_client("s3")
        response = client.get_object(Bucket=bucket, Key=key)
        return json.loads(response["Body"].read().decode("utf-8"))
    else:
        logger.info(f"Loading JSON from local file: {path}")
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
        source_url = url.get('url')
        if not source_url:
            print(f" 取得元URLが設定されていないため{name}をスキップします")
            continue
        list_type = url.get('type', 'ipv4')
        minium_prefix_length = url.get('minium_prefix_length', 1)
        topLevelKey, subLevelKey = find_key(list_type)
        items = fetch_json(source_url)[topLevelKey]
        if len(items) < minium_prefix_length:
            print(f" 最低プレフィックス数 {minium_prefix_length} に満たないため{name}をスキップします")
            continue
        if list_type == 'hybrid':
            items_ipv4 = [item.get(subLevelKey[0]) 
                for item in items if item.get(subLevelKey[0]) is not None]
            items_ipv6 = [item.get(subLevelKey[1])
                for item in items if item.get(subLevelKey[1]) is not None]
            items = items_ipv4 + items_ipv6
        else:
            items = [item.get(subLevelKey) for item in items if item.get(subLevelKey) is not None]
        logger.info(f"{name}: {len(items)} 個のプレフィックスを取得しました")
        results[name] = items
    return results


# AWSクライアントを取得する
def get_aws_client(
    service: str, region: 
    str=AWS_REGION, 
    profile: str = AWS_PROFILE):
    session = Session(profile_name=profile, region_name=region)
    return session.client(service)

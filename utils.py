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
    for name, url in urls.items():
        print(f"Fetching {name} from {url}")
        results[name] = fetch_json(url)["prefixies"]
    return results

# JSON ファイルを保存する
def save_json(data: dict | list[dict], path: str):
    try:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error saving JSON to {path}: {e}")
        raise e

# URL リストを正規化する
def normalize_url_list(urls: list[dict]|dict|str,
    url: str|dict=None,
    ipset_name: str = False) -> list[dict]:
    print(f"normalize_url_list(): got urls as {type(urls)}")
    normalized_urls = []
    # リストで渡したとき
    if url is None:
        for name,item in urls.items():
            print(f"Normalizing: {name}->{item}")
            if isinstance(item, dict): 
                print(f"Extracting as dict {name} -> ({item})")
                normalized_urls.append({
                    "name": item.get("name") if not ipset_name else ipset_name,
                    "url": item.get("url"),
                    "parser": item.get("parser","default"),
                    "minimumItems": item.get("minimumItems", DEFAULT_MINIMUM_ITEMS),
                })
            # {"name":"url"}の形式
            elif isinstance(item, str):
                print(f"Extracting as str {name} -> ({item})")
                normalized_urls.append({
                    "name": name if not ipset_name else ipset_name,
                    "url": item,
                    "parser": "default",
                    "minimumItems": DEFAULT_MINIMUM_ITEMS,
                })
            # ("ipset_name": "url")の形式
            elif isinstance(item, tuple):
                print(f"Extracting as tuple ({item})")
                extracted = {}
                extracted["name"] = item[0]
                extracted["url"] = item[1]
                if len(item) > 2:
                    extracted["parser"] = item[2]
                if len(item) > 3:
                    extracted["minimumItems"] = item[3] if item[3] else DEFAULT_MINIMUM_ITEMS
                normalized_urls.extend(extracted)
            #{"ipset_name":["url1", "url2", "url3"]}の形式
            elif isinstance(item, list):
                print(f"Extracting as list ({item})")
                sub_urls = []
                for item_ in item:
                    print(f"Normalizing sub item: {item_} as {type(item_)}")
                    sub_urls.extend(normalize_url_list(item_, ipset_name=name))
                normalized_urls.extend(sub_urls)

            else:
                raise ValueError(f"Invalid item: {item}")
    # 単品アイテムで渡したとき
    else:
        if isinstance(urls, dict):
            pass
        elif isinstance(urls, str):
            return{"name": ipset_name if not ipset_name else DEFAULT_IPSET_NAME,
                "url": urls,
                "parser": "default",
                "minimumItems": DEFAULT_MINIMUM_ITEMS,
            }
        else:
            raise ValueError(f"Invalid item: {urls}")
    return normalized_urls

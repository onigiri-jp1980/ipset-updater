from urllib.parse import unquote, urlparse


def chop_s3url(url: str) -> tuple[str, str]:
    """s3://bucket/key 形式の URL を (bucket, key) に分離する。"""
    parsed = urlparse(url)
    if parsed.scheme != "s3" or not parsed.netloc:
        raise ValueError(f"Invalid S3 URL: {url}")

    key = unquote(parsed.path.lstrip("/"))
    if not key:
        raise ValueError(f"S3 URL has no key: {url}")

    return parsed.netloc, key

#! /usr/bin/env python3
from os import environ
from utils import collect_prefixes, chop_s3url, load_json, logger
from ip_set import IPSet, IPSetManager

LOCAL_MODE = environ.get("LOCAL_MODE", "false")
CONFIG_FILE = (environ.get("CONFIG_FILE", "s3://some-bucket/key/to/config.json")
 if LOCAL_MODE == "false" else "urls.json")


def lambda_handler(event, context):
    logger.info(f"Lambda handler started")
    urls = load_json(CONFIG_FILE)
    prefixes = collect_prefixes(urls)
    ip_set_manager = IPSetManager()
    for name, prefix in prefixes.items():
        print(name, prefix)
        target = ip_set_manager.get(name=name,as_dict=False)
        diff = target.diff(prefix)
        logger.info(f"Target IPSet: {target}-> add:{diff['add']}, delete:{diff['delete']}")



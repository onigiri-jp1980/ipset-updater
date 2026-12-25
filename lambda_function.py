#! /usr/bin/env python3
from os import environ
import json
from utils import collect_prefixes, chop_s3url, load_json, logger
from ip_set import IPSet, IPSetManager


# 環境変数
LOCAL_MODE = environ.get("LOCAL_MODE", "false")
CONFIG_FILE = (environ.get("CONFIG_FILE", "s3://some-bucket/key/to/config.json")
 if LOCAL_MODE == "false" else "urls.json")
DRY_RUN = environ.get("DRY_RUN", False)


# Lambdaハンドラー
def lambda_handler(event, context):
    logger.info(f"Lambda handler started")
    urls = load_json(CONFIG_FILE)
    prefixes = collect_prefixes(urls)
    ip_set_manager = IPSetManager()
    for name, prefix in prefixes.items():
        target = ip_set_manager.get(name=name,as_dict=False)
        if target is None:
            logger.error(f"IPセットが見つかりません: {name}")
            continue
        diff = target.diff(prefix)
        add = diff['add']
        delete = diff['delete']
        if len(add) + len(delete) > 0:
            logger.info(f"IPセットを更新します: {target.name}-> 追加:{len(add)}, 削除:{len(delete)}")
            if DRY_RUN:
                logger.info(f"DRY_RUNモードです。実際の更新は行われません。")
                continue
            update = target.update(prefix, dry_run=DRY_RUN)
            update = ('成功' 
                if update['ResponseMetadata']['HTTPStatusCode'] == 200 
                else '失敗')
            logger.info(f"IPセットが更新されました: {target.name}-> {update}")
        else:
            logger.info(f"変更なし: {target.name}")
            continue

    logger.info(f"Lambda handler finished")
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Lambda handler finished'
        })
    }

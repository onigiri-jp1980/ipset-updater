# IP set updater

- 仕事で作ってるAWS WAFのIPセットの自動更新をもうちょっと効率化できないかな、って思って作り始めました。
  - SEOの都合でGoogle/Bingは通すけど、Baiduは許さない、みたいな大人の事情があるんすわ。

## urls.jsonの書き方
```json
{
    "IPセット名": { 
        "url": "取得元URL",
        "type": "IPセットタイプ(ipv4/ipv6)",
        "minium_prefix_length": 24 // 収録プレフィックスがこれ以下なら更新をスキップ
    }, ...
}

```
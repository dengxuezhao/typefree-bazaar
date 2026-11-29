# TypeFree 外观集市静态镜像与真实下载统计反代部署说明

客户端默认读取 `https://typefree.xuezhao.space/bazaar/index.json`，并通过同域下的 `/api/v1/bazaar/stats` 与 `/api/v1/bazaar/download` 读写匿名真实下载统计（累计下载 + 最近 7 天滚动下载）。

## 1. 启动统计微服务

将同目录的 `bazaar_stats_server.py` 放到服务器（仅依赖 Python 3 标准库 + 内置 `sqlite3`）：

```bash
BAZAAR_STATS_DB=/var/lib/typefree-bazaar/stats.sqlite3 \
BAZAAR_STATS_PORT=18921 \
python3 bazaar_stats_server.py
```

## 2. Nginx 反代与静态集市配置示例

将本集市 Git 仓库克隆至 `/var/www/typefree-bazaar`（可通过定时 `git pull` 或 Webhook 同步最新 `bazaar/index.json`）：

```nginx
server {
    listen 443 ssl http2;
    server_name typefree.xuezhao.space;

    # 静态集市索引与皮肤/配列原始文件
    location /bazaar/ {
        alias /var/www/typefree-bazaar/bazaar/;
        add_header Cache-Control "public, max-age=120";
        default_type application/json;
    }

    location /themes/ {
        alias /var/www/typefree-bazaar/themes/;
        default_type application/json;
    }

    location /layouts/ {
        alias /var/www/typefree-bazaar/layouts/;
        default_type application/json;
    }

    # 真实下载计数与近 7 日热门统计接口
    location /api/v1/bazaar/ {
        proxy_pass http://127.0.0.1:18921/api/v1/bazaar/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

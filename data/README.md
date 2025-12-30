# 指数数据爬取和管理模块使用说明

## 模块结构

```
data/
├── __init__.py          # 包初始化文件
├── database.py          # 数据库操作模块
├── crawler.py           # 数据爬取模块
├── main.py             # 主入口模块（命令行接口）
└── requirements.txt    # 依赖包列表
```

## 功能说明

### 1. 数据库模块 (database.py)
- `IndexDataDB`: SQLite数据库管理类
- 支持数据的增删查改操作
- 包含完整的指数数据表结构

### 2. 爬虫模块 (crawler.py)
- `IndexDataCrawler`: 指数数据爬取类
- 从akshare获取指数数据
- 支持全量和增量数据更新

### 3. 配置文件 (data_config.yaml)
- 定义需要爬取的指数列表
- 设置默认时间范围和数据库路径

## 使用方法

### 1. 命令行使用

```bash
# 全量爬取数据
python -m data.main --action crawl

# 指定日期范围爬取数据
python -m data.main --action crawl --start-date 2024-01-01 --end-date 2024-12-31

# 增量更新数据
python -m data.main --action crawl --incremental

# 查询数据
python -m data.main --action query --symbol 000300 --start-date 2024-01-01 --end-date 2024-12-31

# 列出所有指数
python -m data.main --action list
```

### 2. 程序中使用

```python
from data.crawler import IndexDataCrawler
from data.database import IndexDataDB

# 创建爬虫实例
crawler = IndexDataCrawler()

# 爬取指定指数的数据
data = crawler.fetch_single_index_data('000300', '2024-01-01', '2024-12-31')

# 存储到数据库
crawler.db.insert_data(data)

# 从数据库查询数据
db = IndexDataDB()
result = db.query_data(symbol='000300', start_date='2024-01-01', end_date='2024-12-31')
```

## 数据库表结构

指数数据表 (index_data) 包含以下字段：
- symbol: 指数代码 (主键)
- date: 日期 (主键)
- open: 开盘价
- close: 收盘价
- high: 最高价
- low: 最低价
- volume: 成交量
- amount: 成交额
- amplitude: 振幅
- percent_change: 涨跌幅
- change_amount: 涨跌额
- turnover_rate: 换手率

注意：数据库使用 INSERT OR REPLACE 语句插入数据，确保不同指数的数据不会相互覆盖。

## 配置文件说明

data_config.yaml 包含以下配置项：

```yaml
indices:                    # 需要爬取的指数列表
  - symbol: "000016"       # 指数代码
    name: "上证50"         # 指数名称
  - symbol: "000300"
    name: "沪深300"
  # ... 其他指数

date_range:                 # 默认时间范围
  start: "2020-01-01"
  end: "2025-12-29"

database:                   # 数据库配置
  path: "investment_data.db"
```
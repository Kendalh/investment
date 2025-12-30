import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.crawler import IndexDataCrawler
from data.database import IndexDataDB
import argparse
import sys
from datetime import datetime


def main():
    """
    主函数 - 提供命令行接口
    """
    parser = argparse.ArgumentParser(description='指数数据爬取和管理工具')
    parser.add_argument('--config', type=str, default='../data_config.yaml', help='配置文件路径')
    parser.add_argument('--start-date', type=str, help='开始日期 (格式: YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, help='结束日期 (格式: YYYY-MM-DD)')
    parser.add_argument('--incremental', action='store_true', help='增量更新模式')
    parser.add_argument('--symbol', type=str, help='指定指数代码进行更新')
    parser.add_argument('--action', type=str, choices=['crawl', 'query', 'list'], 
                        default='crawl', help='执行操作: crawl(爬取数据), query(查询数据), list(列出所有指数)')
    
    args = parser.parse_args()
    
    try:
        if args.action == 'crawl':
            # 爬取数据
            crawler = IndexDataCrawler(config_path=args.config)
            crawler.crawl_and_store(
                start_date=args.start_date, 
                end_date=args.end_date, 
                incremental=args.incremental
            )
            print("数据爬取完成！")
        
        elif args.action == 'query':
            # 查询数据
            db = IndexDataDB()
            result = db.query_data(symbol=args.symbol, start_date=args.start_date, end_date=args.end_date)
            print(f"查询结果 ({len(result)} 条记录):")
            print(result.head(10))  # 只显示前10条记录
        
        elif args.action == 'list':
            # 列出所有指数
            db = IndexDataDB()
            symbols = db.get_symbols()
            print("数据库中的指数代码:")
            for symbol in symbols:
                start_date, end_date = db.get_date_range(symbol)
                print(f"  {symbol}: {start_date} 到 {end_date}")
    
    except Exception as e:
        print(f"执行过程中出现错误: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
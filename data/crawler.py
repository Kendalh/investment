import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
import yaml
from typing import List, Dict, Optional
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.database import IndexDataDB


class IndexDataCrawler:
    def __init__(self, config_path: str = "../data_config.yaml"):
        """
        初始化指数数据爬虫
        :param config_path: 配置文件路径
        """
        import os
        # 如果配置文件路径不存在，尝试使用默认路径
        if not os.path.exists(config_path):
            config_path = "../data_config.yaml"  # 从workspace根目录
            if not os.path.exists(config_path):
                config_path = "data_config.yaml"  # 在当前目录
        
        self.config_path = config_path
        self.config = self.load_config()
        self.db = IndexDataDB(self.config['database']['path'])
        
        # 设置日志
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
    
    def load_config(self) -> Dict:
        """
        加载配置文件
        :return: 配置字典
        """
        with open(self.config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        return config
    
    def fetch_single_index_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        获取单个指数的数据
        :param symbol: 指数代码
        :param start_date: 开始日期 (格式: YYYY-MM-DD)
        :param end_date: 结束日期 (格式: YYYY-MM-DD)
        :return: 包含指数数据的DataFrame
        """
        try:
            # 将日期格式转换为YYYYMMDD
            start_date_formatted = start_date.replace('-', '')
            end_date_formatted = end_date.replace('-', '')
            
            # 使用akshare获取数据
            df = ak.index_zh_a_hist(symbol=symbol, period="daily", start_date=start_date_formatted, end_date=end_date_formatted)
            
            # 添加symbol列
            df['symbol'] = symbol
            
            self.logger.info(f"成功获取 {symbol} 从 {start_date} 到 {end_date} 的 {len(df)} 条数据")
            return df
        except Exception as e:
            self.logger.error(f"获取 {symbol} 数据时出错: {str(e)}")
            raise e
    
    def fetch_all_indices_data(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, pd.DataFrame]:
        """
        获取所有配置中指数的数据
        :param start_date: 开始日期 (格式: YYYY-MM-DD)，如果为None则使用配置文件中的默认值
        :param end_date: 结束日期 (格式: YYYY-MM-DD)，如果为None则使用配置文件中的默认值
        :return: 指数字典，键为指数代码，值为对应的DataFrame
        """
        if start_date is None:
            start_date = self.config['date_range']['start']
        if end_date is None:
            end_date = self.config['date_range']['end']
        
        results = {}
        
        for index_info in self.config['indices']:
            symbol = index_info['symbol']
            name = index_info['name']
            
            self.logger.info(f"开始获取 {name}({symbol}) 的数据...")
            
            try:
                df = self.fetch_single_index_data(symbol, start_date, end_date)
                results[symbol] = df
            except Exception as e:
                self.logger.error(f"获取 {name}({symbol}) 数据失败: {str(e)}")
                continue
        
        return results
    
    def fetch_incremental_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        增量获取数据（用于获取缺失的数据）
        :param symbol: 指数代码
        :param start_date: 开始日期
        :param end_date: 结束日期
        :return: DataFrame
        """
        # 检查数据库中已有的数据日期范围
        existing_start, existing_end = self.db.get_date_range(symbol)
        
        if existing_end:
            # 从数据库中最新日期的下一天开始获取
            start_date = self.get_next_trading_day(existing_end)
        
        if start_date > end_date:
            self.logger.info(f"指数 {symbol} 已是最新数据，无需增量更新")
            return pd.DataFrame()
        
        self.logger.info(f"增量获取 {symbol} 从 {start_date} 到 {end_date} 的数据")
        return self.fetch_single_index_data(symbol, start_date, end_date)
    
    def get_next_trading_day(self, date_str: str) -> str:
        """
        获取下一个交易日（简单实现，实际使用时可能需要更精确的交易日历）
        :param date_str: 当前日期字符串 (YYYY-MM-DD)
        :return: 下一个交易日字符串
        """
        current_date = datetime.strptime(date_str, '%Y-%m-%d')
        next_day = current_date + timedelta(days=1)
        
        # 简单跳过周末（实际应用中应使用交易日历）
        while next_day.weekday() >= 5:  # 5是周六，6是周日
            next_day += timedelta(days=1)
        
        return next_day.strftime('%Y-%m-%d')
    
    def save_data_to_db(self, data_dict: Dict[str, pd.DataFrame]):
        """
        将数据保存到数据库
        :param data_dict: 指数数据字典
        """
        for symbol, df in data_dict.items():
            if not df.empty:
                try:
                    # 将数据插入数据库
                    self.db.insert_data(df)
                    self.logger.info(f"成功将 {symbol} 的 {len(df)} 条数据保存到数据库")
                except Exception as e:
                    self.logger.error(f"保存 {symbol} 数据到数据库失败: {str(e)}")
    
    def crawl_and_store(self, start_date: Optional[str] = None, end_date: Optional[str] = None, incremental: bool = False):
        """
        爬取数据并存储到数据库
        :param start_date: 开始日期
        :param end_date: 结束日期
        :param incremental: 是否增量更新
        """
        if incremental:
            # 增量更新模式
            for index_info in self.config['indices']:
                symbol = index_info['symbol']
                name = index_info['name']
                
                self.logger.info(f"开始增量更新 {name}({symbol}) 的数据...")
                
                # 获取需要更新的日期范围
                latest_date = self.db.query_latest_date(symbol)
                if latest_date:
                    # 从最新日期的下一天开始
                    update_start_date = self.get_next_trading_day(latest_date)
                    update_end_date = end_date or self.config['date_range']['end']
                    
                    if update_start_date <= update_end_date:
                        df = self.fetch_single_index_data(symbol, update_start_date, update_end_date)
                        if not df.empty:
                            self.db.insert_data(df)
                            self.logger.info(f"增量更新 {symbol} 完成，新增 {len(df)} 条数据")
                    else:
                        self.logger.info(f"指数 {symbol} 已是最新数据，无需更新")
                else:
                    # 如果数据库中没有该指数的数据，全量获取
                    full_start_date = start_date or self.config['date_range']['start']
                    full_end_date = end_date or self.config['date_range']['end']
                    df = self.fetch_single_index_data(symbol, full_start_date, full_end_date)
                    if not df.empty:
                        self.db.insert_data(df)
                        self.logger.info(f"首次获取并存储 {symbol} 数据，共 {len(df)} 条")
        else:
            # 全量更新模式
            data_dict = self.fetch_all_indices_data(start_date, end_date)
            self.save_data_to_db(data_dict)


# 使用示例
if __name__ == "__main__":
    crawler = IndexDataCrawler()
    
    # 全量获取数据
    # crawler.crawl_and_store()
    
    # 增量获取数据
    # crawler.crawl_and_store(incremental=True)
    
    # 指定日期范围获取数据
    # crawler.crawl_and_store(start_date="2024-01-01", end_date="2024-12-31")
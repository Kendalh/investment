"""
交易日管理类
维护一个交易日数组，并提供方法来判断指定日期是否为交易日
"""
from datetime import datetime, date
from typing import List, Union
import pandas as pd


class TradingDays:
    """
    交易日管理类
    维护一个交易日数组，并提供方法来判断指定日期是否为交易日
    """
    
    def __init__(self, trading_dates: List[Union[date, datetime, str]] = None):
        """
        初始化交易日管理器
        
        参数:
        - trading_dates: 交易日列表，可以是date/datetime对象或字符串格式的日期
        """
        self._trading_dates_set = set()
        self._trading_dates_list = []
        
        if trading_dates is not None and len(trading_dates) > 0:
            self.add_trading_dates(trading_dates)
    
    def add_trading_dates(self, trading_dates: List[Union[date, datetime, str]]):
        """
        添加交易日
        
        参数:
        - trading_dates: 交易日列表
        """
        # 处理pandas DatetimeIndex
        if hasattr(trading_dates, '__iter__') and not isinstance(trading_dates, (list, tuple, set)):
            # 如果是pandas索引或其他类似序列的对象
            trading_dates = list(trading_dates)
        
        for dt in trading_dates:
            if isinstance(dt, str):
                dt = pd.to_datetime(dt).date()
            elif isinstance(dt, datetime):
                dt = dt.date()
            elif isinstance(dt, date):
                pass  # 已经是date类型
            elif hasattr(dt, 'date') and callable(getattr(dt, 'date')):
                # 处理pandas Timestamp等有date()方法的对象
                dt = dt.date()
            else:
                raise ValueError(f"不支持的日期类型: {type(dt)}")
            
            self._trading_dates_set.add(dt)
            if dt not in self._trading_dates_list:
                self._trading_dates_list.append(dt)
        
        # 排序交易日列表
        self._trading_dates_list.sort()
    
    def is_trading_day(self, check_date: Union[date, datetime, str]) -> bool:
        """
        判断指定日期是否为交易日
        
        参数:
        - check_date: 要检查的日期
        
        返回:
        - bool: 如果是交易日返回True，否则返回False
        """
        if isinstance(check_date, str):
            check_date = pd.to_datetime(check_date).date()
        elif isinstance(check_date, datetime):
            check_date = check_date.date()
        elif isinstance(check_date, date):
            pass  # 已经是date类型
        else:
            raise ValueError(f"不支持的日期类型: {type(check_date)}")
        
        return check_date in self._trading_dates_set
    
    def get_next_trading_day(self, from_date: Union[date, datetime, str]) -> date:
        """
        获取指定日期之后的下一个交易日
        
        参数:
        - from_date: 起始日期
        
        返回:
        - date: 下一个交易日，如果没有找到则返回None
        """
        if isinstance(from_date, str):
            from_date = pd.to_datetime(from_date).date()
        elif isinstance(from_date, datetime):
            from_date = from_date.date()
        
        # 查找下一个交易日
        for trading_date in self._trading_dates_list:
            if trading_date > from_date:
                return trading_date
        
        return None
    
    def get_prev_trading_day(self, from_date: Union[date, datetime, str]) -> date:
        """
        获取指定日期之前的上一个交易日
        
        参数:
        - from_date: 起始日期
        
        返回:
        - date: 上一个交易日，如果没有找到则返回None
        """
        if isinstance(from_date, str):
            from_date = pd.to_datetime(from_date).date()
        elif isinstance(from_date, datetime):
            from_date = from_date.date()
        
        # 从后往前查找上一个交易日
        for trading_date in reversed(self._trading_dates_list):
            if trading_date < from_date:
                return trading_date
        
        return None
    
    def get_trading_days_in_month(self, year: int, month: int) -> List[date]:
        """
        获取指定年月的所有交易日
        
        参数:
        - year: 年份
        - month: 月份
        
        返回:
        - List[date]: 指定月份的交易日列表
        """
        result = []
        for trading_date in self._trading_dates_list:
            if trading_date.year == year and trading_date.month == month:
                result.append(trading_date)
        return result
    
    def get_trading_days_in_week(self, year: int, week: int) -> List[date]:
        """
        获取指定年周的所有交易日
        
        参数:
        - year: 年份
        - week: 周数
        
        返回:
        - List[date]: 指定周的交易日列表
        """
        result = []
        for trading_date in self._trading_dates_list:
            # 使用isocalendar获取ISO周数
            iso_year, iso_week, _ = trading_date.isocalendar()
            if iso_year == year and iso_week == week:
                result.append(trading_date)
        return result
    
    def get_trading_days_in_range(self, start_date: Union[date, datetime, str], 
                                  end_date: Union[date, datetime, str]) -> List[date]:
        """
        获取指定日期范围内的交易日
        
        参数:
        - start_date: 开始日期
        - end_date: 结束日期
        
        返回:
        - List[date]: 日期范围内的交易日列表
        """
        if isinstance(start_date, str):
            start_date = pd.to_datetime(start_date).date()
        elif isinstance(start_date, datetime):
            start_date = start_date.date()
            
        if isinstance(end_date, str):
            end_date = pd.to_datetime(end_date).date()
        elif isinstance(end_date, datetime):
            end_date = end_date.date()
        
        result = []
        for trading_date in self._trading_dates_list:
            if start_date <= trading_date <= end_date:
                result.append(trading_date)
        return result
    
    def get_nth_trading_day_in_month(self, year: int, month: int, n: int) -> date:
        """
        获取指定年月的第n个交易日
        
        参数:
        - year: 年份
        - month: 月份
        - n: 第几个交易日（从1开始）
        
        返回:
        - date: 第n个交易日，如果不存在则返回None
        """
        trading_days_in_month = self.get_trading_days_in_month(year, month)
        if 1 <= n <= len(trading_days_in_month):
            return trading_days_in_month[n - 1]
        return None
    
    def get_nth_trading_day_in_week(self, year: int, week: int, n: int) -> date:
        """
        获取指定年周的第n个交易日
        
        参数:
        - year: 年份
        - week: 周数
        - n: 第几个交易日（从1开始）
        
        返回:
        - date: 第n个交易日，如果不存在则返回None
        """
        trading_days_in_week = self.get_trading_days_in_week(year, week)
        if 1 <= n <= len(trading_days_in_week):
            return trading_days_in_week[n - 1]
        return None


# 使用示例
if __name__ == "__main__":
    # 创建交易日管理器示例
    sample_dates = [
        "2023-01-02", "2023-01-03", "2023-01-04", "2023-01-05", "2023-01-06",  # 周一到周五
        "2023-01-09", "2023-01-10", "2023-01-11", "2023-01-12", "2023-01-13",  # 下一周
    ]
    
    trading_days = TradingDays(sample_dates)
    
    print("交易日列表:", trading_days._trading_dates_list)
    print("2023-01-02 是交易日?", trading_days.is_trading_day("2023-01-02"))
    print("2023-01-01 是交易日?", trading_days.is_trading_day("2023-01-01"))
    print("2023-01-07 是交易日?", trading_days.is_trading_day("2023-01-07"))
    print("2023-01-08 是交易日?", trading_days.is_trading_day("2023-01-08"))
    print("下一个交易日 (2023-01-02):", trading_days.get_next_trading_day("2023-01-02"))
    print("下一个交易日 (2023-01-06):", trading_days.get_next_trading_day("2023-01-06"))
    print("上一个交易日 (2023-01-06):", trading_days.get_prev_trading_day("2023-01-06"))
    print("2023年1月的第3个交易日:", trading_days.get_nth_trading_day_in_month(2023, 1, 3))
    print("2023年1月的交易日:", trading_days.get_trading_days_in_month(2023, 1))
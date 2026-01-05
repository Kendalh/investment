"""
指数定投跟随性测试
随机从2015-2025年间取出3-5年的时间段NUM_RANDOM_PERIODS次，测试沪深300按月定投和中证500按周定投的指数跟随情况
使用reporting.py中的方法打印结果
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from backtest.backtest_engine import MultiAssetBacktestEngine
from backtest.data_adapter import DataAdapter
from strategy.monthly_investment_strategy import MonthlyInvestmentStrategy
from strategy.weekly_investment_strategy import WeeklyInvestmentStrategy
from backtest.reporting import Reporting

# 全局变量：随机时间段测试次数
NUM_RANDOM_PERIODS = 2


def run_index_following_test():
    """
    运行指数定投跟随性测试
    从2015-2025年间随机选择NUM_RANDOM_PERIODS次3-5年的时间段，测试：
    1. 每月第一个交易日定投沪深300
    2. 每周第一个交易日定投中证500
    分别打印每次的定投策略和对应指数的performance表现
    """
    print(f"开始指数定投跟随性测试 ({NUM_RANDOM_PERIODS}次随机时间段)...")
    print("=" * 80)
    
    # 1. 初始化数据适配器
    adapter = DataAdapter()
    
    # 2. 获取沪深300和中证500数据
    symbols = ['000300', '000905']  # 沪深300和中证500
    all_data_start = "2015-01-01"
    all_data_end = "2025-12-31"
    
    print(f"获取数据: {symbols}")
    print(f"完整时间范围: {all_data_start} 到 {all_data_end}")
    
    full_price_data = adapter.get_price_data_for_backtest(symbols, all_data_start, all_data_end)
    
    if not full_price_data:
        print("⚠️  没有获取到数据，使用模拟数据进行演示...")
        return
    
    print(f"获取到 {len(full_price_data)} 个指数的完整数据")
    for symbol, df in full_price_data.items():
        print(f"  {symbol}: {len(df)} 条记录, 从 {df.index[0].date()} 到 {df.index[-1].date()}")
    
    # 3. 运行NUM_RANDOM_PERIODS次随机时间段测试
    print(f"\n开始{NUM_RANDOM_PERIODS}次随机时间段测试...")
    np.random.seed(42)  # 设置随机种子以确保可重现性
    
    all_results = []
    
    # 存储每次测试的差异数据
    monthly_csi300_diffs = []  # 每月定投沪深300 vs 沪深300指数的差异
    weekly_csi500_diffs = []  # 每周定投中证500 vs 中证500指数的差异
    
    for i in range(NUM_RANDOM_PERIODS):
        print(f"\n--- 第 {i+1} 次测试 ---")
        
        # 随机选择开始年份（2015-2021，确保有足够年份）
        start_year = np.random.randint(2015, 2022)
        # 随机选择持续年数（3-5年）
        duration_years = np.random.randint(3, 6)
        end_year = start_year + duration_years
        
        # 确保不超过2025年
        if end_year > 2025:
            end_year = 2025
            duration_years = end_year - start_year
        
        start_date = f"{start_year}-01-01"
        end_date = f"{end_year}-12-31"
        
        print(f"时间段: {start_date} 到 {end_date} ({duration_years}年)")
        
        # 筛选该时间段的数据
        price_data = {}
        for symbol, df in full_price_data.items():
            df_filtered = df[(df.index >= pd.Timestamp(start_date)) & (df.index <= pd.Timestamp(end_date))].copy()
            if len(df_filtered) > 0:
                price_data[symbol] = df_filtered
            else:
                print(f"⚠️  {symbol} 在时间段 {start_date} 到 {end_date} 内没有数据")
                # 使用最近的数据填充
                df_before = df[df.index < pd.Timestamp(start_date)]
                if len(df_before) > 0:
                    last_date = df_before.index[-1]
                    df_filtered = df[df.index >= last_date].copy()
                    if len(df_filtered) > 0:
                        price_data[symbol] = df_filtered
                else:
                    print(f"❌ 无法为 {symbol} 找到数据")
        
        if len(price_data) == 0:
            print(f"❌ 该时间段没有可用数据，跳过此次测试")
            continue
        
        # 计算该时间段内指数本身的表现
        print("计算指数本身的表现...")
        index_performance = MultiAssetBacktestEngine.calculate_asset_performance(price_data, start_date, end_date)
        
        # 显示指数表现（使用简单的打印方式，因为结构不匹配Reporting类）
        for symbol, perf in index_performance.items():
            print(f"\n基础资产 {symbol} 表现:")
            print(f"  总收益率: {perf['total_return_pct']:.2f}%")
            print(f"  年化收益率: {perf['annual_return_pct']:.2f}%")
            print(f"  波动率: {perf['volatility_pct']:.2f}%")
            print(f"  夏普比率: {perf['sharpe_ratio']:.2f}")
            print(f"  最大回撤: {perf['max_drawdown_pct']:.2f}%")
        
        # 设置回测参数
        initial_cash = 100000  # 初始资金10万
        
        # 每月定投沪深300策略
        print(f"\n运行每月定投沪深300策略...")
        monthly_strategy = MonthlyInvestmentStrategy(
            investment_plan=[('000300', 5000)],  # 每月定投5000元沪深300
            day_of_month=1  # 每月第1个交易日
        )
        
        monthly_engine = MultiAssetBacktestEngine(initial_cash=initial_cash)
        monthly_result = monthly_engine.run_backtest(
            strategy=monthly_strategy,
            price_data=price_data,
            start_date=start_date,
            end_date=end_date
        )
        
        # 显示每月定投策略表现（使用Reporting类）
        print(f"\n每月定投沪深300策略表现:")
        Reporting.generate_strategy_report(monthly_result)
        
        # 每周定投中证500策略
        print(f"\n运行每周定投中证500策略...")
        weekly_strategy = WeeklyInvestmentStrategy(
            investment_plan=[('000905', 1200)],  # 每周定投1200元中证500 (约每月5000元)
            day_of_week=1  # 每周第一个交易日
        )
        
        weekly_engine = MultiAssetBacktestEngine(initial_cash=initial_cash)
        weekly_result = weekly_engine.run_backtest(
            strategy=weekly_strategy,
            price_data=price_data,
            start_date=start_date,
            end_date=end_date
        )
        
        # 显示每周定投策略表现（使用Reporting类）
        print(f"\n每周定投中证500策略表现:")
        Reporting.generate_strategy_report(weekly_result)
        
        # 生成对比报告
        print(f"\n时间段 {start_date} 到 {end_date} 的对比报告:")
        strategy_performances = {
            monthly_result['strategy_name']: monthly_result['performance'],
            weekly_result['strategy_name']: weekly_result['performance']
        }
        
        # 生成比较报告
        comparison_df = Reporting.generate_comparison_report(
            performances=strategy_performances,
            asset_performances=index_performance
        )
        
        # 计算并记录差异数据
        monthly_perf = monthly_result['performance']
        weekly_perf = weekly_result['performance']
        
        # 每月定投沪深300 vs 沪深300指数的差异
        if '000300' in index_performance:
            csi300_index = index_performance['000300']
            monthly_csi300_diff = {
                'total_return_diff': monthly_perf['total_return_pct'] - csi300_index['total_return_pct'],
                'annual_return_diff': monthly_perf['annual_return_pct'] - csi300_index['annual_return_pct'],
                'sharpe_ratio_diff': monthly_perf['sharpe_ratio'] - csi300_index['sharpe_ratio'],
                'max_drawdown_diff': monthly_perf['max_drawdown_pct'] - csi300_index['max_drawdown_pct']
            }
            monthly_csi300_diffs.append(monthly_csi300_diff)
        
        # 每周定投中证500 vs 中证500指数的差异
        if '000905' in index_performance:
            csi500_index = index_performance['000905']
            weekly_csi500_diff = {
                'total_return_diff': weekly_perf['total_return_pct'] - csi500_index['total_return_pct'],
                'annual_return_diff': weekly_perf['annual_return_pct'] - csi500_index['annual_return_pct'],
                'sharpe_ratio_diff': weekly_perf['sharpe_ratio'] - csi500_index['sharpe_ratio'],
                'max_drawdown_diff': weekly_perf['max_drawdown_pct'] - csi500_index['max_drawdown_pct']
            }
            weekly_csi500_diffs.append(weekly_csi500_diff)
        
        # 存储结果
        all_results.append({
            'period': f'{start_date} to {end_date}',
            'index_performance': index_performance,
            'monthly_result': monthly_result,
            'weekly_result': weekly_result
        })
    
    # 计算平均差异
    print(f"\n\n{'='*80}")
    print("平均差异分析:")
    print(f"{'='*80}")
    
    if monthly_csi300_diffs:
        avg_monthly_csi300 = {
            'total_return_diff': np.mean([d['total_return_diff'] for d in monthly_csi300_diffs]),
            'annual_return_diff': np.mean([d['annual_return_diff'] for d in monthly_csi300_diffs]),
            'sharpe_ratio_diff': np.mean([d['sharpe_ratio_diff'] for d in monthly_csi300_diffs]),
            'max_drawdown_diff': np.mean([d['max_drawdown_diff'] for d in monthly_csi300_diffs])
        }
        
        print(f"\n每月定投沪深300 vs 沪深300指数平均差异 (基于{len(monthly_csi300_diffs)}次测试):")
        print(f"  总收益率差异: {avg_monthly_csi300['total_return_diff']:.2f}%")
        print(f"  年化收益率差异: {avg_monthly_csi300['annual_return_diff']:.2f}%")
        print(f"  夏普比率差异: {avg_monthly_csi300['sharpe_ratio_diff']:.2f}")
        print(f"  最大回撤差异: {avg_monthly_csi300['max_drawdown_diff']:.2f}%")
    
    if weekly_csi500_diffs:
        avg_weekly_csi500 = {
            'total_return_diff': np.mean([d['total_return_diff'] for d in weekly_csi500_diffs]),
            'annual_return_diff': np.mean([d['annual_return_diff'] for d in weekly_csi500_diffs]),
            'sharpe_ratio_diff': np.mean([d['sharpe_ratio_diff'] for d in weekly_csi500_diffs]),
            'max_drawdown_diff': np.mean([d['max_drawdown_diff'] for d in weekly_csi500_diffs])
        }
        
        print(f"\n每周定投中证500 vs 中证500指数平均差异 (基于{len(weekly_csi500_diffs)}次测试):")
        print(f"  总收益率差异: {avg_weekly_csi500['total_return_diff']:.2f}%")
        print(f"  年化收益率差异: {avg_weekly_csi500['annual_return_diff']:.2f}%")
        print(f"  夏普比率差异: {avg_weekly_csi500['sharpe_ratio_diff']:.2f}")
        print(f"  最大回撤差异: {avg_weekly_csi500['max_drawdown_diff']:.2f}%")
    
    print(f"\n\n完成{NUM_RANDOM_PERIODS}次随机时间段测试！共成功运行 {len(all_results)} 次")
    
    return all_results


if __name__ == "__main__":
    results = run_index_following_test()
"""
投资策略对比测试：定投 vs 定投+再平衡
从2015-2025年间随机取5年时间运行三个策略N次，比较每次运行时这三个策略跟指数的表现差异：
1. 总现金30万，每月5000定投中证500
2. 总现金30万，每月5000定投沪深300
3. 总现金30万，每月第一个交易日分别定投2500到中证500和沪深300；并且每6个月的第5个交易日做50/50资产再平衡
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
from strategy.combined_strategy import CombinedInvestmentStrategy
from backtest.reporting import Reporting

# 全局变量：随机时间段测试次数
NUM_RANDOM_PERIODS = 2

def run_investment_comparison_test():
    """
    运行投资策略对比测试
    从2015-2025年间随机选择NUM_RANDOM_PERIODS次5年的时间段，测试3种投资策略：
    1. 每月第一个交易日定投5000元中证500
    2. 每月第一个交易日定投5000元沪深300
    3. 每月第一个交易日分别定投2500元到中证500和沪深300，每6个月的第5个交易日做50/50资产再平衡
    分别打印每次的策略和对应指数的performance表现
    """
    print(f"开始投资策略对比测试 ({NUM_RANDOM_PERIODS}次随机时间段)...")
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
    
    # 存储每次测试的验证结果（用于计算平均相关性）
    monthly_csi500_correlations = []  # 每月定投中证500的相关性
    monthly_csi300_correlations = []  # 每月定投沪深300的相关性
    combined_correlations = []        # 组合策略的相关性
    
    for i in range(NUM_RANDOM_PERIODS):
        print(f"\n{'='*80}")
        print(f"第 {i+1} 次测试")
        print(f"{'='*80}")
        
        # 随机选择开始年份（2015-2020，确保有足够年份）
        start_year = np.random.randint(2015, 2021)
        # 固定持续5年
        duration_years = 5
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
                continue
        
        if len(price_data) == 0:
            print(f"❌ 该时间段没有可用数据，跳过此次测试")
            continue
        
        # 计算该时间段内指数本身的表现
        print("\n计算指数本身的表现...")
        index_performance = MultiAssetBacktestEngine.calculate_asset_performance(price_data, start_date, end_date)
        
        # 显示指数表现
        for symbol, perf in index_performance.items():
            print(f"\n基础资产 {symbol} 表现:")
            print(f"  总收益率: {perf['total_return_pct']:.2f}%")
            print(f"  年化收益率: {perf['annual_return_pct']:.2f}%")
            print(f"  波动率: {perf['volatility_pct']:.2f}%")
            print(f"  夏普比率: {perf['sharpe_ratio']:.2f}")
            print(f"  最大回撤: {perf['max_drawdown_pct']:.2f}%")
        
        # 设置回测参数
        # 初始资金30万元
        initial_cash = 300000
        
        # 定义3种投资策略
        strategies = [
            {
                'name': '每月定投中证500',
                'target_symbol': '000905',
                'strategy': MonthlyInvestmentStrategy(
                    investment_plan=[('000905', 5000)],  # 每月定投5000元中证500
                    day_of_month=1  # 每月第1个交易日
                )
            },
            {
                'name': '每月定投沪深300',
                'target_symbol': '000300',
                'strategy': MonthlyInvestmentStrategy(
                    investment_plan=[('000300', 5000)],  # 每月定投5000元沪深300
                    day_of_month=1  # 每月第1个交易日
                )
            },
            {
                'name': '组合策略(定投+再平衡)',
                'target_symbol': None,  # 组合策略没有单一目标指数
                'strategy': CombinedInvestmentStrategy(
                    monthly_investment_plan=[('000905', 2500), ('000300', 2500)],  # 每月分别定投2500元
                    rebalance_weights={'000905': 0.5, '000300': 0.5},  # 50/50权重
                    rebalance_cycle_months=6,  # 每6个月再平衡
                    investment_day=1,  # 每月第1个交易日定投
                    rebalance_day=5  # 每周期第5个交易日再平衡
                )
            }
        ]
        
        # 运行所有策略
        strategy_results = {}
        for strategy_info in strategies:
            strategy_name = strategy_info['name']
            target_symbol = strategy_info['target_symbol']
            strategy = strategy_info['strategy']
            
            print(f"\n运行{strategy_name}策略...")
            engine = MultiAssetBacktestEngine(initial_cash=initial_cash)
            result = engine.run_backtest(
                strategy=strategy,
                price_data=price_data,
                start_date=start_date,
                end_date=end_date
            )
            
            # 显示策略表现
            print(f"\n{strategy_name}策略表现:")
            Reporting.generate_strategy_report(result)
            
            # 对于单一指数策略，验证指数跟随性
            verification = None
            if target_symbol:
                verification = MultiAssetBacktestEngine.verify_index_following(
                    backtest_result=result,
                    price_data=price_data,
                    target_symbol=target_symbol
                )
            
            strategy_results[strategy_name] = {
                'result': result,
                'verification': verification,
                'target_symbol': target_symbol
            }
        
        # 生成对比报告
        print(f"\n时间段 {start_date} 到 {end_date} 的对比报告:")
        strategy_performances = {
            name: data['result']['performance'] 
            for name, data in strategy_results.items()
        }
        
        # 生成比较报告
        comparison_df = Reporting.generate_comparison_report(
            performances=strategy_performances,
            asset_performances=index_performance
        )
        
        # 记录相关性数据
        for strategy_name, data in strategy_results.items():
            verification = data['verification']
            if verification:
                correlation = verification.get('correlation', 0)
                
                if strategy_name == '每月定投中证500':
                    monthly_csi500_correlations.append(correlation)
                elif strategy_name == '每月定投沪深300':
                    monthly_csi300_correlations.append(correlation)
        
        # 对于组合策略，计算与两个指数的相关性
        combined_result = strategy_results['组合策略(定投+再平衡)']['result']
        combined_verification_500 = MultiAssetBacktestEngine.verify_index_following(
            backtest_result=combined_result,
            price_data=price_data,
            target_symbol='000905'
        )
        combined_verification_300 = MultiAssetBacktestEngine.verify_index_following(
            backtest_result=combined_result,
            price_data=price_data,
            target_symbol='000300'
        )
        avg_correlation = (combined_verification_500.get('correlation', 0) + 
                          combined_verification_300.get('correlation', 0)) / 2
        combined_correlations.append(avg_correlation)
        
        print(f"\n组合策略 vs 指数跟随性验证:")
        print(f"  vs 中证500 相关系数: {combined_verification_500.get('correlation', 0):.4f}")
        print(f"  vs 沪深300 相关系数: {combined_verification_300.get('correlation', 0):.4f}")
        print(f"  平均相关系数: {avg_correlation:.4f}")
        
        # 存储结果
        all_results.append({
            'period': f'{start_date} to {end_date}',
            'index_performance': index_performance,
            'strategy_results': strategy_results
        })
    
    # 计算平均相关性
    print(f"\n\n{'='*80}")
    print("平均相关性分析:")
    print(f"{'='*80}")
    
    if monthly_csi500_correlations:
        avg_correlation = np.mean(monthly_csi500_correlations)
        std_correlation = np.std(monthly_csi500_correlations)
        print(f"\n每月定投中证500 vs 中证500指数平均相关性 (基于{len(monthly_csi500_correlations)}次测试):")
        print(f"  平均相关性: {avg_correlation:.4f}")
        print(f"  标准差: {std_correlation:.4f}")
        print(f"  最小值: {min(monthly_csi500_correlations):.4f}")
        print(f"  最大值: {max(monthly_csi500_correlations):.4f}")
    
    if monthly_csi300_correlations:
        avg_correlation = np.mean(monthly_csi300_correlations)
        std_correlation = np.std(monthly_csi300_correlations)
        print(f"\n每月定投沪深300 vs 沪深300指数平均相关性 (基于{len(monthly_csi300_correlations)}次测试):")
        print(f"  平均相关性: {avg_correlation:.4f}")
        print(f"  标准差: {std_correlation:.4f}")
        print(f"  最小值: {min(monthly_csi300_correlations):.4f}")
        print(f"  最大值: {max(monthly_csi300_correlations):.4f}")
    
    if combined_correlations:
        avg_correlation = np.mean(combined_correlations)
        std_correlation = np.std(combined_correlations)
        print(f"\n组合策略(定投+再平衡) vs 指数平均相关性 (基于{len(combined_correlations)}次测试):")
        print(f"  平均相关性: {avg_correlation:.4f}")
        print(f"  标准差: {std_correlation:.4f}")
        print(f"  最小值: {min(combined_correlations):.4f}")
        print(f"  最大值: {max(combined_correlations):.4f}")
    
    # 汇总对比
    print(f"\n\n{'='*80}")
    print("3种策略平均相关性汇总:")
    print(f"{'='*80}")
    print(f"{'策略':<30} {'平均相关性':<15} {'标准差':<15} {'测试次数':<10}")
    print(f"{'-'*80}")
    
    if monthly_csi500_correlations:
        print(f"{'每月定投中证500':<30} {np.mean(monthly_csi500_correlations):<15.4f} {np.std(monthly_csi500_correlations):<15.4f} {len(monthly_csi500_correlations):<10}")
    
    if monthly_csi300_correlations:
        print(f"{'每月定投沪深300':<30} {np.mean(monthly_csi300_correlations):<15.4f} {np.std(monthly_csi300_correlations):<15.4f} {len(monthly_csi300_correlations):<10}")
    
    if combined_correlations:
        print(f"{'组合策略(定投+再平衡)':<30} {np.mean(combined_correlations):<15.4f} {np.std(combined_correlations):<15.4f} {len(combined_correlations):<10}")
    
    print(f"{'='*80}")
    
    # 计算平均收益率对比
    print(f"\n\n{'='*80}")
    print("平均收益率对比:")
    print(f"{'='*80}")
    
    monthly_csi500_returns = []
    monthly_csi300_returns = []
    combined_returns = []
    
    for result in all_results:
        monthly_csi500_returns.append(result['strategy_results']['每月定投中证500']['result']['performance']['total_return_pct'])
        monthly_csi300_returns.append(result['strategy_results']['每月定投沪深300']['result']['performance']['total_return_pct'])
        combined_returns.append(result['strategy_results']['组合策略(定投+再平衡)']['result']['performance']['total_return_pct'])
    
    print(f"\n{'策略':<30} {'平均总收益率':<20} {'标准差':<15} {'测试次数':<10}")
    print(f"{'-'*80}")
    
    if monthly_csi500_returns:
        print(f"{'每月定投中证500':<30} {np.mean(monthly_csi500_returns):<20.2f}% {np.std(monthly_csi500_returns):<15.2f}% {len(monthly_csi500_returns):<10}")
    
    if monthly_csi300_returns:
        print(f"{'每月定投沪深300':<30} {np.mean(monthly_csi300_returns):<20.2f}% {np.std(monthly_csi300_returns):<15.2f}% {len(monthly_csi300_returns):<10}")
    
    if combined_returns:
        print(f"{'组合策略(定投+再平衡)':<30} {np.mean(combined_returns):<20.2f}% {np.std(combined_returns):<15.2f}% {len(combined_returns):<10}")
    
    print(f"{'='*80}")
    
    print(f"\n\n完成{NUM_RANDOM_PERIODS}次随机时间段测试！共成功运行 {len(all_results)} 次")
    
    return all_results


if __name__ == "__main__":
    results = run_investment_comparison_test()

import akshare as ak
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# 设置中文字体以正确显示中文
import matplotlib.font_manager as fm

# 尝试使用系统中可用的中文字体
try:
    # 在macOS上通常有这些字体
    plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans', 'Songti SC']
except:
    pass
    
plt.rcParams['axes.unicode_minus'] = False    # 用来正常显示负号

def get_index_data():
    """
    获取近一年沪深300指数和中证500指数的每日收盘价数据
    """
    # 计算一年前的日期
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    
    print(f"获取从 {start_date} 到 {end_date} 的指数数据...")
    
    # 获取沪深300指数数据 (代码: 000300)
    hs300_df = ak.index_zh_a_hist(symbol="000300", period="daily", start_date=start_date, end_date=end_date)
    hs300_df['指数名称'] = '沪深300'
    
    # 获取中证500指数数据 (代码: 000905)
    zz500_df = ak.index_zh_a_hist(symbol="000905", period="daily", start_date=start_date, end_date=end_date)
    zz500_df['指数名称'] = '中证500'
    
    # 数据清洗：将日期列转换为日期格式
    hs300_df['日期'] = pd.to_datetime(hs300_df['日期'])
    zz500_df['日期'] = pd.to_datetime(zz500_df['日期'])
    
    # 只保留日期和收盘价列
    hs300_clean = hs300_df[['日期', '收盘', '指数名称']].rename(columns={'收盘': '收盘价'})
    zz500_clean = zz500_df[['日期', '收盘', '指数名称']].rename(columns={'收盘': '收盘价'})
    
    # 合并两个指数的数据
    combined_data = pd.concat([hs300_clean, zz500_clean], ignore_index=True)
    
    return hs300_clean, zz500_clean, combined_data

def plot_index_data(hs300_data, zz500_data):
    """
    绘制沪深300和中证500指数的收盘价线图
    """
    plt.figure(figsize=(14, 8))
    
    # 绘制沪深300指数线图
    plt.plot(hs300_data['日期'], hs300_data['收盘价'], label='沪深300', linewidth=1.5)
    
    # 绘制中证500指数线图
    plt.plot(zz500_data['日期'], zz500_data['收盘价'], label='中证500', linewidth=1.5)
    
    plt.title('沪深300指数与中证500指数近一年走势对比', fontsize=16)
    plt.xlabel('日期', fontsize=12)
    plt.ylabel('收盘价', fontsize=12)
    plt.legend(fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.6)
    
    # 旋转x轴标签以提高可读性
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # 显示图表
    plt.show()

def main():
    """
    主函数
    """
    try:
        print("开始获取指数数据...")
        hs300_data, zz500_data, combined_data = get_index_data()
        
        print(f"成功获取沪深300指数数据，共 {len(hs300_data)} 条记录")
        print(f"成功获取中证500指数数据，共 {len(zz500_data)} 条记录")
        
        # 显示数据前几行
        print("\n沪深300指数数据前5行:")
        print(hs300_data.head())
        
        print("\n中证500指数数据前5行:")
        print(zz500_data.head())
        
        # 绘制线图
        print("\n正在绘制线图...")
        plot_index_data(hs300_data, zz500_data)
        
        # 保存数据到CSV文件
        combined_data.to_csv('poc/index_data.csv', index=False, encoding='utf-8-sig')
        print("数据已保存至 poc/index_data.csv")
        
    except Exception as e:
        print(f"程序执行过程中出现错误: {str(e)}")

if __name__ == "__main__":
    main()
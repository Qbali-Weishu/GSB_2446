import matplotlib.pyplot as plt
import numpy as np
from mrr_calculator import MRRCalculator

def create_waterfall_chart(calculator: MRRCalculator, save_path: str = 'mrr_waterfall_chart.png'):
    """创建MRR瀑布图"""
    waterfall_data = calculator.get_waterfall_data()
    metrics = calculator.metrics
    
    # 提取数据
    labels = [item['label'] for item in waterfall_data]
    values = [item['value'] for item in waterfall_data]
    changes = [item['change'] for item in waterfall_data]
    percentages = [item['percentage'] for item in waterfall_data]
    cumulative = [item['cumulative'] for item in waterfall_data]
    
    # 设置图表风格
    plt.style.use('default')
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # 定义颜色
    colors = {
        '月初MRR': '#4A90E2',
        '新购增加': '#2ECC71',
        '流失减少': '#E74C3C',
        '升级增加': '#3498DB',
        '降级减少': '#F39C12',
        '月末MRR': '#9B59B6'
    }
    
    # 计算柱子的底部位置
    bottoms = []
    current_bottom = 0
    
    for i, label in enumerate(labels):
        if label == '月初MRR':
            bottoms.append(0)
            current_bottom = cumulative[i]
        elif label == '月末MRR':
            bottoms.append(0)
        else:
            bottoms.append(current_bottom - cumulative[i] if changes[i] < 0 else current_bottom)
            current_bottom = cumulative[i]
    
    # 绘制瀑布图
    bars = ax.bar(
        range(len(labels)),
        values,
        bottom=bottoms,
        color=[colors.get(label, '#808080') for label in labels],
        edgecolor='black',
        linewidth=0.8
    )
    
    # 添加数据标签
    for i, (bar, label, value, change, pct, cum) in enumerate(zip(bars, labels, values, changes, percentages, cumulative)):
        bar_height = bar.get_height()
        bar_bottom = bar.get_y()
        
        # 确定标签位置
        if label in ['月初MRR', '月末MRR']:
            # 基准值，标签在顶部
            text_y = bar_bottom + bar_height + 200
            value_text = f"${cum:,.0f}"
            ax.text(
                bar.get_x() + bar.get_width()/2,
                text_y,
                value_text,
                ha='center',
                va='bottom',
                fontweight='bold',
                fontsize=11
            )
        else:
            # 变动值，标签在中间或顶部
            if change > 0:
                # 增加，标签在柱子上方
                text_y = bar_bottom + bar_height + 100
                value_text = f"+${value:,.0f}\n({pct:,.1f}%)"
            else:
                # 减少，标签在柱子下方
                text_y = bar_bottom - 100
                value_text = f"-${value:,.0f}\n({pct:,.1f}%)"
            
            ax.text(
                bar.get_x() + bar.get_width()/2,
                text_y,
                value_text,
                ha='center',
                va='bottom' if change > 0 else 'top',
                fontsize=10
            )
    
    # 添加连接线
    for i in range(len(cumulative) - 1):
        if labels[i+1] != '月末MRR':
            # 绘制从当前累计值到下一个柱子底部的连接线
            ax.plot(
                [i, i+1],
                [cumulative[i], cumulative[i]],
                color='gray',
                linestyle='--',
                linewidth=1,
                alpha=0.7
            )
    
    # 设置图表标题和标签
    ax.set_title('SaaS订阅月度MRR变动瀑布图', fontsize=16, fontweight='bold', pad=20)
    ax.set_xlabel('变动类型', fontsize=12, fontweight='medium')
    ax.set_ylabel('金额 ($)', fontsize=12, fontweight='medium')
    
    # 设置x轴标签
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=10)
    
    # 添加网格线
    ax.yaxis.grid(True, linestyle='--', alpha=0.7)
    ax.set_axisbelow(True)
    
    # 添加图例
    legend_elements = [
        plt.Rectangle((0, 0), 1, 1, facecolor=colors['月初MRR'], label='基准值'),
        plt.Rectangle((0, 0), 1, 1, facecolor=colors['新购增加'], label='正面影响'),
        plt.Rectangle((0, 0), 1, 1, facecolor=colors['流失减少'], label='负面影响'),
    ]
    ax.legend(handles=legend_elements, loc='upper left', fontsize=10)
    
    # 在图表底部添加汇总信息
    summary_text = f"""
    月度MRR汇总:
    月初MRR: ${metrics['beginning_mrr']:,.0f} | 月末MRR: ${metrics['ending_mrr']:,.0f}
    净变动: ${metrics['net_mrr_change']:,.0f} ({metrics['net_mrr_change']/metrics['beginning_mrr']*100:,.1f}%)
    """
    plt.figtext(0.5, 0.02, summary_text, ha='center', fontsize=10, 
                bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.5))
    
    # 调整布局
    plt.tight_layout()
    plt.subplots_adjust(bottom=0.2)
    
    # 保存图表
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"瀑布图已保存至: {save_path}")
    
    # 显示图表
    plt.show()
    
    return save_path

if __name__ == "__main__":
    calculator = MRRCalculator('subscription_monthly_changes.csv')
    print(calculator.get_metrics_summary())
    create_waterfall_chart(calculator)

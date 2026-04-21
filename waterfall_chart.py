import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np
import argparse
import os
import sys
import logging
from typing import Optional
from mrr_calculator import MRRCalculator, MRRCalculationError
from font_config import configure_matplotlib_fonts, get_font_config_info

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_waterfall_chart(
    calculator: MRRCalculator, 
    save_path: str = 'mrr_waterfall_chart.png',
    show_plot: bool = True
) -> Optional[str]:
    """
    创建MRR瀑布图
    
    参数:
        calculator: MRRCalculator实例
        save_path: 图表保存路径
        show_plot: 是否显示图表（默认为True，默认显示）
        
    返回:
        保存的文件路径，如果失败则返回None
    """
    try:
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
        
        # ========== 简化的瀑布图底部计算逻辑 ==========
        # 使用循环增量累加，简单清晰
        # 
        # 原理：
        # - 月初MRR: 基准值，bottom=0, height=value
        # - 新购/流失/升级/降级: 变动值，bottom=前一个累计值，height=change
        # - 月末MRR: 基准值，bottom=0, height=value
        
        bottoms = []
        heights = []
        
        for i, (label, value, change, cum) in enumerate(zip(labels, values, changes, cumulative)):
            if label in ['月初MRR', '月末MRR']:
                # 基准值：从0开始，高度就是value
                bottoms.append(0)
                heights.append(value)
            else:
                # 变动值：从前一个累计值开始，高度是change
                # 注意：matplotlib的bar如果height是负数，会向下绘制
                bottoms.append(cumulative[i-1])
                heights.append(change)
        
        # 绘制瀑布图
        bars = ax.bar(
            range(len(labels)),
            heights,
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
        
        # 确保保存目录存在
        save_dir = os.path.dirname(save_path)
        if save_dir and not os.path.exists(save_dir):
            os.makedirs(save_dir)
            logger.info(f"已创建目录: {save_dir}")
        
        # 保存图表
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        logger.info(f"瀑布图已保存至: {save_path}")
        
        # 默认显示图表
        if show_plot:
            try:
                plt.show()
            except Exception as e:
                logger.warning(f"无法显示图表: {e}")
        
        # 关闭图表，释放资源
        plt.close(fig)
        
        return save_path
        
    except Exception as e:
        logger.error(f"创建瀑布图时发生错误: {e}", exc_info=True)
        try:
            plt.close('all')
        except:
            pass
        return None


def main():
    """主函数，支持命令行参数"""
    parser = argparse.ArgumentParser(
        description='生成SaaS订阅MRR变动瀑布图',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 waterfall_chart.py -f subscription_monthly_changes.csv -o mrr_chart.png
  python3 waterfall_chart.py --file /path/to/data.csv --output /path/to/chart.png
  python3 waterfall_chart.py --file data.csv --no-show  # 不显示图表
  python3 waterfall_chart.py --font-info  # 显示字体配置信息
        """
    )
    
    parser.add_argument('-f', '--file', 
                        type=str, 
                        default='subscription_monthly_changes.csv',
                        help='订阅数据文件路径 (默认: subscription_monthly_changes.csv)')
    
    parser.add_argument('-o', '--output', 
                        type=str, 
                        default='mrr_waterfall_chart.png',
                        help='输出图表路径 (默认: mrr_waterfall_chart.png)')
    
    parser.add_argument('--no-show', 
                        action='store_true',
                        help='不显示图表（默认显示）')
    
    parser.add_argument('--no-font-config', 
                        action='store_true',
                        help='跳过中文字体配置（用于测试或已知字体问题时）')
    
    parser.add_argument('--font-info', 
                        action='store_true',
                        help='显示字体配置信息后退出')
    
    parser.add_argument('--debug', 
                        action='store_true',
                        help='启用调试日志')
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 显示字体配置信息
    if args.font_info:
        font_info = get_font_config_info()
        logger.info("字体配置信息:")
        for key, value in font_info.items():
            logger.info(f"  {key}: {value}")
        return 0
    
    try:
        # 配置中文字体
        if not args.no_font_config:
            font_configured = configure_matplotlib_fonts()
            if font_configured:
                logger.info("中文字体配置成功")
            else:
                logger.warning("中文字体配置失败，中文可能显示为方块")
        
        # 创建MRR计算器
        logger.info(f"加载数据文件: {args.file}")
        calculator = MRRCalculator(args.file)
        
        # 显示计算摘要
        logger.info(calculator.get_metrics_summary())
        
        # 生成瀑布图
        logger.info("生成瀑布图...")
        saved_path = create_waterfall_chart(
            calculator, 
            save_path=args.output,
            show_plot=not args.no_show  # 默认显示，--no-show时不显示
        )
        
        if saved_path:
            logger.info("瀑布图生成成功!")
            return 0
        else:
            logger.error("瀑布图生成失败!")
            return 1
        
    except MRRCalculationError as e:
        logger.error(f"MRR计算错误: {e}")
        return 1
    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        return 1
    except PermissionError as e:
        logger.error(f"权限错误: {e}")
        return 1
    except Exception as e:
        logger.error(f"发生未知错误: {e}", exc_info=True)
        return 2


if __name__ == "__main__":
    sys.exit(main())

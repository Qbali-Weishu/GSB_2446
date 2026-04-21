import sys
import os
import argparse
import logging
from typing import Optional, List, Tuple
from pathlib import Path

# ========== 关键修复：在导入pyplot之前配置字体 ==========
# 先配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 导入字体配置模块
from font_config import (
    configure_matplotlib_fonts, 
    get_font_config_info, 
    suppress_font_warnings,
    find_chinese_font
)

# 强制配置字体，在导入matplotlib.pyplot之前
# 这是确保中文显示的关键步骤
font_configured = configure_matplotlib_fonts(force_refresh=True, silent=False)
if font_configured:
    logger.info("字体配置成功 (在导入pyplot之前)")
else:
    logger.warning("字体配置失败，中文可能显示为方块")

# 现在导入matplotlib相关模块
import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

# 再次强制配置，确保万无一失
configure_matplotlib_fonts(force_refresh=True, silent=False)

# ========== 获取字体属性，用于显式指定 ==========
def get_chinese_font_properties() -> Tuple[Optional[font_manager.FontProperties], Optional[str]]:
    """
    获取中文字体属性对象，用于显式指定文本字体
    
    返回:
        (FontProperties对象, 字体名称或路径)
    """
    font_info, is_file, font_name = find_chinese_font()
    
    if font_info is None:
        logger.warning("无法获取中文字体属性")
        return None, None
    
    try:
        if is_file:
            # 从文件路径创建FontProperties
            font_prop = font_manager.FontProperties(fname=font_info)
            logger.info(f"从文件创建FontProperties: {font_info}")
            return font_prop, font_info
        else:
            # 从字体名称创建FontProperties
            font_prop = font_manager.FontProperties(family=font_info)
            logger.info(f"从名称创建FontProperties: {font_info}")
            return font_prop, font_name
    except Exception as e:
        logger.error(f"创建FontProperties时出错: {e}")
        return None, None


# 全局字体属性
CHINESE_FONT_PROP, CHINESE_FONT_PATH = get_chinese_font_properties()

if CHINESE_FONT_PROP:
    logger.info(f"全局中文字体属性已准备: {CHINESE_FONT_PROP.get_name()}")
else:
    logger.warning("全局中文字体属性未准备，中文可能显示为方块")


def create_gradient_colors():
    """
    创建渐变颜色映射
    
    返回:
        包含各类型渐变颜色的字典
    """
    color_gradients = {
        '月初MRR': LinearSegmentedColormap.from_list(
            'beginning_gradient', ['#2980B9', '#4A90E2', '#85C1E9']
        ),
        '新购增加': LinearSegmentedColormap.from_list(
            'new_gradient', ['#1E8449', '#2ECC71', '#58D68D']
        ),
        '流失减少': LinearSegmentedColormap.from_list(
            'churn_gradient', ['#922B21', '#E74C3C', '#F1948A']
        ),
        '升级增加': LinearSegmentedColormap.from_list(
            'expansion_gradient', ['#1F618D', '#3498DB', '#85C1E9']
        ),
        '降级减少': LinearSegmentedColormap.from_list(
            'contraction_gradient', ['#B9770E', '#F39C12', '#F9E79F']
        ),
        '月末MRR': LinearSegmentedColormap.from_list(
            'ending_gradient', ['#6C3483', '#9B59B6', '#C39BD3']
        )
    }
    
    base_colors = {
        '月初MRR': '#4A90E2',
        '新购增加': '#2ECC71',
        '流失减少': '#E74C3C',
        '升级增加': '#3498DB',
        '降级减少': '#F39C12',
        '月末MRR': '#9B59B6'
    }
    
    return color_gradients, base_colors


def draw_gradient_bar(ax, x, bottom, height, width, cmap, edgecolor='black', linewidth=0.8):
    """
    绘制带有垂直渐变的柱子
    
    参数:
        ax: matplotlib axes对象
        x: 柱子中心x坐标
        bottom: 柱子底部y坐标
        height: 柱子高度
        width: 柱子宽度
        cmap: 颜色映射对象
        edgecolor: 边框颜色
        linewidth: 边框线宽
    """
    left = x - width / 2
    right = x + width / 2
    bottom_val = bottom
    top_val = bottom + height
    
    if height < 0:
        bottom_val, top_val = top_val, bottom_val
        cmap = cmap.reversed()
    
    gradient = np.linspace(0, 1, 256).reshape(256, 1)
    gradient = np.hstack([gradient, gradient])
    
    im = ax.imshow(
        gradient,
        extent=[left, right, bottom_val, top_val],
        aspect='auto',
        cmap=cmap,
        origin='lower',
        zorder=2
    )
    
    rect = mpatches.Rectangle(
        (left, bottom_val),
        width,
        top_val - bottom_val,
        fill=False,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=3
    )
    ax.add_patch(rect)
    
    shadow = mpatches.Rectangle(
        (left + 2, bottom_val - 2),
        width,
        top_val - bottom_val,
        color='gray',
        alpha=0.15,
        zorder=1
    )
    ax.add_patch(shadow)
    
    return im


def create_waterfall_chart(
    calculator, 
    save_path: str = 'mrr_waterfall_chart.png',
    show_plot: bool = True
) -> Optional[str]:
    """
    创建MRR瀑布图 - 改进版，带渐变颜色、悬浮效果、优化标签和连接线
    
    参数:
        calculator: MRRCalculator实例
        save_path: 图表保存路径
        show_plot: 是否显示图表（默认为True，默认显示）
        
    返回:
        保存的文件路径，如果失败则返回None
    """
    try:
        # ========== 再次强制配置字体，确保在创建图形前生效 ==========
        configure_matplotlib_fonts(force_refresh=True, silent=False)
        
        # 获取字体属性
        font_prop = CHINESE_FONT_PROP
        if font_prop is None:
            logger.warning("中文字体属性不可用，尝试重新获取")
            font_prop, _ = get_chinese_font_properties()
        
        waterfall_data = calculator.get_waterfall_data()
        metrics = calculator.metrics
        
        labels = [item['label'] for item in waterfall_data]
        values = [item['value'] for item in waterfall_data]
        changes = [item['change'] for item in waterfall_data]
        percentages = [item['percentage'] for item in waterfall_data]
        cumulative = [item['cumulative'] for item in waterfall_data]
        
        color_gradients, base_colors = create_gradient_colors()
        
        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(16, 10), dpi=100)
        
        fig.set_facecolor('#FAFAFA')
        ax.set_facecolor('#FAFAFA')
        
        # ========== 再次强制设置rcParams ==========
        if font_prop:
            # 获取字体名称
            font_name = font_prop.get_name()
            
            # 强制设置所有相关的rcParams
            mpl.rcParams['font.family'] = font_name
            mpl.rcParams['font.sans-serif'] = [font_name, font_name, font_name]
            mpl.rcParams['font.serif'] = [font_name, font_name, font_name]
            mpl.rcParams['font.monospace'] = [font_name, font_name, font_name]
            mpl.rcParams['axes.unicode_minus'] = False
            
            logger.info(f"创建图形前再次设置字体: {font_name}")
            
            # 打印当前字体配置用于调试
            logger.info(f"当前font.family: {mpl.rcParams['font.family']}")
            logger.info(f"当前font.sans-serif: {mpl.rcParams['font.sans-serif'][:3]}")
        
        bar_width = 0.6
        num_bars = len(labels)
        x_positions = np.arange(num_bars)
        
        # ========== 简化的底部计算逻辑 ==========
        bottoms = []
        heights = []
        
        for i, (label, value, change, cum) in enumerate(zip(labels, values, changes, cumulative)):
            if label in ['月初MRR', '月末MRR']:
                bottoms.append(0)
                heights.append(value)
            else:
                bottoms.append(cumulative[i-1])
                heights.append(change)
        
        # ========== 绘制瀑布图柱子 ==========
        for i, (x, bottom, height, label) in enumerate(zip(x_positions, bottoms, heights, labels)):
            cmap = color_gradients.get(label, color_gradients['月初MRR'])
            
            draw_gradient_bar(
                ax=ax,
                x=x,
                bottom=bottom,
                height=height,
                width=bar_width,
                cmap=cmap,
                edgecolor='#333333',
                linewidth=1.2
            )
        
        # ========== 绘制连接线 - 简化逻辑 ==========
        for i in range(len(cumulative) - 1):
            ax.plot(
                [i, i + 0.5],
                [cumulative[i], cumulative[i]],
                color='#666666',
                linestyle='--',
                linewidth=1.5,
                alpha=0.7,
                zorder=1
            )
            
            ax.plot(
                [i + 0.5, i + 1],
                [cumulative[i], cumulative[i+1]],
                color='#666666',
                linestyle='--',
                linewidth=1.5,
                alpha=0.7,
                zorder=1
            )
            
            ax.scatter(
                [i + 0.5, i + 1],
                [cumulative[i], cumulative[i+1]],
                color='#4A90E2',
                s=30,
                zorder=4,
                edgecolor='white',
                linewidth=1.5
            )
        
        # ========== 添加数据标签 - 显式指定字体 ==========
        for i, (x, bottom, height, label, value, change, pct, cum) in enumerate(
            zip(x_positions, bottoms, heights, labels, values, changes, percentages, cumulative)
        ):
            if label in ['月初MRR', '月末MRR']:
                y_pos = bottom + height + 250
                label_text = f"${cum:,.0f}"
                
                # ========== 显式指定字体 ==========
                if font_prop:
                    ax.text(
                        x,
                        y_pos,
                        label_text,
                        ha='center',
                        va='bottom',
                        fontweight='bold',
                        fontsize=13,
                        color='#333333',
                        fontproperties=font_prop,  # 关键：显式指定字体属性
                        bbox=dict(
                            boxstyle='round,pad=0.3',
                            facecolor='white',
                            edgecolor=base_colors.get(label, '#333333'),
                            linewidth=1,
                            alpha=0.9
                        )
                    )
                else:
                    # 备用方案：不指定字体
                    ax.text(
                        x,
                        y_pos,
                        label_text,
                        ha='center',
                        va='bottom',
                        fontweight='bold',
                        fontsize=13,
                        color='#333333',
                        bbox=dict(
                            boxstyle='round,pad=0.3',
                            facecolor='white',
                            edgecolor=base_colors.get(label, '#333333'),
                            linewidth=1,
                            alpha=0.9
                        )
                    )
            else:
                if change > 0:
                    y_pos = bottom + height + 150
                    va_align = 'bottom'
                    text_color = '#2ECC71'
                    label_text = f"+${value:,.0f}\n({pct:,.1f}%)"
                else:
                    y_pos = bottom - 150
                    va_align = 'top'
                    text_color = '#E74C3C'
                    label_text = f"-${value:,.0f}\n({pct:,.1f}%)"
                
                # ========== 显式指定字体 ==========
                if font_prop:
                    ax.text(
                        x,
                        y_pos,
                        label_text,
                        ha='center',
                        va=va_align,
                        fontsize=11,
                        fontweight='medium',
                        color=text_color,
                        fontproperties=font_prop,  # 关键：显式指定字体属性
                        bbox=dict(
                            boxstyle='round,pad=0.2',
                            facecolor='white',
                            edgecolor=text_color,
                            linewidth=0.8,
                            alpha=0.85
                        )
                    )
                else:
                    # 备用方案
                    ax.text(
                        x,
                        y_pos,
                        label_text,
                        ha='center',
                        va=va_align,
                        fontsize=11,
                        fontweight='medium',
                        color=text_color,
                        bbox=dict(
                            boxstyle='round,pad=0.2',
                            facecolor='white',
                            edgecolor=text_color,
                            linewidth=0.8,
                            alpha=0.85
                        )
                    )
        
        # ========== 设置图表标题和标签 - 显式指定字体 ==========
        if font_prop:
            ax.set_title(
                'SaaS订阅月度MRR变动瀑布图',
                fontsize=18,
                fontweight='bold',
                pad=25,
                color='#2C3E50',
                fontproperties=font_prop  # 关键：显式指定字体属性
            )
            ax.set_xlabel(
                '变动类型',
                fontsize=13,
                fontweight='medium',
                labelpad=15,
                color='#34495E',
                fontproperties=font_prop  # 关键：显式指定字体属性
            )
            ax.set_ylabel(
                '金额 ($)',
                fontsize=13,
                fontweight='medium',
                labelpad=15,
                color='#34495E',
                fontproperties=font_prop  # 关键：显式指定字体属性
            )
        else:
            ax.set_title(
                'SaaS订阅月度MRR变动瀑布图',
                fontsize=18,
                fontweight='bold',
                pad=25,
                color='#2C3E50'
            )
            ax.set_xlabel(
                '变动类型',
                fontsize=13,
                fontweight='medium',
                labelpad=15,
                color='#34495E'
            )
            ax.set_ylabel(
                '金额 ($)',
                fontsize=13,
                fontweight='medium',
                labelpad=15,
                color='#34495E'
            )
        
        # ========== 设置x轴标签 - 显式指定字体 ==========
        ax.set_xticks(x_positions)
        if font_prop:
            ax.set_xticklabels(
                labels,
                rotation=0,
                ha='center',
                fontsize=11,
                fontweight='medium',
                fontproperties=font_prop  # 关键：显式指定字体属性
            )
        else:
            ax.set_xticklabels(
                labels,
                rotation=0,
                ha='center',
                fontsize=11,
                fontweight='medium'
            )
        
        # ========== 自定义网格线 ==========
        ax.yaxis.grid(
            True,
            linestyle='-',
            alpha=0.3,
            color='#BDC3C7',
            zorder=0
        )
        ax.xaxis.grid(False)
        ax.set_axisbelow(True)
        
        # ========== 创建自定义图例 ==========
        legend_elements = [
            mpatches.Patch(
                facecolor=base_colors['月初MRR'],
                edgecolor='#333333',
                linewidth=1,
                label='基准MRR'
            ),
            mpatches.Patch(
                facecolor=base_colors['新购增加'],
                edgecolor='#333333',
                linewidth=1,
                label='收入增加'
            ),
            mpatches.Patch(
                facecolor=base_colors['流失减少'],
                edgecolor='#333333',
                linewidth=1,
                label='收入减少'
            ),
        ]
        
        # ========== 图例 - 显式指定字体 ==========
        if font_prop:
            ax.legend(
                handles=legend_elements,
                loc='upper left',
                fontsize=11,
                frameon=True,
                facecolor='white',
                edgecolor='#DDDDDD',
                borderpad=1,
                shadow=True,
                prop=font_prop  # 关键：显式指定图例字体
            )
        else:
            ax.legend(
                handles=legend_elements,
                loc='upper left',
                fontsize=11,
                frameon=True,
                facecolor='white',
                edgecolor='#DDDDDD',
                borderpad=1,
                shadow=True
            )
        
        # ========== 在图表底部添加汇总信息 ==========
        net_change = metrics['net_mrr_change']
        net_change_pct = net_change / metrics['beginning_mrr'] * 100 if metrics['beginning_mrr'] > 0 else 0
        
        net_color = '#2ECC71' if net_change >= 0 else '#E74C3C'
        net_sign = '+' if net_change >= 0 else ''
        
        summary_text = (
            f"月初MRR: ${metrics['beginning_mrr']:,.0f}    "
            f"月末MRR: ${metrics['ending_mrr']:,.0f}\n"
            f"净变动: {net_sign}${abs(net_change):,.0f} ({net_sign}{net_change_pct:,.1f}%)"
        )
        
        # ========== 汇总信息文本 - 显式指定字体 ==========
        if font_prop:
            ax.text(
                0.5, -0.18,
                summary_text,
                transform=ax.transAxes,
                ha='center',
                va='center',
                fontsize=12,
                fontweight='medium',
                color='#2C3E50',
                fontproperties=font_prop,  # 关键：显式指定字体属性
                bbox=dict(
                    boxstyle='round,pad=0.8',
                    facecolor='#ECF0F1',
                    edgecolor='#BDC3C7',
                    linewidth=1.2
                )
            )
        else:
            ax.text(
                0.5, -0.18,
                summary_text,
                transform=ax.transAxes,
                ha='center',
                va='center',
                fontsize=12,
                fontweight='medium',
                color='#2C3E50',
                bbox=dict(
                    boxstyle='round,pad=0.8',
                    facecolor='#ECF0F1',
                    edgecolor='#BDC3C7',
                    linewidth=1.2
                )
            )
        
        # ========== 调整布局 ==========
        plt.tight_layout()
        plt.subplots_adjust(bottom=0.22)
        
        # ========== 确保保存目录存在 ==========
        save_dir = os.path.dirname(save_path)
        if save_dir and not os.path.exists(save_dir):
            os.makedirs(save_dir)
            logger.info(f"已创建目录: {save_dir}")
        
        # ========== 保存图表 ==========
        plt.savefig(
            save_path,
            dpi=150,
            bbox_inches='tight',
            facecolor=fig.get_facecolor(),
            edgecolor='none',
            transparent=False
        )
        logger.info(f"瀑布图已保存至: {save_path}")
        
        # ========== 默认显示图表 ==========
        if show_plot:
            try:
                logger.info("显示图形窗口...")
                plt.show()
            except Exception as e:
                logger.warning(f"无法显示图表: {e}")
        
        # ========== 关闭图表，释放资源 ==========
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
    
    parser.add_argument('--silent',
                        action='store_true',
                        help='静默模式，隐藏所有警告')
    
    parser.add_argument('--debug', 
                        action='store_true',
                        help='启用调试日志')
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 静默模式
    if args.silent:
        suppress_font_warnings()
        logging.getLogger().setLevel(logging.ERROR)
    
    # 显示字体配置信息
    if args.font_info:
        font_info = get_font_config_info()
        logger.info("字体配置信息:")
        for key, value in font_info.items():
            logger.info(f"  {key}: {value}")
        
        # 显示字体属性信息
        if CHINESE_FONT_PROP:
            logger.info(f"\n字体属性信息:")
            logger.info(f"  字体名称: {CHINESE_FONT_PROP.get_name()}")
            logger.info(f"  字体路径: {CHINESE_FONT_PATH}")
        else:
            logger.warning("\n字体属性未配置")
        
        return 0
    
    try:
        # 配置中文字体
        if not args.no_font_config:
            # 再次强制配置
            configure_matplotlib_fonts(
                force_refresh=True,
                silent=args.silent
            )
        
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

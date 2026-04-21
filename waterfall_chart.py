import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
import matplotlib as mpl
from matplotlib import font_manager
import numpy as np
import argparse
import os
import sys
import logging
from typing import Optional, List, Tuple
from mrr_calculator import MRRCalculator, MRRCalculationError
from font_config import (
    configure_matplotlib_fonts, 
    get_font_config_info, 
    suppress_font_warnings,
    find_chinese_font,
    get_fonts_dir,
    get_project_root
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_chinese_font_properties() -> Optional[font_manager.FontProperties]:
    """
    获取中文字体的 FontProperties 对象
    
    返回:
        FontProperties 对象，如果找不到字体则返回 None
    """
    font_info, is_file, font_name = find_chinese_font()
    
    if font_info is None:
        logger.warning("未找到中文字体")
        return None
    
    try:
        if is_file:
            # 从文件路径创建字体属性
            font_prop = font_manager.FontProperties(fname=font_info)
            logger.info(f"从文件创建字体属性: {font_info}")
        else:
            # 从字体名称创建字体属性
            font_prop = font_manager.FontProperties(family=font_info)
            logger.info(f"从名称创建字体属性: {font_info}")
        
        return font_prop
    except Exception as e:
        logger.error(f"创建字体属性时发生错误: {e}")
        return None


def apply_style_and_restore_fonts(style_name: str = 'seaborn-v0_8-whitegrid'):
    """
    应用样式并重新配置字体
    
    这是解决 plt.style.use() 覆盖字体设置的关键函数
    """
    # 先应用样式
    plt.style.use(style_name)
    
    # 然后重新配置字体
    configure_matplotlib_fonts(force_refresh=True, silent=False)
    
    logger.info(f"已应用样式 {style_name} 并重新配置字体")


def create_gradient_colors():
    """
    创建渐变颜色映射
    
    返回:
        包含各类型渐变颜色的字典
    """
    # 定义渐变颜色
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
    
    # 基础颜色（用于不需要渐变的地方）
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
    # 计算柱子的实际边界
    left = x - width / 2
    right = x + width / 2
    bottom_val = bottom
    top_val = bottom + height
    
    # 处理负数高度的情况
    if height < 0:
        bottom_val, top_val = top_val, bottom_val
        # 反转颜色映射
        cmap = cmap.reversed()
    
    # 创建渐变
    gradient = np.linspace(0, 1, 256).reshape(256, 1)
    gradient = np.hstack([gradient, gradient])
    
    # 绘制渐变
    im = ax.imshow(
        gradient,
        extent=[left, right, bottom_val, top_val],
        aspect='auto',
        cmap=cmap,
        origin='lower',
        zorder=2
    )
    
    # 绘制边框（悬浮效果）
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
    
    # 添加阴影效果（悬浮感）
    shadow_offset = 3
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
    calculator: MRRCalculator, 
    save_path: str = 'mrr_waterfall_chart.png',
    show_plot: bool = True
) -> Optional[str]:
    """
    创建MRR瀑布图 - 改进版，带渐变颜色、悬浮效果、优化标签和连接线
    关键改进：在关键文本元素中显式使用 FontProperties 确保中文字体正确
    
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
        
        # ========== 关键：获取中文字体属性 ==========
        # 这是确保中文正确显示的关键
        font_prop = get_chinese_font_properties()
        
        if font_prop is not None:
            logger.info(f"使用字体: {font_prop.get_name()}")
        else:
            logger.warning("未找到中文字体，中文可能显示为方块")
        
        # 提取数据
        labels = [item['label'] for item in waterfall_data]
        values = [item['value'] for item in waterfall_data]
        changes = [item['change'] for item in waterfall_data]
        percentages = [item['percentage'] for item in waterfall_data]
        cumulative = [item['cumulative'] for item in waterfall_data]
        
        # 创建渐变颜色
        color_gradients, base_colors = create_gradient_colors()
        
        # ========== 关键：应用样式并重新配置字体 ==========
        # 这解决了 plt.style.use() 覆盖字体设置的问题
        apply_style_and_restore_fonts('seaborn-v0_8-whitegrid')
        
        # 创建图表
        fig, ax = plt.subplots(figsize=(16, 10), dpi=100)
        
        # 设置背景颜色
        fig.set_facecolor('#FAFAFA')
        ax.set_facecolor('#FAFAFA')
        
        # 柱子宽度
        bar_width = 0.6
        num_bars = len(labels)
        x_positions = np.arange(num_bars)
        
        # ========== 简化的底部计算逻辑 ==========
        # 规则：
        # - 基准值（月初MRR、月末MRR）：bottom=0, height=value
        # - 变动值：bottom=前一个累计值, height=change
        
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
        
        # ========== 绘制瀑布图柱子（带渐变和悬浮效果） ==========
        for i, (x, bottom, height, label) in enumerate(zip(x_positions, bottoms, heights, labels)):
            # 获取渐变颜色映射
            cmap = color_gradients.get(label, color_gradients['月初MRR'])
            
            # 绘制带渐变的柱子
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
        # 规则：按累计值列表老老实实画，不依赖任何条件判断
        # 
        # 累计值列表：[月初, 月初+新购, 月初+新购-流失, 月初+新购-流失+升级, 月末, 月末]
        # 
        # 连接线应该从：
        #   累计[0] -> 累计[1]
        #   累计[1] -> 累计[2]
        #   累计[2] -> 累计[3]
        #   累计[3] -> 累计[4]
        # 
        # 不需要任何条件判断，直接按索引绘制
        
        for i in range(len(cumulative) - 1):
            # 从第i个累计值到第i+1个累计值的前半部分
            # 连接线样式：虚线，灰色，带圆角
            ax.plot(
                [i, i + 0.5],
                [cumulative[i], cumulative[i]],
                color='#666666',
                linestyle='--',
                linewidth=1.5,
                alpha=0.7,
                zorder=1
            )
            
            # 从第i+1个累计值的中间到第i+1个累计值
            ax.plot(
                [i + 0.5, i + 1],
                [cumulative[i], cumulative[i+1]],
                color='#666666',
                linestyle='--',
                linewidth=1.5,
                alpha=0.7,
                zorder=1
            )
            
            # 在连接线末端添加小圆点
            ax.scatter(
                [i + 0.5, i + 1],
                [cumulative[i], cumulative[i+1]],
                color='#4A90E2',
                s=30,
                zorder=4,
                edgecolor='white',
                linewidth=1.5
            )
        
        # ========== 添加数据标签 - 优化位置 ==========
        for i, (x, bottom, height, label, value, change, pct, cum) in enumerate(
            zip(x_positions, bottoms, heights, labels, values, changes, percentages, cumulative)
        ):
            if label in ['月初MRR', '月末MRR']:
                # 基准值标签：在柱子顶部居中
                # 计算y位置：柱子顶部 + 间距
                y_pos = bottom + height + 250
                
                # 标签内容：金额
                label_text = f"${cum:,.0f}"
                
                # ========== 关键：显式使用 font_prop ==========
                if font_prop is not None:
                    ax.text(
                        x,
                        y_pos,
                        label_text,
                        ha='center',
                        va='bottom',
                        fontweight='bold',
                        fontsize=13,
                        color='#333333',
                        fontproperties=font_prop,  # 显式指定字体属性
                        bbox=dict(
                            boxstyle='round,pad=0.3',
                            facecolor='white',
                            edgecolor=base_colors.get(label, '#333333'),
                            linewidth=1,
                            alpha=0.9
                        )
                    )
                else:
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
                # 变动值标签：根据正负决定位置
                if change > 0:
                    # 正值：在柱子上方
                    y_pos = bottom + height + 150
                    va_align = 'bottom'
                    text_color = '#2ECC71'
                    label_text = f"+${value:,.0f}\n({pct:,.1f}%)"
                else:
                    # 负值：在柱子下方
                    y_pos = bottom - 150
                    va_align = 'top'
                    text_color = '#E74C3C'
                    label_text = f"-${value:,.0f}\n({pct:,.1f}%)"
                
                # ========== 关键：显式使用 font_prop ==========
                if font_prop is not None:
                    ax.text(
                        x,
                        y_pos,
                        label_text,
                        ha='center',
                        va=va_align,
                        fontsize=11,
                        fontweight='medium',
                        color=text_color,
                        fontproperties=font_prop,  # 显式指定字体属性
                        bbox=dict(
                            boxstyle='round,pad=0.2',
                            facecolor='white',
                            edgecolor=text_color,
                            linewidth=0.8,
                            alpha=0.85
                        )
                    )
                else:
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
        
        # ========== 设置图表标题和标签 - 显式使用字体 ==========
        # ========== 关键：显式使用 font_prop ==========
        if font_prop is not None:
            ax.set_title(
                'SaaS订阅月度MRR变动瀑布图',
                fontsize=18,
                fontweight='bold',
                pad=25,
                color='#2C3E50',
                fontproperties=font_prop  # 显式指定字体属性
            )
            ax.set_xlabel(
                '变动类型',
                fontsize=13,
                fontweight='medium',
                labelpad=15,
                color='#34495E',
                fontproperties=font_prop  # 显式指定字体属性
            )
            ax.set_ylabel(
                '金额 ($)',
                fontsize=13,
                fontweight='medium',
                labelpad=15,
                color='#34495E',
                fontproperties=font_prop  # 显式指定字体属性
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
        
        # ========== 设置x轴标签 ==========
        ax.set_xticks(x_positions)
        
        # ========== 关键：显式使用 font_prop ==========
        if font_prop is not None:
            ax.set_xticklabels(
                labels,
                rotation=0,
                ha='center',
                fontsize=11,
                fontweight='medium',
                fontproperties=font_prop  # 显式指定字体属性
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
        
        # ========== 关键：显式使用 font_prop ==========
        if font_prop is not None:
            ax.legend(
                handles=legend_elements,
                loc='upper left',
                fontsize=11,
                frameon=True,
                facecolor='white',
                edgecolor='#DDDDDD',
                borderpad=1,
                shadow=True,
                prop=font_prop  # 显式指定图例字体属性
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
        
        # 确定净变动颜色
        net_color = '#2ECC71' if net_change >= 0 else '#E74C3C'
        net_sign = '+' if net_change >= 0 else ''
        
        summary_text = (
            f"月初MRR: ${metrics['beginning_mrr']:,.0f}    "
            f"月末MRR: ${metrics['ending_mrr']:,.0f}\n"
            f"净变动: {net_sign}${abs(net_change):,.0f} ({net_sign}{net_change_pct:,.1f}%)"
        )
        
        # ========== 关键：显式使用 font_prop ==========
        # 添加汇总信息框
        if font_prop is not None:
            ax.text(
                0.5, -0.18,
                summary_text,
                transform=ax.transAxes,
                ha='center',
                va='center',
                fontsize=12,
                fontweight='medium',
                color='#2C3E50',
                fontproperties=font_prop,  # 显式指定字体属性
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
        return 0
    
    try:
        # 配置中文字体
        if not args.no_font_config:
            # ========== 关键：在主函数开始时就配置字体 ==========
            # 这确保在任何样式应用之前字体就已配置
            font_configured = configure_matplotlib_fonts(
                force_refresh=True,
                silent=args.silent
            )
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

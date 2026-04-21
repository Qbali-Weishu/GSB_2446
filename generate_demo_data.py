import csv
import argparse
import logging
import json
import os
from typing import List, Dict, Optional, Tuple
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 默认配置
DEFAULT_CONFIG = {
    'new_business_count': 15,
    'renewal_count': 50,
    'churn_count': 10,
    'upgrade_count': 7,
    'downgrade_count': 7,
    'price_tiers': [50, 100, 150, 200, 300, 500]
}


def get_project_root() -> Path:
    """获取项目根目录"""
    return Path(__file__).resolve().parent


def load_config_from_file(config_file: str) -> Dict:
    """
    从JSON配置文件加载配置
    
    参数:
        config_file: 配置文件路径
        
    返回:
        配置字典
    """
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 合并默认配置
        result = DEFAULT_CONFIG.copy()
        result.update(config)
        
        logger.info(f"已从配置文件加载配置: {config_file}")
        return result
        
    except FileNotFoundError:
        logger.warning(f"配置文件不存在: {config_file}，使用默认配置")
        return DEFAULT_CONFIG.copy()
    except json.JSONDecodeError as e:
        logger.error(f"配置文件JSON格式错误: {e}，使用默认配置")
        return DEFAULT_CONFIG.copy()
    except Exception as e:
        logger.error(f"加载配置文件时发生错误: {e}，使用默认配置")
        return DEFAULT_CONFIG.copy()


def generate_fixed_data(count: int, data_template: List[Tuple], cycle: bool = True) -> List[Tuple]:
    """
    根据模板生成固定数量的数据
    
    参数:
        count: 需要生成的数据数量
        data_template: 数据模板列表
        cycle: 是否循环使用模板
        
    返回:
        生成的数据列表
    """
    if not data_template:
        return []
    
    result = []
    template_length = len(data_template)
    
    for i in range(count):
        if cycle:
            # 循环使用模板
            idx = i % template_length
        else:
            # 取最小值，不超出模板范围
            idx = min(i, template_length - 1)
        result.append(data_template[idx])
    
    return result[:count]


def generate_demo_data(
    output_file: str = 'subscription_monthly_changes.csv',
    config: Optional[Dict] = None
) -> Optional[List[Dict]]:
    """
    生成确定的SaaS订阅月度数据，不使用随机数
    
    参数:
        output_file: 输出文件路径
        config: 配置字典，包含各类客户数量和价格层级
        
    返回:
        生成的客户数据列表，如果失败则返回None
    """
    # 使用默认配置如果没有提供
    if config is None:
        config = DEFAULT_CONFIG.copy()
    
    # 提取配置
    new_business_count = config.get('new_business_count', 15)
    renewal_count = config.get('renewal_count', 50)
    churn_count = config.get('churn_count', 10)
    upgrade_count = config.get('upgrade_count', 7)
    downgrade_count = config.get('downgrade_count', 7)
    price_tiers = config.get('price_tiers', [50, 100, 150, 200, 300, 500])
    
    customers = []
    customer_id = 1
    
    # ========== 新购客户数据模板 ==========
    # 新购客户特征: 上月金额=0, 本月金额>0
    new_business_template = [
        (0, 50), (0, 100), (0, 150), (0, 200), (0, 300), (0, 500)
    ]
    new_business_data = generate_fixed_data(new_business_count, new_business_template, cycle=True)
    
    for last, current in new_business_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '新购'
        })
        customer_id += 1
    
    # ========== 续费客户数据模板 ==========
    # 续费客户特征: 上月金额=本月金额>0
    renewal_template = []
    for price in price_tiers:
        renewal_template.append((price, price))
    
    renewal_data = generate_fixed_data(renewal_count, renewal_template, cycle=True)
    
    for last, current in renewal_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '续费'
        })
        customer_id += 1
    
    # ========== 流失客户数据模板 ==========
    # 流失客户特征: 上月金额>0, 本月金额=0
    churn_template = [
        (50, 0), (100, 0), (150, 0), (200, 0), (300, 0), (500, 0)
    ]
    churn_data = generate_fixed_data(churn_count, churn_template, cycle=True)
    
    for last, current in churn_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '流失'
        })
        customer_id += 1
    
    # ========== 升级客户数据模板 ==========
    # 升级客户特征: 本月金额>上月金额>0
    upgrade_template = [
        (50, 100), (100, 150), (150, 200), (200, 300), (300, 500), (50, 200), (100, 300)
    ]
    upgrade_data = generate_fixed_data(upgrade_count, upgrade_template, cycle=True)
    
    for last, current in upgrade_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '升级'
        })
        customer_id += 1
    
    # ========== 降级客户数据模板 ==========
    # 降级客户特征: 0<本月金额<上月金额
    downgrade_template = [
        (100, 50), (150, 100), (200, 150), (300, 200), (500, 300), (200, 100), (300, 150)
    ]
    downgrade_data = generate_fixed_data(downgrade_count, downgrade_template, cycle=True)
    
    for last, current in downgrade_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '降级'
        })
        customer_id += 1
    
    # ========== 保存到CSV文件 ==========
    try:
        # 确保输出目录存在
        output_dir = os.path.dirname(output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
            logger.info(f"已创建输出目录: {output_dir}")
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'customer_id', 'last_month_amount', 'current_month_amount', 'change_type'
            ])
            writer.writeheader()
            for customer in customers:
                writer.writerow(customer)
        
        # 统计各类变动类型
        change_types = {}
        for customer in customers:
            ct = customer['change_type']
            change_types[ct] = change_types.get(ct, 0) + 1
        
        # 计算金额汇总
        amount_summary = {}
        for customer in customers:
            ct = customer['change_type']
            if ct not in amount_summary:
                amount_summary[ct] = {
                    'count': 0,
                    'last_total': 0,
                    'current_total': 0
                }
            amount_summary[ct]['count'] += 1
            amount_summary[ct]['last_total'] += customer['last_month_amount']
            amount_summary[ct]['current_total'] += customer['current_month_amount']
        
        logger.info(f"成功生成demo数据: {output_file}")
        logger.info(f"总计生成 {len(customers)} 条客户订阅记录")
        logger.info("\n各类变动类型统计:")
        for ct in ['新购', '续费', '流失', '升级', '降级']:
            if ct in amount_summary:
                s = amount_summary[ct]
                logger.info(f"  {ct}: {s['count']} 位客户")
                logger.info(f"    上月金额总计: ${s['last_total']:,.0f}, 本月金额总计: ${s['current_total']:,.0f}")
        
        # 验证总数
        logger.info("\n数据验证:")
        total_last = sum(c['last_month_amount'] for c in customers)
        total_current = sum(c['current_month_amount'] for c in customers)
        logger.info(f"  所有客户上月金额总计: ${total_last:,.0f}")
        logger.info(f"  所有客户本月金额总计: ${total_current:,.0f}")
        logger.info(f"  净变动: ${total_current - total_last:,.0f}")
        
        return customers
        
    except IOError as e:
        logger.error(f"文件写入错误: {e}")
        return None
    except Exception as e:
        logger.error(f"生成数据时发生错误: {e}", exc_info=True)
        return None


def print_config_help():
    """打印配置帮助信息"""
    help_text = """
配置说明:
==========

可以通过命令行参数或配置文件来指定各类客户的数量。

命令行参数:
  --new-count N       新购客户数量 (默认: 15)
  --renewal-count N   续费客户数量 (默认: 50)
  --churn-count N     流失客户数量 (默认: 10)
  --upgrade-count N   升级客户数量 (默认: 7)
  --downgrade-count N 降级客户数量 (默认: 7)
  --config FILE       从JSON配置文件加载配置
  -o, --output FILE   输出文件路径 (默认: subscription_monthly_changes.csv)

配置文件格式 (JSON):
{
    "new_business_count": 15,
    "renewal_count": 50,
    "churn_count": 10,
    "upgrade_count": 7,
    "downgrade_count": 7,
    "price_tiers": [50, 100, 150, 200, 300, 500]
}

优先级:
  命令行参数 > 配置文件 > 默认值

示例:
  # 使用默认配置
  python3 generate_demo_data.py
  
  # 通过命令行参数指定数量
  python3 generate_demo_data.py --new-count 20 --churn-count 5
  
  # 使用配置文件
  python3 generate_demo_data.py --config my_config.json
  
  # 混合使用（命令行参数覆盖配置文件）
  python3 generate_demo_data.py --config my_config.json --new-count 30
"""
    print(help_text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='生成SaaS订阅月度数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 generate_demo_data.py
  python3 generate_demo_data.py --new-count 20 --churn-count 5
  python3 generate_demo_data.py --config my_config.json
  python3 generate_demo_data.py --help-config
        """
    )
    
    parser.add_argument('-o', '--output', 
                        type=str, 
                        default='subscription_monthly_changes.csv',
                        help='输出文件路径 (默认: subscription_monthly_changes.csv)')
    
    parser.add_argument('--config', 
                        type=str, 
                        default=None,
                        help='JSON配置文件路径')
    
    parser.add_argument('--new-count', 
                        type=int, 
                        default=None,
                        help='新购客户数量')
    
    parser.add_argument('--renewal-count', 
                        type=int, 
                        default=None,
                        help='续费客户数量')
    
    parser.add_argument('--churn-count', 
                        type=int, 
                        default=None,
                        help='流失客户数量')
    
    parser.add_argument('--upgrade-count', 
                        type=int, 
                        default=None,
                        help='升级客户数量')
    
    parser.add_argument('--downgrade-count', 
                        type=int, 
                        default=None,
                        help='降级客户数量')
    
    parser.add_argument('--help-config', 
                        action='store_true',
                        help='显示配置帮助信息')
    
    parser.add_argument('--debug', 
                        action='store_true',
                        help='启用调试日志')
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 显示配置帮助
    if args.help_config:
        print_config_help()
        exit(0)
    
    # 加载配置
    if args.config:
        config = load_config_from_file(args.config)
    else:
        config = DEFAULT_CONFIG.copy()
    
    # 命令行参数覆盖配置文件
    if args.new_count is not None:
        config['new_business_count'] = args.new_count
    if args.renewal_count is not None:
        config['renewal_count'] = args.renewal_count
    if args.churn_count is not None:
        config['churn_count'] = args.churn_count
    if args.upgrade_count is not None:
        config['upgrade_count'] = args.upgrade_count
    if args.downgrade_count is not None:
        config['downgrade_count'] = args.downgrade_count
    
    # 验证配置
    for key in ['new_business_count', 'renewal_count', 'churn_count', 'upgrade_count', 'downgrade_count']:
        if config[key] < 0:
            logger.error(f"配置错误: {key} 不能为负数")
            exit(1)
    
    # 显示使用的配置
    logger.info("使用的配置:")
    logger.info(f"  新购客户数量: {config['new_business_count']}")
    logger.info(f"  续费客户数量: {config['renewal_count']}")
    logger.info(f"  流失客户数量: {config['churn_count']}")
    logger.info(f"  升级客户数量: {config['upgrade_count']}")
    logger.info(f"  降级客户数量: {config['downgrade_count']}")
    logger.info(f"  价格层级: {config['price_tiers']}")
    
    # 生成数据
    result = generate_demo_data(args.output, config)
    
    if result is None:
        logger.error("数据生成失败!")
        exit(1)
    else:
        logger.info("数据生成成功!")
        exit(0)

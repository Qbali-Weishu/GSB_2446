import os
import sys
from pathlib import Path
from typing import Optional, Tuple
import matplotlib as mpl
from matplotlib import font_manager
import logging

logger = logging.getLogger(__name__)


def get_project_root() -> Path:
    """获取项目根目录的绝对路径"""
    # 获取当前文件所在目录
    current_file = Path(__file__).resolve()
    # 返回父目录（项目根目录）
    return current_file.parent


def get_fonts_dir() -> Path:
    """获取字体目录的绝对路径"""
    project_root = get_project_root()
    fonts_dir = project_root / 'fonts'
    return fonts_dir


def find_chinese_font() -> Tuple[Optional[str], bool]:
    """
    查找中文字体
    
    优先级：
    1. 项目目录下的 fonts/ 目录中的字体文件
    2. 系统中安装的常见中文字体
    
    返回:
        (字体路径或字体名称, 是否为文件路径)
    """
    fonts_dir = get_fonts_dir()
    
    # 1. 优先查找项目目录下的字体文件
    if fonts_dir.exists() and fonts_dir.is_dir():
        # 支持的字体格式
        font_extensions = ['.ttf', '.otf', '.ttc']
        
        # 常见的中文字体文件名
        font_files_to_check = [
            'NotoSansSC-Regular.ttf',
            'NotoSansSC-Medium.ttf',
            'NotoSerifSC-Regular.ttf',
            'SourceHanSansSC-Regular.otf',
            'SourceHanSansCN-Regular.otf',
            'PingFangSC-Regular.ttf',
            'MicrosoftYaHei.ttf',
            'msyh.ttc',
            'SimHei.ttf',
            'STSong.ttf',
        ]
        
        # 检查字体文件
        for font_file in font_files_to_check:
            font_path = fonts_dir / font_file
            if font_path.exists():
                logger.info(f"找到项目字体文件: {font_path}")
                return (str(font_path), True)
        
        # 遍历目录查找所有字体文件
        for ext in font_extensions:
            for font_file in fonts_dir.glob(f'*{ext}'):
                logger.info(f"找到项目字体文件: {font_file}")
                return (str(font_file), True)
    
    # 2. 如果项目目录没有，查找系统字体
    system_fonts = [
        'PingFang SC',
        'Hiragino Sans GB',
        'Heiti SC',
        'Microsoft YaHei',
        'SimHei',
        'STSong',
        'Noto Sans CJK SC',
        'WenQuanYi Micro Hei',
        'Droid Sans Fallback',
        'Arial Unicode MS',
    ]
    
    # 检查系统字体
    system_fonts_list = font_manager.findSystemFonts()
    font_names = set()
    
    for font_path in system_fonts_list:
        try:
            font = font_manager.FontProperties(fname=font_path)
            font_name = font.get_name()
            font_names.add(font_name)
        except Exception:
            continue
    
    for font_name in system_fonts:
        if font_name in font_names:
            logger.info(f"找到系统字体: {font_name}")
            return (font_name, False)
    
    logger.warning("未找到任何中文字体，中文可能显示为方块")
    return (None, False)


def configure_matplotlib_fonts(force_refresh: bool = False) -> bool:
    """
    配置matplotlib的中文字体支持
    
    参数:
        force_refresh: 是否强制刷新字体缓存
        
    返回:
        是否成功配置中文字体
    """
    font_info, is_file = find_chinese_font()
    
    if font_info is None:
        logger.warning("无法配置中文字体，将使用默认字体")
        return False
    
    try:
        if is_file:
            # 从文件路径加载字体
            font_prop = font_manager.FontProperties(fname=font_info)
            
            # 添加字体路径到matplotlib
            font_dir = os.path.dirname(font_info)
            font_manager.fontManager.addfont(font_info)
            
            # 设置字体
            mpl.rcParams['font.family'] = font_prop.get_name()
            mpl.rcParams['font.sans-serif'] = [font_prop.get_name()] + mpl.rcParams['font.sans-serif']
            
            logger.info(f"已配置字体: {font_prop.get_name()} (从文件: {font_info})")
        else:
            # 使用系统字体名称
            mpl.rcParams['font.sans-serif'] = [font_info] + mpl.rcParams['font.sans-serif']
            mpl.rcParams['font.family'] = 'sans-serif'
            logger.info(f"已配置系统字体: {font_info}")
        
        # 解决负号显示问题
        mpl.rcParams['axes.unicode_minus'] = False
        
        # 强制刷新字体缓存
        if force_refresh:
            font_manager._load_fontmanager(try_read_cache=False)
        
        return True
        
    except Exception as e:
        logger.error(f"配置字体时发生错误: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


def get_font_config_info() -> dict:
    """
    获取字体配置信息，用于调试
    
    返回:
        包含字体信息的字典
    """
    info = {
        'project_root': str(get_project_root()),
        'fonts_dir': str(get_fonts_dir()),
        'fonts_dir_exists': get_fonts_dir().exists(),
        'current_font_family': mpl.rcParams.get('font.family', 'N/A'),
        'current_sans_serif': mpl.rcParams.get('font.sans-serif', []),
    }
    
    # 检查项目字体目录
    fonts_dir = get_fonts_dir()
    if fonts_dir.exists():
        font_files = []
        for ext in ['.ttf', '.otf', '.ttc']:
            font_files.extend([str(f) for f in fonts_dir.glob(f'*{ext}')])
        info['project_font_files'] = font_files
    
    return info


# 初始化时自动配置字体
# 但只在非测试环境下自动配置
if 'pytest' not in sys.modules and 'unittest' not in sys.modules:
    configure_matplotlib_fonts()

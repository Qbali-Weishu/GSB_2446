import os
import sys
import warnings
from pathlib import Path
from typing import Optional, Tuple
import matplotlib as mpl
from matplotlib import font_manager
import logging

logger = logging.getLogger(__name__)


def get_project_root() -> Path:
    """获取项目根目录的绝对路径"""
    current_file = Path(__file__).resolve()
    return current_file.parent


def get_fonts_dir() -> Path:
    """获取字体目录的绝对路径"""
    project_root = get_project_root()
    fonts_dir = project_root / 'fonts'
    return fonts_dir


def find_chinese_font() -> Tuple[Optional[str], bool, Optional[str]]:
    """
    查找中文字体
    
    优先级：
    1. 项目目录下的 fonts/ 目录中的字体文件
    2. 系统中安装的常见中文字体
    
    返回:
        (字体路径或字体名称, 是否为文件路径, 字体的实际名称)
    """
    fonts_dir = get_fonts_dir()
    
    # 1. 优先查找项目目录下的字体文件
    if fonts_dir.exists() and fonts_dir.is_dir():
        font_extensions = ['.ttf', '.otf', '.ttc']
        
        font_files_to_check = [
            'NotoSansSC-Regular.ttf',
            'NotoSansSC-Medium.ttf',
            'NotoSansSC-Bold.ttf',
            'NotoSerifSC-Regular.ttf',
            'SourceHanSansSC-Regular.otf',
            'SourceHanSansCN-Regular.otf',
            'PingFangSC-Regular.ttf',
            'MicrosoftYaHei.ttf',
            'msyh.ttc',
            'SimHei.ttf',
            'STSong.ttf',
        ]
        
        # 检查指定名称的字体文件
        for font_file in font_files_to_check:
            font_path = fonts_dir / font_file
            if font_path.exists():
                try:
                    font_prop = font_manager.FontProperties(fname=str(font_path))
                    font_name = font_prop.get_name()
                    logger.info(f"找到项目字体文件: {font_path}, 字体名称: {font_name}")
                    return (str(font_path), True, font_name)
                except Exception as e:
                    logger.warning(f"无法加载字体文件 {font_path}: {e}")
        
        # 遍历目录查找所有字体文件
        for ext in font_extensions:
            for font_file in fonts_dir.glob(f'*{ext}'):
                try:
                    font_prop = font_manager.FontProperties(fname=str(font_file))
                    font_name = font_prop.get_name()
                    logger.info(f"找到项目字体文件: {font_file}, 字体名称: {font_name}")
                    return (str(font_file), True, font_name)
                except Exception as e:
                    logger.warning(f"无法加载字体文件 {font_file}: {e}")
    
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
    
    system_fonts_list = font_manager.findSystemFonts()
    font_names = set()
    font_name_to_path = {}
    
    for font_path in system_fonts_list:
        try:
            font = font_manager.FontProperties(fname=font_path)
            font_name = font.get_name()
            font_names.add(font_name)
            font_name_to_path[font_name] = font_path
        except Exception:
            continue
    
    for font_name in system_fonts:
        if font_name in font_names:
            logger.info(f"找到系统字体: {font_name}")
            return (font_name, False, font_name)
    
    logger.warning("未找到任何中文字体，中文可能显示为方块")
    return (None, False, None)


def configure_matplotlib_fonts(force_refresh: bool = True, silent: bool = False) -> bool:
    """
    配置matplotlib的中文字体支持 - 强制锁定中文字体，防止回退
    
    参数:
        force_refresh: 是否强制刷新字体缓存
        silent: 是否静默模式（不输出警告）
        
    返回:
        是否成功配置中文字体
    """
    # 静默模式下隐藏警告
    if silent:
        warnings.filterwarnings('ignore', category=UserWarning)
        warnings.filterwarnings('ignore', message='.*Glyph.*missing.*')
        logging.getLogger('matplotlib').setLevel(logging.ERROR)
        logging.getLogger('matplotlib.mathtext').setLevel(logging.ERROR)
    
    font_info, is_file, font_name = find_chinese_font()
    
    if font_info is None or font_name is None:
        if not silent:
            logger.warning("无法配置中文字体，将使用默认字体")
        return False
    
    try:
        if is_file:
            # ========== 从文件路径加载字体 - 强制锁定 ==========
            
            # 1. 强制添加字体到fontManager
            font_manager.fontManager.addfont(font_info)
            
            # 2. 创建字体属性对象
            font_prop = font_manager.FontProperties(fname=font_info)
            actual_font_name = font_prop.get_name()
            
            # 3. 强制刷新字体缓存
            if force_refresh:
                font_manager._load_fontmanager(try_read_cache=False)
                # 再次添加字体确保被识别
                font_manager.fontManager.addfont(font_info)
            
            # 4. 锁死所有相关的rcParams参数，防止回退
            # 核心设置：锁定font.family为实际字体名称
            mpl.rcParams['font.family'] = actual_font_name
            mpl.rcParams['font.sans-serif'] = [actual_font_name, actual_font_name, actual_font_name]
            mpl.rcParams['font.serif'] = [actual_font_name, actual_font_name, actual_font_name]
            mpl.rcParams['font.monospace'] = [actual_font_name, actual_font_name, actual_font_name]
            
            # 设置字体文件路径直接映射（更激进的方式）
            # 这会强制matplotlib在找不到字体时使用指定文件
            try:
                # 添加字体路径到matplotlib的字体搜索路径
                font_dir = os.path.dirname(font_info)
                if font_dir not in font_manager.fontManager.defaultPath:
                    font_manager.fontManager.defaultPath.append(font_dir)
                
                # 尝试直接设置字体文件映射
                # 这种方式更强制，防止回退
                for key in ['ttf', 'afm']:
                    if hasattr(font_manager.fontManager, f'{key}fd'):
                        fd = getattr(font_manager.fontManager, f'{key}fd')
                        # 将中文字体名称映射到我们的字体文件
                        fd[actual_font_name] = font_info
                        # 同时将常见别名也映射过去
                        for alias in ['SimHei', 'Microsoft YaHei', 'PingFang SC', 'Heiti SC']:
                            fd[alias] = font_info
            except Exception as e:
                if not silent:
                    logger.debug(f"设置字体文件映射时出现非关键错误: {e}")
            
            if not silent:
                logger.info(f"已强制锁定字体: {actual_font_name} (从文件: {font_info})")
                logger.info(f"font.family = {mpl.rcParams['font.family']}")
                logger.info(f"font.sans-serif = {mpl.rcParams['font.sans-serif']}")
        
        else:
            # ========== 使用系统字体名称 ==========
            # 关键：直接设置 font.family 为实际字体名称，而不是 'sans-serif'
            mpl.rcParams['font.family'] = font_name
            mpl.rcParams['font.sans-serif'] = [font_name, font_name, font_name]
            mpl.rcParams['font.serif'] = [font_name, font_name, font_name]
            mpl.rcParams['font.monospace'] = [font_name, font_name, font_name]
            
            if not silent:
                logger.info(f"已配置系统字体: {font_name}")
                logger.info(f"font.family = {mpl.rcParams['font.family']}")
                logger.info(f"font.sans-serif = {mpl.rcParams['font.sans-serif']}")
        
        # ========== 通用设置 ==========
        # 解决负号显示问题
        mpl.rcParams['axes.unicode_minus'] = False
        
        # 禁用字体回退警告
        mpl.rcParams['text.antialiased'] = True
        
        # 设置mathtext使用普通文本模式，避免字体警告
        mpl.rcParams['mathtext.fontset'] = 'custom'
        mpl.rcParams['mathtext.rm'] = font_name if font_name else 'DejaVu Sans'
        mpl.rcParams['mathtext.it'] = font_name if font_name else 'DejaVu Sans:italic'
        mpl.rcParams['mathtext.bf'] = font_name if font_name else 'DejaVu Sans:bold'
        mpl.rcParams['mathtext.sf'] = font_name if font_name else 'DejaVu Sans'
        mpl.rcParams['mathtext.tt'] = font_name if font_name else 'DejaVu Sans Mono'
        
        # 最后再强制刷新一次
        if force_refresh:
            font_manager._load_fontmanager(try_read_cache=False)
        
        return True
        
    except Exception as e:
        if not silent:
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
        'current_serif': mpl.rcParams.get('font.serif', []),
        'current_monospace': mpl.rcParams.get('font.monospace', []),
        'axes_unicode_minus': mpl.rcParams.get('axes.unicode_minus', 'N/A'),
    }
    
    # 检查项目字体目录
    fonts_dir = get_fonts_dir()
    if fonts_dir.exists():
        font_files = []
        for ext in ['.ttf', '.otf', '.ttc']:
            font_files.extend([str(f) for f in fonts_dir.glob(f'*{ext}')])
        info['project_font_files'] = font_files
    
    return info


def suppress_font_warnings():
    """
    静默所有字体相关的警告
    """
    # 过滤UserWarning
    warnings.filterwarnings('ignore', category=UserWarning)
    warnings.filterwarnings('ignore', message='.*Glyph.*missing.*')
    warnings.filterwarnings('ignore', message='.*font.*')
    warnings.filterwarnings('ignore', message='.*Font.*')
    
    # 设置matplotlib日志级别
    logging.getLogger('matplotlib').setLevel(logging.ERROR)
    logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
    logging.getLogger('matplotlib.mathtext').setLevel(logging.ERROR)
    logging.getLogger('matplotlib.backends').setLevel(logging.ERROR)


# 初始化时自动配置字体
# 但只在非测试环境下自动配置
if 'pytest' not in sys.modules and 'unittest' not in sys.modules:
    configure_matplotlib_fonts(force_refresh=True, silent=False)

import os
import pandas as pd
import traceback
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('survey_validator.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def handle_exception(func):
    """异常处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except FileNotFoundError as e:
            logger.error(f"文件未找到: {str(e)}")
            raise RuntimeError(f"文件不存在，请检查路径是否正确: {str(e)}")
        except PermissionError as e:
            logger.error(f"权限错误: {str(e)}")
            raise RuntimeError(f"没有权限访问文件，请检查文件权限: {str(e)}")
        except pd.errors.EmptyDataError as e:
            logger.error(f"空数据错误: {str(e)}")
            raise RuntimeError(f"文件内容为空，请检查文件: {str(e)}")
        except Exception as e:
            logger.error(f"未知错误: {str(e)}\n{traceback.format_exc()}")
            raise RuntimeError(f"操作失败: {str(e)}")
    return wrapper


def get_file_info(file_path):
    """获取文件信息"""
    if not os.path.exists(file_path):
        return None
    
    stat = os.stat(file_path)
    return {
        'file_name': os.path.basename(file_path),
        'file_size': stat.st_size,
        'create_time': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
        'modify_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
        'extension': os.path.splitext(file_path)[1].lower()
    }


def is_supported_format(file_path):
    """检查是否是支持的文件格式"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in ['.csv', '.txt', '.dat']


def safe_filename(filename):
    """生成安全的文件名"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename

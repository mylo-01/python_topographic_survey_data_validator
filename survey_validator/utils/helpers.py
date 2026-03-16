"""辅助工具函数"""
import re
import chardet
from datetime import datetime
from typing import Optional, Tuple, Union
import math


def detect_encoding(file_path: str, fallback_encodings: list = None) -> str:
    """
    检测文件编码
    
    Args:
        file_path: 文件路径
        fallback_encodings: 备用编码列表
        
    Returns:
        检测到的编码格式
    """
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            encoding = result.get('encoding', 'utf-8')
            confidence = result.get('confidence', 0)
            
            # 如果置信度太低，尝试备用编码
            if confidence < 0.7 and fallback_encodings:
                for enc in fallback_encodings:
                    try:
                        raw_data.decode(enc)
                        return enc
                    except UnicodeDecodeError:
                        continue
            
            return encoding if encoding else 'utf-8'
    except Exception:
        return 'utf-8'


def parse_coordinate(value: Union[str, float, int], 
                     coord_type: str = "X") -> Optional[float]:
    """
    解析坐标值
    
    Args:
        value: 坐标值（字符串或数字）
        coord_type: 坐标类型 (X/Y/Z)
        
    Returns:
        解析后的浮点数值，解析失败返回None
    """
    if value is None or value == "":
        return None
    
    if isinstance(value, (int, float)):
        return float(value)
    
    if isinstance(value, str):
        # 移除常见分隔符和空白
        cleaned = value.strip().replace(',', '').replace(';', '')
        
        # 处理科学计数法
        cleaned = cleaned.replace('E', 'e').replace('e+', 'e')
        
        try:
            return float(cleaned)
        except ValueError:
            return None
    
    return None


def calculate_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """
    计算两点间平面距离
    
    Args:
        x1, y1: 第一点坐标
        x2, y2: 第二点坐标
        
    Returns:
        距离（米）
    """
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def calculate_3d_distance(x1: float, y1: float, z1: float,
                          x2: float, y2: float, z2: float) -> float:
    """
    计算两点间三维距离
    
    Args:
        x1, y1, z1: 第一点坐标
        x2, y2, z2: 第二点坐标
        
    Returns:
        距离（米）
    """
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2 + (z2 - z1) ** 2)


def format_report_date(dt: Optional[datetime] = None) -> str:
    """
    格式化报告日期
    
    Args:
        dt: 日期时间对象，默认为当前时间
        
    Returns:
        格式化后的日期字符串
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y年%m月%d日 %H时%M分")


def format_coordinate(value: float, precision: int = 4) -> str:
    """
    格式化坐标值
    
    Args:
        value: 坐标值
        precision: 小数位数
        
    Returns:
        格式化后的字符串
    """
    return f"{value:.{precision}f}"


def is_valid_point_id(point_id: str) -> bool:
    """
    验证点号格式
    
    Args:
        point_id: 点号字符串
        
    Returns:
        是否有效
    """
    if not point_id or not isinstance(point_id, str):
        return False
    
    # 点号规则：字母、数字、下划线、连字符，长度1-20
    pattern = r'^[a-zA-Z0-9_\-]{1,20}$'
    return bool(re.match(pattern, point_id.strip()))


def parse_angle(angle_str: str) -> Optional[float]:
    """
    解析角度值（度分秒格式或十进制度）
    
    Args:
        angle_str: 角度字符串
        
    Returns:
        十进制度数值
    """
    if not angle_str:
        return None
    
    angle_str = angle_str.strip()
    
    # 尝试直接解析为浮点数（十进制度）
    try:
        return float(angle_str)
    except ValueError:
        pass
    
    # 解析度分秒格式 (e.g., "123°45'30.5" 或 "123:45:30.5")
    patterns = [
        r'^(\d+)°(\d+)\'(\d+(?:\.\d+)?)"?$',  # 123°45'30.5"
        r'^(\d+)d(\d+)m(\d+(?:\.\d+)?)s?$',  # 123d45m30.5s
        r'^(\d+):(\d+):(\d+(?:\.\d+)?)$',     # 123:45:30.5
    ]
    
    for pattern in patterns:
        match = re.match(pattern, angle_str)
        if match:
            degrees = float(match.group(1))
            minutes = float(match.group(2))
            seconds = float(match.group(3))
            return degrees + minutes / 60 + seconds / 3600
    
    return None


def sanitize_filename(filename: str) -> str:
    """
    清理文件名，移除非法字符
    
    Args:
        filename: 原始文件名
        
    Returns:
        清理后的文件名
    """
    # Windows非法字符: < > : " / \ | ? *
    illegal_chars = '<>:"/\\|?*'
    for char in illegal_chars:
        filename = filename.replace(char, '_')
    return filename.strip()


def get_file_extension(filename: str) -> str:
    """
    获取文件扩展名（小写）
    
    Args:
        filename: 文件名
        
    Returns:
        扩展名（包含点）
    """
    if '.' in filename:
        return '.' + filename.rsplit('.', 1)[-1].lower()
    return ''


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小
    
    Args:
        size_bytes: 字节数
        
    Returns:
        格式化后的字符串
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


def truncate_string(s: str, max_length: int, suffix: str = "...") -> str:
    """
    截断字符串
    
    Args:
        s: 原始字符串
        max_length: 最大长度
        suffix: 后缀
        
    Returns:
        截断后的字符串
    """
    if len(s) <= max_length:
        return s
    return s[:max_length - len(suffix)] + suffix


def validate_coordinate_range(value: float, min_val: float, max_val: float) -> bool:
    """
    验证坐标值是否在有效范围内
    
    Args:
        value: 坐标值
        min_val: 最小值
        max_val: 最大值
        
    Returns:
        是否有效
    """
    return min_val <= value <= max_val

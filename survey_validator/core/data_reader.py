"""数据读取模块 - 支持多种测量数据格式"""
import csv
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Callable
import pandas as pd

from models.survey_data import SurveyData, SurveyPoint
from utils.exceptions import FileReadError, DataFormatError
from utils.helpers import detect_encoding, parse_coordinate, get_file_extension
from config.settings import get_settings


class FormatDetector:
    """格式检测器 - 自动识别不同设备的数据格式"""
    
    # 常见列名映射
    COLUMN_MAPPINGS = {
        # 点号
        "point_id": ["点号", "点名", "point", "id", "name", "pt", "pointid", "point_id", "point name", "pt id"],
        # X坐标（东坐标）
        "x": ["x", "东坐标", "east", "e", "东距", "eastings", "coord_x", "x坐标"],
        # Y坐标（北坐标）
        "y": ["y", "北坐标", "north", "n", "北距", "northings", "coord_y", "y坐标"],
        # 高程
        "elevation": ["高程", "h", "z", "elevation", "height", "elev", "高程值", "高差", "level"],
        # 代码
        "code": ["代码", "code", "特征码", "feature", "type", "类别", "分类"],
        # 描述
        "description": ["描述", "description", "备注", "note", "comment", "说明"],
    }
    
    # 常见分隔符
    DELIMITERS = [',', '\t', ';', '|', ' ']
    
    @classmethod
    def detect_format(cls, file_path: str, sample_lines: int = 10) -> Dict[str, Any]:
        """
        检测文件格式
        
        Returns:
            包含格式信息的字典
        """
        settings = get_settings()
        encoding = detect_encoding(file_path, settings.fallback_encodings)
        
        try:
            with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                lines = []
                for i, line in enumerate(f):
                    if i >= sample_lines + 20:  # 多读一些以跳过可能的标题
                        break
                    lines.append(line.strip())
        except Exception as e:
            raise FileReadError(f"无法读取文件: {str(e)}", file_path)
        
        # 检测分隔符
        delimiter = cls._detect_delimiter(lines)
        
        # 检测是否有标题行
        has_header, header_line_idx = cls._detect_header(lines, delimiter)
        
        # 检测列映射
        column_mapping = {}
        if has_header:
            column_mapping = cls._detect_column_mapping(lines[header_line_idx], delimiter)
        else:
            # 无标题行时，尝试按位置推断
            column_mapping = cls._infer_column_mapping(lines, delimiter)
        
        # 检测数据起始行
        data_start_line = header_line_idx + 1 if has_header else cls._find_data_start(lines)
        
        return {
            "encoding": encoding,
            "delimiter": delimiter,
            "has_header": has_header,
            "header_line_idx": header_line_idx if has_header else -1,
            "data_start_line": data_start_line,
            "column_mapping": column_mapping,
            "file_extension": get_file_extension(file_path)
        }
    
    @classmethod
    def _detect_delimiter(cls, lines: List[str]) -> str:
        """检测分隔符"""
        # 过滤空行和注释行
        data_lines = [l for l in lines if l and not l.startswith('#') 
                     and not l.startswith('//')]
        
        if not data_lines:
            return ','
        
        # 统计各分隔符出现频率
        delimiter_counts = {}
        for delimiter in cls.DELIMITERS:
            counts = []
            for line in data_lines[:5]:  # 检查前5行
                counts.append(line.count(delimiter))
            # 如果每行出现次数一致且大于0，认为是有效分隔符
            if len(set(counts)) == 1 and counts[0] > 0:
                delimiter_counts[delimiter] = counts[0]
        
        # 返回出现次数最多的分隔符
        if delimiter_counts:
            return max(delimiter_counts.items(), key=lambda x: x[1])[0]
        
        # 默认使用逗号
        return ','
    
    @classmethod
    def _detect_header(cls, lines: List[str], delimiter: str) -> Tuple[bool, int]:
        """检测是否有标题行"""
        for i, line in enumerate(lines[:10]):  # 检查前10行
            if not line or line.startswith('#') or line.startswith('//'):
                continue
            
            parts = [p.strip().lower() for p in line.split(delimiter)]
            
            # 检查是否包含常见的列名关键词
            header_keywords = []
            for keywords in cls.COLUMN_MAPPINGS.values():
                header_keywords.extend(keywords)
            
            # 如果一行中包含多个关键词，认为是标题行
            matches = sum(1 for p in parts if any(kw in p for kw in header_keywords))
            if matches >= 2:  # 至少匹配2个关键词
                return True, i
            
            # 检查是否包含中文字符（可能是中文标题）
            if any('\u4e00' <= ch <= '\u9fff' for ch in line):
                return True, i
        
        return False, -1
    
    @classmethod
    def _detect_column_mapping(cls, header_line: str, delimiter: str) -> Dict[str, int]:
        """检测列映射关系"""
        columns = [c.strip().lower() for c in header_line.split(delimiter)]
        mapping = {}
        
        for field_name, possible_names in cls.COLUMN_MAPPINGS.items():
            for idx, col in enumerate(columns):
                if any(name.lower() in col for name in possible_names):
                    mapping[field_name] = idx
                    break
        
        return mapping
    
    @classmethod
    def _infer_column_mapping(cls, lines: List[str], delimiter: str) -> Dict[str, int]:
        """无标题行时推断列映射"""
        # 过滤有效数据行
        data_lines = [l for l in lines if l and not l.startswith('#') 
                     and not l.startswith('//')]
        
        if not data_lines:
            return {}
        
        # 尝试解析第一行数据
        first_line = data_lines[0]
        parts = first_line.split(delimiter)
        
        mapping = {}
        
        # 尝试识别各列的数据类型
        for idx, part in enumerate(parts):
            part = part.strip()
            
            # 尝试解析为数字
            try:
                float(part)
                # 如果是数字，可能是坐标或高程
                if "x" not in mapping:
                    mapping["x"] = idx
                elif "y" not in mapping:
                    mapping["y"] = idx
                elif "elevation" not in mapping:
                    mapping["elevation"] = idx
                continue
            except ValueError:
                pass
            
            # 如果不是数字，可能是点号或代码
            if "point_id" not in mapping:
                mapping["point_id"] = idx
            elif "code" not in mapping:
                mapping["code"] = idx
        
        return mapping
    
    @classmethod
    def _find_data_start(cls, lines: List[str]) -> int:
        """查找数据起始行"""
        for i, line in enumerate(lines):
            if line and not line.startswith('#') and not line.startswith('//'):
                return i
        return 0


class DataReader:
    """数据读取器"""
    
    def __init__(self):
        self.settings = get_settings()
    
    def read_file(self, file_path: str, 
                  format_hint: Optional[Dict] = None) -> SurveyData:
        """
        读取测量数据文件
        
        Args:
            file_path: 文件路径
            format_hint: 格式提示（可选）
            
        Returns:
            SurveyData对象
        """
        path = Path(file_path)
        if not path.exists():
            raise FileReadError("文件不存在", file_path)
        
        # 检测格式
        if format_hint is None:
            format_info = FormatDetector.detect_format(file_path)
        else:
            format_info = format_hint
        
        # 根据文件扩展名选择读取方法
        ext = format_info.get("file_extension", path.suffix.lower())
        
        if ext in ['.csv']:
            return self._read_csv(file_path, format_info)
        elif ext in ['.txt', '.dat', '']:
            return self._read_delimited(file_path, format_info)
        else:
            # 尝试通用读取
            return self._read_delimited(file_path, format_info)
    
    def _read_csv(self, file_path: str, format_info: Dict) -> SurveyData:
        """读取CSV文件"""
        try:
            df = pd.read_csv(
                file_path,
                encoding=format_info["encoding"],
                delimiter=format_info.get("delimiter", ','),
                header=format_info["header_line_idx"] if format_info["has_header"] else None,
                skipinitialspace=True,
                on_bad_lines='warn'
            )
            return self._dataframe_to_survey_data(df, file_path, format_info)
        except Exception as e:
            raise FileReadError(f"CSV读取失败: {str(e)}", file_path)
    
    def _read_delimited(self, file_path: str, format_info: Dict) -> SurveyData:
        """读取分隔符分隔的文件"""
        encoding = format_info["encoding"]
        delimiter = format_info.get("delimiter", ',')
        data_start = format_info.get("data_start_line", 0)
        column_mapping = format_info.get("column_mapping", {})
        
        points = []
        raw_lines = []
        
        try:
            with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                lines = f.readlines()
                raw_lines = [l.strip() for l in lines]
        except Exception as e:
            raise FileReadError(f"文件读取失败: {str(e)}", file_path)
        
        # 解析每一行
        for line_idx, line in enumerate(lines[data_start:], start=data_start + 1):
            line = line.strip()
            
            # 跳过空行和注释
            if not line or line.startswith('#') or line.startswith('//'):
                continue
            
            try:
                point = self._parse_line(line, line_idx, column_mapping, delimiter)
                if point:
                    points.append(point)
            except Exception as e:
                # 记录解析错误但继续处理
                print(f"警告: 第 {line_idx} 行解析失败: {e}")
                continue
        
        survey_data = SurveyData(
            file_name=Path(file_path).name,
            file_path=file_path,
            file_format=format_info.get("file_extension", ".txt"),
            points=points,
            encoding=encoding,
            raw_lines=raw_lines
        )
        
        return survey_data
    
    def _parse_line(self, line: str, line_number: int, 
                    column_mapping: Dict[str, int], delimiter: str) -> Optional[SurveyPoint]:
        """解析单行数据"""
        parts = [p.strip() for p in line.split(delimiter)]
        
        if len(parts) < 3:
            return None
        
        # 获取列索引
        point_id_idx = column_mapping.get("point_id", 0)
        x_idx = column_mapping.get("x", 1)
        y_idx = column_mapping.get("y", 2)
        elevation_idx = column_mapping.get("elevation", 3 if len(parts) > 3 else 2)
        code_idx = column_mapping.get("code")
        desc_idx = column_mapping.get("description")
        
        # 提取数据
        try:
            point_id = parts[point_id_idx] if point_id_idx < len(parts) else f"P{line_number}"
            x = parse_coordinate(parts[x_idx]) if x_idx < len(parts) else None
            y = parse_coordinate(parts[y_idx]) if y_idx < len(parts) else None
            elevation = parse_coordinate(parts[elevation_idx]) if elevation_idx < len(parts) else 0.0
            
            if x is None or y is None:
                return None
            
            code = parts[code_idx] if code_idx is not None and code_idx < len(parts) else None
            description = parts[desc_idx] if desc_idx is not None and desc_idx < len(parts) else None
            
            return SurveyPoint(
                point_id=str(point_id),
                x=float(x),
                y=float(y),
                elevation=float(elevation) if elevation else 0.0,
                code=code,
                description=description,
                raw_data=line,
                line_number=line_number
            )
        except (ValueError, IndexError) as e:
            raise DataFormatError(f"数据格式错误: {str(e)}", line_number)
    
    def _dataframe_to_survey_data(self, df: pd.DataFrame, file_path: str, 
                                   format_info: Dict) -> SurveyData:
        """将DataFrame转换为SurveyData"""
        column_mapping = format_info.get("column_mapping", {})
        points = []
        
        for idx, row in df.iterrows():
            try:
                point = self._row_to_point(row, column_mapping, idx + 2)  # +2 for header and 0-index
                if point:
                    points.append(point)
            except Exception as e:
                print(f"警告: 第 {idx + 2} 行转换失败: {e}")
                continue
        
        return SurveyData(
            file_name=Path(file_path).name,
            file_path=file_path,
            file_format=".csv",
            points=points,
            encoding=format_info["encoding"],
            raw_lines=[]
        )
    
    def _row_to_point(self, row: pd.Series, column_mapping: Dict[str, int], 
                      line_number: int) -> Optional[SurveyPoint]:
        """将DataFrame行转换为SurveyPoint"""
        # 如果没有列映射，使用列名直接匹配
        if not column_mapping:
            return SurveyPoint.from_dict(row.to_dict())
        
        # 使用列映射提取数据
        values = row.values if hasattr(row, 'values') else list(row)
        
        point_id_idx = column_mapping.get("point_id", 0)
        x_idx = column_mapping.get("x", 1)
        y_idx = column_mapping.get("y", 2)
        elevation_idx = column_mapping.get("elevation", 3 if len(values) > 3 else 2)
        code_idx = column_mapping.get("code")
        desc_idx = column_mapping.get("description")
        
        try:
            point_id = str(values[point_id_idx]) if point_id_idx < len(values) else f"P{line_number}"
            x = parse_coordinate(values[x_idx]) if x_idx < len(values) else None
            y = parse_coordinate(values[y_idx]) if y_idx < len(values) else None
            elevation = parse_coordinate(values[elevation_idx]) if elevation_idx < len(values) else 0.0
            
            if x is None or y is None:
                return None
            
            code = str(values[code_idx]) if code_idx is not None and code_idx < len(values) else None
            description = str(values[desc_idx]) if desc_idx is not None and desc_idx < len(values) else None
            
            return SurveyPoint(
                point_id=point_id,
                x=float(x),
                y=float(y),
                elevation=float(elevation) if elevation else 0.0,
                code=code,
                description=description,
                line_number=line_number
            )
        except (ValueError, IndexError) as e:
            raise DataFormatError(f"数据转换错误: {str(e)}", line_number)
    
    def read_multiple_files(self, file_paths: List[str]) -> List[SurveyData]:
        """批量读取多个文件"""
        results = []
        for file_path in file_paths:
            try:
                survey_data = self.read_file(file_path)
                results.append(survey_data)
            except Exception as e:
                print(f"错误: 无法读取文件 {file_path}: {e}")
                continue
        return results

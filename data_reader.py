import pandas as pd
import numpy as np
import os
import re
from typing import List, Dict, Tuple, Optional
from config import REQUIRED_FIELDS, FILE_FORMATS, ERROR_CODES


class DataReader:
    """测量数据读取器，支持多种格式的自动识别与解析"""
    
    def __init__(self):
        self.supported_extensions = ['.txt', '.dat', '.csv']
        self.field_mapping = {}
        
    def read_file(self, file_path: str) -> Tuple[Optional[pd.DataFrame], List[Dict]]:
        """
        读取测量数据文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            Tuple[DataFrame, List[Dict]]: 数据框和错误列表
        """
        errors = []
        
        if not os.path.exists(file_path):
            errors.append({
                "code": "E008",
                "message": f"文件不存在: {file_path}",
                "level": "error"
            })
            return None, errors
            
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext not in self.supported_extensions:
            errors.append({
                "code": "E007",
                "message": f"不支持的文件格式: {ext}",
                "level": "error"
            })
            return None, errors
        
        try:
            if ext == '.csv':
                df, read_errors = self._read_csv(file_path)
            else:
                df, read_errors = self._read_txt_dat(file_path)
            
            errors.extend(read_errors)
            
            if df is not None and not df.empty:
                df, mapping_errors = self._map_fields(df)
                errors.extend(mapping_errors)
                
            return df, errors
            
        except Exception as e:
            errors.append({
                "code": "E008",
                "message": f"文件读取失败: {str(e)}",
                "level": "error"
            })
            return None, errors
    
    def _read_csv(self, file_path: str) -> Tuple[Optional[pd.DataFrame], List[Dict]]:
        """读取CSV格式文件"""
        errors = []
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16']
        
        for encoding in encodings:
            try:
                df = pd.read_csv(file_path, encoding=encoding)
                return df, errors
            except UnicodeDecodeError:
                continue
            except Exception as e:
                errors.append({
                    "code": "E008",
                    "message": f"CSV解析错误: {str(e)}",
                    "level": "error"
                })
                return None, errors
        
        errors.append({
            "code": "E008",
            "message": "无法识别文件编码",
            "level": "error"
        })
        return None, errors
    
    def _read_txt_dat(self, file_path: str) -> Tuple[Optional[pd.DataFrame], List[Dict]]:
        """读取TXT/DAT格式文件（全站仪导出格式）"""
        errors = []
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    lines = f.readlines()
                break
            except UnicodeDecodeError:
                continue
            except Exception as e:
                errors.append({
                    "code": "E008",
                    "message": f"文件读取错误: {str(e)}",
                    "level": "error"
                })
                return None, errors
        else:
            errors.append({
                "code": "E008",
                "message": "无法识别文件编码",
                "level": "error"
            })
            return None, errors
        
        delimiter = self._detect_delimiter(lines)
        
        data_lines = []
        header = None
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line or line.startswith('#') or line.startswith('//'):
                continue
            
            parts = re.split(delimiter, line)
            parts = [p.strip() for p in parts if p.strip()]
            
            if not parts:
                continue
            
            if i == 0 and self._is_header(parts):
                header = parts
                continue
            
            data_lines.append(parts)
        
        if not data_lines:
            errors.append({
                "code": "E007",
                "message": "文件中未找到有效数据",
                "level": "error"
            })
            return None, errors
        
        max_cols = max(len(row) for row in data_lines)
        
        if header and len(header) >= max_cols:
            df = pd.DataFrame(data_lines, columns=header[:max_cols])
        else:
            if header:
                for row in data_lines:
                    while len(row) < len(header):
                        row.append('')
            df = pd.DataFrame(data_lines)
        
        return df, errors
    
    def _detect_delimiter(self, lines: List[str]) -> str:
        """检测分隔符"""
        delimiters = [',', '\t', ' ', ';', '|']
        delimiter_counts = {d: 0 for d in delimiters}
        
        for line in lines[:10]:
            line = line.strip()
            if not line:
                continue
            for d in delimiters:
                delimiter_counts[d] += line.count(d)
        
        max_count = max(delimiter_counts.values())
        if max_count > 0:
            for d, count in delimiter_counts.items():
                if count == max_count:
                    return d
        
        return r'\s+'
    
    def _is_header(self, parts: List[str]) -> bool:
        """判断是否为表头行"""
        numeric_count = 0
        for part in parts:
            try:
                float(part)
                numeric_count += 1
            except ValueError:
                pass
        
        return numeric_count < len(parts) * 0.5
    
    def _map_fields(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict]]:
        """映射字段名称到标准字段"""
        errors = []
        self.field_mapping = {}
        
        df_columns_lower = {col.lower().strip(): col for col in df.columns}
        
        for standard_field, config in REQUIRED_FIELDS.items():
            found = False
            for alias in config["aliases"]:
                alias_lower = alias.lower()
                if alias_lower in df_columns_lower:
                    original_col = df_columns_lower[alias_lower]
                    if original_col != standard_field:
                        df = df.rename(columns={original_col: standard_field})
                    self.field_mapping[standard_field] = original_col
                    found = True
                    break
            
            if not found:
                for col in df.columns:
                    if alias_lower in col.lower():
                        df = df.rename(columns={col: standard_field})
                        self.field_mapping[standard_field] = col
                        found = True
                        break
        
        return df, errors
    
    def read_multiple_files(self, file_paths: List[str]) -> Tuple[Optional[pd.DataFrame], List[Dict]]:
        """批量读取多个文件"""
        all_errors = []
        all_dfs = []
        
        for file_path in file_paths:
            df, errors = self.read_file(file_path)
            all_errors.extend(errors)
            if df is not None:
                df['_source_file'] = os.path.basename(file_path)
                all_dfs.append(df)
        
        if all_dfs:
            combined_df = pd.concat(all_dfs, ignore_index=True)
            return combined_df, all_errors
        
        return None, all_errors
    
    def get_field_mapping(self) -> Dict[str, str]:
        """获取字段映射关系"""
        return self.field_mapping


def convert_to_numeric(df: pd.DataFrame, columns: List[str]) -> Tuple[pd.DataFrame, List[Dict]]:
    """将指定列转换为数值类型"""
    errors = []
    
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
            invalid_count = df[col].isna().sum()
            if invalid_count > 0:
                errors.append({
                    "code": "E010",
                    "message": f"列 '{col}' 中有 {invalid_count} 个无效数值",
                    "level": "warning"
                })
    
    return df, errors

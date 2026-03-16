import pandas as pd
import numpy as np
import os
import re


class SurveyDataReader:
    COMMON_FIELD_MAPPINGS = {
        'point_id': ['点号', '点名', 'point', 'point_id', 'pt', 'id', 'name', '编号'],
        'x': ['x', 'x坐标', 'northing', '北坐标', '横坐标'],
        'y': ['y', 'y坐标', 'easting', '东坐标', '纵坐标'],
        'z': ['z', 'z坐标', '高程', 'h', 'height', 'elevation'],
        'code': ['编码', 'code', '属性', 'feature', 'fcode'],
        'remark': ['备注', 'remark', 'note', '注释']
    }

    def __init__(self):
        pass

    def read_file(self, file_path):
        """读取测量数据文件，自动识别格式"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        file_ext = os.path.splitext(file_path)[1].lower()
        
        try:
            if file_ext in ['.csv']:
                return self._read_csv(file_path)
            elif file_ext in ['.txt', '.dat']:
                return self._read_txt_dat(file_path)
            else:
                raise ValueError(f"不支持的文件格式: {file_ext}")
        except Exception as e:
            raise RuntimeError(f"读取文件失败: {str(e)}")

    def _read_csv(self, file_path):
        """读取CSV格式文件"""
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16']
        
        for encoding in encodings:
            try:
                df = pd.read_csv(file_path, encoding=encoding, low_memory=False)
                if len(df.columns) > 1:
                    break
            except:
                continue
        else:
            df = pd.read_csv(file_path, encoding='gbk', errors='ignore')
        
        return self._auto_map_fields(df)

    def _read_txt_dat(self, file_path):
        """读取TXT/DAT格式文件（全站仪格式）"""
        content = self._read_with_encoding(file_path)
        lines = content.strip().split('\n')
        
        if not lines:
            raise ValueError("文件内容为空")
        
        first_line = lines[0].strip()
        delimiter = self._detect_delimiter(first_line)
        
        has_header = self._has_header_line(first_line)
        
        if has_header:
            df = pd.read_csv(file_path, sep=delimiter, encoding=self._detect_encoding(file_path), 
                           skipinitialspace=True)
        else:
            df = pd.read_csv(file_path, sep=delimiter, encoding=self._detect_encoding(file_path),
                           header=None, skipinitialspace=True)
            df = self._guess_columns(df)
        
        return self._auto_map_fields(df)

    def _read_with_encoding(self, file_path):
        """尝试多种编码读取文件"""
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16', 'ascii']
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except:
                continue
        with open(file_path, 'r', encoding='gbk', errors='ignore') as f:
            return f.read()

    def _detect_encoding(self, file_path):
        """检测文件编码"""
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16']
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    f.readline()
                    return encoding
            except:
                continue
        return 'gbk'

    def _detect_delimiter(self, line):
        """检测分隔符"""
        delimiters = [',', '\t', ';', ' ', '|']
        counts = {d: line.count(d) for d in delimiters}
        return max(counts, key=counts.get)

    def _has_header_line(self, line):
        """判断第一行是否是表头"""
        has_chinese = bool(re.search('[\u4e00-\u9fff]', line))
        has_text = bool(re.search('[a-zA-Z]', line))
        has_numbers = bool(re.search(r'\d', line))
        return (has_chinese or has_text) and not has_numbers

    def _guess_columns(self, df):
        """猜测无表头数据的列含义"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        n_cols = len(df.columns)
        
        new_names = []
        for i, col in enumerate(df.columns):
            col_data = df[col]
            if pd.api.types.is_numeric_dtype(col_data):
                if len(new_names) == 0 and col_data.nunique() == len(col_data):
                    new_names.append('point_id')
                elif 'x' not in new_names:
                    new_names.append('x')
                elif 'y' not in new_names:
                    new_names.append('y')
                elif 'z' not in new_names:
                    new_names.append('z')
                else:
                    new_names.append(f'col_{i}')
            else:
                if 'point_id' not in new_names:
                    new_names.append('point_id')
                else:
                    new_names.append(f'col_{i}')
        
        df.columns = new_names
        return df

    def _auto_map_fields(self, df):
        """自动映射字段到标准名称"""
        df = df.copy()
        original_columns = list(df.columns)
        
        mapped = {}
        for std_field, aliases in self.COMMON_FIELD_MAPPINGS.items():
            for col in original_columns:
                col_lower = str(col).lower().strip()
                for alias in aliases:
                    alias_lower = str(alias).lower().strip()
                    if alias_lower == col_lower or col_lower in alias_lower or alias_lower in col_lower:
                        if std_field not in mapped:
                            mapped[std_field] = str(col)
                            break
        
        rename_dict = {v: k for k, v in mapped.items()}
        df = df.rename(columns=rename_dict)
        
        for col in ['point_id', 'x', 'y', 'z']:
            if col not in df.columns:
                df[col] = np.nan
        
        df['point_id'] = df['point_id'].astype(str)
        df['x'] = pd.to_numeric(df['x'], errors='coerce')
        df['y'] = pd.to_numeric(df['y'], errors='coerce')
        df['z'] = pd.to_numeric(df['z'], errors='coerce')
        
        return df[['point_id', 'x', 'y', 'z'] + [c for c in df.columns if c not in ['point_id', 'x', 'y', 'z']]]


def batch_read_files(file_paths):
    """批量读取多个文件"""
    results = []
    errors = []
    
    for file_path in file_paths:
        try:
            reader = SurveyDataReader()
            df = reader.read_file(file_path)
            results.append({
                'file_path': file_path,
                'data': df,
                'success': True
            })
        except Exception as e:
            errors.append({
                'file_path': file_path,
                'error': str(e),
                'success': False
            })
    
    return results, errors

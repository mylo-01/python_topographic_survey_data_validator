import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from config import (
    SURVEY_GRADES, DISTANCE_RULES, REQUIRED_FIELDS, 
    DEFAULT_COORDINATE_BOUNDS, ERROR_CODES
)


@dataclass
class ValidationResult:
    """验证结果数据类"""
    is_valid: bool
    errors: List[Dict] = field(default_factory=list)
    warnings: List[Dict] = field(default_factory=list)
    statistics: Dict = field(default_factory=dict)


class SurveyDataValidator:
    """测量数据验证器，依据GB 50026-2020标准"""
    
    def __init__(self, survey_grade: str = "二级", 
                 coordinate_bounds: Dict = None):
        """
        初始化验证器
        
        Args:
            survey_grade: 测量等级（一级/二级）
            coordinate_bounds: 坐标范围边界
        """
        self.survey_grade = survey_grade
        self.coordinate_bounds = coordinate_bounds or DEFAULT_COORDINATE_BOUNDS.copy()
        self.grade_config = SURVEY_GRADES.get(survey_grade, SURVEY_GRADES["二级"])
        
    def validate(self, df: pd.DataFrame) -> ValidationResult:
        """
        执行完整验证
        
        Args:
            df: 测量数据DataFrame
            
        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult(is_valid=True)
        
        df = df.copy()
        df = df.reset_index(drop=True)
        df['_row_number'] = range(1, len(df) + 1)
        
        self._validate_completeness(df, result)
        self._validate_coordinate_bounds(df, result)
        self._validate_adjacent_distance(df, result)
        self._validate_closure(df, result)
        self._validate_duplicate_points(df, result)
        
        result.is_valid = len(result.errors) == 0
        
        result.statistics = self._calculate_statistics(df)
        
        return result
    
    def _validate_completeness(self, df: pd.DataFrame, result: ValidationResult):
        """验证数据完整性"""
        for field_name, config in REQUIRED_FIELDS.items():
            if field_name not in df.columns:
                result.errors.append({
                    "code": "E001" if field_name == "point_id" else "E002",
                    "message": f"缺少必填字段: {config['description']} ({field_name})",
                    "level": "error",
                    "field": field_name,
                    "reference": "GB 50026-2020 第4.1.3条"
                })
                continue
            
            missing_mask = df[field_name].isna() | (df[field_name].astype(str).str.strip() == '')
            missing_rows = df[missing_mask]['_row_number'].tolist()
            
            if missing_rows:
                level = "error" if field_name in ["point_id", "x_coord", "y_coord"] else "warning"
                code = "E001" if field_name == "point_id" else ("E002" if field_name in ["x_coord", "y_coord"] else "E003")
                result.errors.append({
                    "code": code,
                    "message": f"字段 '{config['description']}' 在第 {missing_rows[:10]} 行缺失",
                    "level": level,
                    "field": field_name,
                    "rows": missing_rows,
                    "reference": "GB 50026-2020 第4.1.3条"
                })
    
    def _validate_coordinate_bounds(self, df: pd.DataFrame, result: ValidationResult):
        """验证坐标范围"""
        for coord_type in ['x_coord', 'y_coord']:
            if coord_type not in df.columns:
                continue
                
            coord_min = self.coordinate_bounds.get(f'{coord_type[0]}_min', -float('inf'))
            coord_max = self.coordinate_bounds.get(f'{coord_type[0]}_max', float('inf'))
            
            numeric_coords = pd.to_numeric(df[coord_type], errors='coerce')
            
            out_of_bounds = df[
                (numeric_coords < coord_min) | (numeric_coords > coord_max)
            ]['_row_number'].tolist()
            
            if out_of_bounds:
                coord_name = "X坐标" if coord_type == "x_coord" else "Y坐标"
                result.warnings.append({
                    "code": "E004",
                    "message": f"{coord_name}超出测区范围[{coord_min}, {coord_max}]，涉及第 {out_of_bounds[:10]} 行",
                    "level": "warning",
                    "field": coord_type,
                    "rows": out_of_bounds,
                    "reference": "项目测区边界设置"
                })
    
    def _validate_adjacent_distance(self, df: pd.DataFrame, result: ValidationResult):
        """验证相邻点距离"""
        if 'x_coord' not in df.columns or 'y_coord' not in df.columns:
            return
        
        x_coords = pd.to_numeric(df['x_coord'], errors='coerce')
        y_coords = pd.to_numeric(df['y_coord'], errors='coerce')
        
        min_dist = DISTANCE_RULES['min_distance']
        max_dist = DISTANCE_RULES['max_distance']
        
        close_pairs = []
        far_pairs = []
        
        for i in range(len(df) - 1):
            x1, y1 = x_coords.iloc[i], y_coords.iloc[i]
            x2, y2 = x_coords.iloc[i + 1], y_coords.iloc[i + 1]
            
            if pd.isna(x1) or pd.isna(y1) or pd.isna(x2) or pd.isna(y2):
                continue
            
            distance = np.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
            
            row1 = df['_row_number'].iloc[i]
            row2 = df['_row_number'].iloc[i + 1]
            
            if distance < min_dist:
                close_pairs.append((row1, row2, distance))
            elif distance > max_dist:
                far_pairs.append((row1, row2, distance))
        
        if close_pairs:
            result.warnings.append({
                "code": "E005",
                "message": f"发现 {len(close_pairs)} 对相邻点距离小于{min_dist}m",
                "level": "warning",
                "details": close_pairs[:10],
                "suggestion": DISTANCE_RULES['min_warning'],
                "reference": "GB 50026-2020 第4.2.4条"
            })
        
        if far_pairs:
            result.warnings.append({
                "code": "E005",
                "message": f"发现 {len(far_pairs)} 对相邻点距离大于{max_dist}m",
                "level": "warning",
                "details": far_pairs[:10],
                "suggestion": DISTANCE_RULES['max_warning'],
                "reference": "GB 50026-2020 第4.2.4条"
            })
    
    def _validate_closure(self, df: pd.DataFrame, result: ValidationResult):
        """验证闭合差精度"""
        if 'elevation' not in df.columns:
            return
        
        elevations = pd.to_numeric(df['elevation'], errors='coerce')
        
        if elevations.isna().all():
            return
        
        if len(df) < 3:
            return
        
        first_point = df.iloc[0]
        last_point = df.iloc[-1]
        
        first_id = str(first_point.get('point_id', '')).strip().upper()
        last_id = str(last_point.get('point_id', '')).strip().upper()
        
        is_closed = False
        if first_id and last_id and first_id == last_id:
            is_closed = True
        elif len(df) >= 2:
            x1 = pd.to_numeric(first_point.get('x_coord'), errors='coerce')
            y1 = pd.to_numeric(first_point.get('y_coord'), errors='coerce')
            x2 = pd.to_numeric(last_point.get('x_coord'), errors='coerce')
            y2 = pd.to_numeric(last_point.get('y_coord'), errors='coerce')
            
            if not (pd.isna(x1) or pd.isna(y1) or pd.isna(x2) or pd.isna(y2)):
                dist = np.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                if dist < 0.01:
                    is_closed = True
        
        if is_closed:
            first_elev = elevations.iloc[0]
            last_elev = elevations.iloc[-1]
            
            if not (pd.isna(first_elev) or pd.isna(last_elev)):
                closure_error = abs(last_elev - first_elev)
                tolerance = self.grade_config['closure_tolerance']
                
                if closure_error > tolerance:
                    result.errors.append({
                        "code": "E006",
                        "message": f"闭合差 {closure_error*1000:.2f}mm 超出{self.survey_grade}容许值 ±{tolerance*1000:.0f}mm",
                        "level": "error",
                        "closure_error": closure_error,
                        "tolerance": tolerance,
                        "reference": self.grade_config['reference'],
                        "suggestion": f"建议检查高程测量数据，或重新测量闭合路线"
                    })
                else:
                    result.statistics['closure_valid'] = True
                    result.statistics['closure_error_mm'] = closure_error * 1000
                    result.statistics['tolerance_mm'] = tolerance * 1000
    
    def _validate_duplicate_points(self, df: pd.DataFrame, result: ValidationResult):
        """验证重复点号"""
        if 'point_id' not in df.columns:
            return
        
        point_ids = df['point_id'].astype(str).str.strip()
        point_ids = point_ids.replace('', np.nan)
        
        duplicates = df[point_ids.duplicated(keep=False) & ~point_ids.isna()]
        
        if not duplicates.empty:
            dup_groups = duplicates.groupby('point_id')['_row_number'].apply(list).to_dict()
            
            for point_id, rows in dup_groups.items():
                if len(rows) > 1:
                    result.warnings.append({
                        "code": "E009",
                        "message": f"点号 '{point_id}' 重复出现，涉及第 {rows} 行",
                        "level": "warning",
                        "point_id": point_id,
                        "rows": rows,
                        "suggestion": "请核实是否为同一测点的多次测量，如是请合并数据"
                    })
    
    def _calculate_statistics(self, df: pd.DataFrame) -> Dict:
        """计算数据统计信息"""
        stats = {
            "total_points": len(df),
            "survey_grade": self.survey_grade,
            "grade_description": self.grade_config['description']
        }
        
        if 'x_coord' in df.columns:
            x_coords = pd.to_numeric(df['x_coord'], errors='coerce')
            stats['x_range'] = (float(x_coords.min()), float(x_coords.max()))
        
        if 'y_coord' in df.columns:
            y_coords = pd.to_numeric(df['y_coord'], errors='coerce')
            stats['y_range'] = (float(y_coords.min()), float(y_coords.max()))
        
        if 'elevation' in df.columns:
            elevations = pd.to_numeric(df['elevation'], errors='coerce')
            stats['elevation_range'] = (float(elevations.min()), float(elevations.max()))
            stats['elevation_count'] = int(elevations.notna().sum())
        
        return stats
    
    def set_coordinate_bounds(self, x_min: float, x_max: float, 
                              y_min: float, y_max: float):
        """设置坐标范围边界"""
        self.coordinate_bounds = {
            'x_min': x_min, 'x_max': x_max,
            'y_min': y_min, 'y_max': y_max
        }
    
    def set_survey_grade(self, grade: str):
        """设置测量等级"""
        if grade in SURVEY_GRADES:
            self.survey_grade = grade
            self.grade_config = SURVEY_GRADES[grade]

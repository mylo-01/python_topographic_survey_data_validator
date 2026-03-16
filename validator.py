import pandas as pd
import numpy as np
from datetime import datetime


class SurveyValidator:
    GB_STANDARD = "GB 50026-2020"
    
    CLOSURE_TOLERANCES = {
        '一级': 5.0,
        '二级': 10.0
    }
    
    DISTANCE_THRESHOLDS = {
        'min': 0.1,
        'max': 100.0
    }
    
    def __init__(self):
        self.validation_results = []
        self.summary = {}
    
    def validate_all(self, df, project_bounds=None, survey_level='二级'):
        """执行所有验证"""
        self.validation_results = []
        df = df.copy()
        
        required_fields = ['point_id', 'x', 'y', 'z']
        for field in required_fields:
            if field not in df.columns:
                raise ValueError(f"缺少必填字段: {field}")
        
        self._validate_data_completeness(df)
        self._validate_coordinate_range(df, project_bounds)
        self._validate_adjacent_distance(df)
        self._validate_closure_error(df, survey_level)
        
        self._generate_summary(df)
        
        return {
            'results': self.validation_results,
            'summary': self.summary,
            'data': df
        }
    
    def _add_result(self, level, rule, description, suggestion, point_ids=None, value=None, limit=None, article=None):
        """添加验证结果"""
        result = {
            'timestamp': datetime.now().isoformat(),
            'level': level,
            'rule': rule,
            'standard': self.GB_STANDARD,
            'article': article,
            'description': description,
            'suggestion': suggestion,
            'point_ids': point_ids if point_ids else [],
            'value': value,
            'limit': limit
        }
        self.validation_results.append(result)
    
    def _validate_data_completeness(self, df):
        """数据完整性验证"""
        total_points = len(df)
        
        missing_point_id = df['point_id'].isna() | (df['point_id'] == 'nan') | (df['point_id'] == '')
        missing_x = df['x'].isna()
        missing_y = df['y'].isna()
        missing_z = df['z'].isna()
        
        missing_any = missing_point_id | missing_x | missing_y | missing_z
        
        if missing_any.any():
            missing_points = df[missing_any]['point_id'].tolist()
            self._add_result(
                level='error',
                rule='数据完整性验证',
                description=f"共发现 {missing_any.sum()} 个点存在字段缺失",
                suggestion="检查原始测量数据，补全缺失的点号、坐标或高程值",
                point_ids=missing_points,
                article="4.1.1"
            )
        
        duplicate_ids = df[df.duplicated('point_id', keep=False)]['point_id'].unique()
        if len(duplicate_ids) > 0:
            self._add_result(
                level='warning',
                rule='重复点号检测',
                description=f"发现 {len(duplicate_ids)} 个重复点号",
                suggestion="修改重复的点号，确保每个点具有唯一标识",
                point_ids=list(duplicate_ids),
                article="4.1.3"
            )
    
    def _validate_coordinate_range(self, df, project_bounds=None):
        """坐标范围验证"""
        if project_bounds is None:
            return
        
        x_min, x_max = project_bounds.get('x', (None, None))
        y_min, y_max = project_bounds.get('y', (None, None))
        
        out_of_bounds = []
        
        if x_min is not None:
            out_of_x_min = df[df['x'] < x_min]['point_id'].tolist()
            if out_of_x_min:
                out_of_bounds.extend(out_of_x_min)
                self._add_result(
                    level='warning',
                    rule='坐标范围验证',
                    description=f"{len(out_of_x_min)} 个点X坐标小于最小值 {x_min}",
                    suggestion="检查坐标是否正确，或确认项目边界设置",
                    point_ids=out_of_x_min,
                    limit=f"X ≥ {x_min}",
                    article="5.1.2"
                )
        
        if x_max is not None:
            out_of_x_max = df[df['x'] > x_max]['point_id'].tolist()
            if out_of_x_max:
                out_of_bounds.extend(out_of_x_max)
                self._add_result(
                    level='warning',
                    rule='坐标范围验证',
                    description=f"{len(out_of_x_max)} 个点X坐标大于最大值 {x_max}",
                    suggestion="检查坐标是否正确，或确认项目边界设置",
                    point_ids=out_of_x_max,
                    limit=f"X ≤ {x_max}",
                    article="5.1.2"
                )
        
        if y_min is not None:
            out_of_y_min = df[df['y'] < y_min]['point_id'].tolist()
            if out_of_y_min:
                out_of_bounds.extend(out_of_y_min)
                self._add_result(
                    level='warning',
                    rule='坐标范围验证',
                    description=f"{len(out_of_y_min)} 个点Y坐标小于最小值 {y_min}",
                    suggestion="检查坐标是否正确，或确认项目边界设置",
                    point_ids=out_of_y_min,
                    limit=f"Y ≥ {y_min}",
                    article="5.1.2"
                )
        
        if y_max is not None:
            out_of_y_max = df[df['y'] > y_max]['point_id'].tolist()
            if out_of_y_max:
                out_of_bounds.extend(out_of_y_max)
                self._add_result(
                    level='warning',
                    rule='坐标范围验证',
                    description=f"{len(out_of_y_max)} 个点Y坐标大于最大值 {y_max}",
                    suggestion="检查坐标是否正确，或确认项目边界设置",
                    point_ids=out_of_y_max,
                    limit=f"Y ≤ {y_max}",
                    article="5.1.2"
                )
    
    def _validate_adjacent_distance(self, df):
        """相邻点距离验证"""
        if len(df) < 2:
            return
        
        points = df.sort_values('point_id').reset_index(drop=True)
        min_dist = self.DISTANCE_THRESHOLDS['min']
        max_dist = self.DISTANCE_THRESHOLDS['max']
        
        too_close = []
        too_far = []
        
        for i in range(len(points) - 1):
            p1 = points.iloc[i]
            p2 = points.iloc[i + 1]
            
            if pd.isna(p1['x']) or pd.isna(p1['y']) or pd.isna(p2['x']) or pd.isna(p2['y']):
                continue
            
            dist = np.sqrt((p2['x'] - p1['x'])**2 + (p2['y'] - p1['y'])**2)
            
            if dist < min_dist:
                too_close.append({
                    'points': [p1['point_id'], p2['point_id']],
                    'distance': round(dist, 3)
                })
            elif dist > max_dist:
                too_far.append({
                    'points': [p1['point_id'], p2['point_id']],
                    'distance': round(dist, 3)
                })
        
        if too_close:
            point_pairs = [f"{p['points'][0]}-{p['points'][1]}" for p in too_close]
            self._add_result(
                level='warning',
                rule='相邻点距离验证',
                description=f"发现 {len(too_close)} 组相邻点距离小于 {min_dist}m",
                suggestion="检查点是否重复测量或坐标输入错误",
                point_ids=point_pairs,
                limit=f"> {min_dist}m",
                article="5.3.3"
            )
        
        if too_far:
            point_pairs = [f"{p['points'][0]}-{p['points'][1]}" for p in too_far]
            self._add_result(
                level='warning',
                rule='相邻点距离验证',
                description=f"发现 {len(too_far)} 组相邻点距离大于 {max_dist}m",
                suggestion="确认是否存在漏测或点号排序问题",
                point_ids=point_pairs,
                limit=f"< {max_dist}m",
                article="5.3.3"
            )
    
    def _validate_closure_error(self, df, survey_level='二级'):
        """闭合差精度验证"""
        if len(df) < 3:
            return
        
        tolerance = self.CLOSURE_TOLERANCES.get(survey_level, 10.0)
        
        valid_points = df.dropna(subset=['x', 'y', 'z'])
        if len(valid_points) < 3:
            return
        
        first_point = valid_points.iloc[0]
        last_point = valid_points.iloc[-1]
        
        if first_point['point_id'] == last_point['point_id']:
            closure_dist_x = abs(last_point['x'] - first_point['x'])
            closure_dist_y = abs(last_point['y'] - first_point['y'])
            closure_dist_z = abs(last_point['z'] - first_point['z'])
            
            total_closure = np.sqrt(closure_dist_x**2 + closure_dist_y**2 + closure_dist_z**2) * 1000
            
            if total_closure > tolerance:
                self._add_result(
                    level='error',
                    rule='闭合差精度验证',
                    description=f"{survey_level}导线闭合差 {round(total_closure, 2)}mm 超过限差 {tolerance}mm",
                    suggestion="检查测量过程，重新观测或进行平差计算",
                    value=round(total_closure, 2),
                    limit=f"≤ ±{tolerance}mm",
                    article="6.3.2"
                )
            else:
                self._add_result(
                    level='info',
                    rule='闭合差精度验证',
                    description=f"{survey_level}导线闭合差 {round(total_closure, 2)}mm 符合要求",
                    suggestion="闭合差合格，数据精度满足规范要求",
                    value=round(total_closure, 2),
                    limit=f"≤ ±{tolerance}mm",
                    article="6.3.2"
                )
        
        z_range = valid_points['z'].max() - valid_points['z'].min()
        if z_range > 100:
            self._add_result(
                level='info',
                rule='高程范围检查',
                description=f"测区高程范围较大: {round(z_range, 2)}m",
                suggestion="注意高程投影变形影响",
                article="5.2.4"
            )
    
    def _generate_summary(self, df):
        """生成验证摘要"""
        errors = [r for r in self.validation_results if r['level'] == 'error']
        warnings = [r for r in self.validation_results if r['level'] == 'warning']
        infos = [r for r in self.validation_results if r['level'] == 'info']
        
        valid_points = df.dropna(subset=['x', 'y', 'z'])
        
        self.summary = {
            'total_points': len(df),
            'valid_points': len(valid_points),
            'error_count': len(errors),
            'warning_count': len(warnings),
            'info_count': len(infos),
            'has_errors': len(errors) > 0,
            'has_warnings': len(warnings) > 0,
            'overall_status': '不合格' if len(errors) > 0 else ('有警告' if len(warnings) > 0 else '合格'),
            'standard': self.GB_STANDARD
        }


def batch_validate(df_list, project_bounds=None, survey_level='二级'):
    """批量验证"""
    results = []
    
    for item in df_list:
        try:
            validator = SurveyValidator()
            result = validator.validate_all(item['data'], project_bounds, survey_level)
            results.append({
                'file_path': item['file_path'],
                'success': True,
                'result': result
            })
        except Exception as e:
            results.append({
                'file_path': item['file_path'],
                'success': False,
                'error': str(e)
            })
    
    return results

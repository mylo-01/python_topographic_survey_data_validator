"""验证规则模块 - 符合GB 50026-2020规范"""
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple, Dict, Any
import math

from models.survey_data import (
    SurveyData, SurveyPoint, ValidationResult, ValidationError, ValidationLevel
)
from utils.helpers import calculate_distance, is_valid_point_id
from config.settings import get_settings


class BaseValidator(ABC):
    """验证器基类"""
    
    def __init__(self):
        self.settings = get_settings()
    
    @abstractmethod
    def validate(self, survey_data: SurveyData, result: ValidationResult) -> None:
        """执行验证"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """验证器名称"""
        pass


class CompletenessValidator(BaseValidator):
    """数据完整性验证器"""
    
    name = "数据完整性验证"
    
    # GB 50026-2020 相关条文
    SPEC_REFERENCE = "GB 50026-2020 第5.1.2条"
    
    def validate(self, survey_data: SurveyData, result: ValidationResult) -> None:
        """验证必填字段是否完整"""
        required_fields = self.settings.validation_rules.required_fields
        
        for point in survey_data.points:
            # 检查点号
            if not point.point_id or not is_valid_point_id(point.point_id):
                error = ValidationError(
                    error_type="缺少点号",
                    message=f"点号无效或缺失",
                    level=ValidationLevel.ERROR,
                    point_id=point.point_id if point.point_id else None,
                    line_number=point.line_number,
                    spec_reference=self.SPEC_REFERENCE,
                    suggestion="请确保每行数据包含有效的点号（字母、数字、下划线、连字符，长度1-20）"
                )
                result.add_error(error)
            
            # 检查X坐标
            if point.x is None:
                error = ValidationError(
                    error_type="缺少X坐标",
                    message=f"X坐标（东坐标）缺失",
                    level=ValidationLevel.ERROR,
                    point_id=point.point_id,
                    line_number=point.line_number,
                    spec_reference=self.SPEC_REFERENCE,
                    suggestion="请确保每行数据包含X坐标值"
                )
                result.add_error(error)
            
            # 检查Y坐标
            if point.y is None:
                error = ValidationError(
                    error_type="缺少Y坐标",
                    message=f"Y坐标（北坐标）缺失",
                    level=ValidationLevel.ERROR,
                    point_id=point.point_id,
                    line_number=point.line_number,
                    spec_reference=self.SPEC_REFERENCE,
                    suggestion="请确保每行数据包含Y坐标值"
                )
                result.add_error(error)
            
            # 检查高程
            if point.elevation is None:
                error = ValidationError(
                    error_type="缺少高程",
                    message=f"高程值缺失",
                    level=ValidationLevel.WARNING,  # 高程缺失为警告级别
                    point_id=point.point_id,
                    line_number=point.line_number,
                    spec_reference=self.SPEC_REFERENCE,
                    suggestion="如为平面测量可忽略，否则请补充高程数据"
                )
                result.add_error(error)
            
            # 如果所有必填字段都存在，添加到有效点列表
            if (point.point_id and point.x is not None and point.y is not None):
                result.add_point(point)


class CoordinateValidator(BaseValidator):
    """坐标范围验证器"""
    
    name = "坐标范围验证"
    
    # GB 50026-2020 相关条文
    SPEC_REFERENCE = "GB 50026-2020 第3.0.5条"
    
    def __init__(self, x_min: Optional[float] = None, x_max: Optional[float] = None,
                 y_min: Optional[float] = None, y_max: Optional[float] = None):
        super().__init__()
        rules = self.settings.validation_rules
        self.x_min = x_min if x_min is not None else rules.coord_x_min
        self.x_max = x_max if x_max is not None else rules.coord_x_max
        self.y_min = y_min if y_min is not None else rules.coord_y_min
        self.y_max = y_max if y_max is not None else rules.coord_y_max
    
    def validate(self, survey_data: SurveyData, result: ValidationResult) -> None:
        """验证坐标是否在有效范围内"""
        for point in survey_data.points:
            # 验证X坐标
            if point.x is not None:
                if point.x < self.x_min or point.x > self.x_max:
                    error = ValidationError(
                        error_type="X坐标超出范围",
                        message=f"X坐标 {point.x:.3f} 超出项目测区范围 [{self.x_min:.3f}, {self.x_max:.3f}]",
                        level=ValidationLevel.ERROR,
                        point_id=point.point_id,
                        line_number=point.line_number,
                        spec_reference=self.SPEC_REFERENCE,
                        suggestion="请检查坐标值是否正确，或调整项目测区边界设置",
                        related_data={
                            "x_value": point.x,
                            "x_min": self.x_min,
                            "x_max": self.x_max
                        }
                    )
                    result.add_error(error)
            
            # 验证Y坐标
            if point.y is not None:
                if point.y < self.y_min or point.y > self.y_max:
                    error = ValidationError(
                        error_type="Y坐标超出范围",
                        message=f"Y坐标 {point.y:.3f} 超出项目测区范围 [{self.y_min:.3f}, {self.y_max:.3f}]",
                        level=ValidationLevel.ERROR,
                        point_id=point.point_id,
                        line_number=point.line_number,
                        spec_reference=self.SPEC_REFERENCE,
                        suggestion="请检查坐标值是否正确，或调整项目测区边界设置",
                        related_data={
                            "y_value": point.y,
                            "y_min": self.y_min,
                            "y_max": self.y_max
                        }
                    )
                    result.add_error(error)


class DistanceValidator(BaseValidator):
    """相邻点距离验证器"""
    
    name = "相邻点距离验证"
    
    # GB 50026-2020 相关条文
    SPEC_REFERENCE = "GB 50026-2020 第4.2.1条"
    
    def __init__(self, min_distance: Optional[float] = None, 
                 max_distance: Optional[float] = None):
        super().__init__()
        rules = self.settings.validation_rules
        self.min_distance = min_distance if min_distance is not None else rules.min_point_distance
        self.max_distance = max_distance if max_distance is not None else rules.max_point_distance
    
    def validate(self, survey_data: SurveyData, result: ValidationResult) -> None:
        """验证相邻点之间的距离"""
        points = survey_data.points
        
        if len(points) < 2:
            return
        
        # 检查相邻点（按文件中顺序）
        for i in range(len(points) - 1):
            p1 = points[i]
            p2 = points[i + 1]
            
            distance = calculate_distance(p1.x, p1.y, p2.x, p2.y)
            
            # 检查最小距离
            if distance < self.min_distance:
                error = ValidationError(
                    error_type="点距过小",
                    message=f"相邻点 {p1.point_id} 与 {p2.point_id} 间距 {distance:.3f}m < 最小限值 {self.min_distance}m",
                    level=ValidationLevel.WARNING,
                    point_id=f"{p1.point_id}-{p2.point_id}",
                    line_number=p2.line_number,
                    spec_reference=self.SPEC_REFERENCE,
                    suggestion="点距过小可能是重复测量或数据错误，建议检查测量记录",
                    related_data={
                        "distance": distance,
                        "min_distance": self.min_distance,
                        "point1": p1.point_id,
                        "point2": p2.point_id
                    }
                )
                result.add_error(error)
            
            # 检查最大距离
            if distance > self.max_distance:
                error = ValidationError(
                    error_type="点距过大",
                    message=f"相邻点 {p1.point_id} 与 {p2.point_id} 间距 {distance:.3f}m > 最大限值 {self.max_distance}m",
                    level=ValidationLevel.WARNING,
                    point_id=f"{p1.point_id}-{p2.point_id}",
                    line_number=p2.line_number,
                    spec_reference=self.SPEC_REFERENCE,
                    suggestion="点距过大可能遗漏中间点，建议检查测量路线连续性",
                    related_data={
                        "distance": distance,
                        "max_distance": self.max_distance,
                        "point1": p1.point_id,
                        "point2": p2.point_id
                    }
                )
                result.add_error(error)
        
        # 检查所有点对的距离（检测异常接近的非相邻点）
        self._check_all_point_distances(points, result)
    
    def _check_all_point_distances(self, points: List[SurveyPoint], 
                                    result: ValidationResult) -> None:
        """检查所有点对的距离，找出异常接近的点"""
        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                p1 = points[i]
                p2 = points[j]
                
                distance = calculate_distance(p1.x, p1.y, p2.x, p2.y)
                
                # 如果两个不同点号的位置非常接近，可能是重复测量
                if distance < self.min_distance and p1.point_id != p2.point_id:
                    error = ValidationError(
                        error_type="重复点",
                        message=f"点 {p1.point_id} 与 {p2.point_id} 位置重复（距离 {distance:.3f}m）",
                        level=ValidationLevel.ERROR,
                        point_id=f"{p1.point_id},{p2.point_id}",
                        line_number=p2.line_number,
                        spec_reference=self.SPEC_REFERENCE,
                        suggestion="不同点号的位置过于接近，请检查是否为重复测量或点号录入错误",
                        related_data={
                            "distance": distance,
                            "point1": p1.point_id,
                            "point2": p2.point_id,
                            "point1_coords": (p1.x, p1.y),
                            "point2_coords": (p2.x, p2.y)
                        }
                    )
                    result.add_error(error)


class ClosureValidator(BaseValidator):
    """闭合差精度验证器"""
    
    name = "闭合差精度验证"
    
    # GB 50026-2020 相关条文
    SPEC_REFERENCE_LEVEL1 = "GB 50026-2020 第4.2.4条（一级导线）"
    SPEC_REFERENCE_LEVEL2 = "GB 50026-2020 第4.2.4条（二级导线）"
    
    def __init__(self, survey_level: str = "一级"):
        super().__init__()
        self.survey_level = survey_level
        rules = self.settings.validation_rules
        
        if survey_level in ["一级", "level1"]:
            self.closure_tolerance = rules.closure_tolerance_level1 / 1000  # 转换为米
            self.spec_reference = self.SPEC_REFERENCE_LEVEL1
        else:
            self.closure_tolerance = rules.closure_tolerance_level2 / 1000  # 转换为米
            self.spec_reference = self.SPEC_REFERENCE_LEVEL2
    
    def validate(self, survey_data: SurveyData, result: ValidationResult) -> None:
        """验证闭合差精度"""
        result.survey_level = self.survey_level
        
        points = survey_data.points
        if len(points) < 2:
            return
        
        # 尝试识别闭合导线
        # 如果第一个点和最后一个点号相同或位置接近，认为是闭合导线
        first_point = points[0]
        last_point = points[-1]
        
        # 检查是否为闭合导线
        is_closed = (
            first_point.point_id == last_point.point_id or
            calculate_distance(first_point.x, first_point.y, 
                             last_point.x, last_point.y) < 0.1
        )
        
        if is_closed:
            self._validate_closed_traverse(points, result)
        else:
            # 附合导线检查
            self._validate_connected_traverse(points, result)
    
    def _validate_closed_traverse(self, points: List[SurveyPoint], 
                                   result: ValidationResult) -> None:
        """验证闭合导线"""
        # 移除重复的闭合点
        unique_points = points[:-1] if points[0].point_id == points[-1].point_id else points
        
        if len(unique_points) < 3:
            return
        
        # 计算坐标增量闭合差
        sum_dx = 0.0
        sum_dy = 0.0
        sum_dh = 0.0
        total_distance = 0.0
        
        for i in range(len(unique_points)):
            p1 = unique_points[i]
            p2 = unique_points[(i + 1) % len(unique_points)]
            
            dx = p2.x - p1.x
            dy = p2.y - p1.y
            dh = p2.elevation - p1.elevation
            dist = calculate_distance(p1.x, p1.y, p2.x, p2.y)
            
            sum_dx += dx
            sum_dy += dy
            sum_dh += dh
            total_distance += dist
        
        # 计算闭合差
        fx = sum_dx
        fy = sum_dy
        fh = sum_dh
        
        # 导线全长闭合差
        fs = math.sqrt(fx**2 + fy**2)
        
        # 相对闭合差
        if total_distance > 0:
            relative_closure = fs / total_distance
        else:
            relative_closure = float('inf')
        
        # 验证平面闭合差
        if fs > self.closure_tolerance:
            error = ValidationError(
                error_type="平面闭合差超限",
                message=f"导线全长闭合差 {fs*1000:.1f}mm > 限值 {self.closure_tolerance*1000:.1f}mm（{self.survey_level}）",
                level=ValidationLevel.ERROR,
                spec_reference=self.spec_reference,
                suggestion="平面闭合差超限，请检查测量数据或重新观测",
                related_data={
                    "closure_error": fs,
                    "tolerance": self.closure_tolerance,
                    "fx": fx,
                    "fy": fy,
                    "total_distance": total_distance,
                    "relative_closure": relative_closure
                }
            )
            result.add_error(error)
        
        # 验证高程闭合差
        elevation_tolerance = self.settings.validation_rules.elevation_tolerance
        if abs(fh) > elevation_tolerance:
            error = ValidationError(
                error_type="高程闭合差超限",
                message=f"高程闭合差 {abs(fh)*1000:.1f}mm > 限值 {elevation_tolerance*1000:.1f}mm",
                level=ValidationLevel.WARNING,
                spec_reference=self.spec_reference,
                suggestion="高程闭合差超限，请检查水准测量数据",
                related_data={
                    "elevation_closure": fh,
                    "elevation_tolerance": elevation_tolerance
                }
            )
            result.add_error(error)
    
    def _validate_connected_traverse(self, points: List[SurveyPoint], 
                                      result: ValidationResult) -> None:
        """验证附合导线"""
        # 附合导线需要已知起始点和终止点
        # 这里仅做基本检查，实际应用需要输入已知点坐标
        
        if len(points) < 3:
            return
        
        # 计算总长度
        total_distance = 0.0
        for i in range(len(points) - 1):
            p1 = points[i]
            p2 = points[i + 1]
            total_distance += calculate_distance(p1.x, p1.y, p2.x, p2.y)
        
        # 添加信息提示
        info = ValidationError(
            error_type="附合导线提示",
            message=f"检测到附合导线，总长度 {total_distance:.2f}m。请提供已知点坐标进行闭合差计算。",
            level=ValidationLevel.INFO,
            spec_reference=self.spec_reference,
            suggestion="附合导线需要输入起始已知点和终止已知点坐标才能计算闭合差"
        )
        result.add_error(info)


class DuplicatePointValidator(BaseValidator):
    """重复点号验证器"""
    
    name = "重复点号验证"
    
    SPEC_REFERENCE = "GB 50026-2020 第5.1.3条"
    
    def validate(self, survey_data: SurveyData, result: ValidationResult) -> None:
        """验证是否存在重复点号"""
        point_ids = {}
        
        for point in survey_data.points:
            if point.point_id in point_ids:
                # 发现重复点号
                first_occurrence = point_ids[point.point_id]
                error = ValidationError(
                    error_type="重复点号",
                    message=f"点号 '{point.point_id}' 重复出现",
                    level=ValidationLevel.ERROR,
                    point_id=point.point_id,
                    line_number=point.line_number,
                    spec_reference=self.SPEC_REFERENCE,
                    suggestion="点号应具有唯一性，请修改重复点号或合并数据",
                    related_data={
                        "first_line": first_occurrence,
                        "duplicate_line": point.line_number
                    }
                )
                result.add_error(error)
            else:
                point_ids[point.point_id] = point.line_number


class ValidationEngine:
    """验证引擎 - 协调所有验证器"""
    
    def __init__(self):
        self.validators: List[BaseValidator] = []
        self.settings = get_settings()
    
    def add_validator(self, validator: BaseValidator) -> None:
        """添加验证器"""
        self.validators.append(validator)
    
    def add_default_validators(self, survey_level: str = "一级",
                                coord_bounds: Optional[Tuple] = None) -> None:
        """添加默认验证器"""
        # 1. 数据完整性验证
        self.add_validator(CompletenessValidator())
        
        # 2. 坐标范围验证
        if coord_bounds:
            x_min, x_max, y_min, y_max = coord_bounds
            self.add_validator(CoordinateValidator(x_min, x_max, y_min, y_max))
        else:
            self.add_validator(CoordinateValidator())
        
        # 3. 相邻点距离验证
        self.add_validator(DistanceValidator())
        
        # 4. 重复点号验证
        self.add_validator(DuplicatePointValidator())
        
        # 5. 闭合差精度验证
        self.add_validator(ClosureValidator(survey_level))
    
    def validate(self, survey_data: SurveyData, 
                 file_name: Optional[str] = None) -> ValidationResult:
        """
        执行完整验证
        
        Args:
            survey_data: 测量数据
            file_name: 文件名（可选）
            
        Returns:
            验证结果
        """
        result = ValidationResult(
            file_name=file_name or survey_data.file_name,
            total_points=len(survey_data.points)
        )
        
        # 执行所有验证器
        for validator in self.validators:
            try:
                validator.validate(survey_data, result)
            except Exception as e:
                # 验证器异常不应中断整个流程
                error = ValidationError(
                    error_type="验证器错误",
                    message=f"{validator.name} 执行失败: {str(e)}",
                    level=ValidationLevel.ERROR
                )
                result.add_error(error)
        
        return result
    
    def validate_batch(self, survey_data_list: List[SurveyData]) -> List[ValidationResult]:
        """批量验证"""
        results = []
        for survey_data in survey_data_list:
            result = self.validate(survey_data)
            results.append(result)
        return results

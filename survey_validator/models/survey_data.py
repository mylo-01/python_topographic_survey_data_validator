"""测量数据模型"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
import uuid


class ValidationLevel(Enum):
    """验证级别"""
    INFO = "信息"
    WARNING = "警告"
    ERROR = "错误"
    CRITICAL = "严重错误"


@dataclass
class SurveyPoint:
    """测量点数据模型"""
    point_id: str
    x: float
    y: float
    elevation: float
    
    # 可选字段
    code: Optional[str] = None
    description: Optional[str] = None
    timestamp: Optional[datetime] = None
    
    # 原始数据（用于追溯）
    raw_data: Optional[str] = None
    line_number: int = 0
    
    # 额外属性
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化后处理"""
        # 确保数值类型正确
        self.x = float(self.x)
        self.y = float(self.y)
        self.elevation = float(self.elevation)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "point_id": self.point_id,
            "x": self.x,
            "y": self.y,
            "elevation": self.elevation,
            "code": self.code,
            "description": self.description,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "line_number": self.line_number,
            **self.attributes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SurveyPoint":
        """从字典创建"""
        # 提取必需字段
        point_id = data.get("point_id") or data.get("点号") or data.get("id")
        x = data.get("x") or data.get("X") or data.get("东坐标")
        y = data.get("y") or data.get("Y") or data.get("北坐标")
        elevation = data.get("elevation") or data.get("高程") or data.get("H")
        
        return cls(
            point_id=str(point_id),
            x=float(x),
            y=float(y),
            elevation=float(elevation),
            code=data.get("code") or data.get("代码"),
            description=data.get("description") or data.get("描述"),
            line_number=data.get("line_number", 0),
            attributes={k: v for k, v in data.items() 
                       if k not in ["point_id", "x", "y", "elevation", 
                                   "code", "description", "timestamp", "line_number"]}
        )


@dataclass
class ValidationError:
    """验证错误详情"""
    error_type: str
    message: str
    level: ValidationLevel
    point_id: Optional[str] = None
    line_number: int = 0
    
    # 规范引用
    spec_reference: Optional[str] = None  # GB 50026-2020 条文
    
    # 整改建议
    suggestion: Optional[str] = None
    
    # 相关数据
    related_data: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "error_type": self.error_type,
            "message": self.message,
            "level": self.level.value,
            "point_id": self.point_id,
            "line_number": self.line_number,
            "spec_reference": self.spec_reference,
            "suggestion": self.suggestion,
            "related_data": self.related_data
        }


@dataclass
class ValidationResult:
    """验证结果"""
    # 基本信息
    file_name: str
    validation_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    validation_time: datetime = field(default_factory=datetime.now)
    
    # 验证统计
    total_points: int = 0
    valid_points: int = 0
    error_count: int = 0
    warning_count: int = 0
    
    # 详细结果
    errors: List[ValidationError] = field(default_factory=list)
    validated_points: List[SurveyPoint] = field(default_factory=list)
    
    # 坐标范围
    x_min: Optional[float] = None
    x_max: Optional[float] = None
    y_min: Optional[float] = None
    y_max: Optional[float] = None
    
    # 测量等级
    survey_level: Optional[str] = None
    
    def add_error(self, error: ValidationError) -> None:
        """添加错误"""
        self.errors.append(error)
        if error.level in [ValidationLevel.ERROR, ValidationLevel.CRITICAL]:
            self.error_count += 1
        elif error.level == ValidationLevel.WARNING:
            self.warning_count += 1
    
    def add_point(self, point: SurveyPoint) -> None:
        """添加验证通过的点"""
        self.validated_points.append(point)
        self.valid_points += 1
        
        # 更新坐标范围
        if self.x_min is None or point.x < self.x_min:
            self.x_min = point.x
        if self.x_max is None or point.x > self.x_max:
            self.x_max = point.x
        if self.y_min is None or point.y < self.y_min:
            self.y_min = point.y
        if self.y_max is None or point.y > self.y_max:
            self.y_max = point.y
    
    def get_errors_by_level(self, level: ValidationLevel) -> List[ValidationError]:
        """按级别获取错误"""
        return [e for e in self.errors if e.level == level]
    
    def get_errors_by_type(self, error_type: str) -> List[ValidationError]:
        """按类型获取错误"""
        return [e for e in self.errors if e.error_type == error_type]
    
    def has_critical_errors(self) -> bool:
        """是否有严重错误"""
        return any(e.level == ValidationLevel.CRITICAL for e in self.errors)
    
    def is_valid(self) -> bool:
        """是否验证通过（无错误）"""
        return self.error_count == 0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "validation_id": self.validation_id,
            "file_name": self.file_name,
            "validation_time": self.validation_time.isoformat(),
            "total_points": self.total_points,
            "valid_points": self.valid_points,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "is_valid": self.is_valid(),
            "has_critical_errors": self.has_critical_errors(),
            "survey_level": self.survey_level,
            "coordinate_bounds": {
                "x_min": self.x_min,
                "x_max": self.x_max,
                "y_min": self.y_min,
                "y_max": self.y_max
            },
            "errors": [e.to_dict() for e in self.errors],
            "points": [p.to_dict() for p in self.validated_points]
        }


@dataclass
class SurveyData:
    """测量数据集"""
    # 基本信息
    file_name: str
    file_path: Optional[str] = None
    file_format: Optional[str] = None
    
    # 数据内容
    points: List[SurveyPoint] = field(default_factory=list)
    
    # 元数据
    import_time: datetime = field(default_factory=datetime.now)
    encoding: Optional[str] = None
    
    # 原始数据
    raw_lines: List[str] = field(default_factory=list)
    
    def __len__(self) -> int:
        return len(self.points)
    
    def add_point(self, point: SurveyPoint) -> None:
        """添加测量点"""
        self.points.append(point)
    
    def get_point_by_id(self, point_id: str) -> Optional[SurveyPoint]:
        """根据点号获取点"""
        for point in self.points:
            if point.point_id == point_id:
                return point
        return None
    
    def get_points_by_code(self, code: str) -> List[SurveyPoint]:
        """根据代码获取点列表"""
        return [p for p in self.points if p.code == code]
    
    def to_dataframe(self):
        """转换为pandas DataFrame"""
        import pandas as pd
        data = [p.to_dict() for p in self.points]
        return pd.DataFrame(data)
    
    def get_bounds(self) -> Optional[Dict[str, float]]:
        """获取坐标范围"""
        if not self.points:
            return None
        
        x_coords = [p.x for p in self.points]
        y_coords = [p.y for p in self.points]
        
        return {
            "x_min": min(x_coords),
            "x_max": max(x_coords),
            "y_min": min(y_coords),
            "y_max": max(y_coords)
        }

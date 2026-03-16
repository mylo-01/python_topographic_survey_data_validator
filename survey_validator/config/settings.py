"""全局配置设置"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import os


@dataclass
class ValidationRules:
    """验证规则配置"""
    # 坐标范围验证
    coord_x_min: float = -1000000.0
    coord_x_max: float = 1000000.0
    coord_y_min: float = -1000000.0
    coord_y_max: float = 1000000.0
    
    # 相邻点距离验证
    min_point_distance: float = 0.1  # 米
    max_point_distance: float = 100.0  # 米
    
    # 闭合差精度验证 (GB 50026-2020)
    # 一级导线: ≤ ±5mm
    # 二级导线: ≤ ±10mm
    closure_tolerance_level1: float = 5.0  # mm
    closure_tolerance_level2: float = 10.0  # mm
    
    # 高程精度
    elevation_tolerance: float = 0.05  # 米
    
    # 必填字段
    required_fields: List[str] = field(default_factory=lambda: [
        "point_id", "x", "y", "elevation"
    ])


@dataclass
class OutputConfig:
    """输出配置"""
    # 报告格式
    report_formats: List[str] = field(default_factory=lambda: ["pdf", "excel", "txt"])
    
    # DXF配置
    dxf_version: str = "AC1027"  # AutoCAD 2013
    dxf_layer_points: str = "SURVEY_POINTS"
    dxf_layer_errors: str = "ERROR_POINTS"
    
    # 报告模板
    include_spec_reference: bool = True
    include_correction_suggestions: bool = True
    include_statistics: bool = True


@dataclass
class Settings:
    """应用设置"""
    # 应用信息
    app_name: str = "土木工程测量数据验证工具"
    app_version: str = "1.0.0"
    
    # 支持的文件格式
    supported_formats: List[str] = field(default_factory=lambda: [
        ".txt", ".dat", ".csv"
    ])
    
    # 编码设置
    default_encoding: str = "utf-8"
    fallback_encodings: List[str] = field(default_factory=lambda: [
        "gbk", "gb2312", "gb18030", "latin1"
    ])
    
    # 验证规则
    validation_rules: ValidationRules = field(default_factory=ValidationRules)
    
    # 输出配置
    output_config: OutputConfig = field(default_factory=OutputConfig)
    
    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # 批量处理
    max_batch_files: int = 100
    batch_size: int = 10
    
    def update_coord_bounds(self, x_min: float, x_max: float, 
                           y_min: float, y_max: float) -> None:
        """更新坐标边界"""
        self.validation_rules.coord_x_min = x_min
        self.validation_rules.coord_x_max = x_max
        self.validation_rules.coord_y_min = y_min
        self.validation_rules.coord_y_max = y_max
    
    def set_survey_level(self, level: str) -> None:
        """设置测量等级 (一级/二级)"""
        if level not in ["一级", "二级", "level1", "level2"]:
            raise ValueError(f"不支持的测量等级: {level}")
        
        if level in ["一级", "level1"]:
            self.validation_rules.closure_tolerance = \
                self.validation_rules.closure_tolerance_level1
        else:
            self.validation_rules.closure_tolerance = \
                self.validation_rules.closure_tolerance_level2


# 全局设置实例
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """获取全局设置实例"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """重置设置为默认值"""
    global _settings
    _settings = Settings()

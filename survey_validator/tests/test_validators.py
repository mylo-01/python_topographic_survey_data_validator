"""测试验证器模块"""
import pytest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.validators import (
    ValidationEngine,
    CompletenessValidator,
    CoordinateValidator,
    DistanceValidator,
    ClosureValidator,
    DuplicatePointValidator
)
from models.survey_data import SurveyData, SurveyPoint, ValidationLevel
from config.settings import get_settings


@pytest.fixture
def sample_survey_data():
    """创建示例测量数据"""
    points = [
        SurveyPoint(point_id="P001", x=1000.0, y=2000.0, elevation=50.0, line_number=1),
        SurveyPoint(point_id="P002", x=1001.0, y=2001.0, elevation=51.0, line_number=2),
        SurveyPoint(point_id="P003", x=1002.0, y=2002.0, elevation=52.0, line_number=3),
    ]
    survey_data = SurveyData(file_name="test.txt", points=points)
    return survey_data


@pytest.fixture
def survey_data_with_errors():
    """创建包含错误的测量数据"""
    points = [
        SurveyPoint(point_id="P001", x=1000.0, y=2000.0, elevation=50.0, line_number=1),
        SurveyPoint(point_id="", x=1001.0, y=2001.0, elevation=51.0, line_number=2),  # 缺少点号
        SurveyPoint(point_id="P003", x=None, y=2002.0, elevation=52.0, line_number=3),  # 缺少X坐标
        SurveyPoint(point_id="P004", x=1003.0, y=2003.0, elevation=None, line_number=4),  # 缺少高程
    ]
    survey_data = SurveyData(file_name="test_errors.txt", points=points)
    return survey_data


def test_completeness_validator(sample_survey_data):
    """测试完整性验证器"""
    validator = CompletenessValidator()
    from models.survey_data import ValidationResult
    result = ValidationResult(file_name="test.txt")
    validator.validate(sample_survey_data, result)

    assert result.valid_points == 3
    assert result.error_count == 0


def test_completeness_validator_with_errors(survey_data_with_errors):
    """测试完整性验证器（带错误数据）"""
    validator = CompletenessValidator()
    from models.survey_data import ValidationResult
    result = ValidationResult(file_name="test_errors.txt")
    validator.validate(survey_data_with_errors, result)

    assert result.valid_points == 1  # 只有P001完整
    assert result.error_count >= 2  # 至少有2个错误


def test_coordinate_validator(sample_survey_data):
    """测试坐标范围验证器"""
    validator = CoordinateValidator(x_min=0, x_max=2000, y_min=0, y_max=3000)
    from models.survey_data import ValidationResult
    result = ValidationResult(file_name="test.txt")
    validator.validate(sample_survey_data, result)

    assert result.error_count == 0


def test_coordinate_validator_out_of_range(sample_survey_data):
    """测试坐标范围验证器（超范围）"""
    validator = CoordinateValidator(x_min=0, x_max=1000.5, y_min=0, y_max=3000)
    from models.survey_data import ValidationResult
    result = ValidationResult(file_name="test.txt")
    validator.validate(sample_survey_data, result)

    assert result.error_count > 0


def test_distance_validator(sample_survey_data):
    """测试距离验证器"""
    validator = DistanceValidator(min_distance=0.5, max_distance=50.0)
    from models.survey_data import ValidationResult
    result = ValidationResult(file_name="test.txt")
    validator.validate(sample_survey_data, result)

    # P001到P002距离约1.41m，在0.5-50m范围内
    assert result.error_count == 0


def test_distance_validator_too_close(sample_survey_data):
    """测试距离验证器（距离过小）"""
    validator = DistanceValidator(min_distance=2.0, max_distance=50.0)
    from models.survey_data import ValidationResult
    result = ValidationResult(file_name="test.txt")
    validator.validate(sample_survey_data, result)

    # P001到P002距离约1.41m < 2.0m
    assert result.warning_count > 0


def test_duplicate_point_validator():
    """测试重复点号验证器"""
    points = [
        SurveyPoint(point_id="P001", x=1000.0, y=2000.0, elevation=50.0, line_number=1),
        SurveyPoint(point_id="P001", x=1001.0, y=2001.0, elevation=51.0, line_number=2),  # 重复点号
    ]
    survey_data = SurveyData(file_name="test_duplicate.txt", points=points)

    validator = DuplicatePointValidator()
    from models.survey_data import ValidationResult
    result = ValidationResult(file_name="test_duplicate.txt")
    validator.validate(survey_data, result)

    assert result.error_count > 0


def test_validation_engine(sample_survey_data):
    """测试验证引擎"""
    engine = ValidationEngine()
    engine.add_default_validators(survey_level="一级")

    result = engine.validate(sample_survey_data)

    assert result.total_points == 3
    assert result.file_name == "test.txt"


def test_validation_engine_with_bounds(sample_survey_data):
    """测试验证引擎（带边界参数）"""
    engine = ValidationEngine()
    engine.add_default_validators(
        survey_level="一级",
        coord_bounds=(0, 2000, 0, 3000)
    )

    result = engine.validate(sample_survey_data)
    assert result.total_points == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

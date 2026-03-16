"""测试数据读取模块"""
import pytest
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_reader import DataReader, FormatDetector
from utils.exceptions import FileReadError, DataFormatError


@pytest.fixture
def sample_csv_file():
    """创建示例CSV文件"""
    content = """点号,X坐标,Y坐标,高程,代码
P001,1000.123,2000.456,50.789,1
P002,1001.234,2001.567,51.234,1
P003,1002.345,2002.678,52.345,2
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write(content)
        temp_path = f.name
    yield temp_path
    os.unlink(temp_path)


@pytest.fixture
def sample_txt_file():
    """创建示例TXT文件"""
    content = """P001 1000.123 2000.456 50.789
P002 1001.234 2001.567 51.234
P003 1002.345 2002.678 52.345
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write(content)
        temp_path = f.name
    yield temp_path
    os.unlink(temp_path)


@pytest.fixture
def sample_dat_file():
    """创建示例DAT文件（带标题）"""
    content = """点名,东坐标,北坐标,高程
G001,1000.123,2000.456,50.789
G002,1001.234,2001.567,51.234
G003,1002.345,2002.678,52.345
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.dat', delete=False, encoding='utf-8') as f:
        f.write(content)
        temp_path = f.name
    yield temp_path
    os.unlink(temp_path)


def test_format_detector_csv(sample_csv_file):
    """测试CSV格式检测"""
    format_info = FormatDetector.detect_format(sample_csv_file)

    assert format_info["delimiter"] == ","
    assert format_info["has_header"] == True
    assert "point_id" in format_info["column_mapping"]
    assert "x" in format_info["column_mapping"]
    assert "y" in format_info["column_mapping"]


def test_format_detector_txt(sample_txt_file):
    """测试TXT格式检测"""
    format_info = FormatDetector.detect_format(sample_txt_file)

    assert format_info["delimiter"] == " "
    assert format_info["has_header"] == False


def test_data_reader_csv(sample_csv_file):
    """测试CSV文件读取"""
    reader = DataReader()
    survey_data = reader.read_file(sample_csv_file)

    assert len(survey_data.points) == 3
    assert survey_data.points[0].point_id == "P001"
    assert survey_data.points[0].x == 1000.123
    assert survey_data.points[0].y == 2000.456
    assert survey_data.points[0].elevation == 50.789


def test_data_reader_txt(sample_txt_file):
    """测试TXT文件读取"""
    reader = DataReader()
    survey_data = reader.read_file(sample_txt_file)

    assert len(survey_data.points) == 3
    assert survey_data.points[0].point_id == "P001"


def test_data_reader_dat(sample_dat_file):
    """测试DAT文件读取"""
    reader = DataReader()
    survey_data = reader.read_file(sample_dat_file)

    assert len(survey_data.points) == 3
    assert survey_data.points[0].point_id == "G001"


def test_data_reader_file_not_found():
    """测试文件不存在错误"""
    reader = DataReader()

    with pytest.raises(FileReadError):
        reader.read_file("nonexistent_file.txt")


def test_data_reader_multiple_files(sample_csv_file, sample_txt_file):
    """测试批量读取"""
    reader = DataReader()
    results = reader.read_multiple_files([sample_csv_file, sample_txt_file])

    assert len(results) == 2
    assert all(len(r.points) == 3 for r in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

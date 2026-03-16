SURVEY_GRADES = {
    "一级": {
        "closure_tolerance": 0.005,
        "description": "一级测量，闭合差容许值±5mm",
        "reference": "GB 50026-2020 第4.3.2条"
    },
    "二级": {
        "closure_tolerance": 0.010,
        "description": "二级测量，闭合差容许值±10mm",
        "reference": "GB 50026-2020 第4.3.2条"
    }
}

DISTANCE_RULES = {
    "min_distance": 0.1,
    "max_distance": 100.0,
    "min_warning": "相邻点距离小于0.1m，可能存在重复测量或数据录入错误",
    "max_warning": "相邻点距离大于100m，超出常规测量范围，请核实数据"
}

REQUIRED_FIELDS = {
    "point_id": {
        "aliases": ["点号", "point_id", "PointID", "点编号", "point_name", "name", "id"],
        "description": "测量点编号"
    },
    "x_coord": {
        "aliases": ["X", "x", "x_coord", "X坐标", "东坐标", "E", "easting"],
        "description": "X坐标（东坐标）"
    },
    "y_coord": {
        "aliases": ["Y", "y", "y_coord", "Y坐标", "北坐标", "N", "northing"],
        "description": "Y坐标（北坐标）"
    },
    "elevation": {
        "aliases": ["高程", "H", "h", "elevation", "height", "Z", "z", "高", "标高"],
        "description": "高程值"
    }
}

DEFAULT_COORDINATE_BOUNDS = {
    "x_min": -100000.0,
    "x_max": 100000.0,
    "y_min": -100000.0,
    "y_max": 100000.0
}

FILE_FORMATS = {
    "total_station": {
        "extensions": [".txt", ".dat"],
        "description": "全站仪导出格式"
    },
    "gps": {
        "extensions": [".csv"],
        "description": "GPS导出格式"
    }
}

REPORT_TEMPLATE = {
    "title": "土木工程测量数据验证报告",
    "standard": "GB 50026-2020《工程测量标准》",
    "sections": ["项目信息", "数据概况", "验证结果", "问题清单", "整改建议"]
}

ERROR_CODES = {
    "E001": {"message": "点号缺失", "level": "error"},
    "E002": {"message": "坐标值缺失", "level": "error"},
    "E003": {"message": "高程值缺失", "level": "warning"},
    "E004": {"message": "坐标超出测区范围", "level": "warning"},
    "E005": {"message": "相邻点距离异常", "level": "warning"},
    "E006": {"message": "闭合差超限", "level": "error"},
    "E007": {"message": "数据格式错误", "level": "error"},
    "E008": {"message": "文件读取失败", "level": "error"},
    "E009": {"message": "重复点号", "level": "warning"},
    "E010": {"message": "坐标值无效（非数字）", "level": "error"}
}

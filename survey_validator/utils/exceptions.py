"""自定义异常类"""


class SurveyValidationError(Exception):
    """测量数据验证基础异常"""
    def __init__(self, message: str, error_code: str = "VAL-001"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)
    
    def __str__(self):
        return f"[{self.error_code}] {self.message}"


class FileReadError(SurveyValidationError):
    """文件读取错误"""
    def __init__(self, message: str, filename: str = "", error_code: str = "FILE-001"):
        self.filename = filename
        super().__init__(message, error_code)
    
    def __str__(self):
        if self.filename:
            return f"[{self.error_code}] 文件 '{self.filename}': {self.message}"
        return f"[{self.error_code}] {self.message}"


class DataFormatError(SurveyValidationError):
    """数据格式错误"""
    def __init__(self, message: str, line_number: int = 0, error_code: str = "DATA-001"):
        self.line_number = line_number
        super().__init__(message, error_code)
    
    def __str__(self):
        if self.line_number > 0:
            return f"[{self.error_code}] 第 {self.line_number} 行: {self.message}"
        return f"[{self.error_code}] {self.message}"


class ValidationRuleError(SurveyValidationError):
    """验证规则错误"""
    def __init__(self, message: str, rule_name: str = "", error_code: str = "RULE-001"):
        self.rule_name = rule_name
        super().__init__(message, error_code)
    
    def __str__(self):
        if self.rule_name:
            return f"[{self.error_code}] 规则 '{self.rule_name}': {self.message}"
        return f"[{self.error_code}] {self.message}"


class ExportError(SurveyValidationError):
    """导出错误"""
    def __init__(self, message: str, export_format: str = "", error_code: str = "EXP-001"):
        self.export_format = export_format
        super().__init__(message, error_code)
    
    def __str__(self):
        if self.export_format:
            return f"[{self.error_code}] {self.export_format} 导出失败: {self.message}"
        return f"[{self.error_code}] {self.message}"


class ConfigError(SurveyValidationError):
    """配置错误"""
    def __init__(self, message: str, config_key: str = "", error_code: str = "CFG-001"):
        self.config_key = config_key
        super().__init__(message, error_code)
    
    def __str__(self):
        if self.config_key:
            return f"[{self.error_code}] 配置项 '{self.config_key}': {self.message}"
        return f"[{self.error_code}] {self.message}"

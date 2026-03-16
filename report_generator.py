import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Optional
from io import StringIO
import os

try:
    import ezdxf
    from ezdxf.enums import TextEntityAlignment
    DXF_AVAILABLE = True
except ImportError:
    DXF_AVAILABLE = False

from validator import ValidationResult
from config import REPORT_TEMPLATE, SURVEY_GRADES


class ReportGenerator:
    """验证报告生成器"""
    
    def __init__(self, project_name: str = "测量数据验证项目"):
        self.project_name = project_name
        self.generated_time = datetime.now()
        
    def generate_text_report(self, df: pd.DataFrame, 
                            result: ValidationResult,
                            file_path: Optional[str] = None) -> str:
        """
        生成文本格式验证报告
        
        Args:
            df: 原始数据DataFrame
            result: 验证结果
            file_path: 保存路径（可选）
            
        Returns:
            str: 报告内容
        """
        report = StringIO()
        
        report.write("=" * 70 + "\n")
        report.write(f"{REPORT_TEMPLATE['title']}\n")
        report.write("=" * 70 + "\n\n")
        
        report.write("【项目信息】\n")
        report.write(f"  项目名称：{self.project_name}\n")
        report.write(f"  验证时间：{self.generated_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.write(f"  执行标准：{REPORT_TEMPLATE['standard']}\n")
        report.write(f"  测量等级：{result.statistics.get('survey_grade', '未设置')}\n")
        report.write("\n")
        
        report.write("【数据概况】\n")
        report.write(f"  测点总数：{result.statistics.get('total_points', 0)} 个\n")
        
        if 'x_range' in result.statistics:
            x_range = result.statistics['x_range']
            report.write(f"  X坐标范围：{x_range[0]:.3f} ~ {x_range[1]:.3f}\n")
        
        if 'y_range' in result.statistics:
            y_range = result.statistics['y_range']
            report.write(f"  Y坐标范围：{y_range[0]:.3f} ~ {y_range[1]:.3f}\n")
        
        if 'elevation_range' in result.statistics:
            elev_range = result.statistics['elevation_range']
            report.write(f"  高程范围：{elev_range[0]:.3f} ~ {elev_range[1]:.3f} m\n")
            report.write(f"  有效高程数：{result.statistics.get('elevation_count', 0)} 个\n")
        
        if 'closure_valid' in result.statistics:
            closure_status = "合格" if result.statistics['closure_valid'] else "不合格"
            report.write(f"  闭合差：{result.statistics.get('closure_error_mm', 0):.2f} mm ")
            report.write(f"(容许值：±{result.statistics.get('tolerance_mm', 0):.0f} mm) - {closure_status}\n")
        
        report.write("\n")
        
        report.write("【验证结果】\n")
        status = "✓ 验证通过" if result.is_valid else "✗ 验证未通过"
        report.write(f"  总体状态：{status}\n")
        report.write(f"  错误数量：{len(result.errors)} 项\n")
        report.write(f"  警告数量：{len(result.warnings)} 项\n")
        report.write("\n")
        
        if result.errors:
            report.write("【错误清单】\n")
            report.write("-" * 70 + "\n")
            for i, error in enumerate(result.errors, 1):
                report.write(f"\n{i}. 错误代码：{error.get('code', 'N/A')}\n")
                report.write(f"   错误描述：{error.get('message', '')}\n")
                if 'reference' in error:
                    report.write(f"   规范依据：{error['reference']}\n")
                if 'suggestion' in error:
                    report.write(f"   整改建议：{error['suggestion']}\n")
                if 'rows' in error:
                    report.write(f"   涉及行号：{error['rows'][:10]}\n")
            report.write("\n")
        
        if result.warnings:
            report.write("【警告清单】\n")
            report.write("-" * 70 + "\n")
            for i, warning in enumerate(result.warnings, 1):
                report.write(f"\n{i}. 警告代码：{warning.get('code', 'N/A')}\n")
                report.write(f"   警告描述：{warning.get('message', '')}\n")
                if 'reference' in warning:
                    report.write(f"   规范依据：{warning['reference']}\n")
                if 'suggestion' in warning:
                    report.write(f"   整改建议：{warning['suggestion']}\n")
            report.write("\n")
        
        report.write("【整改建议】\n")
        report.write("-" * 70 + "\n")
        
        suggestions = self._generate_suggestions(result)
        for i, suggestion in enumerate(suggestions, 1):
            report.write(f"{i}. {suggestion}\n")
        
        report.write("\n")
        report.write("=" * 70 + "\n")
        report.write("报告生成完毕\n")
        report.write("=" * 70 + "\n")
        
        content = report.getvalue()
        
        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        
        return content
    
    def _generate_suggestions(self, result: ValidationResult) -> List[str]:
        """生成整改建议"""
        suggestions = []
        
        error_codes = {e.get('code') for e in result.errors}
        warning_codes = {w.get('code') for w in result.warnings}
        
        if 'E001' in error_codes:
            suggestions.append("请补充缺失的点号信息，确保每个测点都有唯一标识")
        
        if 'E002' in error_codes:
            suggestions.append("请检查并补充缺失的坐标数据，坐标是测量的核心数据")
        
        if 'E003' in error_codes or 'E003' in warning_codes:
            suggestions.append("建议补充缺失的高程数据，以完整描述测点三维坐标")
        
        if 'E004' in warning_codes:
            suggestions.append("请核实超出测区范围的坐标点，确认是否为数据录入错误")
        
        if 'E005' in warning_codes:
            suggestions.append("请检查相邻点距离异常的测点，确认测量顺序和数据正确性")
        
        if 'E006' in error_codes:
            suggestions.append("闭合差超限，建议重新测量或检查高程数据计算过程")
        
        if 'E009' in warning_codes:
            suggestions.append("请核实重复点号，确认是否需要合并或区分处理")
        
        if not suggestions:
            suggestions.append("数据验证通过，建议定期复核测量数据以保证工程质量")
        
        return suggestions
    
    def generate_excel_report(self, df: pd.DataFrame,
                             result: ValidationResult,
                             file_path: str):
        """
        生成Excel格式验证报告
        
        Args:
            df: 原始数据DataFrame
            result: 验证结果
            file_path: 保存路径
        """
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            summary_data = {
                "项目": ["项目名称", "验证时间", "执行标准", "测量等级", 
                        "测点总数", "错误数量", "警告数量", "验证状态"],
                "内容": [
                    self.project_name,
                    self.generated_time.strftime('%Y-%m-%d %H:%M:%S'),
                    REPORT_TEMPLATE['standard'],
                    result.statistics.get('survey_grade', '未设置'),
                    result.statistics.get('total_points', 0),
                    len(result.errors),
                    len(result.warnings),
                    "通过" if result.is_valid else "未通过"
                ]
            }
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='验证摘要', index=False)
            
            if result.errors:
                errors_df = pd.DataFrame(result.errors)
                errors_df.to_excel(writer, sheet_name='错误清单', index=False)
            
            if result.warnings:
                warnings_df = pd.DataFrame(result.warnings)
                warnings_df.to_excel(writer, sheet_name='警告清单', index=False)
            
            df.to_excel(writer, sheet_name='原始数据', index=False)
            
            validated_df = df.copy()
            validated_df['验证状态'] = '正常'
            
            for error in result.errors:
                if 'rows' in error:
                    for row in error['rows']:
                        if row <= len(validated_df):
                            validated_df.loc[row - 1, '验证状态'] = '错误'
            
            for warning in result.warnings:
                if 'rows' in warning:
                    for row in warning['rows']:
                        if row <= len(validated_df):
                            if validated_df.loc[row - 1, '验证状态'] == '正常':
                                validated_df.loc[row - 1, '验证状态'] = '警告'
            
            validated_df.to_excel(writer, sheet_name='验证结果', index=False)


class DXFExporter:
    """DXF格式导出器"""
    
    def __init__(self):
        if not DXF_AVAILABLE:
            raise ImportError("ezdxf库未安装，无法导出DXF格式。请执行: pip install ezdxf")
    
    def export_to_dxf(self, df: pd.DataFrame, 
                     result: ValidationResult,
                     file_path: str,
                     layer_prefix: str = "SURVEY"):
        """
        导出验证结果到DXF文件
        
        Args:
            df: 测量数据DataFrame
            result: 验证结果
            file_path: 输出文件路径
            layer_prefix: 图层前缀
        """
        doc = ezdxf.new()
        msp = doc.modelspace()
        
        doc.layers.new(name=f'{layer_prefix}_VALID', dxfattribs={'color': 3})
        doc.layers.new(name=f'{layer_prefix}_ERROR', dxfattribs={'color': 1})
        doc.layers.new(name=f'{layer_prefix}_WARNING', dxfattribs={'color': 2})
        doc.layers.new(name=f'{layer_prefix}_TEXT', dxfattribs={'color': 7})
        
        error_rows = set()
        for error in result.errors:
            if 'rows' in error:
                error_rows.update(error['rows'])
        
        warning_rows = set()
        for warning in result.warnings:
            if 'rows' in warning:
                warning_rows.update(warning['rows'])
        
        for idx, row in df.iterrows():
            row_num = idx + 1
            
            x = pd.to_numeric(row.get('x_coord'), errors='coerce')
            y = pd.to_numeric(row.get('y_coord'), errors='coerce')
            
            if pd.isna(x) or pd.isna(y):
                continue
            
            point_id = str(row.get('point_id', f'P{row_num}'))
            
            if row_num in error_rows:
                layer = f'{layer_prefix}_ERROR'
            elif row_num in warning_rows:
                layer = f'{layer_prefix}_WARNING'
            else:
                layer = f'{layer_prefix}_VALID'
            
            msp.add_point((x, y, 0), dxfattribs={'layer': layer})
            
            msp.add_text(
                point_id,
                height=0.5,
                dxfattribs={'layer': f'{layer_prefix}_TEXT'}
            ).set_placement((x + 0.5, y + 0.5, 0))
            
            elevation = row.get('elevation')
            if pd.notna(elevation):
                try:
                    elev_val = float(elevation)
                    msp.add_text(
                        f'H={elev_val:.3f}',
                        height=0.3,
                        dxfattribs={'layer': f'{layer_prefix}_TEXT'}
                    ).set_placement((x + 0.5, y - 0.5, 0))
                except (ValueError, TypeError):
                    pass
        
        doc.saveas(file_path)
    
    def export_points_only(self, df: pd.DataFrame, file_path: str):
        """仅导出测点（不包含验证结果）"""
        doc = ezdxf.new()
        msp = doc.modelspace()
        
        doc.layers.new(name='POINTS', dxfattribs={'color': 3})
        doc.layers.new(name='LABELS', dxfattribs={'color': 7})
        
        for idx, row in df.iterrows():
            x = pd.to_numeric(row.get('x_coord'), errors='coerce')
            y = pd.to_numeric(row.get('y_coord'), errors='coerce')
            
            if pd.isna(x) or pd.isna(y):
                continue
            
            point_id = str(row.get('point_id', f'P{idx+1}'))
            
            msp.add_point((x, y, 0), dxfattribs={'layer': 'POINTS'})
            msp.add_text(
                point_id,
                height=0.5,
                dxfattribs={'layer': 'LABELS'}
            ).set_placement((x + 0.5, y + 0.5, 0))
        
        doc.saveas(file_path)

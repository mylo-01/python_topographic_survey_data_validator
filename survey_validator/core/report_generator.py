"""报告生成模块 - 支持多种格式导出"""
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import io

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, Image, KeepTogether
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import ezdxf
from ezdxf.enums import TextEntityAlignment

from models.survey_data import ValidationResult, ValidationError, ValidationLevel, SurveyPoint
from utils.helpers import format_report_date, format_coordinate, sanitize_filename
from utils.exceptions import ExportError
from config.settings import get_settings


class ReportGenerator:
    """报告生成器"""
    
    def __init__(self):
        self.settings = get_settings()
    
    def generate_pdf_report(self, result: ValidationResult, 
                           output_path: Optional[str] = None) -> str:
        """
        生成PDF验证报告
        
        Args:
            result: 验证结果
            output_path: 输出路径（可选）
            
        Returns:
            生成的文件路径
        """
        if output_path is None:
            base_name = sanitize_filename(
                Path(result.file_name).stem + "_验证报告"
            )
            output_path = f"{base_name}.pdf"
        
        try:
            doc = SimpleDocTemplate(
                output_path,
                pagesize=A4,
                rightMargin=2*cm,
                leftMargin=2*cm,
                topMargin=2*cm,
                bottomMargin=2*cm
            )
            
            # 注册中文字体（使用系统默认字体）
            try:
                # 尝试注册常见中文字体
                font_paths = [
                    "C:/Windows/Fonts/simhei.ttf",  # 黑体
                    "C:/Windows/Fonts/simsun.ttc",  # 宋体
                    "C:/Windows/Fonts/msyh.ttc",    # 微软雅黑
                ]
                for font_path in font_paths:
                    if os.path.exists(font_path):
                        pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                        break
            except Exception:
                pass
            
            styles = getSampleStyleSheet()
            
            # 创建自定义样式
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                spaceAfter=30,
                alignment=1  # 居中
            )
            
            heading2_style = ParagraphStyle(
                'CustomHeading2',
                parent=styles['Heading2'],
                fontSize=14,
                spaceAfter=12
            )
            
            normal_style = styles['Normal']
            
            story = []
            
            # 报告标题
            story.append(Paragraph("土木工程测量数据验证报告", title_style))
            story.append(Spacer(1, 20))
            
            # 基本信息
            story.append(Paragraph("一、基本信息", heading2_style))
            basic_info = [
                ["验证编号", result.validation_id],
                ["数据文件", result.file_name],
                ["验证时间", format_report_date(result.validation_time)],
                ["测量等级", result.survey_level or "未指定"],
                ["总点数", str(result.total_points)],
                ["有效点数", str(result.valid_points)],
                ["错误数", str(result.error_count)],
                ["警告数", str(result.warning_count)],
            ]
            
            if result.x_min is not None:
                basic_info.extend([
                    ["X坐标范围", f"{result.x_min:.3f} ~ {result.x_max:.3f}"],
                    ["Y坐标范围", f"{result.y_min:.3f} ~ {result.y_max:.3f}"],
                ])
            
            t = Table(basic_info, colWidths=[4*cm, 10*cm])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            story.append(t)
            story.append(Spacer(1, 20))
            
            # 验证结论
            story.append(Paragraph("二、验证结论", heading2_style))
            if result.is_valid():
                conclusion = "✓ 数据验证通过，符合规范要求"
                conclusion_color = colors.green
            elif result.has_critical_errors():
                conclusion = "✗ 数据存在严重错误，需要整改后重新验证"
                conclusion_color = colors.red
            else:
                conclusion = "⚠ 数据存在警告，建议检查确认"
                conclusion_color = colors.orange
            
            story.append(Paragraph(
                f"<font color='{conclusion_color.hexval()}'>{conclusion}</font>",
                normal_style
            ))
            story.append(Spacer(1, 20))
            
            # 详细错误列表
            if result.errors:
                story.append(Paragraph("三、详细问题列表", heading2_style))
                
                # 按级别分组
                errors_by_level = {
                    ValidationLevel.CRITICAL: [],
                    ValidationLevel.ERROR: [],
                    ValidationLevel.WARNING: [],
                    ValidationLevel.INFO: []
                }
                
                for error in result.errors:
                    errors_by_level[error.level].append(error)
                
                for level in [ValidationLevel.CRITICAL, ValidationLevel.ERROR, 
                             ValidationLevel.WARNING, ValidationLevel.INFO]:
                    level_errors = errors_by_level[level]
                    if level_errors:
                        story.append(Paragraph(
                            f"{level.value} ({len(level_errors)}项)",
                            heading2_style
                        ))
                        
                        for error in level_errors:
                            error_data = [
                                ["错误类型", error.error_type],
                                ["问题描述", error.message],
                            ]
                            
                            if error.point_id:
                                error_data.append(["相关点号", error.point_id])
                            if error.line_number:
                                error_data.append(["行号", str(error.line_number)])
                            if error.spec_reference:
                                error_data.append(["规范引用", error.spec_reference])
                            if error.suggestion:
                                error_data.append(["整改建议", error.suggestion])
                            
                            t = Table(error_data, colWidths=[3*cm, 11*cm])
                            t.setStyle(TableStyle([
                                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                                ('FONTSIZE', (0, 0), (-1, -1), 9),
                                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                            ]))
                            story.append(t)
                            story.append(Spacer(1, 10))
            
            # 有效点列表
            if result.validated_points:
                story.append(PageBreak())
                story.append(Paragraph("四、有效点坐标列表", heading2_style))
                
                point_data = [["序号", "点号", "X坐标", "Y坐标", "高程", "代码"]]
                for i, point in enumerate(result.validated_points, 1):
                    point_data.append([
                        str(i),
                        point.point_id,
                        format_coordinate(point.x),
                        format_coordinate(point.y),
                        format_coordinate(point.elevation),
                        point.code or ""
                    ])
                
                t = Table(point_data, repeatRows=1)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                story.append(t)
            
            # 生成PDF
            doc.build(story)
            return output_path
            
        except Exception as e:
            raise ExportError(f"PDF生成失败: {str(e)}", "PDF")
    
    def generate_excel_report(self, result: ValidationResult,
                              output_path: Optional[str] = None) -> str:
        """
        生成Excel验证报告
        
        Args:
            result: 验证结果
            output_path: 输出路径（可选）
            
        Returns:
            生成的文件路径
        """
        if output_path is None:
            base_name = sanitize_filename(
                Path(result.file_name).stem + "_验证报告"
            )
            output_path = f"{base_name}.xlsx"
        
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # 基本信息表
                basic_info = {
                    "项目": ["验证编号", "数据文件", "验证时间", "测量等级",
                           "总点数", "有效点数", "错误数", "警告数"],
                    "值": [
                        result.validation_id,
                        result.file_name,
                        format_report_date(result.validation_time),
                        result.survey_level or "未指定",
                        result.total_points,
                        result.valid_points,
                        result.error_count,
                        result.warning_count
                    ]
                }
                
                if result.x_min is not None:
                    basic_info["项目"].extend(["X坐标范围", "Y坐标范围"])
                    basic_info["值"].extend([
                        f"{result.x_min:.3f} ~ {result.x_max:.3f}",
                        f"{result.y_min:.3f} ~ {result.y_max:.3f}"
                    ])
                
                df_info = pd.DataFrame(basic_info)
                df_info.to_excel(writer, sheet_name='基本信息', index=False)
                
                # 错误列表
                if result.errors:
                    errors_data = []
                    for error in result.errors:
                        errors_data.append({
                            "级别": error.level.value,
                            "错误类型": error.error_type,
                            "问题描述": error.message,
                            "点号": error.point_id or "",
                            "行号": error.line_number or "",
                            "规范引用": error.spec_reference or "",
                            "整改建议": error.suggestion or ""
                        })
                    
                    df_errors = pd.DataFrame(errors_data)
                    df_errors.to_excel(writer, sheet_name='问题列表', index=False)
                
                # 有效点列表
                if result.validated_points:
                    points_data = []
                    for i, point in enumerate(result.validated_points, 1):
                        points_data.append({
                            "序号": i,
                            "点号": point.point_id,
                            "X坐标": point.x,
                            "Y坐标": point.y,
                            "高程": point.elevation,
                            "代码": point.code or "",
                            "描述": point.description or ""
                        })
                    
                    df_points = pd.DataFrame(points_data)
                    df_points.to_excel(writer, sheet_name='有效点坐标', index=False)
                
                # 验证结论
                conclusion_data = {
                    "验证结论": ["通过" if result.is_valid() else "未通过"],
                    "严重错误": ["有" if result.has_critical_errors() else "无"],
                    "建议": ["数据符合规范要求" if result.is_valid() 
                           else "请根据问题列表整改后重新验证"]
                }
                df_conclusion = pd.DataFrame(conclusion_data)
                df_conclusion.to_excel(writer, sheet_name='验证结论', index=False)
            
            return output_path
            
        except Exception as e:
            raise ExportError(f"Excel生成失败: {str(e)}", "Excel")
    
    def generate_text_report(self, result: ValidationResult,
                            output_path: Optional[str] = None) -> str:
        """
        生成文本验证报告
        
        Args:
            result: 验证结果
            output_path: 输出路径（可选）
            
        Returns:
            生成的文件路径
        """
        if output_path is None:
            base_name = sanitize_filename(
                Path(result.file_name).stem + "_验证报告"
            )
            output_path = f"{base_name}.txt"
        
        try:
            lines = []
            lines.append("=" * 60)
            lines.append("土木工程测量数据验证报告")
            lines.append("=" * 60)
            lines.append("")
            
            # 基本信息
            lines.append("一、基本信息")
            lines.append("-" * 40)
            lines.append(f"验证编号: {result.validation_id}")
            lines.append(f"数据文件: {result.file_name}")
            lines.append(f"验证时间: {format_report_date(result.validation_time)}")
            lines.append(f"测量等级: {result.survey_level or '未指定'}")
            lines.append(f"总点数: {result.total_points}")
            lines.append(f"有效点数: {result.valid_points}")
            lines.append(f"错误数: {result.error_count}")
            lines.append(f"警告数: {result.warning_count}")
            
            if result.x_min is not None:
                lines.append(f"X坐标范围: {result.x_min:.3f} ~ {result.x_max:.3f}")
                lines.append(f"Y坐标范围: {result.y_min:.3f} ~ {result.y_max:.3f}")
            
            lines.append("")
            
            # 验证结论
            lines.append("二、验证结论")
            lines.append("-" * 40)
            if result.is_valid():
                lines.append("✓ 数据验证通过，符合规范要求")
            elif result.has_critical_errors():
                lines.append("✗ 数据存在严重错误，需要整改后重新验证")
            else:
                lines.append("⚠ 数据存在警告，建议检查确认")
            lines.append("")
            
            # 详细错误
            if result.errors:
                lines.append("三、详细问题列表")
                lines.append("-" * 40)
                
                for error in result.errors:
                    lines.append(f"\n[{error.level.value}] {error.error_type}")
                    lines.append(f"  描述: {error.message}")
                    if error.point_id:
                        lines.append(f"  点号: {error.point_id}")
                    if error.line_number:
                        lines.append(f"  行号: {error.line_number}")
                    if error.spec_reference:
                        lines.append(f"  规范: {error.spec_reference}")
                    if error.suggestion:
                        lines.append(f"  建议: {error.suggestion}")
                
                lines.append("")
            
            # 有效点列表
            if result.validated_points:
                lines.append("四、有效点坐标列表")
                lines.append("-" * 40)
                lines.append(f"{'序号':<6}{'点号':<12}{'X坐标':<15}{'Y坐标':<15}{'高程':<10}{'代码'}")
                lines.append("-" * 70)
                
                for i, point in enumerate(result.validated_points, 1):
                    lines.append(
                        f"{i:<6}{point.point_id:<12}"
                        f"{point.x:<15.3f}{point.y:<15.3f}"
                        f"{point.elevation:<10.3f}{point.code or ''}"
                    )
            
            lines.append("")
            lines.append("=" * 60)
            lines.append("报告结束")
            lines.append("=" * 60)
            
            # 写入文件
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            
            return output_path
            
        except Exception as e:
            raise ExportError(f"文本报告生成失败: {str(e)}", "TXT")


class DXFExporter:
    """DXF导出器"""
    
    def __init__(self):
        self.settings = get_settings()
    
    def export_points(self, result: ValidationResult,
                     output_path: Optional[str] = None,
                     include_errors: bool = True) -> str:
        """
        导出点为DXF格式
        
        Args:
            result: 验证结果
            output_path: 输出路径（可选）
            include_errors: 是否包含错误点
            
        Returns:
            生成的文件路径
        """
        if output_path is None:
            base_name = sanitize_filename(
                Path(result.file_name).stem + "_验证结果"
            )
            output_path = f"{base_name}.dxf"
        
        try:
            # 创建DXF文档
            doc = ezdxf.new(self.settings.output_config.dxf_version)
            msp = doc.modelspace()
            
            # 设置图层
            layer_points = self.settings.output_config.dxf_layer_points
            layer_errors = self.settings.output_config.dxf_layer_errors
            
            doc.layers.add(layer_points, color=2)  # 黄色
            doc.layers.add(layer_errors, color=1)  # 红色
            
            # 添加有效点
            for point in result.validated_points:
                self._add_point_to_dxf(msp, point, layer_points)
            
            # 添加错误点（如果启用）
            if include_errors:
                error_point_ids = set()
                for error in result.errors:
                    if error.point_id and error.level in [ValidationLevel.ERROR, ValidationLevel.CRITICAL]:
                        error_point_ids.add(error.point_id)
                
                for point in result.validated_points:
                    if point.point_id in error_point_ids:
                        self._add_error_marker(msp, point, layer_errors)
            
            # 保存文件
            doc.saveas(output_path)
            return output_path
            
        except Exception as e:
            raise ExportError(f"DXF导出失败: {str(e)}", "DXF")
    
    def _add_point_to_dxf(self, msp, point: SurveyPoint, layer: str) -> None:
        """添加点到DXF"""
        # 添加点实体
        dxf_point = msp.add_point((point.x, point.y, point.elevation))
        dxf_point.dxf.layer = layer
        
        # 添加点号标注
        text = msp.add_text(
            point.point_id,
            height=1.0,
            dxfattribs={
                'layer': layer,
                'insert': (point.x + 0.5, point.y + 0.5)
            }
        )
        
        # 添加高程标注（如果有）
        if point.elevation != 0:
            elev_text = msp.add_text(
                f"H={point.elevation:.2f}",
                height=0.8,
                dxfattribs={
                    'layer': layer,
                    'insert': (point.x + 0.5, point.y - 0.5)
                }
            )
    
    def _add_error_marker(self, msp, point: SurveyPoint, layer: str) -> None:
        """添加错误标记"""
        # 添加红色圆圈标记错误点
        circle = msp.add_circle(
            center=(point.x, point.y),
            radius=2.0,
            dxfattribs={'layer': layer}
        )
        
        # 添加错误标记文字
        error_text = msp.add_text(
            "ERROR",
            height=1.2,
            dxfattribs={
                'layer': layer,
                'insert': (point.x - 1.5, point.y + 2.5),
                'color': 1  # 红色
            }
        )
    
    def export_comparison(self, results: List[ValidationResult],
                         output_path: Optional[str] = None) -> str:
        """
        导出多个验证结果的对比DXF（用不同颜色区分）
        
        Args:
            results: 多个验证结果
            output_path: 输出路径（可选）
            
        Returns:
            生成的文件路径
        """
        if output_path is None:
            output_path = "批量验证结果对比.dxf"
        
        try:
            doc = ezdxf.new(self.settings.output_config.dxf_version)
            msp = doc.modelspace()
            
            # 为每个结果创建不同颜色的图层
            colors = [2, 3, 4, 5, 6, 7]  # 黄绿青蓝品红白
            
            for i, result in enumerate(results):
                layer_name = f"DATA_{i+1}_{Path(result.file_name).stem[:20]}"
                color = colors[i % len(colors)]
                doc.layers.add(layer_name, color=color)
                
                for point in result.validated_points:
                    self._add_point_to_dxf(msp, point, layer_name)
            
            doc.saveas(output_path)
            return output_path
            
        except Exception as e:
            raise ExportError(f"对比DXF导出失败: {str(e)}", "DXF")

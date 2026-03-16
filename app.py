import streamlit as st
import pandas as pd
import numpy as np
import os
import tempfile
from datetime import datetime
from typing import List, Tuple, Optional

from config import SURVEY_GRADES, DISTANCE_RULES, DEFAULT_COORDINATE_BOUNDS
from data_reader import DataReader, convert_to_numeric
from validator import SurveyDataValidator, ValidationResult
from report_generator import ReportGenerator, DXFExporter

st.set_page_config(
    page_title="土木工程测量数据验证工具",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #333;
        margin-top: 1rem;
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        background-color: #f8d7da;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .warning-box {
        padding: 1rem;
        background-color: #fff3cd;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    if 'uploaded_files' not in st.session_state:
        st.session_state.uploaded_files = []
    if 'df' not in st.session_state:
        st.session_state.df = None
    if 'validation_result' not in st.session_state:
        st.session_state.validation_result = None
    if 'errors' not in st.session_state:
        st.session_state.errors = []


def sidebar_settings():
    st.sidebar.header("⚙️ 参数设置")
    
    st.sidebar.subheader("测量等级")
    survey_grade = st.sidebar.selectbox(
        "选择测量等级",
        options=list(SURVEY_GRADES.keys()),
        index=1,
        help="根据GB 50026-2020选择测量等级"
    )
    
    grade_config = SURVEY_GRADES[survey_grade]
    st.sidebar.info(f"**{grade_config['description']}**\n\n依据：{grade_config['reference']}")
    
    st.sidebar.subheader("坐标范围")
    col1, col2 = st.sidebar.columns(2)
    
    with col1:
        x_min = st.number_input("X最小值", value=DEFAULT_COORDINATE_BOUNDS['x_min'], format="%.3f")
        y_min = st.number_input("Y最小值", value=DEFAULT_COORDINATE_BOUNDS['y_min'], format="%.3f")
    
    with col2:
        x_max = st.number_input("X最大值", value=DEFAULT_COORDINATE_BOUNDS['x_max'], format="%.3f")
        y_max = st.number_input("Y最大值", value=DEFAULT_COORDINATE_BOUNDS['y_max'], format="%.3f")
    
    st.sidebar.subheader("距离验证")
    col3, col4 = st.sidebar.columns(2)
    with col3:
        min_dist = st.number_input("最小距离", value=DISTANCE_RULES['min_distance'], format="%.2f")
    with col4:
        max_dist = st.number_input("最大距离", value=DISTANCE_RULES['max_distance'], format="%.1f")
    
    return {
        'survey_grade': survey_grade,
        'x_min': x_min,
        'x_max': x_max,
        'y_min': y_min,
        'y_max': y_max,
        'min_dist': min_dist,
        'max_dist': max_dist
    }


def file_upload_section():
    st.header("📁 数据上传")
    
    uploaded_files = st.file_uploader(
        "上传测量数据文件",
        type=['txt', 'dat', 'csv'],
        accept_multiple_files=True,
        help="支持全站仪TXT/DAT格式、GPS导出CSV格式，可批量上传"
    )
    
    if uploaded_files:
        st.success(f"已上传 {len(uploaded_files)} 个文件")
        
        for file in uploaded_files:
            st.write(f"- {file.name} ({file.size / 1024:.1f} KB)")
    
    return uploaded_files


def process_files(uploaded_files, settings) -> Tuple[Optional[pd.DataFrame], List]:
    if not uploaded_files:
        return None, [{"code": "E008", "message": "请先上传文件", "level": "error"}]
    
    reader = DataReader()
    all_errors = []
    all_dfs = []
    
    for uploaded_file in uploaded_files:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_path = tmp_file.name
        
        try:
            df, errors = reader.read_file(tmp_path)
            all_errors.extend(errors)
            
            if df is not None:
                df['_source_file'] = uploaded_file.name
                all_dfs.append(df)
        finally:
            os.unlink(tmp_path)
    
    if all_dfs:
        combined_df = pd.concat(all_dfs, ignore_index=True)
        
        numeric_columns = ['x_coord', 'y_coord', 'elevation']
        for col in numeric_columns:
            if col in combined_df.columns:
                combined_df[col] = pd.to_numeric(combined_df[col], errors='coerce')
        
        return combined_df, all_errors
    
    return None, all_errors


def display_data_preview(df: pd.DataFrame):
    st.subheader("📊 数据预览")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("测点总数", len(df))
    
    with col2:
        if 'x_coord' in df.columns:
            x_valid = df['x_coord'].notna().sum()
            st.metric("有效X坐标", x_valid)
    
    with col3:
        if 'y_coord' in df.columns:
            y_valid = df['y_coord'].notna().sum()
            st.metric("有效Y坐标", y_valid)
    
    with col4:
        if 'elevation' in df.columns:
            elev_valid = df['elevation'].notna().sum()
            st.metric("有效高程", elev_valid)
    
    st.dataframe(df.head(20), use_container_width=True)
    
    if len(df) > 20:
        st.info(f"显示前20行，共 {len(df)} 行数据")


def display_validation_result(result: ValidationResult, df: pd.DataFrame):
    st.header("📋 验证结果")
    
    if result.is_valid:
        st.markdown('<div class="success-box">✅ <strong>验证通过</strong> - 数据符合规范要求</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="error-box">❌ <strong>验证未通过</strong> - 请查看下方问题清单</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("测点总数", result.statistics.get('total_points', 0))
    
    with col2:
        error_count = len(result.errors)
        st.metric("错误数量", error_count, delta=None if error_count == 0 else f"-{error_count}")
    
    with col3:
        warning_count = len(result.warnings)
        st.metric("警告数量", warning_count)
    
    if result.errors:
        st.subheader("🔴 错误清单")
        for i, error in enumerate(result.errors, 1):
            with st.expander(f"错误 {i}: {error.get('code', 'N/A')} - {error.get('message', '')[:50]}...", expanded=(i<=3)):
                st.write(f"**错误代码**: {error.get('code', 'N/A')}")
                st.write(f"**错误描述**: {error.get('message', '')}")
                if 'reference' in error:
                    st.write(f"**规范依据**: {error['reference']}")
                if 'suggestion' in error:
                    st.write(f"**整改建议**: {error['suggestion']}")
                if 'rows' in error:
                    st.write(f"**涉及行号**: {error['rows'][:10]}")
    
    if result.warnings:
        st.subheader("⚠️ 警告清单")
        for i, warning in enumerate(result.warnings, 1):
            with st.expander(f"警告 {i}: {warning.get('code', 'N/A')} - {warning.get('message', '')[:50]}...", expanded=(i<=3)):
                st.write(f"**警告代码**: {warning.get('code', 'N/A')}")
                st.write(f"**警告描述**: {warning.get('message', '')}")
                if 'reference' in warning:
                    st.write(f"**规范依据**: {warning['reference']}")
                if 'suggestion' in warning:
                    st.write(f"**整改建议**: {warning['suggestion']}")


def export_section(df: pd.DataFrame, result: ValidationResult, settings: dict):
    st.header("📥 导出结果")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📄 生成文本报告", use_container_width=True):
            report_gen = ReportGenerator(settings.get('project_name', '测量数据验证'))
            report_content = report_gen.generate_text_report(df, result)
            
            st.download_button(
                label="下载文本报告",
                data=report_content,
                file_name=f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain",
                use_container_width=True
            )
    
    with col2:
        if st.button("📊 生成Excel报告", use_container_width=True):
            report_gen = ReportGenerator(settings.get('project_name', '测量数据验证'))
            
            with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                report_gen.generate_excel_report(df, result, tmp.name)
                with open(tmp.name, 'rb') as f:
                    excel_data = f.read()
                os.unlink(tmp.name)
            
            st.download_button(
                label="下载Excel报告",
                data=excel_data,
                file_name=f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
    
    with col3:
        try:
            if st.button("📐 导出DXF文件", use_container_width=True):
                dxf_exporter = DXFExporter()
                
                with tempfile.NamedTemporaryFile(delete=False, suffix='.dxf') as tmp:
                    dxf_exporter.export_to_dxf(df, result, tmp.name)
                    with open(tmp.name, 'rb') as f:
                        dxf_data = f.read()
                    os.unlink(tmp.name)
                
                st.download_button(
                    label="下载DXF文件",
                    data=dxf_data,
                    file_name=f"survey_points_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dxf",
                    mime="application/dxf",
                    use_container_width=True
                )
        except ImportError:
            st.warning("DXF导出需要安装ezdxf库：`pip install ezdxf`")


def main():
    init_session_state()
    
    st.markdown('<p class="main-header">📐 土木工程测量数据验证工具</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #666;">依据 GB 50026-2020《工程测量标准》</p>', unsafe_allow_html=True)
    
    settings = sidebar_settings()
    
    tab1, tab2, tab3 = st.tabs(["数据上传与验证", "使用说明", "关于"])
    
    with tab1:
        uploaded_files = file_upload_section()
        
        project_name = st.text_input("项目名称", value="测量数据验证项目")
        settings['project_name'] = project_name
        
        col_validate, col_clear = st.columns([1, 1])
        
        with col_validate:
            validate_btn = st.button("🔍 开始验证", type="primary", use_container_width=True)
        
        with col_clear:
            clear_btn = st.button("🗑️ 清除数据", use_container_width=True)
        
        if clear_btn:
            st.session_state.df = None
            st.session_state.validation_result = None
            st.session_state.errors = []
            st.rerun()
        
        if validate_btn and uploaded_files:
            with st.spinner("正在处理数据..."):
                df, errors = process_files(uploaded_files, settings)
                
                if df is not None:
                    st.session_state.df = df
                    
                    validator = SurveyDataValidator(
                        survey_grade=settings['survey_grade'],
                        coordinate_bounds={
                            'x_min': settings['x_min'],
                            'x_max': settings['x_max'],
                            'y_min': settings['y_min'],
                            'y_max': settings['y_max']
                        }
                    )
                    
                    result = validator.validate(df)
                    st.session_state.validation_result = result
                    st.session_state.errors = errors
                else:
                    st.error("数据处理失败，请检查文件格式")
                    for error in errors:
                        st.error(error.get('message', str(error)))
        
        if st.session_state.df is not None:
            display_data_preview(st.session_state.df)
        
        if st.session_state.validation_result is not None:
            display_validation_result(st.session_state.validation_result, st.session_state.df)
            export_section(st.session_state.df, st.session_state.validation_result, settings)
    
    with tab2:
        st.header("📖 使用说明")
        
        st.subheader("1. 支持的数据格式")
        st.write("- **全站仪格式**: TXT、DAT文件")
        st.write("- **GPS格式**: CSV文件")
        st.write("- **自动识别字段**: 点号、X坐标、Y坐标、高程")
        
        st.subheader("2. 验证规则（依据GB 50026-2020）")
        st.write("- **坐标范围验证**: 检查坐标是否在设定的测区范围内")
        st.write("- **相邻点距离验证**: 距离<0.1m或>100m时预警")
        st.write("- **闭合差精度验证**: 一级≤±5mm，二级≤±10mm")
        st.write("- **数据完整性验证**: 检查必填字段是否缺失")
        
        st.subheader("3. 操作步骤")
        st.write("1. 在左侧设置测量等级和坐标范围")
        st.write("2. 上传测量数据文件（支持批量上传）")
        st.write("3. 点击「开始验证」按钮")
        st.write("4. 查看验证结果并导出报告")
        
        st.subheader("4. 导出格式")
        st.write("- **文本报告**: 符合工程归档要求的验证报告")
        st.write("- **Excel报告**: 包含验证摘要、问题清单、原始数据")
        st.write("- **DXF文件**: 可直接导入CAD的测点文件")
    
    with tab3:
        st.header("ℹ️ 关于")
        
        st.write("**土木工程测量数据验证工具**")
        st.write("版本: 1.0.0")
        st.write("")
        st.write("**执行标准**: GB 50026-2020《工程测量标准》")
        st.write("")
        st.write("**功能特点**:")
        st.write("- 支持多种测量设备数据格式")
        st.write("- 自动识别字段映射")
        st.write("- 严格依据国家标准验证")
        st.write("- 生成专业验证报告")
        st.write("- 支持CAD格式导出")
        st.write("")
        st.write("**技术支持**: 如有问题请联系开发团队")


if __name__ == "__main__":
    main()

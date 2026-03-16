import streamlit as st
import pandas as pd
import numpy as np
import os
import tempfile
from datetime import datetime

from data_reader import SurveyDataReader, batch_read_files
from validator import SurveyValidator, batch_validate
from exporter import ReportGenerator, DXFExporter, export_validated_data

st.set_page_config(
    page_title="土木工程测量数据验证工具",
    page_icon="📏",
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    st.title("📏 土木工程测量数据验证工具")
    st.markdown("""
    依据 **GB 50026-2020《工程测量规范》** 开发，支持全站仪TXT/DAT、GPS CSV格式数据验证。
    """)
    
    with st.sidebar:
        st.header("⚙️ 参数设置")
        
        st.subheader("项目测区边界")
        use_bounds = st.checkbox("启用坐标范围验证", value=False)
        x_min = st.number_input("X坐标最小值", value=0.0, step=1.0, disabled=not use_bounds)
        x_max = st.number_input("X坐标最大值", value=1000.0, step=1.0, disabled=not use_bounds)
        y_min = st.number_input("Y坐标最小值", value=0.0, step=1.0, disabled=not use_bounds)
        y_max = st.number_input("Y坐标最大值", value=1000.0, step=1.0, disabled=not use_bounds)
        
        project_bounds = {
            'x': (x_min, x_max) if use_bounds else None,
            'y': (y_min, y_max) if use_bounds else None
        } if use_bounds else None
        
        st.subheader("测量等级")
        survey_level = st.selectbox("选择测量等级", options=["一级", "二级"], index=1)
        
        st.subheader("距离阈值")
        min_dist = st.number_input("最小相邻距离(m)", value=0.1, step=0.1, format="%.1f")
        max_dist = st.number_input("最大相邻距离(m)", value=100.0, step=10.0)
        
        SurveyValidator.DISTANCE_THRESHOLDS = {'min': min_dist, 'max': max_dist}
    
    tab1, tab2 = st.tabs(["📤 文件上传与验证", "📊 批量处理"])
    
    with tab1:
        st.subheader("上传测量数据文件")
        uploaded_files = st.file_uploader(
            "选择文件 (支持 CSV, TXT, DAT 格式)",
            type=['csv', 'txt', 'dat'],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            for uploaded_file in uploaded_files:
                st.markdown(f"---\n### 📄 {uploaded_file.name}")
                
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp_file:
                    tmp_file.write(uploaded_file.getvalue())
                    temp_path = tmp_file.name
                
                try:
                    reader = SurveyDataReader()
                    df = reader.read_file(temp_path)
                    
                    st.success("✅ 文件读取成功！")
                    
                    with st.expander("查看数据预览"):
                        st.dataframe(df.head(10), use_container_width=True)
                        st.caption(f"共 {len(df)} 条记录，{len(df.columns)} 个字段")
                    
                    if st.button(f"开始验证 - {uploaded_file.name}", key=f"validate_{uploaded_file.name}"):
                        with st.spinner("正在执行验证..."):
                            validator = SurveyValidator()
                            result = validator.validate_all(df, project_bounds, survey_level)
                            
                            display_validation_results(result)
                            
                            st.session_state[f"result_{uploaded_file.name}"] = result
                            st.session_state[f"data_{uploaded_file.name}"] = df
                    
                    if f"result_{uploaded_file.name}" in st.session_state:
                        result = st.session_state[f"result_{uploaded_file.name}"]
                        df = st.session_state[f"data_{uploaded_file.name}"]
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.html') as tmp:
                                report_gen = ReportGenerator()
                                report_path = report_gen.save_html_report(result, tmp.name)
                                with open(report_path, 'rb') as f:
                                    st.download_button(
                                        label="📥 下载验证报告(HTML)",
                                        data=f.read(),
                                        file_name=f"验证报告_{uploaded_file.name.split('.')[0]}_{datetime.now().strftime('%Y%m%d')}.html",
                                        mime="text/html"
                                    )
                        
                        with col2:
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.dxf') as tmp:
                                try:
                                    dxf_exp = DXFExporter()
                                    dxf_path = dxf_exp.export_to_dxf(df, tmp.name)
                                    with open(dxf_path, 'rb') as f:
                                        st.download_button(
                                            label="📥 下载DXF文件",
                                            data=f.read(),
                                            file_name=f"测量数据_{uploaded_file.name.split('.')[0]}.dxf",
                                            mime="application/dxf"
                                        )
                                except Exception as e:
                                    st.warning(f"DXF导出失败: {str(e)}")
                        
                        with col3:
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp:
                                export_validated_data(df, tmp.name)
                                with open(tmp.name, 'rb') as f:
                                    st.download_button(
                                        label="📥 下载有效数据(CSV)",
                                        data=f.read(),
                                        file_name=f"有效数据_{uploaded_file.name.split('.')[0]}.csv",
                                        mime="text/csv"
                                    )
                
                except Exception as e:
                    st.error(f"❌ 处理文件失败: {str(e)}")
                finally:
                    if os.path.exists(temp_path):
                        os.unlink(temp_path)
    
    with tab2:
        st.subheader("批量文件处理")
        batch_files = st.file_uploader(
            "选择多个文件进行批量处理",
            type=['csv', 'txt', 'dat'],
            accept_multiple_files=True,
            key="batch_upload"
        )
        
        if batch_files and st.button("开始批量验证"):
            temp_files = []
            for f in batch_files:
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(f.name)[1]) as tmp:
                    tmp.write(f.getvalue())
                    temp_files.append({'file': f, 'path': tmp.name})
            
            results_list = []
            progress_bar = st.progress(0)
            
            for i, item in enumerate(temp_files):
                progress_bar.progress((i + 1) / len(temp_files))
                try:
                    reader = SurveyDataReader()
                    df = reader.read_file(item['path'])
                    validator = SurveyValidator()
                    result = validator.validate_all(df, project_bounds, survey_level)
                    results_list.append({
                        'file_name': item['file'].name,
                        'success': True,
                        'summary': result['summary'],
                        'error_count': result['summary']['error_count'],
                        'warning_count': result['summary']['warning_count']
                    })
                except Exception as e:
                    results_list.append({
                        'file_name': item['file'].name,
                        'success': False,
                        'error': str(e)
                    })
                finally:
                    if os.path.exists(item['path']):
                        os.unlink(item['path'])
            
            progress_bar.empty()
            
            st.subheader("批量处理结果")
            summary_df = pd.DataFrame(results_list)
            st.dataframe(summary_df, use_container_width=True)
            
            success_count = sum(1 for r in results_list if r['success'])
            error_count = sum(1 for r in results_list if not r['success'])
            st.info(f"✅ 成功处理: {success_count} | ❌ 处理失败: {error_count}")

def display_validation_results(result):
    """显示验证结果"""
    summary = result['summary']
    
    status_color = {
        '合格': 'green',
        '有警告': 'orange',
        '不合格': 'red'
    }.get(summary['overall_status'], 'blue')
    
    st.markdown(f"### 📊 验证结果: <span style='color:{status_color}'>{summary['overall_status']}</span>", unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("总点数", summary['total_points'])
    col2.metric("有效点数", summary['valid_points'])
    col3.metric("错误数", summary['error_count'], delta=None if summary['error_count'] == 0 else -summary['error_count'])
    col4.metric("警告数", summary['warning_count'], delta=None if summary['warning_count'] == 0 else -summary['warning_count'])
    
    results = result['results']
    if results:
        errors = [r for r in results if r['level'] == 'error']
        warnings = [r for r in results if r['level'] == 'warning']
        infos = [r for r in results if r['level'] == 'info']
        
        for err in errors:
            with st.expander(f"❌ [错误] {err['rule']}", expanded=True):
                st.markdown(f"**描述:** {err['description']}")
                if err['value']:
                    st.markdown(f"**实测值:** {err['value']}")
                if err['limit']:
                    st.markdown(f"**规范限差:** {err['limit']}")
                st.markdown(f"**规范:** {err['standard']} 第{err['article']}条")
                st.markdown(f"**整改建议:** {err['suggestion']}")
        
        for warn in warnings:
            with st.expander(f"⚠️ [警告] {warn['rule']}", expanded=False):
                st.markdown(f"**描述:** {warn['description']}")
                st.markdown(f"**规范:** {warn['standard']} 第{warn['article']}条")
                st.markdown(f"**整改建议:** {warn['suggestion']}")
        
        for info in infos:
            with st.expander(f"ℹ️ [提示] {info['rule']}", expanded=False):
                st.markdown(f"**描述:** {info['description']}")
                st.markdown(f"**规范:** {info['standard']} 第{info['article']}条")

if __name__ == "__main__":
    main()

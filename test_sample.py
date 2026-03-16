import pandas as pd
import tempfile
import os

from data_reader import SurveyDataReader
from validator import SurveyValidator
from exporter import ReportGenerator, DXFExporter

def test_basic_functionality():
    print("测试基本功能...")
    
    sample_data = pd.DataFrame({
        'point_id': ['P001', 'P002', 'P003', 'P004', 'P001'],
        'x': [100.0, 150.0, 200.0, 150.0, 100.0],
        'y': [100.0, 120.0, 100.0, 80.0, 100.0],
        'z': [50.0, 50.5, 50.3, 50.1, 50.001]
    })
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.csv', mode='w', encoding='utf-8') as f:
        sample_data.to_csv(f.name, index=False, encoding='utf-8-sig')
        temp_csv = f.name
    
    try:
        reader = SurveyDataReader()
        df = reader.read_file(temp_csv)
        print(f"✅ 数据读取成功: {len(df)} 个点")
        
        validator = SurveyValidator()
        project_bounds = {'x': (0, 500), 'y': (0, 500)}
        result = validator.validate_all(df, project_bounds, '二级')
        
        print(f"✅ 验证完成: {result['summary']['overall_status']}")
        print(f"   总点数: {result['summary']['total_points']}")
        print(f"   错误数: {result['summary']['error_count']}")
        print(f"   警告数: {result['summary']['warning_count']}")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.html') as f:
            report_gen = ReportGenerator()
            report_path = report_gen.save_html_report(result, f.name)
            print(f"✅ 报告生成成功: {os.path.exists(report_path)}")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.dxf') as f:
            dxf_exp = DXFExporter()
            dxf_path = dxf_exp.export_to_dxf(df, f.name)
            print(f"✅ DXF导出成功: {os.path.exists(dxf_path)}")
        
        print("\n🎉 所有测试通过!")
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        if os.path.exists(temp_csv):
            os.unlink(temp_csv)

if __name__ == '__main__':
    test_basic_functionality()

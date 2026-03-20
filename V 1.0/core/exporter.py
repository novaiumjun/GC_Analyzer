import os
import pandas as pd
from core.parser import read_chemstation_ch
from core.integrator import integrate_by_windows

def batch_process_to_excel(master_dir, selected_folders, output_excel, windows):
    if not selected_folders:
        raise ValueError("未选中任何测试数据！")
        
    sheet1_results = []
    sheet2_results = []
    
    defined_species = []
    for w in windows:
        if w.get('species') and w['species'] not in defined_species:
            defined_species.append(w['species'])
            
    # 【新增】空行模板也加入面积占比
    empty_row = {
        "样品(Sample)": "", "通道(Channel)": "", "物种(Species)": "", 
        "保留时间(RT)": "", "峰高(Height)": "", "峰面积(Area)": "", 
        "面积占比(%)": "", "响应因子(RF)": "", "状态": ""
    }
    
    for i, d_folder in enumerate(selected_folders):
        folder_path = os.path.join(master_dir, d_folder)
        ch_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.ch')]
        
        summary_row = {"样品(Sample)": d_folder}
        for sp in defined_species:
            summary_row[sp] = 0.0
            
        has_error = False
        
        for ch_file in ch_files:
            full_path = os.path.join(folder_path, ch_file)
            channel_name = ch_file.replace('.ch', '')
            
            try:
                chrom = read_chemstation_ch(full_path)
                scaled_intensity = chrom.intensity * 1e6
                peaks = integrate_by_windows(chrom.retention_time, scaled_intensity, windows, channel_name)
                
                if not peaks:
                    sheet1_results.append({
                        "样品(Sample)": d_folder, "通道(Channel)": channel_name,
                        "物种(Species)": "无峰", "状态": "正常"
                    })
                    
                for pk in peaks:
                    # 【新增】在 Sheet1 详细记录中输出面积占比
                    sheet1_results.append({
                        "样品(Sample)": d_folder, 
                        "通道(Channel)": channel_name,
                        "物种(Species)": pk["species"], 
                        "保留时间(RT)": round(pk["rt"], 4),
                        "峰高(Height)": round(pk["height"], 2), 
                        "峰面积(Area)": round(pk["area"], 2),
                        "面积占比(%)": round(pk["area_percent"], 2),
                        "响应因子(RF)": pk["rf"], 
                        "状态": "正常"
                    })
                    
                    if pk["species"] in summary_row:
                        summary_row[pk["species"]] += pk["area"]
                        
            except Exception as e:
                sheet1_results.append({"样品(Sample)": d_folder, "通道(Channel)": channel_name, "状态": f"失败: {str(e)}"})
                has_error = True
                
        if has_error:
            summary_row["备注(Note)"] = "部分通道读取失败"
        sheet2_results.append(summary_row)
        
        if i < len(selected_folders) - 1:
            sheet1_results.append(empty_row.copy())
            sheet1_results.append(empty_row.copy())
            
    df1 = pd.DataFrame(sheet1_results)
    df2 = pd.DataFrame(sheet2_results)
    
    with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
        df1.to_excel(writer, sheet_name='详细记录 (Sheet1)', index=False)
        df2.to_excel(writer, sheet_name='面积汇总 (Sheet2)', index=False)
        
    return len(selected_folders)
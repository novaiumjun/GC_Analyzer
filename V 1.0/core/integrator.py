import numpy as np

def integrate_by_windows(time, intensity, windows, channel_name):
    """
    根据给定的时间窗口列表和通道名称进行强制积分
    """
    peak_results = []
    total_area = 0.0  # 【新增】用于统计当前通道内所有检测到峰的总面积
    
    for i, win in enumerate(windows):
        target_channel = win.get('channel', 'All')
        if target_channel != 'All' and target_channel not in channel_name:
            continue
            
        start_t = win['start']
        end_t = win['end']
        species = win['species']
        base_type = win['baseline_type']
        rf = win['rf']

        mask = (time >= start_t) & (time <= end_t)
        if not np.any(mask):
            continue
            
        x_peak = time[mask]
        y_peak = intensity[mask]
        
        if len(x_peak) < 2:
            continue

        start_y = y_peak[0]
        end_y = y_peak[-1]
        
        if base_type == "开始Y值":
            baseline_y = np.full_like(x_peak, start_y)
        elif base_type == "结束Y值":
            baseline_y = np.full_like(x_peak, end_y)
        else: # "起始Y值"
            baseline_y = np.interp(x_peak, [x_peak[0], x_peak[-1]], [start_y, end_y])

        y_corrected = y_peak - baseline_y
        y_corrected[y_corrected < 0] = 0
        area = np.trapezoid(y_corrected, x_peak)
        
        # 累加总面积
        total_area += area
        
        max_idx = np.argmax(y_corrected)
        rt = x_peak[max_idx]
        height = y_corrected[max_idx]
        raw_height = y_peak[max_idx]

        peak_results.append({
            "peak_num": i + 1, "species": species, "rt": rt,
            "height": height, "raw_height": raw_height, "area": area, "rf": rf,
            "x_peak": x_peak, "y_peak": y_peak, "baseline_y": baseline_y
        })
        
    # 【新增】第二遍循环，计算每个峰的面积占比 (%)
    for pk in peak_results:
        pk["area_percent"] = (pk["area"] / total_area * 100.0) if total_area > 0 else 0.0
        
    return peak_results
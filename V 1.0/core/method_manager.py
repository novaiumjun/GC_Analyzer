import json
import os

class MethodManager:
    @staticmethod
    def save_method(filepath, windows_data):
        """将时间窗积分方法列表保存为 JSON"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(windows_data, f, indent=4, ensure_ascii=False)

    @staticmethod
    def load_method(filepath):
        """读取积分方法"""
        if not os.path.exists(filepath):
            raise FileNotFoundError("找不到方法文件！")
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
import json
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QPushButton, QTableWidget, 
                             QTableWidgetItem, QComboBox, QHBoxLayout, QHeaderView, QFileDialog, QMessageBox)
from core.method_manager import MethodManager

class MethodDialog(QDialog):
    def __init__(self, current_windows, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙️ 高级积分方法设置 (强制时间窗)")
        self.resize(850, 800)
        self.init_ui()
        self.set_windows(current_windows)

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ 添加峰")
        self.btn_del = QPushButton("➖ 删除选中行")
        self.btn_load = QPushButton("📂 加载方法 (.json)")
        self.btn_save = QPushButton("💾 保存方法 (.json)")
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_load)
        btn_layout.addWidget(self.btn_save)
        
        # 加入了“通道”列
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["通道 (如FID1A/All)", "物种", "开始时间", "结束时间", "基线类型", "响应因子"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        bottom_layout = QHBoxLayout()
        self.btn_ok = QPushButton("✅ 确定并应用")
        self.btn_cancel = QPushButton("❌ 取消")
        self.btn_ok.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 6px;")
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.btn_cancel)
        bottom_layout.addWidget(self.btn_ok)
        
        layout.addLayout(btn_layout)
        layout.addWidget(self.table)
        layout.addLayout(bottom_layout)
        
        self.btn_add.clicked.connect(self.add_empty_row)
        self.btn_del.clicked.connect(self.delete_row)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save.clicked.connect(self.save_method)
        self.btn_load.clicked.connect(self.load_method)

    def add_empty_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem("All"))
        self.table.setItem(row, 1, QTableWidgetItem(f"Peak_{row+1}"))
        self.table.setItem(row, 2, QTableWidgetItem("1.0"))
        self.table.setItem(row, 3, QTableWidgetItem("2.0"))
        combo = QComboBox()
        combo.addItems(["起始Y值", "开始Y值", "结束Y值"])
        self.table.setCellWidget(row, 4, combo)
        self.table.setItem(row, 5, QTableWidgetItem("1.0"))

    def delete_row(self):
        r = self.table.currentRow()
        if r >= 0: self.table.removeRow(r)

    def get_windows(self):
        windows = []
        for r in range(self.table.rowCount()):
            try:
                windows.append({
                    "channel": self.table.item(r, 0).text().strip(),
                    "species": self.table.item(r, 1).text().strip(),
                    "start": float(self.table.item(r, 2).text()),
                    "end": float(self.table.item(r, 3).text()),
                    "baseline_type": self.table.cellWidget(r, 4).currentText(),
                    "rf": float(self.table.item(r, 5).text())
                })
            except: pass
        return windows

    def set_windows(self, windows):
        self.table.setRowCount(0)
        for w in windows:
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(w.get("channel", "All")))
            self.table.setItem(r, 1, QTableWidgetItem(w.get("species", "")))
            self.table.setItem(r, 2, QTableWidgetItem(str(w.get("start", 0))))
            self.table.setItem(r, 3, QTableWidgetItem(str(w.get("end", 0))))
            combo = QComboBox()
            combo.addItems(["起始Y值", "开始Y值", "结束Y值"])
            combo.setCurrentText(w.get("baseline_type", "起始Y值"))
            self.table.setCellWidget(r, 4, combo)
            self.table.setItem(r, 5, QTableWidgetItem(str(w.get("rf", 1.0))))

    def save_method(self):
        path, _ = QFileDialog.getSaveFileName(self, "保存积分方法", "", "JSON Files (*.json)")
        if path:
            MethodManager.save_method(path, self.get_windows())
            QMessageBox.information(self, "成功", "方法已保存")

    def load_method(self):
        path, _ = QFileDialog.getOpenFileName(self, "加载积分方法", "", "JSON Files (*.json)")
        if path:
            self.set_windows(MethodManager.load_method(path))
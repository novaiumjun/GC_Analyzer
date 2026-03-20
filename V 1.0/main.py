import sys
from PyQt5.QtWidgets import QApplication
from gui.main_window import MainWindow

def main():
    # 启用高分屏支持，让界面更清晰
    QApplication.setAttribute(170) # Qt.AA_EnableHighDpiScaling
    app = QApplication(sys.argv)
    
    # 设置全局基础字体
    font = app.font()
    font.setPointSize(10)
    app.setFont(font)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
# GC_Analyzer
第三方安捷伦色谱数据读取和处理工具
***

```markdown
# GC Analyzer Pro 🚀

GC Analyzer Pro 是一款专为催化反应（如水煤气变换 WGS 等小分子气体评价）量身定制的气相色谱（GC）数据批量处理与分析工作站。

本项目彻底抛弃了臃肿且容易报错的第三方色谱解析库，底层采用纯 Python 二进制解码器，完美免疫安捷伦 (Agilent) ChemStation / OpenLab 软件因系统语言、时间格式引起的 `Invalid injection time` 等读取崩溃问题。

## ✨ 核心功能 (Key Features)

* **硬核底层解析**：无视一切文本元数据乱码，直接从 `.ch` 文件按字节偏移量提取最原始的物理信号（自动适配 8, 30, 81, 130, 179 等多个安捷伦历史版本的魔数）。
* **多通道并列色谱图**：一键生成 FID 和 TCD 的堆叠对比图，内置 Matplotlib 官方工具栏，支持无缝放大、平移和局部细节查看。
* **强制时间窗积分 (Forced Integration)**：专为复杂催化评价设计。可自定义物种保留时间窗口、基线类型（起始Y值、结束Y值、点对点相连），完美解决“切阀截断峰”和“微小肩峰”的积分难题。
* **智能批量导出 (Batch Export)**：一键遍历数十个 `.D` 循环测试目录。导出的 Excel 包含带空行分割的明细溯源页（Sheet1）和面积横向汇总页（Sheet2），方便直接复制计算。
* **快速分析与作图 (Quick Analysis)**：内置安全沙盒计算器，支持自定义公式（如 `(CO+CH4)/(CO+CH4+CO2)`），直接基于“面积×响应因子(RF)”实时绘制转化率、选择性趋势折线图。

## 📦 获取与安装 (Installation)

本项目提供 **免安装打包版 (Release)** 和 **源码 (Source Code)** 两种获取方式，请根据需求选择。

### 方式一：下载免安装版 (推荐给实验人员)
直接在 GitHub 仓库右侧的 **Releases** 页面下载最新打包好的 `.zip` 文件。解压后，无需配置任何 Python 环境，双击文件夹内的 `GC_Analyzer_Pro.exe` 即可直接运行，极速秒开。

### 方式二：源码运行 (推荐给开发者)
如果你希望进行二次开发或修改底层算法，可以通过源码运行：

1. 克隆本仓库到本地：
   ```bash
   git clone [https://github.com/yourusername/GC_Analyzer_Pro.git](https://github.com/yourusername/GC_Analyzer_Pro.git)
   cd GC_Analyzer_Pro
   ```
2. 推荐使用虚拟环境，并安装所需的核心依赖库（已配置清华镜像源加速）：
   ```bash
   pip install PyQt5 matplotlib numpy scipy pandas openpyxl -i [https://pypi.tuna.tsinghua.edu.cn/simple](https://pypi.tuna.tsinghua.edu.cn/simple)
   ```
3. 启动软件：
   ```bash
   python main.py
   ```

## 🛠️ 快速上手指南 (Quick Start)

1. **加载数据**：点击左侧面板的【1. 打开总测试目录 (.D)】，选择包含多个 `.D` 测试夹的母目录。
2. **设置方法**：点击【2. 设置积分方法】，在弹窗中配置你的目标物种、通道（如 `FID1A` / `TCD2B`）、时间窗口、基线类型和响应因子 (RF)。点击“保存”可将其存为 `.json` 模板以便日后直接调用。
3. **数据预览**：在左侧列表中单选任何一个文件夹，右侧会实时展示色谱图、积分阴影、精确面积和面积占比(%)。
4. **批量导出**：在左侧列表中按住 `Ctrl` 或 `Shift` 键选中多个数据，点击【3. 导出选中数据至 Excel】即可瞬间生成结构化报表。
5. **快速作图**：多选数据后，点击橙色的【快速分析趋势图】，输入转化率或选择性的计算公式，一键生成催化活性变化趋势折线图！

## 🤝 联系方式与支持 (Contact & Support)

* **Institution**: 大连化学物理研究所 (DICP)
* **Email**: novaium@qq.com

如果你在使用过程中遇到任何未知的安捷伦文件格式报错，或者对异相催化数据处理有更多定制化的代码需求，欢迎提交 Issue 或直接邮件联系沟通交流！
```

***

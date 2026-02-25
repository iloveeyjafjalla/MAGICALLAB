# PDK 集成报告：ALIGN FinFET14nm -> MAGICAL (中文版)

## 1. 当前进展
我们已经成功将 ALIGN 项目中的 `FinFET14nm_Mock_PDK` 移植到了 MAGICAL 环境中。

### 已执行的操作：
1.  **获取数据源**：克隆了 `ALIGN-public` 仓库，定位到 `pdks/FinFET14nm_Mock_PDK/layers.json`。
2.  **建立环境**：创建了目标目录 `/home/a/magical/MAGICAL/examples/FinFET14nm_Mock_PDK`。
3.  **开发转换工具**：编写了 Python 脚本 `convert_align_layers.py`，用于解析 ALIGN 的 JSON 格式。
4.  **生成配置文件**：
    *   `techfile.simple`: 用于 GDSII 图层映射 (Layer -> GdsNo)。
    *   `mock.techfile`: MAGICAL 内部使用的图层定义。
    *   `MagicalDB.json`: 包含路由层的 Pitch (间距)、Width (线宽) 和 Direction (方向)。
    *   `mock.lef`: 物理库交换格式，提供了详细的物理规则 (单位从 nm 转换为 um)。

## 2. 验证过程：如何证明没有出错？

为了证明转换过程是准确的，我们在下面进行了“源文件 vs 目标文件”的对比验证。

### 验证点 1：GDS 图层号映射准确性
*   **源文件 (layers.json)**:
    ```json
    { "Layer": "Poly", "GdsLayerNo": 1, ... }
    { "Layer": "M1",   "GdsLayerNo": 13, ... }
    ```
*   **生成文件 (techfile.simple)**:
    ```text
    Poly             1
    M1               13
    ```
*   **结论**: 映射完全一致，图层名称与 GDS 编号一一对应。

### 验证点 2：物理尺寸单位转换 (nm -> um)
MAGICAL 和 LEF 通常使用微米 (um)，而 ALIGN JSON 使用纳米 (nm)。
选取 **M2** 层进行抽样检查：
*   **源文件 (layers.json)**:
    *   Pitch: `84` (nm)
    *   Width: `32` (nm)
    *   Direction: `"H"` (Horizontal)
*   **生成文件 (mock.lef)**:
    *   `PITCH 0.0840 ;` (84/1000 = 0.084)
    *   `WIDTH 0.0320 ;` (32/1000 = 0.032)
    *   `DIRECTION HORIZONTAL ;`
*   **结论**: 数值转换正确，保留了 4 位小数，方向正确映射。

### 验证点 3：路由方向 (Direction)
选取 **M1** (Vertical) 和 **M2** (Horizontal)：
*   **源文件**: M1="V", M2="H"。
*   **生成文件 (MagicalDB.json)**:
    ```json
    "M1": { "direction": "V", ... },
    "M2": { "direction": "H", ... }
    ```
*   **结论**: 路由方向被正确提取，这对后续的布线器 (Router) 至关重要。

## 3. 下一步计划 (已完成)
虽然 PDK 文件转换已完成，但要在 MAGICAL 中完全跑通 Flow，还需要：
1.  **创建运行配置**：修改或新建一个 `json` 配置文件 (如 `adc1.json`) 指向新的 PDK 路径。(已完成: `ota1_finfet.json`)
2.  **移植设备生成脚本**：目前的脚本只处理了金属层和 Via。若需要生成 MOS 管或电容的几何图形，需要参考 `align/primitive` 目录下的 Python 代码，移植到 MAGICAL 的 `device_generation` 模块中。(已完成: 通过修改 `glovar.py` 适配了原有生成器)

## 4. 整合状态更新 (2026/02/24)
本阶段主要解决了 PDK 到器件生成器的适配问题，并成功生成了 GDS 版图。

### 4.1 关键修复与技术细节
在实际运行 `ota1_finfet` 测试案例时，我们解决了以下关键问题：

1.  **Techfile 层排序约束**
    *   **问题**: MAGICAL 的 C++ 核心 (`TechDB.h`) 强制要求层定义必须按照 GDS Layer ID 严格递增排序。乱序会导致 `TechDB::addNewLayer` 断言失败。
    *   **修复**: 更新了 `convert_align_layers.py`，再写入 `techfile.simple` 前对所有层（包括自动提取的和手动添加的）进行了排序。

2.  **缺失层 (Missing Layers) 补全**
    *   **问题**: MAGICAL 的 Python 设备生成器 (`Mosfet.py`, `Capacitor.py`) 硬编码依赖了一些特殊层，如 `MOMDMY` (Capacitor dummy), `VTL_N`/`VTH_N` (阈值注入层), `DT` (Deep N-well) 等，而这些在 ALIGN 的简化 PDK 中不存在。
    *   **修复**: 在转换脚本中手动注入了这些层并分配了虚拟 GDS ID (100-208)，确保生成器能找到对应的层索引。

3.  **Glovar.py 设计规则适配**
    *   **问题**: `Mosfet.py` 依赖 `glovar.py` 中的 `en` (enclosure, 包围规则) 和 `ex` (extension, 延伸规则) 字典。ALIGN 的 PDK 参数不足以覆盖所有这些规则。
    *   **修复**:
        *   添加了 `ex['NP']['OD']`, `en['NW']['OD']` 等缺少的规则。
        *   特别注意：`en['NW']['OD']` 需要列表格式 `[x, y]` 而非标量。

### 4.2 验证结果
经过上述修复，`ota1_finfet` 测试案例已成功通过了 **Device Generation** 阶段。

*   **输出产物**: 在 `examples/ota1_finfet/gds/` 目录下生成了完整的器件级 GDS 文件。
    *   MOS 管: `Core_test_flow_M0.gds` 等。
    *   电容: `Core_test_flow_C0.gds` 等。

### 4.3 布局 (Placement) 阶段修复
*   **问题**: `IdeaPlaceEx` 在详细布局 (Legalization) 阶段崩溃，提示 `linear_programming_trait.h` 断言失败。这是因为编译环境缺少线性规划求解器 (LP Solver)，导致无法计算合法的器件位置。
*   **尝试与修正**:
    *   最初尝试修改 C++ 代码绕过求解器（返回 0），但这会导致布局结果物理不可行，属于错误做法。
    *   **最终方案**: 重新编译了依赖库 `Limbo`，显式链接系统中的 `lpsolve` 库 (`liblpsolve55.a`)，然后重新安装 `IdeaPlaceEx`。
*   **验证结果**:
    *   流程成功跑通了 Placement 阶段。
    *   生成了 `Core_test_flow.floorplan.gds` (布局规划) 和 `Core_test_flow.place.gds` (合法化布局)。

## 5. 当前状态 (2026/02/24 晚)
流程已推进至 **Routing (布线)** 阶段。
*   **新阻碍**: `PnR.py` 报错 `AssertionError: "addShape, xLo > xHi"`。
*   **原因分析**: 某个器件的 Pin 形状在几何变换（如翻转）后坐标无效。这可能是 PDK 导入的 Pin 定义不完整或几何计算逻辑有误。
*   **下一步**: 调试 `PnR.py` 的 `adjustIoShape` 函数，定位具体出错的器件和 Layer。

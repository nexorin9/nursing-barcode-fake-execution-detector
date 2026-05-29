# 护理条码执行闭环假执行检测引擎

## 项目简介

本项目针对医院护理条码执行闭环中的「假执行」问题，提供时序异常检测能力。通过分析 HIS 医嘱执行时间戳序列，自动发现「批量扫码」「扫码-执行间隔异常短」等假执行模式，输出科室假执行风险排名和整改清单，供护士长和护理部进行质量管理。

## 核心功能

- **时序异常检测**：采用孤立森林 + EWMA 控制图复合检测算法
- **多种假执行模式识别**：
  - 批量扫码（同一护士在短时间执行大量医嘱）
  - 扫码-执行间隔异常短（物理上不可能的速度）
  - 可疑模式综合分析
- **多维度报告**：CLI 彩色输出 + HTML 可视化报告
- **科室整改清单**：自动生成整改建议，支持 JSON/CSV 导出

## 技术架构

- **Python 核心引擎**（数据适配层、时序异常检测引擎、报告生成层）
- **TypeScript/Node.js CLI**（命令行界面，调用 Python 核心）

### 核心模块

| 模块 | 说明 |
|------|------|
| `src/data/` | 数据适配层（CSV/JSON 读取、模拟数据生成） |
| `src/engine/` | 异常检测引擎（孤立森林、EWMA、复合检测） |
| `src/report/` | 报告生成层（CLI 彩色、HTML 可视化、整改清单） |

## 安装

### Python 依赖

```bash
pip install -r requirements.txt
```

### TypeScript CLI

```bash
cd cli
npm install
npm run build
```

## 使用

### 生成模拟数据

```bash
python src/main.py --generate-sample-data
```

### 执行检测

```bash
python src/main.py --data-path data/sample_mixed.csv --format both
```

### CLI 命令

```bash
# 检测假执行
npm run start -- detect --data-path ../data/sample_mixed.csv

# 生成模拟数据
npm run start -- sample

# 查看 HTML 报告
npm run start -- serve --port 8080 --open
```

## 输出说明

- **CLI 报告**：彩色输出科室风险排名、护士异常摘要
- **HTML 报告**：包含热力图、散点图、时间线等可视化
- **整改清单**：JSON/CSV 格式，包含整改建议

## 伦理声明

**重要**：本系统仅用于护理质量管理和持续改进目的，不用于绩效惩罚或裁员依据。检测结果应结合人工复核使用，避免机械套用。

## 数据格式

CSV 格式字段：
- `patient_id`：患者 ID
- `nurse_id`：护士 ID
- `order_id`：医嘱 ID
- `scan_time`：扫码时间
- `exec_time`：执行时间
- `dept_name`：科室名称

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
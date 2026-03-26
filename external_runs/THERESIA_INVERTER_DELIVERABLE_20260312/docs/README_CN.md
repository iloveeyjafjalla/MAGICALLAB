# Theresia inverter 试跑包说明

这个包用于在有 Calibre 的机器上跑一版 inverter 的 DRC/LVS。

## 目录
- `inputs/layout/INVERTER_0.gds`
- `inputs/schematic/inverter.sp`
- `rules/calibre.drc`
- `rules/calibre.lvs`
- `rules/tsmcN45.layermap`
- `run/prepare_rules.sh`
- `run/run_drc.sh`
- `run/run_lvs.sh`

## 执行步骤
```bash
cd THERESIA_INVERTER_DELIVERABLE_20260312/run
./prepare_rules.sh
./run_drc.sh
./run_lvs.sh
```

## 可选参数
- `LAYOUT_TOP`（默认 `INVERTER_0`）
- `SOURCE_TOP`（默认 `inverter`）

示例：
```bash
LAYOUT_TOP=INVERTER_0 SOURCE_TOP=inverter ./prepare_rules.sh
```

## 输出
- DRC:
  - `run/calibre_drc_run.log`
  - deck 中定义的 DRC 报告（如 `DRC.rep` / `DRC_RES.db`）
- LVS:
  - `run/calibre_lvs_run.log`
  - deck 中定义的 LVS 报告（如 `lvs.rep`）

## 备注
- 规则文件来自老师给的 `Theresia`。
- 这版输入用的是本地 inverter baseline。
- 是否作为最终 signoff 结果，以老师确认口径为准。

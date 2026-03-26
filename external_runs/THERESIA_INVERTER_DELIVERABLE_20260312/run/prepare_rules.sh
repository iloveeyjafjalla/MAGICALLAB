#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BASE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
RUN_DIR="$BASE_DIR/run"
RULES_DIR="$BASE_DIR/rules"
LAYOUT_GDS="$BASE_DIR/inputs/layout/INVERTER_0.gds"
SOURCE_NETLIST="$BASE_DIR/inputs/schematic/inverter.sp"

LAYOUT_TOP="${LAYOUT_TOP:-INVERTER_0}"
SOURCE_TOP="${SOURCE_TOP:-inverter}"

cp "$RULES_DIR/calibre.drc" "$RUN_DIR/calibre_drc_inverter.rule"
cp "$RULES_DIR/calibre.lvs" "$RUN_DIR/calibre_lvs_inverter.rule"

# 替换 DRC 占位符
sed -i "s|\"GDSFILENAME\"|\"$LAYOUT_GDS\"|g" "$RUN_DIR/calibre_drc_inverter.rule"
sed -i "s|\"TOPCELLNAME\"|\"$LAYOUT_TOP\"|g" "$RUN_DIR/calibre_drc_inverter.rule"

# 替换 LVS 示例占位符
sed -i "s|LAYOUT PRIMARY \"lvs_top\"|LAYOUT PRIMARY \"$LAYOUT_TOP\"|g" "$RUN_DIR/calibre_lvs_inverter.rule"
sed -i "s|LAYOUT PATH \"lvs_top.gds\"|LAYOUT PATH \"$LAYOUT_GDS\"|g" "$RUN_DIR/calibre_lvs_inverter.rule"
sed -i "s|SOURCE PRIMARY \"lvs_top\"|SOURCE PRIMARY \"$SOURCE_TOP\"|g" "$RUN_DIR/calibre_lvs_inverter.rule"
sed -i "s|SOURCE PATH \"lvs_top.cdl\"|SOURCE PATH \"$SOURCE_NETLIST\"|g" "$RUN_DIR/calibre_lvs_inverter.rule"

echo "Prepared: $RUN_DIR/calibre_drc_inverter.rule"
echo "Prepared: $RUN_DIR/calibre_lvs_inverter.rule"
echo "Layout top: $LAYOUT_TOP"
echo "Source top: $SOURCE_TOP"

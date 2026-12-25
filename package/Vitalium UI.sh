#!/bin/bash
source "${ZYNTHIAN_DIR:-/zynthian}/zynthian-packages/zynpackage_lib.sh"

PACKAGE_TYPE="lv2_widget"
GITHUB="dmtry3/vitalium.zyngui"
VERSION=""
BUNDLE="vitalium.zyngui.lv2"

zynpackage_main "$@"

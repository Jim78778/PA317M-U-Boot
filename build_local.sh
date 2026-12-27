#!/bin/sh
# Local build helper for PA317M U-Boot (hanwckf/bl-mt798x).
# Requires: git, build-essential, gcc-aarch64-linux-gnu, flex, bison, libssl-dev,
#           device-tree-compiler, python3, swig, bc, libgnutls28-dev, uuid-dev
set -e

if [ ! -d src ]; then
    git clone --depth 1 https://github.com/hanwckf/bl-mt798x.git src
fi

cp board/mt7981-pa317m.dts src/uboot-mtk-20230718-09eda825/arch/arm/dts/mt7981-pa317m.dts
cp board/mt7981_pa317m_defconfig src/uboot-mtk-20230718-09eda825/configs/mt7981_pa317m_defconfig
cp board/mt7981_pa317m_atf_defconfig src/atf-20240117-bacca82a8/configs/mt7981_pa317m_defconfig

cd src
chmod +x build.sh
SOC=mt7981 BOARD=pa317m ./build.sh
ls -l output/

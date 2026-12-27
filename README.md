# PA317M U-Boot 云编译工程（hanwckf/bl-mt798x）

目标：编出一个带 Web failsafe、NMBM、PA317M 分区表的 MT7981 U-Boot（BL2 + FIP）。
基线：`hanwckf/bl-mt798x`（`uboot-mtk-20230718-09eda825` + `atf-20240117-bacca82a8`），编译方式与它自带的 `jcg_q30` 等 MT7981 板一致。


## 文件说明

| 文件 | 作用 |
| --- | --- |
| `.github/workflows/build-uboot.yml` | GitHub Actions 工作流：装依赖 → clone bl-mt798x → 拷入 PA317M 板级文件 → `SOC=mt7981 BOARD=pa317m ./build.sh` → 上传产物 |
| `board/mt7981-pa317m.dts` | PA317M 板级 DTS：LED/按键 GPIO、内存 256MB、SPI NAND 52MHz、网口 gmac0 SGMII + EN8801SC（PHY 地址 0x18，复位 GPIO 39） |
| `board/mt7981_pa317m_defconfig` | U-Boot defconfig：`CONFIG_MTK_WEB_FAILSAFE=y`、`CONFIG_ENABLE_NAND_NMBM=y`、PA317M 的 7 分区 mtdparts、`CONFIG_ENV_IS_IN_MTD`（u-boot-env 分区）、默认 `ipaddr=192.168.1.1` / `serverip=192.168.1.2` |
| `board/mt7981_pa317m_atf_defconfig` | ATF/TF-A 配置（MT7981 BGA） |
| `build_local.sh` | 如果你有 Linux 机器，本地一键编译（需要 `aarch64-linux-gnu-gcc`） |



## 刷写命令（U-Boot 控制台，供产物出来后用）

```text
# 先看分区名（应为 bl2 / u-boot-env / Factory / fip / ubi / nvram_config / app_config）
mtd list

# 以 TFTP 为例（U-Boot 侧 ip 192.168.1.1，电脑 192.168.1.2）
tftpboot 0x46000000 mt7981_pa317m-fip-fixed-parts.bin
mtd write fip 0x46000000 0 0x200000

# 确认新 FIP 工作正常后，再考虑写 BL2（写 BL2 时绝对不能断电）
tftpboot 0x46000000 mt7981_pa317m-bl2.bin
mtd write bl2 0x46000000 0 0x100000
```

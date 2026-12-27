# PA317M U-Boot 云编译工程（hanwckf/bl-mt798x）

目标：编出一个带 Web failsafe、NMBM、PA317M 分区表的 MT7981 U-Boot（BL2 + FIP）。
基线：`hanwckf/bl-mt798x`（`uboot-mtk-20230718-09eda825` + `atf-20240117-bacca82a8`），编译方式与它自带的 `jcg_q30` 等 MT7981 板一致。

> 状态：**尚未编译验证**。我这边没有云电脑 / Linux 编译环境，只能把工程准备好；你在 GitHub Actions 点运行后，如果编译报错，把 Actions 日志发我，我继续改。

## 文件说明

| 文件 | 作用 |
| --- | --- |
| `.github/workflows/build-uboot.yml` | GitHub Actions 工作流：装依赖 → clone bl-mt798x → 拷入 PA317M 板级文件 → `SOC=mt7981 BOARD=pa317m ./build.sh` → 上传产物 |
| `board/mt7981-pa317m.dts` | PA317M 板级 DTS：LED/按键 GPIO、内存 256MB、SPI NAND 52MHz、网口 gmac0 SGMII + EN8801SC（PHY 地址 0x18，复位 GPIO 39） |
| `board/mt7981_pa317m_defconfig` | U-Boot defconfig：`CONFIG_MTK_WEB_FAILSAFE=y`、`CONFIG_ENABLE_NAND_NMBM=y`、PA317M 的 7 分区 mtdparts、`CONFIG_ENV_IS_IN_MTD`（u-boot-env 分区）、默认 `ipaddr=192.168.1.1` / `serverip=192.168.1.2` |
| `board/mt7981_pa317m_atf_defconfig` | ATF/TF-A 配置（MT7981 BGA） |
| `build_local.sh` | 如果你有 Linux 机器，本地一键编译（需要 `aarch64-linux-gnu-gcc`） |

## 怎么在 GitHub 上云编译

1. 在 GitHub 新建一个仓库（public/private 都行，private 的 Actions 也有免费额度）。
2. 把本目录 `08_uboot_build/` 里的内容推到仓库根目录（注意 `.github/` 是隐藏目录，网页上传时要用 “Add file → Upload files” 拖整个文件夹，或本地 `git push`）：
   ```
   git init
   git add .
   git commit -m "PA317M uboot build"
   git branch -M main
   git remote add origin https://github.com/<你的用户名>/<仓库名>.git
   git push -u origin main
   ```
3. 打开仓库的 **Actions** 页面 → 左侧 `Build PA317M U-Boot (hanwckf bl-mt798x)` → 右侧 **Run workflow** → 等 5~15 分钟。
4. 成功后点进这次运行，页面底部 **Artifacts** 下载 `pa317m-uboot.zip`，里面应有：
   - `mt7981_pa317m-bl2.bin`（BL2 / preloader，约 220KB）
   - `mt7981_pa317m-fip-fixed-parts.bin`（FIP：BL31 + U-Boot，约 1MB 左右）
5. 失败的话点开报错步骤，把日志复制给我。

## 本地 Linux 编译（可选）

```sh
sudo apt-get install -y build-essential gcc-aarch64-linux-gnu flex bison libssl-dev \
  device-tree-compiler python3 python3-dev python3-setuptools swig bc libgnutls28-dev uuid-dev
sh build_local.sh
# 产物在 src/output/
```

## 预期行为（刷入后）

- 串口 115200（COM100）应看到 hanwckf U-Boot 启动，提示符 `MT7981>`；Web failsafe 默认 `192.168.1.1`，电脑设 `192.168.1.2`
- 本版 U-Boot 的网络只用了 **gmac0 → EN8801SC（1G LAN 口）**，所以 Web 页应走 LAN 口（和原厂 U-Boot 只走 2.5G 口相反）
- NMBM 保持开启，分区表按 PA317M 的 7 个分区写死：
  `nmbm0:1024k(bl2),512k(u-boot-env),2048k(Factory),2048k(fip),65536k(ubi),512k(nvram_config),2048k(app_config)`

## 已知风险 / 可能要迭代的点

1. **还没编过**：DTS/defconfig 是按 `jcg_q30` 和 `mt7981-gmac2-spim-nand-rfb` 改的，首次编译可能需要修小错（比如节点属性、config 选项名）。
2. **引导原厂固件不一定开箱即用**：hanwckf U-Boot 的 `mtkboardboot` 主要面向 OpenWrt/MTK 布局，原厂是 UBI `kernel`/`rootfs` 双槽 + FIT `rootfs` 哈希校验；首版目标是先让 Web failsafe 和网络工作，能不能直接引导原厂 `kernel` 卷需要实测，后续可能要改 `bootcmd`/env 或做 FIT 适配。
3. **EN8801SC PHY**：DTS 用的是通用 PHY 绑定（`ethernet-phy-id03a2.9471` + 复位 GPIO 39，600us/20000us 时序）；如果 Web 页不通、串口报 PHY 超时，可能要调复位时序或加专用 PHY 驱动。
4. **刷写风险**：FIP/BL2 写错会变砖。已有全片备份 `../03_firmware_backup/pa317m_full_128MB.bin`，编程器可救；刷之前先在 U-Boot 里确认分区名和大小（`mtd list`），不要用错地址。
5. 刷写前建议先只写 FIP 试（保留原 BL2），确认 U-Boot 能起、Web 能进，再考虑是否换 BL2。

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

原厂 U-Boot 没有 `tftpput`，但 `tftpboot` 可用；如果原厂 U-Boot 的 2.5G 口不方便，先用串口 `loady` 传文件，或者按 `../03_firmware_backup/RESTORE.md` 用 `mtd write`。

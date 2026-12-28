#!/usr/bin/env python3
#
# PA317M: U-Boot 2023.07 (hanwckf/bl-mt798x) 的 mtk_eth 不会去释放 PHY 硬复位引脚，
# 这导致 EN8811H 一直在复位里，固件加载失败（en8811h_wait_mcu_ready failed）。
# 这里在 mtk_eth_of_to_plat() 的真 PHY 分支里插入一段：申请 DTS 上的
# "phy-reset-gpios" 并拉高（GPIO_ACTIVE_HIGH 时 value=1 就是物理高电平），
# 保证 phy_connect() 之前 PHY 已经退出复位。
#
# 用法: python3 pa317m_mtk_eth_phy_reset.py [mtk_eth.c 路径]

import sys

path = sys.argv[1] if len(sys.argv) > 1 else \
    'src/uboot-mtk-20230718-09eda825/drivers/net/mtk_eth.c'

src = open(path).read()

marker = 'PA317M: phy reset released'
anchor = '\t\tpriv->phy_addr = ofnode_read_s32_default(args.node, "reg", -1);'

if marker in src:
    print('already patched:', path)
    sys.exit(0)

if src.count(anchor) != 1:
    print('anchor not found exactly once (count=%d), abort' % src.count(anchor))
    sys.exit(1)

inject = anchor + '''
		/* PA317M: release PHY hardware reset before phy_connect() */
		if (!gpio_request_by_name(dev, "phy-reset-gpios", 0,
					  &priv->rst_gpio, GPIOD_IS_OUT)) {
			dm_gpio_set_value(&priv->rst_gpio, 1);
			mdelay(30);
			printf("PA317M: phy reset released\\n");
		}'''

open(path, 'w').write(src.replace(anchor, inject))
print('patched:', path)

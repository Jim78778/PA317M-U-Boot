#!/usr/bin/env python3
"""
PA317M: 给 MTK 2025 树（Yuzhii0718/bl-mt798x-dhcpd）的 bootmenu 加
"上电长按复位键 3 秒 -> 直接进 Web failsafe" 逻辑。

用法：
    python3 board-dhcpd/patch_bootmenu_button.py <path/to/cmd_mtkautoboot.c>

特性：幂等（已打过就只报 ok）、锚点必须唯一命中，避免上游改动后误插。
"""
import sys

INCLUDES = "#include <asm/gpio.h>\n#include <linux/delay.h>\n"

HELPERS = r'''/*
 * PA317M: 复位键接在 MT7981 GPIO1（低有效，按下读到 0）。
 * 上电长按 3 秒 -> 不起菜单，直接进 Web failsafe（httpd + DHCPD 自动分配 IP）。
 * 不按 / 中途松手 -> 走原有流程，日常零串口依赖。
 */
#define PA317M_BTN_GPIO_NAME	"1"
#define PA317M_BTN_HOLD_MS	3000

static int pa317m_btn_state(void)
{
	struct gpio_desc desc;
	int ret;

	ret = dm_gpio_lookup_name(PA317M_BTN_GPIO_NAME, &desc);
	if (ret) {
		printf("PA317M: reset button gpio lookup failed (%d)\n", ret);
		return -1;
	}

	ret = dm_gpio_get_value(&desc);
	if (ret < 0)
		printf("PA317M: reset button read failed (%d)\n", ret);

	return ret;
}

static bool pa317m_web_failsafe_requested(void)
{
	u64 tmo;

	if (pa317m_btn_state() != 0)
		return false;

	printf("PA317M: reset button detected, hold 3s to enter Web failsafe\n");

	tmo = timer_get_us() + (u64)PA317M_BTN_HOLD_MS * 1000;
	while (timer_get_us() < tmo) {
		if (pa317m_btn_state() != 0) {
			printf("PA317M: button released, continue normal boot\n");
			return false;
		}
		udelay(20000);
	}

	return true;
}

'''

HOOK = r'''	if (pa317m_web_failsafe_requested()) {
		printf("PA317M: entering Web failsafe (http://192.168.1.1)\n");
		env_set("ipaddr", "192.168.1.1");
		env_set("netmask", "255.255.255.0");
		env_set("serverip", "192.168.1.2");
		run_command("httpd", 0);
		return CMD_RET_SUCCESS;
	}

'''

ANCHOR_ENV_CHECK = (
    "\tif (!menu_entries || !menu_count) {\n"
    "\t\tprintf(\"mtkautoboot is not configured!\\n\");\n"
    "\t\treturn CMD_RET_FAILURE;\n"
    "\t}\n"
)

ANCHOR_DO_FUNC = "static int do_mtkautoboot(struct cmd_tbl *cmdtp, int flag, int argc,"

ANCHOR_INCLUDE = "#include \"autoboot_helper.h\"\n"


def die(msg):
    sys.stderr.write("patch_bootmenu_button: %s\n" % msg)
    sys.exit(1)


def main():
    if len(sys.argv) != 2:
        die("usage: patch_bootmenu_button.py <path/to/cmd_mtkautoboot.c>")

    path = sys.argv[1]
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()

    if "PA317M_BTN_GPIO_NAME" in src:
        print("patch_bootmenu_button: already patched, skip (%s)" % path)
        return

    # 1) includes
    n = src.count(ANCHOR_INCLUDE)
    if n != 1:
        die("include anchor hit %d times (expect 1)" % n)
    src = src.replace(ANCHOR_INCLUDE, ANCHOR_INCLUDE + INCLUDES, 1)

    # 2) helpers 插在 do_mtkautoboot 定义之前
    n = src.count(ANCHOR_DO_FUNC)
    if n != 1:
        die("do_mtkautoboot anchor hit %d times (expect 1)" % n)
    src = src.replace(ANCHOR_DO_FUNC, HELPERS + ANCHOR_DO_FUNC, 1)

    # 3) 在菜单校验之后插入按键判断
    n = src.count(ANCHOR_ENV_CHECK)
    if n != 1:
        die("menu check anchor hit %d times (expect 1)" % n)
    src = src.replace(ANCHOR_ENV_CHECK, ANCHOR_ENV_CHECK + HOOK, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(src)

    print("patch_bootmenu_button: patched %s" % path)


if __name__ == "__main__":
    main()

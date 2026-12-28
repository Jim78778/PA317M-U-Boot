#!/usr/bin/env python3
"""
PA317M: hold the reset button (MT7981 GPIO1, active low) while powering on
and U-Boot boots straight into the web failsafe (http://192.168.1.1).

Usage: pa317m_bootmenu_button.py <path-to-cmd/bootmenu.c>
Idempotent: exits 0 when the patch is already applied.
"""
import sys

MARK = "PA317M: reset button held -> entering WEB FAILSAFE"

HELPERS = r'''
/* ---------------- PA317M: reset button -> web failsafe ---------------- */
static int pa317m_btn_pressed(void)
{
	struct gpio_desc desc;
	int ret;

	ret = dm_gpio_lookup_name("mt7981_pinctrl1", &desc);
	if (ret)
		return 0;

	ret = dm_gpio_get_value(&desc);
	if (ret == -EBUSY) {
		if (dm_gpio_request(&desc, "pa317m-btn"))
			return 0;
		ret = dm_gpio_get_value(&desc);
	}
	if (ret < 0)
		return 0;

	return ret == 0;	/* active low: 0 == pressed */
}

static void pa317m_maybe_web_failsafe(void)
{
	int i;

	if (!pa317m_btn_pressed())
		return;

	printf("PA317M: reset button held, waiting 3s ...\n");
	for (i = 0; i < 30; i++) {
		mdelay(100);
		if (!pa317m_btn_pressed())
			return;	/* released early: boot normally */
	}

	printf("PA317M: reset button held -> entering WEB FAILSAFE\n");
	env_set("ipaddr", "192.168.1.1");
	env_set("netmask", "255.255.255.0");
	env_set("serverip", "192.168.1.1");
	run_command("httpd", 0);
}
/* ---------------------------------------------------------------------- */

'''

INC_ANCHOR = "#include <linux/string.h>\n"
INC_NEW = "#include <linux/string.h>\n#include <asm/gpio.h>\n"

MENU_DEF = "int menu_show(int bootdelay)\n{\n\tint ret;\n"
MENU_BODY = "int menu_show(int bootdelay)\n{\n\tint ret;\n\n\tpa317m_maybe_web_failsafe();\n"
MENU_HEAD = "int menu_show(int bootdelay)\n{\n"


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "cmd/bootmenu.c"
    with open(path, encoding="utf-8") as f:
        src = f.read()

    if MARK in src:
        print("pa317m bootmenu patch: already applied, skip")
        return 0

    for anchor, what in ((INC_ANCHOR, "#include <linux/string.h>"),
                         (MENU_DEF, "menu_show()")):
        n = src.count(anchor)
        if n != 1:
            print("pa317m bootmenu patch: anchor %r found %d times, expected 1"
                  % (what, n))
            return 1

    src = src.replace(INC_ANCHOR, INC_NEW, 1)
    src = src.replace(MENU_DEF, MENU_BODY, 1)
    src = src.replace(MENU_HEAD, HELPERS + MENU_HEAD, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(src)

    print("pa317m bootmenu patch: applied to %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Patch Yuzhii0718/bl-mt798x-dhcpd build.sh so ATF 2.13 builds with the cross toolchain.

Upstream build_atf() passes CONFIG_CROSS_COMPILER=... which ATF 2.13 (Kconfig based,
makeconfig_pre.mk imports CROSS_COMPILE from build/.config) ignores, so BL2/BL31 end up
compiled with the host gcc and die on '-mstrict-align'. Adding CC/CPP/AS/LD/AR/OC/OD to
the 'make all' invocation fixes it.

Idempotent: running twice is a no-op.
"""
import pathlib
import sys

OLD = '''\t\tCROSS_COMPILE="${TOOLCHAIN}" \\
\t\tCONFIG_BL33='''

NEW = '''\t\tCROSS_COMPILE="${TOOLCHAIN}" \\
\t\tCC="${TOOLCHAIN}gcc" CPP="${TOOLCHAIN}cpp" AS="${TOOLCHAIN}gcc" \\
\t\tLD="${TOOLCHAIN}ld" AR="${TOOLCHAIN}ar" OC="${TOOLCHAIN}objcopy" OD="${TOOLCHAIN}objdump" \\
\t\tCONFIG_BL33='''


def main() -> int:
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "build.sh")
    text = path.read_text()
    if 'CC="${TOOLCHAIN}gcc"' in text:
        print(f"{path}: already patched")
        return 0
    if OLD not in text:
        print(f"{path}: anchor not found, upstream layout changed", file=sys.stderr)
        return 1
    path.write_text(text.replace(OLD, NEW, 1))
    print(f"{path}: patched ATF toolchain variables")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

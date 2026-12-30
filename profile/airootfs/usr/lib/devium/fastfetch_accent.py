"""Give Devium's fastfetch the user's accent colour (picked in Devium Tools > Make it yours).

  python3 fastfetch_accent.py /etc/xdg/fastfetch/config.jsonc

Prints the path of the config to use: a recoloured copy in ~/.cache/devium, or the one it was given when
the accent is Devium's own blue or anything goes wrong. It reads the accent each time, so a new colour
shows the next time fastfetch runs.
"""
import colorsys
import os
import re
import sys

DEFAULT = "#8fb4d8"
HEX = re.compile(r"#[0-9a-fA-F]{6}\Z")


def rgb(hexcol):
    return tuple(int(hexcol[i:i + 2], 16) for i in (1, 3, 5))


def mix(c, d, amount):
    return tuple(round(x + (y - x) * amount) for x, y in zip(c, d))


def readable(c, least=0.60):
    """Dark accents (Black, navy) would vanish on a dark terminal: the same colour, made light enough to read."""
    h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in c))
    return tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, max(l, least), s))


def colours(a, b):
    main, partner = readable(rgb(a)), readable(rgb(b), 0.68)
    return {"1": mix(main, (255, 255, 255), 0.35), "2": main, "3": mix(main, (0, 0, 0), 0.2),
            "keys": main, "title": partner, "separator": mix(main, (70, 74, 82), 0.65)}


def recolour(text, a, b):
    for name, c in colours(a, b).items():
        text = re.sub(rf'("{name}"\s*:\s*")38;2;\d+;\d+;\d+"', lambda m: m[1] + "38;2;%d;%d;%d\"" % c, text)
    return text


def main(cfg):
    home = os.path.expanduser("~")
    try:
        a, b = open(os.path.join(home, ".config/devium/accent")).read().split()[:2]
        if not (HEX.match(a) and HEX.match(b)) or a.lower() == DEFAULT:
            return cfg
        folder = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(home, ".cache"), "devium")
        os.makedirs(folder, exist_ok=True)
        out = os.path.join(folder, "fastfetch-" + os.path.basename(cfg))
        text = recolour(open(cfg, encoding="utf-8").read(), a, b)
        tmp = f"{out}.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, out)
        return out
    except (OSError, ValueError):
        return cfg


if __name__ == "__main__":
    print(main(sys.argv[1]))

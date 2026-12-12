"""Nubia rear LED preview control using Android's service executable.

Tested on Z2571N / Android 16 via PyDroid. No ADB, Shizuku, root or
third-party Python packages are used. Other firmware may behave differently.
"""

import argparse
import subprocess
from enum import IntEnum
from time import sleep


class Color(IntEnum):
    """Known working preset colour IDs; these are not raw RGB values."""

    OFF = 0x000
    RED = 0x001
    ORANGE = 0x002
    AMBER = 0x003
    WHITE = 0x004
    LIME = 0x005
    CYAN = 0x006
    PINK = 0x007


class Effect(IntEnum):
    """All discovered vendor effect IDs.

    X_ means failed with the currently tested invocation method on the
    Z2571N (location 04, simple eight-character Binder preview configuration,
    transaction 2), not necessarily unsupported by the hardware. Other
    configurations or firmware may behave differently. X_CUSTOM in
    particular may require additional sequence parameters.
    """

    AUDIO_REACTIVE = 0x001
    CONSTANT = 0x002
    BREATH = 0x003
    FLASH = 0x004
    X_ALTERNATE = 0x005
    X_FLOW = 0x006
    X_RIPPLE = 0x007
    X_ECHO = 0x008
    X_JUMP = 0x009
    STROBE = 0x00A
    X_CYCLE_FLASH = 0x00B
    X_STEADY = 0x101
    X_PULSE = 0x102
    X_RHYTHM = 0x103
    X_FLASHING = 0x104
    X_CUSTOM = 0x201

    @property
    def supported(self) -> bool:
        """Whether the preset worked in the reported Z2571N preview test."""
        return not self.name.startswith("X_")


def light(
    color: Color | int = Color.RED,
    effect: Effect | int = Effect.CONSTANT,
    enabled: bool = True,
) -> str:
    """Send a preview command and return the raw Binder reply.

    Integer IDs are accepted for further research. A successful Binder
    reply does not guarantee a visible lighting effect.
    """
    if not (0 <= color <= 0xFFF and 0 <= effect <= 0xFFF):
        raise ValueError("Colour and effect IDs must fit three hex digits.")

    config = f"04{effect:03x}{color:03x}"

    return subprocess.check_output(
        [
            "/system/bin/service", "call",
            "ColorfulLightService", "2",
            "i32", str(int(enabled)),
            "s16", config,
        ],
        text=True,
    ).strip()


def test_colors(duration: float = 3) -> None:
    """Show every known colour, starting with OFF."""
    try:
        for color in Color:
            print(f"{color.name} (0x{color:03x})", flush=True)
            print(light(color), flush=True)
            sleep(duration)
    finally:
        light(enabled=False)


def test_effects(
    color: Color = Color.CYAN,
    duration: float = 5,
    *,
    include_failed: bool = False,
) -> None:
    """Test presets individually, optionally including failed effects.

    Some effects produce rapid flashing. Do not run around anyone
    sensitive to flashing lights.
    """
    for effect in Effect:
        if not include_failed and not effect.supported:
            continue

        print(f"\n{effect.name} (0x{effect:03x})", flush=True)

        try:
            print(light(color, effect), flush=True)
            sleep(duration)
        finally:
            light(color, effect, enabled=False)

        sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--effects", action="store_true",
                      help="Test the working effect presets (includes strobe).")
    mode.add_argument("--all-effects", action="store_true",
                      help="Test all effects, including X_ presets and strobe.")
    args = parser.parse_args()

    try:
        if args.effects or args.all_effects:
            test_effects(include_failed=args.all_effects)
        else:
            test_colors()
    except KeyboardInterrupt:
        pass

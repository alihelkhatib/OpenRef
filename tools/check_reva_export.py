"""Compare KiCad XML export to the captured pin map used by the PCB tests."""
import sys
import xml.etree.ElementTree as ET

from reva_power import CONTROLS, PARTS, SUPERVISOR, net_path
from reva_headset import PARTS as AUDIO, net_path as audio_path
import reva_link
import reva_radio
import reva_mcu
import reva_haptic
import reva_regulators
import reva_codec
AUDIO = AUDIO | reva_codec.PARTS | reva_codec.BUS_PARTS | reva_codec.CONTROL_PARTS


def check(path):
    expected = {}
    radio = reva_radio.PARTS | reva_radio.PORT | reva_radio.RESET
    for ref, part in (PARTS | SUPERVISOR | CONTROLS | AUDIO | reva_link.PARTS | radio | reva_mcu.PARTS | reva_haptic.PARTS | reva_regulators.ENABLE_PARTS | reva_codec.SAFETY_PARTS).items():
        for pin, name in enumerate(part[2], 1):
            if name:
                if ref in reva_codec.SAFETY_PARTS:
                    expected[ref, str(pin)] = reva_codec.safety_path(name)
                elif ref in reva_haptic.PARTS:
                    expected[ref, str(pin)] = reva_haptic.net_path(name)
                elif ref in reva_mcu.PARTS:
                    expected[ref, str(pin)] = reva_mcu.net_path(name)
                elif ref in radio:
                    expected[ref, str(pin)] = reva_radio.net_path(name)
                elif ref in reva_link.PARTS:
                    expected[ref, str(pin)] = reva_link.net_path(name)
                else:
                    expected[ref, str(pin)] = audio_path(name) if ref in AUDIO else net_path(name)
    actual = {}
    for net in ET.parse(path).findall(".//nets/net"):
        for node in net.findall("node"):
            if node.get("pintype", "").endswith("+no_connect"):
                continue
            key = node.attrib["ref"], node.attrib["pin"]
            if key in actual:
                raise ValueError(f"duplicate pin {key}")
            actual[key] = net.attrib["name"]
    if expected != actual:
        raise ValueError(sorted(expected.items() ^ actual.items()))
    print(f"Verified {len(actual)} connected pins on {len(set(actual.values()))} nets")


if __name__ == "__main__":
    check(sys.argv[1])

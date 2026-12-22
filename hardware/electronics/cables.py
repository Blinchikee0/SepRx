"""Every wire outside the two boards: which connector pin, which colour, which pins at the far end.

The connections themselves come from circuit.py. The wiring diagram, wiring_table.csv and the 3D model all read this
list, so a wire has the same colour and the same ends in each of them. Standard library only, because Fusion loads it.
"""
import collections

import circuit as ct

WIRE_COLOR = {"+5V": "red", "5V_SW": "red", "VBUS": "red", "GND": "black", "+3V3": "orange", "I2C_SDA": "blue", "I2C_SCL": "yellow", "SPI_SCLK": "yellow",
              "SPI_MOSI": "green", "SPI_MISO": "blue", "ADC_DRDY": "violet", "ADC_CS": "white", "PD1": "green", "PD2": "white", "LED760_K": "brown",
              "LED850_K": "violet", "ECG_ADC": "green", "LED1_A": "green", "LED2_A": "yellow", "LED3_A": "brown", "PUMP_D": "brown", "VALVE_P": "violet",
              "VALVE_D": "grey", "STOP_1": "white", "WIN_RESET": "yellow", "STOP_SENSE": "green"}

# cable: connector, title of the far side, parts that hang on it, wire length in mm, shielded
CABLES = [
    ("J4", "U6  ADS1256 converter, digital side", ("U6",), 120, False), ("J5", "U6  ADS1256 converter, analog side", ("U6",), 100, True),
    ("J3", "Optode head and temperature pod", ("D1", "D2", "U7A", "U7B", "U8", "U10A", "U10B"), 370, True),
    ("J6", "U9  AD8232 ECG module", ("U9",), 120, False), ("J7", "Lamps in the lid", ("LED1", "LED2", "LED3"), 150, False),
    ("J8", "Power inlet J10 and switch SW1", ("SW1", "J10"), 80, False), ("J9", "M1  air pump MAP-AM-265", ("M1",), 140, False),
    ("J11", "V1  valve KSV05A, open at rest", ("V1",), 100, False), ("J12", "S1  STOP button, two NC contacts", ("S1",), 180, False)]
RIBBON_LENGTH, INLET_LENGTH = 60, 40
SPARE, SHIELD = ("J7", "5"), ("J3", "10")

Wire = collections.namedtuple("Wire", "ref pin net color ends")


def far_ends(connector, num, parts):
    """Pins of the listed parts that are on the same net as the connector pin."""
    net = ct.PARTS[connector].nets[num]
    out = []
    for ref in parts:
        hits = [n for n, x in ct.PARTS[ref].nets.items() if x == net]
        if ref == "U6":
            hits = [n for n in hits if (int(n) <= 8) == (connector == "J4")]
        out += [(ref, n) for n in hits]
    return out


def wires(connector):
    """The wires that leave one connector. The spare pin and the cable shield have no far end."""
    parts = next(c[2] for c in CABLES if c[0] == connector)
    out = []
    for num, net in ct.PARTS[connector].nets.items():
        if (connector, num) == SPARE:
            continue
        shield = (connector, num) == SHIELD
        out.append(Wire(connector, num, net, "white" if shield else WIRE_COLOR[net], [] if shield else far_ends(connector, num, parts)))
    return out


def inlet_wire():
    return Wire("J10", "7", "VBUS", WIRE_COLOR["VBUS"], [("SW1", "1")])

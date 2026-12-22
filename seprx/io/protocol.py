"""Lines between the rig and the PC, the counterpart of firmware/bench_esp32/src/protocol.h.

    P,12345,87.41,3,2048,87.1|01A7*9C1E      payload | running number * CRC-16 of everything before the star
"""
from __future__ import annotations

import binascii
import re
from dataclasses import dataclass
from typing import List, Optional

_TAIL = re.compile(r"^(.*)\|([0-9A-F]{4})\*([0-9A-F]{4})$")


def crc16(text: str) -> int:
    return binascii.crc_hqx(text.encode("utf-8"), 0xFFFF)


def encode(payload: str, number: int) -> str:
    body = f"{payload}|{number & 0xFFFF:04X}"
    return f"{body}*{crc16(body):04X}"


@dataclass
class LineDecoder:
    """Checks each line and counts what the cable lost.

    Recordings made before the checksum existed are accepted as they are. As soon as one line with a valid checksum
    has arrived, a line without one can only be a damaged line and is dropped.
    """
    good: int = 0
    damaged: int = 0
    missing: int = 0
    strict: bool = False
    _number: Optional[int] = None

    def feed(self, line: str) -> Optional[List[str]]:
        line = line.strip("\r\n")
        if not line:
            return None
        m = _TAIL.match(line)
        if m is None or crc16(line[:-5]) != int(m[3], 16):
            if self.strict or m is not None:
                self.damaged += 1
                return None
            self.good += 1
            return line.split(",")
        self.strict = True
        fields, number = m[1].split(","), int(m[2], 16)
        boot = len(fields) > 2 and fields[0] == "E" and fields[2] == "BOOT"
        if self._number is not None and not boot:
            self.missing += (number - self._number - 1) & 0xFFFF
        self._number = number
        self.good += 1
        return fields

    @property
    def loss(self) -> float:
        """Share of lines that did not arrive. A damaged line also leaves a gap in the numbers, so it counts once."""
        lost = max(self.missing, self.damaged)
        return lost / max(self.good + lost, 1)

"""Schematics of the SepRx bench prototype (schemdraw).  Net-label style: same label = same net.

    python -m pip install schemdraw
    python hardware/electronics/schematics.py      -> hardware/electronics/*.svg / *.png
"""
from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import schemdraw  # noqa: E402
import schemdraw.elements as elm  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent
schemdraw.config(fontsize=11, lw=1.3)
NOTE = "#7b241c"


def net(d, at, name, loc="right", color="#1a5276"):
    d += elm.Dot().at(at)
    d += elm.Label().at(at).label(name, loc=loc, color=color, fontsize=10)


def _save(d, name):
    d.save(str(OUT / f"{name}.svg"))
    d.save(str(OUT / f"{name}.png"), dpi=140)


# ---------------------------------------------------------------------------- A
def block_a_555():
    """Hardware occlusion window: TLC555 monostable, T = 1.1 R1 C1 ~ 120 s."""
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.0)
        ic = elm.Ic555().at((0, 0)).theta(0)
        d += ic
        d += elm.Line().at(ic.Vcc).up(1.0)
        d += elm.Vdd().theta(0).label("+5V")
        d += elm.Line().at(ic.GND).down(0.8)
        d += elm.Ground().theta(0)
        d += elm.Line().at(ic.RST).up(1.0)
        net(d, d.here, "RESET", loc="left")
        d += elm.Line().at(ic.OUT).right(1.5)
        net(d, d.here, "SAFE_OK -> Q2, Q4 gates; GPIO17 via 10k/20k divider")
        d += elm.Line().at(ic.CTL).right(0.8)
        d += elm.Capacitor().down(1.5).label("C2 10 nF", loc="bottom")
        d += elm.Ground().theta(0)
        d += elm.Line().at(ic.DIS).left(1.0)
        n_dis = d.here
        d += elm.Resistor().up(2.0).label("R1 1 MΩ")
        d += elm.Vdd().theta(0).label("+5V")
        d += elm.Line().at(ic.THR).left(1.0)
        n_thr = d.here
        d += elm.Line().to(n_dis)
        d += elm.Dot().at(n_dis)
        d += elm.Line().at(n_thr).left(1.6)
        d += elm.Capacitor(polar=True).down(2.2).label("C1 110 µF\nlow leakage", loc="bottom")
        d += elm.Ground().theta(0)
        d += elm.Line().at(ic.TRG).left(0.6)
        d += elm.Line().down(1.8)
        n_c = d.here
        d += elm.Dot().at(n_c)
        d += elm.Resistor().at(n_c).left(2.0).label("R2 10 k", loc="top")
        net(d, d.here, "+5V", loc="left")
        q5 = elm.BjtNpn(circle=True).at(n_c).anchor("collector").theta(0).label("Q5 2N3904", loc="right")
        d += q5
        d += elm.Line().at(q5.emitter).down(0.5)
        d += elm.Ground().theta(0)
        d += elm.Resistor().at(q5.base).left(2.0).label("R3 4.7 k", loc="bottom")
        net(d, d.here, "GPIO16 SAFE_ARM", loc="left")
        _save(d, "sch_A_555_window")


# ---------------------------------------------------------------------------- B
def block_b_reset():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.0)
        rn = (0, 0)
        net(d, rn, "RESET", loc="top")
        d += elm.Resistor().at(rn).down(2.0).label("R4 10 k  (default: window CLOSED)", loc="bottom")
        d += elm.Ground().theta(0)
        d += elm.Line().at(rn).right(1.0)
        d += elm.Switch(nc=True).right(2.4).label("S1 STOP\nNC, latching", loc="top")
        d += elm.Resistor().right(2.0).label("R5 1 k", loc="top")
        net(d, d.here, "+5V")
        d += elm.Line().at(rn).left(1.2)
        net(d, d.here, "U4A output (open collector)", loc="left")
        _save(d, "sch_B_reset")


# ---------------------------------------------------------------------------- C
def block_c_comparator():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.0)
        oa = elm.Opamp(leads=True).at((0, 0)).theta(0)
        d += oa
        d += elm.Label().at((oa.out.x - 1.6, oa.out.y + 1.3)).label("U4A LM393", fontsize=9)
        d += elm.Line().at(oa.in1).left(1.0)
        net(d, d.here, "P_SAFETY (XGZP6847A, 0.5-4.5 V)", loc="left")
        d += elm.Line().at(oa.in2).left(1.0)
        n_plus = d.here
        d += elm.Dot().at(n_plus)
        d += elm.Line().at(n_plus).left(1.0)
        net(d, d.here, "VREF ~3.8 V", loc="left")
        d += elm.Line().at(oa.out).right(1.2)
        n_out = d.here
        net(d, n_out, "RESET (low = overpressure)")
        d += elm.Line().at(n_plus).down(1.8)
        corner = d.here
        d += elm.Resistor().at(corner).tox(n_out.x).label("R6 1 MΩ hysteresis", loc="bottom")
        d += elm.Line().to(n_out)
        y0 = corner.y - 3.0
        d += elm.Vdd().at((n_plus.x - 1.0, y0)).theta(0).label("+5V")
        pot = elm.Potentiometer().at((n_plus.x - 1.0, y0)).down(2.0).label("RV1 10 k", loc="top")
        d += pot
        d += elm.Ground().theta(0)
        d += elm.Line().at(pot.tap).right(1.0)
        net(d, d.here, "VREF")
        d += elm.Label().at((n_plus.x - 6.5, y0 - 3.6)).label(
            "U4B (second comparator, same inputs): output -> GPIO21 OVERP_SENSE, 10 k pull-up to 3.3 V",
            loc="right", fontsize=9, color=NOTE)
        _save(d, "sch_C_overpressure")


# ---------------------------------------------------------------------------- D
def block_d_actuators():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.0)
        for x0, name, gpio, elem, q in ((0.0, "M1 pump", "GPIO6 PUMP_EN", elm.Motor, ("Q1", "Q2")),
                                        (9.0, "V1 valve NO", "GPIO7 VALVE_EN", elm.Inductor2, ("Q3", "Q4"))):
            d += elm.Vdd().at((x0, 0)).theta(0).label("+5V")
            d += elm.Line().at((x0, 0)).down(0.4)
            top = d.here
            d += elem().down(2.0).label(name, loc="top")
            bot = d.here
            d += elm.Line().at(top).right(1.6)
            d += elm.Diode().down(2.0).reverse().label("1N5819", loc="bottom")
            d += elm.Line().to(bot)
            d += elm.Dot().at(top)
            d += elm.Dot().at(bot)
            f1 = elm.NFet(bulk=False).at(bot).anchor("drain").theta(0).reverse().label(q[0], loc="right")
            d += f1
            d += elm.Resistor().at(f1.gate).left(1.8).label("100 Ω", loc="top")
            net(d, d.here, gpio, loc="left")
            f2 = elm.NFet(bulk=False).at(f1.source).anchor("drain").theta(0).reverse().label(q[1], loc="right")
            d += f2
            d += elm.Line().at(f2.gate).left(1.8)
            net(d, d.here, "SAFE_OK", loc="left")
            d += elm.Line().at(f2.source).down(0.4)
            d += elm.Ground().theta(0)
        d += elm.Label().at((-4.0, -9.5)).label(
            "Q1-Q4: AO3400A.  Every gate has 10 k to GND (all OFF at boot/reset).\n"
            "Current flows only if MCU enable AND SAFE_OK (555 window open).", loc="right", fontsize=9, color=NOTE)
        _save(d, "sch_D_actuators")


def safety_chain():
    block_a_555()
    block_b_reset()
    block_c_comparator()
    block_d_actuators()
    titles = {"sch_A_555_window": "A. Hardware occlusion window: TLC555 monostable, T = 1.1 R1 C1 ~ 120 s (96-144 s)",
              "sch_B_reset": "B. RESET node: STOP pressed, broken wire or overpressure => window closes",
              "sch_C_overpressure": "C. Independent overpressure trip: separate sensor + LM393, ~250 mmHg",
              "sch_D_actuators": "D. Actuators: series MOSFETs = MCU enable AND hardware window"}
    fig, axs = plt.subplots(2, 2, figsize=(22, 15), gridspec_kw={"hspace": 0.12, "wspace": 0.05})
    for ax, (k, t) in zip(axs.ravel(), titles.items()):
        ax.imshow(plt.imread(OUT / f"{k}.png"))
        ax.set_title(t, fontsize=14, loc="left")
        ax.axis("off")
    fig.suptitle("SepRx bench: safety chain (nets with the same label are connected)", fontsize=17, weight="bold")
    fig.savefig(OUT / "safety_chain.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------- NIRS
def nirs_frontend():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.0)
        for i, (x0, wl, gpio) in enumerate(((0.0, "760 nm", "GPIO4 -> RC -> Vset 50 mV"),
                                            (12.0, "850 nm", "GPIO5 -> RC -> Vset 50 mV"))):
            d += elm.Vdd().at((x0, 0)).theta(0).label("+5V")
            d += elm.LED().at((x0, 0)).down(2.0).label(f"D{i + 1} {wl}", loc="bottom")
            fet = elm.NFet(bulk=False).anchor("drain").theta(0).reverse().label(f"Q{6 + i}", loc="right")
            d += fet
            d += elm.Line().at(fet.source).down(0.5)
            n_s = d.here
            d += elm.Dot().at(n_s)
            d += elm.Resistor().down(2.0).label("Rs 1 Ω", loc="bottom")
            d += elm.Ground().theta(0)
            oa = elm.Opamp(leads=True).at((fet.gate.x - 1.0, fet.gate.y)).anchor("out").theta(0)
            d += oa
            d += elm.Line().at(oa.out).to(fet.gate)
            d += elm.Label().at((oa.out.x - 1.6, oa.out.y + 1.3)).label("LM358", fontsize=8)
            d += elm.Line().at(oa.in1).left(0.6)
            d += elm.Line().toy(n_s.y - 1.2)
            d += elm.Line().tox(n_s.x - 0.6)
            d += elm.Line().toy(n_s.y)
            d += elm.Line().tox(n_s.x)
            d += elm.Line().at(oa.in2).left(1.0)
            net(d, d.here, gpio, loc="left")
        for i, (x0, rho, ain) in enumerate(((0.0, "15 mm", "AIN0"), (12.0, "30 mm", "AIN1"))):
            ic = elm.Ic(pins=[elm.IcPin(name="Vs", side="top", pin="1"),
                              elm.IcPin(name="-In", side="left", pin="2", anchorname="inm"),
                              elm.IcPin(name="Out", side="right", pin="5"),
                              elm.IcPin(name="Com", side="bottom", pin="8")],
                        size=(2.6, 2.0), label=f"U{7 + i}").at((x0, -11.0)).anchor("center").theta(0)
            d += ic
            d += elm.Label().at((x0 - 2.2, -12.9)).label(f"OPT101 at {rho}; pin 3 (-V) to GND", loc="left", fontsize=9)
            d += elm.Line().at(ic.Out).right(1.2)
            nout = d.here
            net(d, nout, f"{ain} -> ADS1256")
            d += elm.Line().at(ic.Vs).up(0.5)
            d += elm.Line().right(0.8)
            net(d, d.here, "+5V")
            d += elm.Line().at(ic.Com).down(0.9)
            d += elm.Ground().theta(0)
            d += elm.Line().at(ic.inm).left(0.8)
            d += elm.Line().up(2.6)
            d += elm.Resistor().tox(nout.x).label("Rf 10 MΩ || 10 pF", loc="top")
            d += elm.Line().to(nout)
        d += elm.Label().at((-5.0, -15.5)).label(
            "ADS1256: AINCOM = GND, 2000 SPS, input buffer on.  Frame = dark / 760 / 850 x 2 detectors; "
            "20 frames averaged -> ~10 Hz.  Shielded cable <= 30 cm.", loc="right", fontsize=9, color=NOTE)
        _save(d, "nirs_frontend")


# ---------------------------------------------------------------------------- block diagram
def block_diagram():
    fig, ax = plt.subplots(figsize=(13, 7))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7)
    ax.axis("off")

    def box(x, y, w, h, text, fc):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=fc, ec="#1b2631"))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9)

    def arrow(x1, y1, x2, y2, t=""):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->", lw=1.2))
        if t:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, t, fontsize=7.5, ha="center", color="#566573")

    box(5.2, 2.8, 2.6, 1.6, "ESP32-S3\nVOT state machine\nonline oscillometry\n100 Hz loop + WDT", "#d6eaf8")
    box(0.3, 5.4, 2.6, 1.0, "MPRLS\ncuff pressure (I2C)", "#e8f8f5")
    box(0.3, 4.0, 2.6, 1.0, "LIS3DH\nmotion (I2C)", "#e8f8f5")
    box(0.3, 2.6, 2.6, 1.0, "ADS1256 + 2x OPT101\nNIRS 15/30 mm (SPI)", "#e8f8f5")
    box(0.3, 1.2, 2.6, 1.0, "LEDs 760/850 nm\nconstant-current sinks", "#e8f8f5")
    box(0.3, 0.0, 2.6, 0.9, "AD8232 ECG / 2x TMP117\n(optional)", "#f4f6f6")
    box(10.0, 5.4, 2.7, 1.0, "Pump M1\n(Q1 AND Q2)", "#fdebd0")
    box(10.0, 4.0, 2.7, 1.0, "Valve V1 NORMALLY OPEN\n(Q3 AND Q4)", "#fdebd0")
    box(10.0, 2.2, 2.7, 1.3, "SAFETY BOARD\n555 window ~120 s\nLM393 trip 250 mmHg\nNC STOP chain", "#fadbd8")
    box(10.0, 0.8, 2.7, 1.0, "XGZP6847A\nindependent pressure", "#fadbd8")
    box(5.2, 0.6, 2.6, 1.2, "USB / BLE -> PC\nseprx.io.bench\nfit_vot, forecaster", "#e9f7ef")
    box(5.2, 5.4, 2.6, 1.0, "Cuff (forearm) +\nmechanical relief ~300", "#fdebd0")
    for y in (5.9, 4.5, 3.1):
        arrow(2.9, y, 5.2, 3.6)
    arrow(5.2, 3.0, 2.9, 1.7, "LED mux")
    arrow(7.8, 3.9, 10.0, 5.9, "PUMP_EN")
    arrow(7.8, 3.6, 10.0, 4.5, "VALVE_EN")
    arrow(7.8, 3.2, 10.0, 2.9, "SAFE_ARM")
    arrow(10.0, 2.5, 7.8, 3.0, "SAFE_OK / STOP / OVERP")
    arrow(11.35, 3.5, 11.35, 4.0)
    arrow(11.0, 3.5, 11.0, 5.4)
    arrow(11.35, 1.8, 11.35, 2.2)
    arrow(10.0, 5.9, 7.8, 5.9, "air")
    arrow(6.5, 2.8, 6.5, 1.8, "CSV")
    ax.text(6.5, 6.75, "SepRx bench prototype: block diagram", ha="center", fontsize=13, weight="bold")
    fig.savefig(OUT / "block_diagram.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    block_diagram()
    safety_chain()
    nirs_frontend()
    print("schematics written")

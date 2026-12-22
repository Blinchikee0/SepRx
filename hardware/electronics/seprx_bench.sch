<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE eagle SYSTEM "eagle.dtd">
<eagle version="7.7.0">
<drawing>
<settings>
<setting alwaysvectorfont="no"/>
<setting verticaltext="up"/>
</settings>
<grid distance="0.1" unitdist="inch" unit="inch" style="lines" multiple="1" display="no" altdistance="0.01" altunitdist="inch" altunit="inch"/>
<layers>
<layer number="91" name="Nets" color="2" fill="1" visible="yes" active="yes"/>
<layer number="92" name="Busses" color="1" fill="1" visible="yes" active="yes"/>
<layer number="93" name="Pins" color="2" fill="1" visible="yes" active="yes"/>
<layer number="94" name="Symbols" color="4" fill="1" visible="yes" active="yes"/>
<layer number="95" name="Names" color="7" fill="1" visible="yes" active="yes"/>
<layer number="96" name="Values" color="7" fill="1" visible="yes" active="yes"/>
<layer number="97" name="Info" color="7" fill="1" visible="yes" active="yes"/>
<layer number="98" name="Guide" color="6" fill="1" visible="yes" active="yes"/>
</layers>
<schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">
<libraries>
<library name="seprx">
<description>Symbols of the SepRx bench rig. Without footprints: the rig is built on perfboard.</description>
<packages>
</packages>
<symbols>
<symbol name="USB-C-INLET-5-V">
<wire x1="-10.16" y1="-7.62" x2="10.16" y2="-7.62" width="0.254" layer="94"/>
<wire x1="10.16" y1="-7.62" x2="10.16" y2="2.54" width="0.254" layer="94"/>
<wire x1="10.16" y1="2.54" x2="-10.16" y2="2.54" width="0.254" layer="94"/>
<wire x1="-10.16" y1="2.54" x2="-10.16" y2="-7.62" width="0.254" layer="94"/>
<wire x1="10.16" y1="0" x2="12.7" y2="0" width="0.1524" layer="94"/>
<text x="9.398" y="0" size="1.3386" layer="94" align="center-right">VBUS</text>
<text x="11.43" y="0.8128" size="0.9068" layer="94" align="center">7</text>
<wire x1="10.16" y1="-5.08" x2="12.7" y2="-5.08" width="0.1524" layer="94"/>
<text x="9.398" y="-5.08" size="1.3386" layer="94" align="center-right">GND</text>
<text x="11.43" y="-4.2672" size="0.9068" layer="94" align="center">8</text>
<pin name="VBUS@7" x="12.7" y="0" visible="off" length="point" direction="pas"/>
<pin name="GND@8" x="12.7" y="-5.08" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="KCD11">
<wire x1="-5.08" y1="0" x2="-2.286" y2="0" width="0.1524" layer="94"/>
<wire x1="2.286" y1="0" x2="5.08" y2="0" width="0.1524" layer="94"/>
<circle x="-2.032" y="0" radius="0.3048" width="0.1524" layer="94"/>
<circle x="2.032" y="0" radius="0.3048" width="0.1524" layer="94"/>
<wire x1="-1.778" y1="0.2032" x2="1.778" y2="2.032" width="0.1524" layer="94"/>
<pin name="1" x="-5.08" y="0" visible="off" length="point" direction="pas"/>
<pin name="2" x="5.08" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-2-1">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="1" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-2-2">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="2" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="F">
<wire x1="-2.794" y1="-1.016" x2="2.794" y2="-1.016" width="0.254" layer="94"/>
<wire x1="2.794" y1="-1.016" x2="2.794" y2="1.016" width="0.254" layer="94"/>
<wire x1="2.794" y1="1.016" x2="-2.794" y2="1.016" width="0.254" layer="94"/>
<wire x1="-2.794" y1="1.016" x2="-2.794" y2="-1.016" width="0.254" layer="94"/>
<wire x1="-5.08" y1="0" x2="5.08" y2="0" width="0.1524" layer="94"/>
<pin name="1" x="-5.08" y="0" visible="off" length="point" direction="pas"/>
<pin name="2" x="5.08" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="C">
<wire x1="-2.54" y1="0" x2="-0.4572" y2="0" width="0.1524" layer="94"/>
<wire x1="0.4572" y1="0" x2="2.54" y2="0" width="0.1524" layer="94"/>
<wire x1="-0.4572" y1="-1.905" x2="-0.4572" y2="1.905" width="0.1524" layer="94"/>
<wire x1="0.4572" y1="-1.905" x2="0.4572" y2="1.905" width="0.1524" layer="94"/>
<wire x1="-1.905" y1="1.27" x2="-0.889" y2="1.27" width="0.1524" layer="94"/>
<wire x1="-1.397" y1="0.762" x2="-1.397" y2="1.778" width="0.1524" layer="94"/>
<pin name="1" x="-2.54" y="0" visible="off" length="point" direction="pas"/>
<pin name="2" x="2.54" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="D">
<polygon width="0.1524" layer="94"><vertex x="-1.27" y="1.397"/><vertex x="-1.27" y="-1.397"/><vertex x="1.143" y="0"/></polygon>
<wire x1="1.143" y1="1.397" x2="1.143" y2="-1.397" width="0.1524" layer="94"/>
<wire x1="-2.54" y1="0" x2="-1.27" y2="0" width="0.1524" layer="94"/>
<wire x1="1.143" y1="0" x2="2.54" y2="0" width="0.1524" layer="94"/>
<wire x1="1.143" y1="1.397" x2="1.778" y2="1.397" width="0.1524" layer="94"/>
<wire x1="1.143" y1="-1.397" x2="0.508" y2="-1.397" width="0.1524" layer="94"/>
<pin name="A" x="-2.54" y="0" visible="off" length="point" direction="pas"/>
<pin name="K" x="2.54" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="ESP32-S3-DEVKITC-1-N8R8">
<wire x1="-22.86" y1="-55.88" x2="22.86" y2="-55.88" width="0.254" layer="94"/>
<wire x1="22.86" y1="-55.88" x2="22.86" y2="2.54" width="0.254" layer="94"/>
<wire x1="22.86" y1="2.54" x2="-22.86" y2="2.54" width="0.254" layer="94"/>
<wire x1="-22.86" y1="2.54" x2="-22.86" y2="-55.88" width="0.254" layer="94"/>
<wire x1="-22.86" y1="0" x2="-25.4" y2="0" width="0.1524" layer="94"/>
<text x="-22.098" y="0" size="1.3386" layer="94" align="center-left">3V3</text>
<text x="-24.13" y="0.8128" size="0.9068" layer="94" align="center">L1</text>
<wire x1="-22.86" y1="-2.54" x2="-25.4" y2="-2.54" width="0.1524" layer="94"/>
<text x="-22.098" y="-2.54" size="1.3386" layer="94" align="center-left">3V3</text>
<text x="-24.13" y="-1.7272" size="0.9068" layer="94" align="center">L2</text>
<wire x1="-22.86" y1="-5.08" x2="-25.4" y2="-5.08" width="0.1524" layer="94"/>
<text x="-22.098" y="-5.08" size="1.3386" layer="94" align="center-left">RST</text>
<text x="-24.13" y="-4.2672" size="0.9068" layer="94" align="center">L3</text>
<wire x1="-22.86" y1="-7.62" x2="-25.4" y2="-7.62" width="0.1524" layer="94"/>
<text x="-22.098" y="-7.62" size="1.3386" layer="94" align="center-left">GPIO4</text>
<text x="-24.13" y="-6.8072" size="0.9068" layer="94" align="center">L4</text>
<wire x1="-22.86" y1="-10.16" x2="-25.4" y2="-10.16" width="0.1524" layer="94"/>
<text x="-22.098" y="-10.16" size="1.3386" layer="94" align="center-left">GPIO5</text>
<text x="-24.13" y="-9.3472" size="0.9068" layer="94" align="center">L5</text>
<wire x1="-22.86" y1="-12.7" x2="-25.4" y2="-12.7" width="0.1524" layer="94"/>
<text x="-22.098" y="-12.7" size="1.3386" layer="94" align="center-left">GPIO6</text>
<text x="-24.13" y="-11.8872" size="0.9068" layer="94" align="center">L6</text>
<wire x1="-22.86" y1="-15.24" x2="-25.4" y2="-15.24" width="0.1524" layer="94"/>
<text x="-22.098" y="-15.24" size="1.3386" layer="94" align="center-left">GPIO7</text>
<text x="-24.13" y="-14.4272" size="0.9068" layer="94" align="center">L7</text>
<wire x1="-22.86" y1="-17.78" x2="-25.4" y2="-17.78" width="0.1524" layer="94"/>
<text x="-22.098" y="-17.78" size="1.3386" layer="94" align="center-left">GPIO15</text>
<text x="-24.13" y="-16.9672" size="0.9068" layer="94" align="center">L8</text>
<wire x1="-22.86" y1="-20.32" x2="-25.4" y2="-20.32" width="0.1524" layer="94"/>
<text x="-22.098" y="-20.32" size="1.3386" layer="94" align="center-left">GPIO16</text>
<text x="-24.13" y="-19.5072" size="0.9068" layer="94" align="center">L9</text>
<wire x1="-22.86" y1="-22.86" x2="-25.4" y2="-22.86" width="0.1524" layer="94"/>
<text x="-22.098" y="-22.86" size="1.3386" layer="94" align="center-left">GPIO17</text>
<text x="-24.13" y="-22.0472" size="0.9068" layer="94" align="center">L10</text>
<wire x1="-22.86" y1="-25.4" x2="-25.4" y2="-25.4" width="0.1524" layer="94"/>
<text x="-22.098" y="-25.4" size="1.3386" layer="94" align="center-left">GPIO18</text>
<text x="-24.13" y="-24.5872" size="0.9068" layer="94" align="center">L11</text>
<wire x1="-22.86" y1="-27.94" x2="-25.4" y2="-27.94" width="0.1524" layer="94"/>
<text x="-22.098" y="-27.94" size="1.3386" layer="94" align="center-left">GPIO8</text>
<text x="-24.13" y="-27.1272" size="0.9068" layer="94" align="center">L12</text>
<wire x1="-22.86" y1="-30.48" x2="-25.4" y2="-30.48" width="0.1524" layer="94"/>
<text x="-22.098" y="-30.48" size="1.3386" layer="94" align="center-left">GPIO3</text>
<text x="-24.13" y="-29.6672" size="0.9068" layer="94" align="center">L13</text>
<wire x1="-22.86" y1="-33.02" x2="-25.4" y2="-33.02" width="0.1524" layer="94"/>
<text x="-22.098" y="-33.02" size="1.3386" layer="94" align="center-left">GPIO46</text>
<text x="-24.13" y="-32.2072" size="0.9068" layer="94" align="center">L14</text>
<wire x1="-22.86" y1="-35.56" x2="-25.4" y2="-35.56" width="0.1524" layer="94"/>
<text x="-22.098" y="-35.56" size="1.3386" layer="94" align="center-left">GPIO9</text>
<text x="-24.13" y="-34.7472" size="0.9068" layer="94" align="center">L15</text>
<wire x1="-22.86" y1="-38.1" x2="-25.4" y2="-38.1" width="0.1524" layer="94"/>
<text x="-22.098" y="-38.1" size="1.3386" layer="94" align="center-left">GPIO10</text>
<text x="-24.13" y="-37.2872" size="0.9068" layer="94" align="center">L16</text>
<wire x1="-22.86" y1="-40.64" x2="-25.4" y2="-40.64" width="0.1524" layer="94"/>
<text x="-22.098" y="-40.64" size="1.3386" layer="94" align="center-left">GPIO11</text>
<text x="-24.13" y="-39.8272" size="0.9068" layer="94" align="center">L17</text>
<wire x1="-22.86" y1="-43.18" x2="-25.4" y2="-43.18" width="0.1524" layer="94"/>
<text x="-22.098" y="-43.18" size="1.3386" layer="94" align="center-left">GPIO12</text>
<text x="-24.13" y="-42.3672" size="0.9068" layer="94" align="center">L18</text>
<wire x1="-22.86" y1="-45.72" x2="-25.4" y2="-45.72" width="0.1524" layer="94"/>
<text x="-22.098" y="-45.72" size="1.3386" layer="94" align="center-left">GPIO13</text>
<text x="-24.13" y="-44.9072" size="0.9068" layer="94" align="center">L19</text>
<wire x1="-22.86" y1="-48.26" x2="-25.4" y2="-48.26" width="0.1524" layer="94"/>
<text x="-22.098" y="-48.26" size="1.3386" layer="94" align="center-left">GPIO14</text>
<text x="-24.13" y="-47.4472" size="0.9068" layer="94" align="center">L20</text>
<wire x1="-22.86" y1="-50.8" x2="-25.4" y2="-50.8" width="0.1524" layer="94"/>
<text x="-22.098" y="-50.8" size="1.3386" layer="94" align="center-left">5V</text>
<text x="-24.13" y="-49.9872" size="0.9068" layer="94" align="center">L21</text>
<wire x1="-22.86" y1="-53.34" x2="-25.4" y2="-53.34" width="0.1524" layer="94"/>
<text x="-22.098" y="-53.34" size="1.3386" layer="94" align="center-left">G</text>
<text x="-24.13" y="-52.5272" size="0.9068" layer="94" align="center">L22</text>
<wire x1="22.86" y1="0" x2="25.4" y2="0" width="0.1524" layer="94"/>
<text x="22.098" y="0" size="1.3386" layer="94" align="center-right">G</text>
<text x="24.13" y="0.8128" size="0.9068" layer="94" align="center">R1</text>
<wire x1="22.86" y1="-2.54" x2="25.4" y2="-2.54" width="0.1524" layer="94"/>
<text x="22.098" y="-2.54" size="1.3386" layer="94" align="center-right">TX</text>
<text x="24.13" y="-1.7272" size="0.9068" layer="94" align="center">R2</text>
<wire x1="22.86" y1="-5.08" x2="25.4" y2="-5.08" width="0.1524" layer="94"/>
<text x="22.098" y="-5.08" size="1.3386" layer="94" align="center-right">RX</text>
<text x="24.13" y="-4.2672" size="0.9068" layer="94" align="center">R3</text>
<wire x1="22.86" y1="-7.62" x2="25.4" y2="-7.62" width="0.1524" layer="94"/>
<text x="22.098" y="-7.62" size="1.3386" layer="94" align="center-right">GPIO1</text>
<text x="24.13" y="-6.8072" size="0.9068" layer="94" align="center">R4</text>
<wire x1="22.86" y1="-10.16" x2="25.4" y2="-10.16" width="0.1524" layer="94"/>
<text x="22.098" y="-10.16" size="1.3386" layer="94" align="center-right">GPIO2</text>
<text x="24.13" y="-9.3472" size="0.9068" layer="94" align="center">R5</text>
<wire x1="22.86" y1="-12.7" x2="25.4" y2="-12.7" width="0.1524" layer="94"/>
<text x="22.098" y="-12.7" size="1.3386" layer="94" align="center-right">GPIO42</text>
<text x="24.13" y="-11.8872" size="0.9068" layer="94" align="center">R6</text>
<wire x1="22.86" y1="-15.24" x2="25.4" y2="-15.24" width="0.1524" layer="94"/>
<text x="22.098" y="-15.24" size="1.3386" layer="94" align="center-right">GPIO41</text>
<text x="24.13" y="-14.4272" size="0.9068" layer="94" align="center">R7</text>
<wire x1="22.86" y1="-17.78" x2="25.4" y2="-17.78" width="0.1524" layer="94"/>
<text x="22.098" y="-17.78" size="1.3386" layer="94" align="center-right">GPIO40</text>
<text x="24.13" y="-16.9672" size="0.9068" layer="94" align="center">R8</text>
<wire x1="22.86" y1="-20.32" x2="25.4" y2="-20.32" width="0.1524" layer="94"/>
<text x="22.098" y="-20.32" size="1.3386" layer="94" align="center-right">GPIO39</text>
<text x="24.13" y="-19.5072" size="0.9068" layer="94" align="center">R9</text>
<wire x1="22.86" y1="-22.86" x2="25.4" y2="-22.86" width="0.1524" layer="94"/>
<text x="22.098" y="-22.86" size="1.3386" layer="94" align="center-right">GPIO38</text>
<text x="24.13" y="-22.0472" size="0.9068" layer="94" align="center">R10</text>
<wire x1="22.86" y1="-25.4" x2="25.4" y2="-25.4" width="0.1524" layer="94"/>
<text x="22.098" y="-25.4" size="1.3386" layer="94" align="center-right">GPIO37</text>
<text x="24.13" y="-24.5872" size="0.9068" layer="94" align="center">R11</text>
<wire x1="22.86" y1="-27.94" x2="25.4" y2="-27.94" width="0.1524" layer="94"/>
<text x="22.098" y="-27.94" size="1.3386" layer="94" align="center-right">GPIO36</text>
<text x="24.13" y="-27.1272" size="0.9068" layer="94" align="center">R12</text>
<wire x1="22.86" y1="-30.48" x2="25.4" y2="-30.48" width="0.1524" layer="94"/>
<text x="22.098" y="-30.48" size="1.3386" layer="94" align="center-right">GPIO35</text>
<text x="24.13" y="-29.6672" size="0.9068" layer="94" align="center">R13</text>
<wire x1="22.86" y1="-33.02" x2="25.4" y2="-33.02" width="0.1524" layer="94"/>
<text x="22.098" y="-33.02" size="1.3386" layer="94" align="center-right">GPIO0</text>
<text x="24.13" y="-32.2072" size="0.9068" layer="94" align="center">R14</text>
<wire x1="22.86" y1="-35.56" x2="25.4" y2="-35.56" width="0.1524" layer="94"/>
<text x="22.098" y="-35.56" size="1.3386" layer="94" align="center-right">GPIO45</text>
<text x="24.13" y="-34.7472" size="0.9068" layer="94" align="center">R15</text>
<wire x1="22.86" y1="-38.1" x2="25.4" y2="-38.1" width="0.1524" layer="94"/>
<text x="22.098" y="-38.1" size="1.3386" layer="94" align="center-right">GPIO48</text>
<text x="24.13" y="-37.2872" size="0.9068" layer="94" align="center">R16</text>
<wire x1="22.86" y1="-40.64" x2="25.4" y2="-40.64" width="0.1524" layer="94"/>
<text x="22.098" y="-40.64" size="1.3386" layer="94" align="center-right">GPIO47</text>
<text x="24.13" y="-39.8272" size="0.9068" layer="94" align="center">R17</text>
<wire x1="22.86" y1="-43.18" x2="25.4" y2="-43.18" width="0.1524" layer="94"/>
<text x="22.098" y="-43.18" size="1.3386" layer="94" align="center-right">GPIO21</text>
<text x="24.13" y="-42.3672" size="0.9068" layer="94" align="center">R18</text>
<wire x1="22.86" y1="-45.72" x2="25.4" y2="-45.72" width="0.1524" layer="94"/>
<text x="22.098" y="-45.72" size="1.3386" layer="94" align="center-right">GPIO20</text>
<text x="24.13" y="-44.9072" size="0.9068" layer="94" align="center">R19</text>
<wire x1="22.86" y1="-48.26" x2="25.4" y2="-48.26" width="0.1524" layer="94"/>
<text x="22.098" y="-48.26" size="1.3386" layer="94" align="center-right">GPIO19</text>
<text x="24.13" y="-47.4472" size="0.9068" layer="94" align="center">R20</text>
<wire x1="22.86" y1="-50.8" x2="25.4" y2="-50.8" width="0.1524" layer="94"/>
<text x="22.098" y="-50.8" size="1.3386" layer="94" align="center-right">G</text>
<text x="24.13" y="-49.9872" size="0.9068" layer="94" align="center">R21</text>
<wire x1="22.86" y1="-53.34" x2="25.4" y2="-53.34" width="0.1524" layer="94"/>
<text x="22.098" y="-53.34" size="1.3386" layer="94" align="center-right">G</text>
<text x="24.13" y="-52.5272" size="0.9068" layer="94" align="center">R22</text>
<pin name="3V3@L1" x="-25.4" y="0" visible="off" length="point" direction="pas"/>
<pin name="3V3@L2" x="-25.4" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="RST@L3" x="-25.4" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="GPIO4@L4" x="-25.4" y="-7.62" visible="off" length="point" direction="pas"/>
<pin name="GPIO5@L5" x="-25.4" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="GPIO6@L6" x="-25.4" y="-12.7" visible="off" length="point" direction="pas"/>
<pin name="GPIO7@L7" x="-25.4" y="-15.24" visible="off" length="point" direction="pas"/>
<pin name="GPIO15@L8" x="-25.4" y="-17.78" visible="off" length="point" direction="pas"/>
<pin name="GPIO16@L9" x="-25.4" y="-20.32" visible="off" length="point" direction="pas"/>
<pin name="GPIO17@L10" x="-25.4" y="-22.86" visible="off" length="point" direction="pas"/>
<pin name="GPIO18@L11" x="-25.4" y="-25.4" visible="off" length="point" direction="pas"/>
<pin name="GPIO8@L12" x="-25.4" y="-27.94" visible="off" length="point" direction="pas"/>
<pin name="GPIO3@L13" x="-25.4" y="-30.48" visible="off" length="point" direction="pas"/>
<pin name="GPIO46@L14" x="-25.4" y="-33.02" visible="off" length="point" direction="pas"/>
<pin name="GPIO9@L15" x="-25.4" y="-35.56" visible="off" length="point" direction="pas"/>
<pin name="GPIO10@L16" x="-25.4" y="-38.1" visible="off" length="point" direction="pas"/>
<pin name="GPIO11@L17" x="-25.4" y="-40.64" visible="off" length="point" direction="pas"/>
<pin name="GPIO12@L18" x="-25.4" y="-43.18" visible="off" length="point" direction="pas"/>
<pin name="GPIO13@L19" x="-25.4" y="-45.72" visible="off" length="point" direction="pas"/>
<pin name="GPIO14@L20" x="-25.4" y="-48.26" visible="off" length="point" direction="pas"/>
<pin name="5V@L21" x="-25.4" y="-50.8" visible="off" length="point" direction="pas"/>
<pin name="G@L22" x="-25.4" y="-53.34" visible="off" length="point" direction="pas"/>
<pin name="G@R1" x="25.4" y="0" visible="off" length="point" direction="pas"/>
<pin name="TX@R2" x="25.4" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="RX@R3" x="25.4" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="GPIO1@R4" x="25.4" y="-7.62" visible="off" length="point" direction="pas"/>
<pin name="GPIO2@R5" x="25.4" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="GPIO42@R6" x="25.4" y="-12.7" visible="off" length="point" direction="pas"/>
<pin name="GPIO41@R7" x="25.4" y="-15.24" visible="off" length="point" direction="pas"/>
<pin name="GPIO40@R8" x="25.4" y="-17.78" visible="off" length="point" direction="pas"/>
<pin name="GPIO39@R9" x="25.4" y="-20.32" visible="off" length="point" direction="pas"/>
<pin name="GPIO38@R10" x="25.4" y="-22.86" visible="off" length="point" direction="pas"/>
<pin name="GPIO37@R11" x="25.4" y="-25.4" visible="off" length="point" direction="pas"/>
<pin name="GPIO36@R12" x="25.4" y="-27.94" visible="off" length="point" direction="pas"/>
<pin name="GPIO35@R13" x="25.4" y="-30.48" visible="off" length="point" direction="pas"/>
<pin name="GPIO0@R14" x="25.4" y="-33.02" visible="off" length="point" direction="pas"/>
<pin name="GPIO45@R15" x="25.4" y="-35.56" visible="off" length="point" direction="pas"/>
<pin name="GPIO48@R16" x="25.4" y="-38.1" visible="off" length="point" direction="pas"/>
<pin name="GPIO47@R17" x="25.4" y="-40.64" visible="off" length="point" direction="pas"/>
<pin name="GPIO21@R18" x="25.4" y="-43.18" visible="off" length="point" direction="pas"/>
<pin name="GPIO20@R19" x="25.4" y="-45.72" visible="off" length="point" direction="pas"/>
<pin name="GPIO19@R20" x="25.4" y="-48.26" visible="off" length="point" direction="pas"/>
<pin name="G@R21" x="25.4" y="-50.8" visible="off" length="point" direction="pas"/>
<pin name="G@R22" x="25.4" y="-53.34" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="IDC-2X7">
<wire x1="-7.62" y1="-17.78" x2="7.62" y2="-17.78" width="0.254" layer="94"/>
<wire x1="7.62" y1="-17.78" x2="7.62" y2="2.54" width="0.254" layer="94"/>
<wire x1="7.62" y1="2.54" x2="-7.62" y2="2.54" width="0.254" layer="94"/>
<wire x1="-7.62" y1="2.54" x2="-7.62" y2="-17.78" width="0.254" layer="94"/>
<wire x1="-7.62" y1="0" x2="-10.16" y2="0" width="0.1524" layer="94"/>
<text x="-8.89" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="-7.62" y1="-2.54" x2="-10.16" y2="-2.54" width="0.1524" layer="94"/>
<text x="-8.89" y="-1.7272" size="0.9068" layer="94" align="center">3</text>
<wire x1="-7.62" y1="-5.08" x2="-10.16" y2="-5.08" width="0.1524" layer="94"/>
<text x="-8.89" y="-4.2672" size="0.9068" layer="94" align="center">5</text>
<wire x1="-7.62" y1="-7.62" x2="-10.16" y2="-7.62" width="0.1524" layer="94"/>
<text x="-8.89" y="-6.8072" size="0.9068" layer="94" align="center">7</text>
<wire x1="-7.62" y1="-10.16" x2="-10.16" y2="-10.16" width="0.1524" layer="94"/>
<text x="-8.89" y="-9.3472" size="0.9068" layer="94" align="center">9</text>
<wire x1="-7.62" y1="-12.7" x2="-10.16" y2="-12.7" width="0.1524" layer="94"/>
<text x="-8.89" y="-11.8872" size="0.9068" layer="94" align="center">11</text>
<wire x1="-7.62" y1="-15.24" x2="-10.16" y2="-15.24" width="0.1524" layer="94"/>
<text x="-8.89" y="-14.4272" size="0.9068" layer="94" align="center">13</text>
<wire x1="7.62" y1="0" x2="10.16" y2="0" width="0.1524" layer="94"/>
<text x="8.89" y="0.8128" size="0.9068" layer="94" align="center">2</text>
<wire x1="7.62" y1="-2.54" x2="10.16" y2="-2.54" width="0.1524" layer="94"/>
<text x="8.89" y="-1.7272" size="0.9068" layer="94" align="center">4</text>
<wire x1="7.62" y1="-5.08" x2="10.16" y2="-5.08" width="0.1524" layer="94"/>
<text x="8.89" y="-4.2672" size="0.9068" layer="94" align="center">6</text>
<wire x1="7.62" y1="-7.62" x2="10.16" y2="-7.62" width="0.1524" layer="94"/>
<text x="8.89" y="-6.8072" size="0.9068" layer="94" align="center">8</text>
<wire x1="7.62" y1="-10.16" x2="10.16" y2="-10.16" width="0.1524" layer="94"/>
<text x="8.89" y="-9.3472" size="0.9068" layer="94" align="center">10</text>
<wire x1="7.62" y1="-12.7" x2="10.16" y2="-12.7" width="0.1524" layer="94"/>
<text x="8.89" y="-11.8872" size="0.9068" layer="94" align="center">12</text>
<wire x1="7.62" y1="-15.24" x2="10.16" y2="-15.24" width="0.1524" layer="94"/>
<text x="8.89" y="-14.4272" size="0.9068" layer="94" align="center">14</text>
<pin name="1" x="-10.16" y="0" visible="off" length="point" direction="pas"/>
<pin name="3" x="-10.16" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="5" x="-10.16" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="7" x="-10.16" y="-7.62" visible="off" length="point" direction="pas"/>
<pin name="9" x="-10.16" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="11" x="-10.16" y="-12.7" visible="off" length="point" direction="pas"/>
<pin name="13" x="-10.16" y="-15.24" visible="off" length="point" direction="pas"/>
<pin name="2" x="10.16" y="0" visible="off" length="point" direction="pas"/>
<pin name="4" x="10.16" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="6" x="10.16" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="8" x="10.16" y="-7.62" visible="off" length="point" direction="pas"/>
<pin name="10" x="10.16" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="12" x="10.16" y="-12.7" visible="off" length="point" direction="pas"/>
<pin name="14" x="10.16" y="-15.24" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="LED">
<polygon width="0.1524" layer="94"><vertex x="-1.27" y="1.397"/><vertex x="-1.27" y="-1.397"/><vertex x="1.143" y="0"/></polygon>
<wire x1="1.143" y1="1.397" x2="1.143" y2="-1.397" width="0.1524" layer="94"/>
<wire x1="-2.54" y1="0" x2="-1.27" y2="0" width="0.1524" layer="94"/>
<wire x1="1.143" y1="0" x2="2.54" y2="0" width="0.1524" layer="94"/>
<wire x1="0" y1="1.778" x2="1.27" y2="3.048" width="0.1524" layer="94"/>
<wire x1="1.27" y1="3.048" x2="0.635" y2="2.921" width="0.1524" layer="94"/>
<wire x1="1.27" y1="3.048" x2="1.143" y2="2.413" width="0.1524" layer="94"/>
<wire x1="1.27" y1="1.524" x2="2.54" y2="2.794" width="0.1524" layer="94"/>
<wire x1="2.54" y1="2.794" x2="1.905" y2="2.667" width="0.1524" layer="94"/>
<wire x1="2.54" y1="2.794" x2="2.413" y2="2.159" width="0.1524" layer="94"/>
<pin name="A" x="-2.54" y="0" visible="off" length="point" direction="pas"/>
<pin name="K" x="2.54" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-5-3">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="3" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-5-4">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="4" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-5-5">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="5" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="R">
<wire x1="-2.794" y1="-1.016" x2="2.794" y2="-1.016" width="0.254" layer="94"/>
<wire x1="2.794" y1="-1.016" x2="2.794" y2="1.016" width="0.254" layer="94"/>
<wire x1="2.794" y1="1.016" x2="-2.794" y2="1.016" width="0.254" layer="94"/>
<wire x1="-2.794" y1="1.016" x2="-2.794" y2="-1.016" width="0.254" layer="94"/>
<wire x1="-5.08" y1="0" x2="-2.794" y2="0" width="0.1524" layer="94"/>
<wire x1="2.794" y1="0" x2="5.08" y2="0" width="0.1524" layer="94"/>
<pin name="1" x="-5.08" y="0" visible="off" length="point" direction="pas"/>
<pin name="2" x="5.08" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="5-V-ACTIVE">
<wire x1="0" y1="5.08" x2="0" y2="3.048" width="0.1524" layer="94"/>
<wire x1="0" y1="-5.08" x2="0" y2="-3.048" width="0.1524" layer="94"/>
<text x="0" y="0" size="1.9431" layer="94" align="center">BZ</text>
<wire x1="-3.048" y1="-3.048" x2="3.048" y2="-3.048" width="0.254" layer="94"/>
<wire x1="3.048" y1="-3.048" x2="3.048" y2="3.048" width="0.254" layer="94"/>
<wire x1="3.048" y1="3.048" x2="-3.048" y2="3.048" width="0.254" layer="94"/>
<wire x1="-3.048" y1="3.048" x2="-3.048" y2="-3.048" width="0.254" layer="94"/>
<pin name="1" x="0" y="5.08" visible="off" length="point" direction="pas"/>
<pin name="2" x="0" y="-5.08" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="2N3904">
<circle x="0.889" y="0" radius="3.683" width="0.1524" layer="94"/>
<wire x1="-5.08" y1="0" x2="-0.889" y2="0" width="0.1524" layer="94"/>
<wire x1="-0.889" y1="-2.159" x2="-0.889" y2="2.159" width="0.1524" layer="94"/>
<wire x1="-0.889" y1="0.889" x2="2.54" y2="3.048" width="0.1524" layer="94"/>
<wire x1="2.54" y1="3.048" x2="2.54" y2="5.08" width="0.1524" layer="94"/>
<wire x1="-0.889" y1="-0.889" x2="2.54" y2="-3.048" width="0.1524" layer="94"/>
<wire x1="2.54" y1="-3.048" x2="2.54" y2="-5.08" width="0.1524" layer="94"/>
<polygon width="0.1524" layer="94"><vertex x="2.54" y="-3.048"/><vertex x="1.143" y="-2.794"/><vertex x="1.8288" y="-1.778"/></polygon>
<pin name="B@2" x="-5.08" y="0" visible="off" length="point" direction="pas"/>
<pin name="C@3" x="2.54" y="5.08" visible="off" length="point" direction="pas"/>
<pin name="E@1" x="2.54" y="-5.08" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="AD8232-MODULE">
<wire x1="-15.24" y1="-12.7" x2="15.24" y2="-12.7" width="0.254" layer="94"/>
<wire x1="15.24" y1="-12.7" x2="15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="15.24" y1="2.54" x2="-15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="-15.24" y1="2.54" x2="-15.24" y2="-12.7" width="0.254" layer="94"/>
<wire x1="-15.24" y1="0" x2="-17.78" y2="0" width="0.1524" layer="94"/>
<text x="-14.478" y="0" size="1.3386" layer="94" align="center-left">3.3V</text>
<text x="-16.51" y="0.8128" size="0.9068" layer="94" align="center">2</text>
<wire x1="-15.24" y1="-5.08" x2="-17.78" y2="-5.08" width="0.1524" layer="94"/>
<text x="-14.478" y="-5.08" size="1.3386" layer="94" align="center-left">GND</text>
<text x="-16.51" y="-4.2672" size="0.9068" layer="94" align="center">1</text>
<wire x1="-15.24" y1="-10.16" x2="-17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="-14.478" y="-10.16" size="1.3386" layer="94" align="center-left">OUTPUT</text>
<text x="-16.51" y="-9.3472" size="0.9068" layer="94" align="center">3</text>
<wire x1="15.24" y1="0" x2="17.78" y2="0" width="0.1524" layer="94"/>
<text x="14.478" y="0" size="1.3386" layer="94" align="center-right">LO-</text>
<text x="16.51" y="0.8128" size="0.9068" layer="94" align="center">4</text>
<wire x1="15.24" y1="-5.08" x2="17.78" y2="-5.08" width="0.1524" layer="94"/>
<text x="14.478" y="-5.08" size="1.3386" layer="94" align="center-right">LO+</text>
<text x="16.51" y="-4.2672" size="0.9068" layer="94" align="center">5</text>
<wire x1="15.24" y1="-10.16" x2="17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="14.478" y="-10.16" size="1.3386" layer="94" align="center-right">SDN</text>
<text x="16.51" y="-9.3472" size="0.9068" layer="94" align="center">6</text>
<pin name="3.3V@2" x="-17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="GND@1" x="-17.78" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="OUTPUT@3" x="-17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="LO-@4" x="17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="LO+@5" x="17.78" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="SDN@6" x="17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XGZP6847A040KPG">
<wire x1="-12.7" y1="-12.7" x2="12.7" y2="-12.7" width="0.254" layer="94"/>
<wire x1="12.7" y1="-12.7" x2="12.7" y2="2.54" width="0.254" layer="94"/>
<wire x1="12.7" y1="2.54" x2="-12.7" y2="2.54" width="0.254" layer="94"/>
<wire x1="-12.7" y1="2.54" x2="-12.7" y2="-12.7" width="0.254" layer="94"/>
<wire x1="-12.7" y1="0" x2="-15.24" y2="0" width="0.1524" layer="94"/>
<text x="-11.938" y="0" size="1.3386" layer="94" align="center-left">NC</text>
<text x="-13.97" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="-12.7" y1="-2.54" x2="-15.24" y2="-2.54" width="0.1524" layer="94"/>
<text x="-11.938" y="-2.54" size="1.3386" layer="94" align="center-left">NC</text>
<text x="-13.97" y="-1.7272" size="0.9068" layer="94" align="center">2</text>
<wire x1="-12.7" y1="-5.08" x2="-15.24" y2="-5.08" width="0.1524" layer="94"/>
<text x="-11.938" y="-5.08" size="1.3386" layer="94" align="center-left">NC</text>
<text x="-13.97" y="-4.2672" size="0.9068" layer="94" align="center">6</text>
<wire x1="12.7" y1="0" x2="15.24" y2="0" width="0.1524" layer="94"/>
<text x="11.938" y="0" size="1.3386" layer="94" align="center-right">VDD</text>
<text x="13.97" y="0.8128" size="0.9068" layer="94" align="center">4</text>
<wire x1="12.7" y1="-5.08" x2="15.24" y2="-5.08" width="0.1524" layer="94"/>
<text x="11.938" y="-5.08" size="1.3386" layer="94" align="center-right">OUT</text>
<text x="13.97" y="-4.2672" size="0.9068" layer="94" align="center">5</text>
<wire x1="12.7" y1="-10.16" x2="15.24" y2="-10.16" width="0.1524" layer="94"/>
<text x="11.938" y="-10.16" size="1.3386" layer="94" align="center-right">VSS</text>
<text x="13.97" y="-9.3472" size="0.9068" layer="94" align="center">3</text>
<pin name="NC@1" x="-15.24" y="0" visible="off" length="point" direction="pas"/>
<pin name="NC@2" x="-15.24" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="NC@6" x="-15.24" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="VDD@4" x="15.24" y="0" visible="off" length="point" direction="pas"/>
<pin name="OUT@5" x="15.24" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="VSS@3" x="15.24" y="-10.16" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="MPRLS-MODULE">
<wire x1="-15.24" y1="-12.7" x2="15.24" y2="-12.7" width="0.254" layer="94"/>
<wire x1="15.24" y1="-12.7" x2="15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="15.24" y1="2.54" x2="-15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="-15.24" y1="2.54" x2="-15.24" y2="-12.7" width="0.254" layer="94"/>
<wire x1="-15.24" y1="0" x2="-17.78" y2="0" width="0.1524" layer="94"/>
<text x="-14.478" y="0" size="1.3386" layer="94" align="center-left">3Vo</text>
<text x="-16.51" y="0.8128" size="0.9068" layer="94" align="center">2</text>
<wire x1="-15.24" y1="-5.08" x2="-17.78" y2="-5.08" width="0.1524" layer="94"/>
<text x="-14.478" y="-5.08" size="1.3386" layer="94" align="center-left">EOC</text>
<text x="-16.51" y="-4.2672" size="0.9068" layer="94" align="center">6</text>
<wire x1="-15.24" y1="-10.16" x2="-17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="-14.478" y="-10.16" size="1.3386" layer="94" align="center-left">RST</text>
<text x="-16.51" y="-9.3472" size="0.9068" layer="94" align="center">7</text>
<wire x1="15.24" y1="0" x2="17.78" y2="0" width="0.1524" layer="94"/>
<text x="14.478" y="0" size="1.3386" layer="94" align="center-right">VIN</text>
<text x="16.51" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="15.24" y1="-2.54" x2="17.78" y2="-2.54" width="0.1524" layer="94"/>
<text x="14.478" y="-2.54" size="1.3386" layer="94" align="center-right">GND</text>
<text x="16.51" y="-1.7272" size="0.9068" layer="94" align="center">3</text>
<wire x1="15.24" y1="-5.08" x2="17.78" y2="-5.08" width="0.1524" layer="94"/>
<text x="14.478" y="-5.08" size="1.3386" layer="94" align="center-right">SCL</text>
<text x="16.51" y="-4.2672" size="0.9068" layer="94" align="center">4</text>
<wire x1="15.24" y1="-7.62" x2="17.78" y2="-7.62" width="0.1524" layer="94"/>
<text x="14.478" y="-7.62" size="1.3386" layer="94" align="center-right">SDA</text>
<text x="16.51" y="-6.8072" size="0.9068" layer="94" align="center">5</text>
<pin name="3Vo@2" x="-17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="EOC@6" x="-17.78" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="RST@7" x="-17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="VIN@1" x="17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="GND@3" x="17.78" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="SCL@4" x="17.78" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="SDA@5" x="17.78" y="-7.62" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="C-2">
<wire x1="-2.54" y1="0" x2="-0.4572" y2="0" width="0.1524" layer="94"/>
<wire x1="0.4572" y1="0" x2="2.54" y2="0" width="0.1524" layer="94"/>
<wire x1="-0.4572" y1="-1.905" x2="-0.4572" y2="1.905" width="0.1524" layer="94"/>
<wire x1="0.4572" y1="-1.905" x2="0.4572" y2="1.905" width="0.1524" layer="94"/>
<pin name="1" x="-2.54" y="0" visible="off" length="point" direction="pas"/>
<pin name="2" x="2.54" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="10K-25-TURNS">
<wire x1="-1.016" y1="-2.794" x2="1.016" y2="-2.794" width="0.254" layer="94"/>
<wire x1="1.016" y1="-2.794" x2="1.016" y2="2.794" width="0.254" layer="94"/>
<wire x1="1.016" y1="2.794" x2="-1.016" y2="2.794" width="0.254" layer="94"/>
<wire x1="-1.016" y1="2.794" x2="-1.016" y2="-2.794" width="0.254" layer="94"/>
<wire x1="0" y1="5.08" x2="0" y2="2.794" width="0.1524" layer="94"/>
<wire x1="0" y1="-5.08" x2="0" y2="-2.794" width="0.1524" layer="94"/>
<wire x1="1.016" y1="0" x2="5.08" y2="0" width="0.1524" layer="94"/>
<polygon width="0.1524" layer="94"><vertex x="1.016" y="0"/><vertex x="2.413" y="0.635"/><vertex x="2.413" y="-0.635"/></polygon>
<pin name="1" x="0" y="5.08" visible="off" length="point" direction="pas"/>
<pin name="3" x="0" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="2" x="5.08" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="LM393-A">
<wire x1="-5.08" y1="5.08" x2="-5.08" y2="-5.08" width="0.1524" layer="94"/>
<wire x1="-5.08" y1="-5.08" x2="5.08" y2="0" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="-5.08" y2="5.08" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="2.54" x2="-5.08" y2="2.54" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="-2.54" x2="-5.08" y2="-2.54" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="7.62" y2="0" width="0.1524" layer="94"/>
<text x="-3.81" y="-2.54" size="1.7272" layer="94" align="center">+</text>
<text x="-3.81" y="2.54" size="1.7272" layer="94" align="center">-</text>
<pin name="+@3" x="-7.62" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="-@2" x="-7.62" y="2.54" visible="off" length="point" direction="pas"/>
<pin name="1" x="7.62" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="LM393-B">
<wire x1="-5.08" y1="5.08" x2="-5.08" y2="-5.08" width="0.1524" layer="94"/>
<wire x1="-5.08" y1="-5.08" x2="5.08" y2="0" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="-5.08" y2="5.08" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="2.54" x2="-5.08" y2="2.54" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="-2.54" x2="-5.08" y2="-2.54" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="7.62" y2="0" width="0.1524" layer="94"/>
<text x="-3.81" y="-2.54" size="1.7272" layer="94" align="center">+</text>
<text x="-3.81" y="2.54" size="1.7272" layer="94" align="center">-</text>
<pin name="+@5" x="-7.62" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="-@6" x="-7.62" y="2.54" visible="off" length="point" direction="pas"/>
<pin name="7" x="7.62" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="LM393-P">
<wire x1="0" y1="5.08" x2="0" y2="3.048" width="0.1524" layer="94"/>
<wire x1="0" y1="-5.08" x2="0" y2="-3.048" width="0.1524" layer="94"/>
<wire x1="-3.048" y1="-3.048" x2="3.048" y2="-3.048" width="0.254" layer="94"/>
<wire x1="3.048" y1="-3.048" x2="3.048" y2="3.048" width="0.254" layer="94"/>
<wire x1="3.048" y1="3.048" x2="-3.048" y2="3.048" width="0.254" layer="94"/>
<wire x1="-3.048" y1="3.048" x2="-3.048" y2="-3.048" width="0.254" layer="94"/>
<text x="0" y="1.778" size="1.1875" layer="94" align="center">V+</text>
<text x="0" y="-1.778" size="1.1875" layer="94" align="center">V-</text>
<pin name="8" x="0" y="5.08" visible="off" length="point" direction="pas"/>
<pin name="4" x="0" y="-5.08" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="STOP-A">
<wire x1="-5.08" y1="0" x2="-2.286" y2="0" width="0.1524" layer="94"/>
<wire x1="2.286" y1="0" x2="5.08" y2="0" width="0.1524" layer="94"/>
<circle x="-2.032" y="0" radius="0.3048" width="0.1524" layer="94"/>
<circle x="2.032" y="0" radius="0.3048" width="0.1524" layer="94"/>
<wire x1="-2.032" y1="0.3048" x2="2.413" y2="0.889" width="0.1524" layer="94"/>
<wire x1="2.032" y1="0" x2="2.032" y2="1.143" width="0.1524" layer="94"/>
<pin name="11" x="-5.08" y="0" visible="off" length="point" direction="pas"/>
<pin name="12" x="5.08" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="STOP-B">
<wire x1="-5.08" y1="0" x2="-2.286" y2="0" width="0.1524" layer="94"/>
<wire x1="2.286" y1="0" x2="5.08" y2="0" width="0.1524" layer="94"/>
<circle x="-2.032" y="0" radius="0.3048" width="0.1524" layer="94"/>
<circle x="2.032" y="0" radius="0.3048" width="0.1524" layer="94"/>
<wire x1="-2.032" y1="0.3048" x2="2.413" y2="0.889" width="0.1524" layer="94"/>
<wire x1="2.032" y1="0" x2="2.032" y2="1.143" width="0.1524" layer="94"/>
<pin name="21" x="-5.08" y="0" visible="off" length="point" direction="pas"/>
<pin name="22" x="5.08" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="TLC555">
<wire x1="-12.7" y1="-38.1" x2="12.7" y2="-38.1" width="0.254" layer="94"/>
<wire x1="12.7" y1="-38.1" x2="12.7" y2="2.54" width="0.254" layer="94"/>
<wire x1="12.7" y1="2.54" x2="-12.7" y2="2.54" width="0.254" layer="94"/>
<wire x1="-12.7" y1="2.54" x2="-12.7" y2="-38.1" width="0.254" layer="94"/>
<wire x1="-12.7" y1="0" x2="-15.24" y2="0" width="0.1524" layer="94"/>
<text x="-11.938" y="0" size="1.3386" layer="94" align="center-left">RESET</text>
<text x="-13.97" y="0.8128" size="0.9068" layer="94" align="center">4</text>
<wire x1="-12.7" y1="-15.24" x2="-15.24" y2="-15.24" width="0.1524" layer="94"/>
<text x="-11.938" y="-15.24" size="1.3386" layer="94" align="center-left">TRIG</text>
<text x="-13.97" y="-14.4272" size="0.9068" layer="94" align="center">2</text>
<wire x1="-12.7" y1="-30.48" x2="-15.24" y2="-30.48" width="0.1524" layer="94"/>
<text x="-11.938" y="-30.48" size="1.3386" layer="94" align="center-left">DISCH</text>
<text x="-13.97" y="-29.6672" size="0.9068" layer="94" align="center">7</text>
<wire x1="-12.7" y1="-35.56" x2="-15.24" y2="-35.56" width="0.1524" layer="94"/>
<text x="-11.938" y="-35.56" size="1.3386" layer="94" align="center-left">THRES</text>
<text x="-13.97" y="-34.7472" size="0.9068" layer="94" align="center">6</text>
<wire x1="12.7" y1="0" x2="15.24" y2="0" width="0.1524" layer="94"/>
<text x="11.938" y="0" size="1.3386" layer="94" align="center-right">VDD</text>
<text x="13.97" y="0.8128" size="0.9068" layer="94" align="center">8</text>
<wire x1="12.7" y1="-10.16" x2="15.24" y2="-10.16" width="0.1524" layer="94"/>
<text x="11.938" y="-10.16" size="1.3386" layer="94" align="center-right">OUT</text>
<text x="13.97" y="-9.3472" size="0.9068" layer="94" align="center">3</text>
<wire x1="12.7" y1="-25.4" x2="15.24" y2="-25.4" width="0.1524" layer="94"/>
<text x="11.938" y="-25.4" size="1.3386" layer="94" align="center-right">CONT</text>
<text x="13.97" y="-24.5872" size="0.9068" layer="94" align="center">5</text>
<wire x1="12.7" y1="-35.56" x2="15.24" y2="-35.56" width="0.1524" layer="94"/>
<text x="11.938" y="-35.56" size="1.3386" layer="94" align="center-right">GND</text>
<text x="13.97" y="-34.7472" size="0.9068" layer="94" align="center">1</text>
<pin name="RESET@4" x="-15.24" y="0" visible="off" length="point" direction="pas"/>
<pin name="TRIG@2" x="-15.24" y="-15.24" visible="off" length="point" direction="pas"/>
<pin name="DISCH@7" x="-15.24" y="-30.48" visible="off" length="point" direction="pas"/>
<pin name="THRES@6" x="-15.24" y="-35.56" visible="off" length="point" direction="pas"/>
<pin name="VDD@8" x="15.24" y="0" visible="off" length="point" direction="pas"/>
<pin name="OUT@3" x="15.24" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="CONT@5" x="15.24" y="-25.4" visible="off" length="point" direction="pas"/>
<pin name="GND@1" x="15.24" y="-35.56" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="MAP-AM-265">
<wire x1="0" y1="5.08" x2="0" y2="3.048" width="0.1524" layer="94"/>
<wire x1="0" y1="-5.08" x2="0" y2="-3.048" width="0.1524" layer="94"/>
<text x="0" y="0" size="1.9431" layer="94" align="center">M</text>
<circle x="0" y="0" radius="3.048" width="0.1524" layer="94"/>
<pin name="1" x="0" y="5.08" visible="off" length="point" direction="pas"/>
<pin name="2" x="0" y="-5.08" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="KSV05A">
<wire x1="0" y1="5.08" x2="0" y2="3.048" width="0.1524" layer="94"/>
<wire x1="0" y1="-5.08" x2="0" y2="-3.048" width="0.1524" layer="94"/>
<text x="0" y="0" size="1.9431" layer="94" align="center">V</text>
<wire x1="-3.048" y1="-3.048" x2="3.048" y2="-3.048" width="0.254" layer="94"/>
<wire x1="3.048" y1="-3.048" x2="3.048" y2="3.048" width="0.254" layer="94"/>
<wire x1="3.048" y1="3.048" x2="-3.048" y2="3.048" width="0.254" layer="94"/>
<wire x1="-3.048" y1="3.048" x2="-3.048" y2="-3.048" width="0.254" layer="94"/>
<pin name="1" x="0" y="5.08" visible="off" length="point" direction="pas"/>
<pin name="2" x="0" y="-5.08" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="IRLZ44N">
<circle x="0.889" y="0" radius="3.683" width="0.1524" layer="94"/>
<wire x1="-5.08" y1="0" x2="-1.397" y2="0" width="0.1524" layer="94"/>
<wire x1="-1.397" y1="-2.032" x2="-1.397" y2="2.032" width="0.1524" layer="94"/>
<wire x1="-0.635" y1="1.27" x2="-0.635" y2="2.54" width="0.1524" layer="94"/>
<wire x1="-0.635" y1="-0.635" x2="-0.635" y2="0.635" width="0.1524" layer="94"/>
<wire x1="-0.635" y1="-2.54" x2="-0.635" y2="-1.27" width="0.1524" layer="94"/>
<wire x1="-0.635" y1="1.905" x2="2.54" y2="1.905" width="0.1524" layer="94"/>
<wire x1="2.54" y1="1.905" x2="2.54" y2="5.08" width="0.1524" layer="94"/>
<wire x1="-0.635" y1="-1.905" x2="2.54" y2="-1.905" width="0.1524" layer="94"/>
<wire x1="2.54" y1="-5.08" x2="2.54" y2="0" width="0.1524" layer="94"/>
<wire x1="-0.635" y1="0" x2="2.54" y2="0" width="0.1524" layer="94"/>
<polygon width="0.1524" layer="94"><vertex x="-0.508" y="0"/><vertex x="0.635" y="0.635"/><vertex x="0.635" y="-0.635"/></polygon>
<pin name="G@1" x="-5.08" y="0" visible="off" length="point" direction="pas"/>
<pin name="D@2" x="2.54" y="5.08" visible="off" length="point" direction="pas"/>
<pin name="S@3" x="2.54" y="-5.08" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="LM358-A">
<wire x1="-5.08" y1="5.08" x2="-5.08" y2="-5.08" width="0.1524" layer="94"/>
<wire x1="-5.08" y1="-5.08" x2="5.08" y2="0" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="-5.08" y2="5.08" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="2.54" x2="-5.08" y2="2.54" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="-2.54" x2="-5.08" y2="-2.54" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="7.62" y2="0" width="0.1524" layer="94"/>
<text x="-3.81" y="2.54" size="1.7272" layer="94" align="center">+</text>
<text x="-3.81" y="-2.54" size="1.7272" layer="94" align="center">-</text>
<pin name="+@3" x="-7.62" y="2.54" visible="off" length="point" direction="pas"/>
<pin name="-@2" x="-7.62" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="1" x="7.62" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="LM358-B">
<wire x1="-5.08" y1="5.08" x2="-5.08" y2="-5.08" width="0.1524" layer="94"/>
<wire x1="-5.08" y1="-5.08" x2="5.08" y2="0" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="-5.08" y2="5.08" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="2.54" x2="-5.08" y2="2.54" width="0.1524" layer="94"/>
<wire x1="-7.62" y1="-2.54" x2="-5.08" y2="-2.54" width="0.1524" layer="94"/>
<wire x1="5.08" y1="0" x2="7.62" y2="0" width="0.1524" layer="94"/>
<text x="-3.81" y="2.54" size="1.7272" layer="94" align="center">+</text>
<text x="-3.81" y="-2.54" size="1.7272" layer="94" align="center">-</text>
<pin name="+@5" x="-7.62" y="2.54" visible="off" length="point" direction="pas"/>
<pin name="-@6" x="-7.62" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="7" x="7.62" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-10">
<wire x1="-20.32" y1="-48.26" x2="20.32" y2="-48.26" width="0.254" layer="94"/>
<wire x1="20.32" y1="-48.26" x2="20.32" y2="2.54" width="0.254" layer="94"/>
<wire x1="20.32" y1="2.54" x2="-20.32" y2="2.54" width="0.254" layer="94"/>
<wire x1="-20.32" y1="2.54" x2="-20.32" y2="-48.26" width="0.254" layer="94"/>
<wire x1="20.32" y1="0" x2="22.86" y2="0" width="0.1524" layer="94"/>
<text x="19.558" y="0" size="1.3386" layer="94" align="center-right">+5V</text>
<text x="21.59" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="20.32" y1="-5.08" x2="22.86" y2="-5.08" width="0.1524" layer="94"/>
<text x="19.558" y="-5.08" size="1.3386" layer="94" align="center-right">GND</text>
<text x="21.59" y="-4.2672" size="0.9068" layer="94" align="center">2</text>
<wire x1="20.32" y1="-10.16" x2="22.86" y2="-10.16" width="0.1524" layer="94"/>
<text x="19.558" y="-10.16" size="1.3386" layer="94" align="center-right">LED 760 cathode</text>
<text x="21.59" y="-9.3472" size="0.9068" layer="94" align="center">3</text>
<wire x1="20.32" y1="-15.24" x2="22.86" y2="-15.24" width="0.1524" layer="94"/>
<text x="19.558" y="-15.24" size="1.3386" layer="94" align="center-right">LED 850 cathode</text>
<text x="21.59" y="-14.4272" size="0.9068" layer="94" align="center">4</text>
<wire x1="20.32" y1="-20.32" x2="22.86" y2="-20.32" width="0.1524" layer="94"/>
<text x="19.558" y="-20.32" size="1.3386" layer="94" align="center-right">PD1 signal</text>
<text x="21.59" y="-19.5072" size="0.9068" layer="94" align="center">5</text>
<wire x1="20.32" y1="-25.4" x2="22.86" y2="-25.4" width="0.1524" layer="94"/>
<text x="19.558" y="-25.4" size="1.3386" layer="94" align="center-right">PD2 signal</text>
<text x="21.59" y="-24.5872" size="0.9068" layer="94" align="center">6</text>
<wire x1="20.32" y1="-30.48" x2="22.86" y2="-30.48" width="0.1524" layer="94"/>
<text x="19.558" y="-30.48" size="1.3386" layer="94" align="center-right">3.3 V</text>
<text x="21.59" y="-29.6672" size="0.9068" layer="94" align="center">7</text>
<wire x1="20.32" y1="-35.56" x2="22.86" y2="-35.56" width="0.1524" layer="94"/>
<text x="19.558" y="-35.56" size="1.3386" layer="94" align="center-right">SDA</text>
<text x="21.59" y="-34.7472" size="0.9068" layer="94" align="center">8</text>
<wire x1="20.32" y1="-40.64" x2="22.86" y2="-40.64" width="0.1524" layer="94"/>
<text x="19.558" y="-40.64" size="1.3386" layer="94" align="center-right">SCL</text>
<text x="21.59" y="-39.8272" size="0.9068" layer="94" align="center">9</text>
<wire x1="20.32" y1="-45.72" x2="22.86" y2="-45.72" width="0.1524" layer="94"/>
<text x="19.558" y="-45.72" size="1.3386" layer="94" align="center-right">shield</text>
<text x="21.59" y="-44.9072" size="0.9068" layer="94" align="center">10</text>
<pin name="+5V@1" x="22.86" y="0" visible="off" length="point" direction="pas"/>
<pin name="GND@2" x="22.86" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="LED_760_cathode@3" x="22.86" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="LED_850_cathode@4" x="22.86" y="-15.24" visible="off" length="point" direction="pas"/>
<pin name="PD1_signal@5" x="22.86" y="-20.32" visible="off" length="point" direction="pas"/>
<pin name="PD2_signal@6" x="22.86" y="-25.4" visible="off" length="point" direction="pas"/>
<pin name="3.3_V@7" x="22.86" y="-30.48" visible="off" length="point" direction="pas"/>
<pin name="SDA@8" x="22.86" y="-35.56" visible="off" length="point" direction="pas"/>
<pin name="SCL@9" x="22.86" y="-40.64" visible="off" length="point" direction="pas"/>
<pin name="shield@10" x="22.86" y="-45.72" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="ADS1256-MODULE">
<wire x1="-17.78" y1="-53.34" x2="17.78" y2="-53.34" width="0.254" layer="94"/>
<wire x1="17.78" y1="-53.34" x2="17.78" y2="2.54" width="0.254" layer="94"/>
<wire x1="17.78" y1="2.54" x2="-17.78" y2="2.54" width="0.254" layer="94"/>
<wire x1="-17.78" y1="2.54" x2="-17.78" y2="-53.34" width="0.254" layer="94"/>
<wire x1="-17.78" y1="0" x2="-20.32" y2="0" width="0.1524" layer="94"/>
<text x="-17.018" y="0" size="1.3386" layer="94" align="center-left">5V</text>
<text x="-19.05" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="-17.78" y1="-5.08" x2="-20.32" y2="-5.08" width="0.1524" layer="94"/>
<text x="-17.018" y="-5.08" size="1.3386" layer="94" align="center-left">GND</text>
<text x="-19.05" y="-4.2672" size="0.9068" layer="94" align="center">2</text>
<wire x1="-17.78" y1="-10.16" x2="-20.32" y2="-10.16" width="0.1524" layer="94"/>
<text x="-17.018" y="-10.16" size="1.3386" layer="94" align="center-left">SCLK</text>
<text x="-19.05" y="-9.3472" size="0.9068" layer="94" align="center">3</text>
<wire x1="-17.78" y1="-15.24" x2="-20.32" y2="-15.24" width="0.1524" layer="94"/>
<text x="-17.018" y="-15.24" size="1.3386" layer="94" align="center-left">DIN</text>
<text x="-19.05" y="-14.4272" size="0.9068" layer="94" align="center">4</text>
<wire x1="-17.78" y1="-20.32" x2="-20.32" y2="-20.32" width="0.1524" layer="94"/>
<text x="-17.018" y="-20.32" size="1.3386" layer="94" align="center-left">DOUT</text>
<text x="-19.05" y="-19.5072" size="0.9068" layer="94" align="center">5</text>
<wire x1="-17.78" y1="-25.4" x2="-20.32" y2="-25.4" width="0.1524" layer="94"/>
<text x="-17.018" y="-25.4" size="1.3386" layer="94" align="center-left">DRDY</text>
<text x="-19.05" y="-24.5872" size="0.9068" layer="94" align="center">6</text>
<wire x1="-17.78" y1="-30.48" x2="-20.32" y2="-30.48" width="0.1524" layer="94"/>
<text x="-17.018" y="-30.48" size="1.3386" layer="94" align="center-left">CS</text>
<text x="-19.05" y="-29.6672" size="0.9068" layer="94" align="center">7</text>
<wire x1="-17.78" y1="-35.56" x2="-20.32" y2="-35.56" width="0.1524" layer="94"/>
<text x="-17.018" y="-35.56" size="1.3386" layer="94" align="center-left">PDWN</text>
<text x="-19.05" y="-34.7472" size="0.9068" layer="94" align="center">8</text>
<wire x1="-17.78" y1="-40.64" x2="-20.32" y2="-40.64" width="0.1524" layer="94"/>
<text x="-17.018" y="-40.64" size="1.3386" layer="94" align="center-left">AIN0</text>
<text x="-19.05" y="-39.8272" size="0.9068" layer="94" align="center">9</text>
<wire x1="-17.78" y1="-45.72" x2="-20.32" y2="-45.72" width="0.1524" layer="94"/>
<text x="-17.018" y="-45.72" size="1.3386" layer="94" align="center-left">AIN1</text>
<text x="-19.05" y="-44.9072" size="0.9068" layer="94" align="center">10</text>
<wire x1="-17.78" y1="-50.8" x2="-20.32" y2="-50.8" width="0.1524" layer="94"/>
<text x="-17.018" y="-50.8" size="1.3386" layer="94" align="center-left">AINCOM</text>
<text x="-19.05" y="-49.9872" size="0.9068" layer="94" align="center">11</text>
<pin name="5V@1" x="-20.32" y="0" visible="off" length="point" direction="pas"/>
<pin name="GND@2" x="-20.32" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="SCLK@3" x="-20.32" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="DIN@4" x="-20.32" y="-15.24" visible="off" length="point" direction="pas"/>
<pin name="DOUT@5" x="-20.32" y="-20.32" visible="off" length="point" direction="pas"/>
<pin name="DRDY@6" x="-20.32" y="-25.4" visible="off" length="point" direction="pas"/>
<pin name="CS@7" x="-20.32" y="-30.48" visible="off" length="point" direction="pas"/>
<pin name="PDWN@8" x="-20.32" y="-35.56" visible="off" length="point" direction="pas"/>
<pin name="AIN0@9" x="-20.32" y="-40.64" visible="off" length="point" direction="pas"/>
<pin name="AIN1@10" x="-20.32" y="-45.72" visible="off" length="point" direction="pas"/>
<pin name="AINCOM@11" x="-20.32" y="-50.8" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-8-6">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="6" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-8-7">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="7" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="XH-8-8">
<wire x1="-0.8128" y1="-0.8128" x2="0.8128" y2="-0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="-0.8128" x2="0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="0.8128" y1="0.8128" x2="-0.8128" y2="0.8128" width="0.254" layer="94"/>
<wire x1="-0.8128" y1="0.8128" x2="-0.8128" y2="-0.8128" width="0.254" layer="94"/>
<pin name="8" x="0" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="OPT101P">
<wire x1="-15.24" y1="-22.86" x2="15.24" y2="-22.86" width="0.254" layer="94"/>
<wire x1="15.24" y1="-22.86" x2="15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="15.24" y1="2.54" x2="-15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="-15.24" y1="2.54" x2="-15.24" y2="-22.86" width="0.254" layer="94"/>
<wire x1="-15.24" y1="0" x2="-17.78" y2="0" width="0.1524" layer="94"/>
<text x="-14.478" y="0" size="1.3386" layer="94" align="center-left">VS</text>
<text x="-16.51" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="-15.24" y1="-10.16" x2="-17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="-14.478" y="-10.16" size="1.3386" layer="94" align="center-left">COM</text>
<text x="-16.51" y="-9.3472" size="0.9068" layer="94" align="center">8</text>
<wire x1="-15.24" y1="-20.32" x2="-17.78" y2="-20.32" width="0.1524" layer="94"/>
<text x="-14.478" y="-20.32" size="1.3386" layer="94" align="center-left">-V</text>
<text x="-16.51" y="-19.5072" size="0.9068" layer="94" align="center">3</text>
<wire x1="15.24" y1="0" x2="17.78" y2="0" width="0.1524" layer="94"/>
<text x="14.478" y="0" size="1.3386" layer="94" align="center-right">-IN</text>
<text x="16.51" y="0.8128" size="0.9068" layer="94" align="center">2</text>
<wire x1="15.24" y1="-10.16" x2="17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="14.478" y="-10.16" size="1.3386" layer="94" align="center-right">1M</text>
<text x="16.51" y="-9.3472" size="0.9068" layer="94" align="center">4</text>
<wire x1="15.24" y1="-20.32" x2="17.78" y2="-20.32" width="0.1524" layer="94"/>
<text x="14.478" y="-20.32" size="1.3386" layer="94" align="center-right">OUT</text>
<text x="16.51" y="-19.5072" size="0.9068" layer="94" align="center">5</text>
<pin name="VS@1" x="-17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="COM@8" x="-17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="-V@3" x="-17.78" y="-20.32" visible="off" length="point" direction="pas"/>
<pin name="-IN@2" x="17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="1M@4" x="17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="OUT@5" x="17.78" y="-20.32" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="LIS3DH-MODULE">
<wire x1="-15.24" y1="-17.78" x2="15.24" y2="-17.78" width="0.254" layer="94"/>
<wire x1="15.24" y1="-17.78" x2="15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="15.24" y1="2.54" x2="-15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="-15.24" y1="2.54" x2="-15.24" y2="-17.78" width="0.254" layer="94"/>
<wire x1="-15.24" y1="0" x2="-17.78" y2="0" width="0.1524" layer="94"/>
<text x="-14.478" y="0" size="1.3386" layer="94" align="center-left">VIN</text>
<text x="-16.51" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="-15.24" y1="-2.54" x2="-17.78" y2="-2.54" width="0.1524" layer="94"/>
<text x="-14.478" y="-2.54" size="1.3386" layer="94" align="center-left">GND</text>
<text x="-16.51" y="-1.7272" size="0.9068" layer="94" align="center">3</text>
<wire x1="-15.24" y1="-5.08" x2="-17.78" y2="-5.08" width="0.1524" layer="94"/>
<text x="-14.478" y="-5.08" size="1.3386" layer="94" align="center-left">SCL</text>
<text x="-16.51" y="-4.2672" size="0.9068" layer="94" align="center">4</text>
<wire x1="-15.24" y1="-7.62" x2="-17.78" y2="-7.62" width="0.1524" layer="94"/>
<text x="-14.478" y="-7.62" size="1.3386" layer="94" align="center-left">SDA</text>
<text x="-16.51" y="-6.8072" size="0.9068" layer="94" align="center">5</text>
<wire x1="-15.24" y1="-10.16" x2="-17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="-14.478" y="-10.16" size="1.3386" layer="94" align="center-left">SDO</text>
<text x="-16.51" y="-9.3472" size="0.9068" layer="94" align="center">11</text>
<wire x1="15.24" y1="0" x2="17.78" y2="0" width="0.1524" layer="94"/>
<text x="14.478" y="0" size="1.3386" layer="94" align="center-right">3Vo</text>
<text x="16.51" y="0.8128" size="0.9068" layer="94" align="center">2</text>
<wire x1="15.24" y1="-2.54" x2="17.78" y2="-2.54" width="0.1524" layer="94"/>
<text x="14.478" y="-2.54" size="1.3386" layer="94" align="center-right">INT</text>
<text x="16.51" y="-1.7272" size="0.9068" layer="94" align="center">6</text>
<wire x1="15.24" y1="-5.08" x2="17.78" y2="-5.08" width="0.1524" layer="94"/>
<text x="14.478" y="-5.08" size="1.3386" layer="94" align="center-right">CS</text>
<text x="16.51" y="-4.2672" size="0.9068" layer="94" align="center">12</text>
<wire x1="15.24" y1="-7.62" x2="17.78" y2="-7.62" width="0.1524" layer="94"/>
<text x="14.478" y="-7.62" size="1.3386" layer="94" align="center-right">I2</text>
<text x="16.51" y="-6.8072" size="0.9068" layer="94" align="center">7</text>
<wire x1="15.24" y1="-10.16" x2="17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="14.478" y="-10.16" size="1.3386" layer="94" align="center-right">A1</text>
<text x="16.51" y="-9.3472" size="0.9068" layer="94" align="center">10</text>
<wire x1="15.24" y1="-12.7" x2="17.78" y2="-12.7" width="0.1524" layer="94"/>
<text x="14.478" y="-12.7" size="1.3386" layer="94" align="center-right">A2</text>
<text x="16.51" y="-11.8872" size="0.9068" layer="94" align="center">9</text>
<wire x1="15.24" y1="-15.24" x2="17.78" y2="-15.24" width="0.1524" layer="94"/>
<text x="14.478" y="-15.24" size="1.3386" layer="94" align="center-right">A3</text>
<text x="16.51" y="-14.4272" size="0.9068" layer="94" align="center">8</text>
<pin name="VIN@1" x="-17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="GND@3" x="-17.78" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="SCL@4" x="-17.78" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="SDA@5" x="-17.78" y="-7.62" visible="off" length="point" direction="pas"/>
<pin name="SDO@11" x="-17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="3Vo@2" x="17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="INT@6" x="17.78" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="CS@12" x="17.78" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="I2@7" x="17.78" y="-7.62" visible="off" length="point" direction="pas"/>
<pin name="A1@10" x="17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="A2@9" x="17.78" y="-12.7" visible="off" length="point" direction="pas"/>
<pin name="A3@8" x="17.78" y="-15.24" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
<symbol name="TMP117-MODULE">
<wire x1="-15.24" y1="-12.7" x2="15.24" y2="-12.7" width="0.254" layer="94"/>
<wire x1="15.24" y1="-12.7" x2="15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="15.24" y1="2.54" x2="-15.24" y2="2.54" width="0.254" layer="94"/>
<wire x1="-15.24" y1="2.54" x2="-15.24" y2="-12.7" width="0.254" layer="94"/>
<wire x1="-15.24" y1="0" x2="-17.78" y2="0" width="0.1524" layer="94"/>
<text x="-14.478" y="0" size="1.3386" layer="94" align="center-left">VIN</text>
<text x="-16.51" y="0.8128" size="0.9068" layer="94" align="center">1</text>
<wire x1="-15.24" y1="-2.54" x2="-17.78" y2="-2.54" width="0.1524" layer="94"/>
<text x="-14.478" y="-2.54" size="1.3386" layer="94" align="center-left">GND</text>
<text x="-16.51" y="-1.7272" size="0.9068" layer="94" align="center">2</text>
<wire x1="-15.24" y1="-5.08" x2="-17.78" y2="-5.08" width="0.1524" layer="94"/>
<text x="-14.478" y="-5.08" size="1.3386" layer="94" align="center-left">SCL</text>
<text x="-16.51" y="-4.2672" size="0.9068" layer="94" align="center">3</text>
<wire x1="-15.24" y1="-7.62" x2="-17.78" y2="-7.62" width="0.1524" layer="94"/>
<text x="-14.478" y="-7.62" size="1.3386" layer="94" align="center-left">SDA</text>
<text x="-16.51" y="-6.8072" size="0.9068" layer="94" align="center">4</text>
<wire x1="-15.24" y1="-10.16" x2="-17.78" y2="-10.16" width="0.1524" layer="94"/>
<text x="-14.478" y="-10.16" size="1.3386" layer="94" align="center-left">ADDR</text>
<text x="-16.51" y="-9.3472" size="0.9068" layer="94" align="center">6</text>
<wire x1="15.24" y1="0" x2="17.78" y2="0" width="0.1524" layer="94"/>
<text x="14.478" y="0" size="1.3386" layer="94" align="center-right">INT</text>
<text x="16.51" y="0.8128" size="0.9068" layer="94" align="center">5</text>
<pin name="VIN@1" x="-17.78" y="0" visible="off" length="point" direction="pas"/>
<pin name="GND@2" x="-17.78" y="-2.54" visible="off" length="point" direction="pas"/>
<pin name="SCL@3" x="-17.78" y="-5.08" visible="off" length="point" direction="pas"/>
<pin name="SDA@4" x="-17.78" y="-7.62" visible="off" length="point" direction="pas"/>
<pin name="ADDR@6" x="-17.78" y="-10.16" visible="off" length="point" direction="pas"/>
<pin name="INT@5" x="17.78" y="0" visible="off" length="point" direction="pas"/>
<text x="0" y="0" size="1.27" layer="95">&gt;NAME</text>
<text x="0" y="-1.27" size="1.27" layer="96">&gt;VALUE</text>
</symbol>
</symbols>
<devicesets>
<deviceset name="DEV-USB-C-INLET-5-V" prefix="J" uservalue="yes">
<gates><gate name="G$1" symbol="USB-C-INLET-5-V" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-KCD11" prefix="SW" uservalue="yes">
<gates><gate name="G$1" symbol="KCD11" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-XH-2" prefix="J" uservalue="yes">
<gates><gate name="1" symbol="XH-2-1" x="0" y="0"/><gate name="2" symbol="XH-2-2" x="30.48" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-F" prefix="F" uservalue="yes">
<gates><gate name="G$1" symbol="F" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-C" prefix="C" uservalue="yes">
<gates><gate name="G$1" symbol="C" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-D" prefix="D" uservalue="yes">
<gates><gate name="G$1" symbol="D" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-ESP32-S3-DEVKITC-1-N8R8" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="ESP32-S3-DEVKITC-1-N8R8" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-IDC-2X7" prefix="J" uservalue="yes">
<gates><gate name="G$1" symbol="IDC-2X7" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-LED" prefix="LED" uservalue="yes">
<gates><gate name="G$1" symbol="LED" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-XH-5" prefix="J" uservalue="yes">
<gates><gate name="1" symbol="XH-2-1" x="0" y="0"/><gate name="2" symbol="XH-2-2" x="30.48" y="0"/><gate name="3" symbol="XH-5-3" x="60.96" y="0"/><gate name="4" symbol="XH-5-4" x="91.44" y="0"/><gate name="5" symbol="XH-5-5" x="121.92" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-R" prefix="R" uservalue="yes">
<gates><gate name="G$1" symbol="R" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-5-V-ACTIVE" prefix="BZ" uservalue="yes">
<gates><gate name="G$1" symbol="5-V-ACTIVE" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-2N3904" prefix="Q" uservalue="yes">
<gates><gate name="G$1" symbol="2N3904" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-AD8232-MODULE" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="AD8232-MODULE" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-XH-3" prefix="J" uservalue="yes">
<gates><gate name="1" symbol="XH-2-1" x="0" y="0"/><gate name="2" symbol="XH-2-2" x="30.48" y="0"/><gate name="3" symbol="XH-5-3" x="60.96" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-XGZP6847A040KPG" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="XGZP6847A040KPG" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-MPRLS-MODULE" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="MPRLS-MODULE" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-C-2" prefix="C" uservalue="yes">
<gates><gate name="G$1" symbol="C-2" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-10K-25-TURNS" prefix="RV" uservalue="yes">
<gates><gate name="G$1" symbol="10K-25-TURNS" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-LM393" prefix="U" uservalue="yes">
<gates><gate name="A" symbol="LM393-A" x="0" y="0"/><gate name="B" symbol="LM393-B" x="30.48" y="0"/><gate name="P" symbol="LM393-P" x="60.96" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-STOP" prefix="S" uservalue="yes">
<gates><gate name="A" symbol="STOP-A" x="0" y="0"/><gate name="B" symbol="STOP-B" x="30.48" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-XH-4" prefix="J" uservalue="yes">
<gates><gate name="1" symbol="XH-2-1" x="0" y="0"/><gate name="2" symbol="XH-2-2" x="30.48" y="0"/><gate name="3" symbol="XH-5-3" x="60.96" y="0"/><gate name="4" symbol="XH-5-4" x="91.44" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-TLC555" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="TLC555" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-MAP-AM-265" prefix="M" uservalue="yes">
<gates><gate name="G$1" symbol="MAP-AM-265" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-KSV05A" prefix="V" uservalue="yes">
<gates><gate name="G$1" symbol="KSV05A" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-IRLZ44N" prefix="Q" uservalue="yes">
<gates><gate name="G$1" symbol="IRLZ44N" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-LM358" prefix="U" uservalue="yes">
<gates><gate name="A" symbol="LM358-A" x="0" y="0"/><gate name="B" symbol="LM358-B" x="30.48" y="0"/><gate name="P" symbol="LM393-P" x="60.96" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-XH-10" prefix="J" uservalue="yes">
<gates><gate name="G$1" symbol="XH-10" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-ADS1256-MODULE" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="ADS1256-MODULE" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-XH-8" prefix="J" uservalue="yes">
<gates><gate name="1" symbol="XH-2-1" x="0" y="0"/><gate name="2" symbol="XH-2-2" x="30.48" y="0"/><gate name="3" symbol="XH-5-3" x="60.96" y="0"/><gate name="4" symbol="XH-5-4" x="91.44" y="0"/><gate name="5" symbol="XH-5-5" x="121.92" y="0"/><gate name="6" symbol="XH-8-6" x="152.4" y="0"/><gate name="7" symbol="XH-8-7" x="182.88" y="0"/><gate name="8" symbol="XH-8-8" x="213.36" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-OPT101P" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="OPT101P" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-LIS3DH-MODULE" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="LIS3DH-MODULE" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
<deviceset name="DEV-TMP117-MODULE" prefix="U" uservalue="yes">
<gates><gate name="G$1" symbol="TMP117-MODULE" x="0" y="0"/></gates>
<devices><device name=""><technologies><technology name=""/></technologies></device></devices>
</deviceset>
</devicesets>
</library>
</libraries>
<attributes>
</attributes>
<variantdefs>
</variantdefs>
<classes>
<class number="0" name="default" width="0" drill="0">
</class>
</classes>
<parts>
<part name="J10" library="seprx" deviceset="DEV-USB-C-INLET-5-V" device="" value="USB-C inlet 5 V"/>
<part name="SW1" library="seprx" deviceset="DEV-KCD11" device="" value="KCD11"/>
<part name="J8" library="seprx" deviceset="DEV-XH-2" device="" value="XH-2"/>
<part name="F1" library="seprx" deviceset="DEV-F" device="" value="PPTC 1.6 A"/>
<part name="C3" library="seprx" deviceset="DEV-C" device="" value="470 uF 16 V"/>
<part name="D5" library="seprx" deviceset="DEV-D" device="" value="1N5822"/>
<part name="C7" library="seprx" deviceset="DEV-C" device="" value="100 uF 16 V"/>
<part name="U1" library="seprx" deviceset="DEV-ESP32-S3-DEVKITC-1-N8R8" device="" value="ESP32-S3-DevKitC-1-N8R8"/>
<part name="J1" library="seprx" deviceset="DEV-IDC-2X7" device="" value="IDC 2x7"/>
<part name="J2" library="seprx" deviceset="DEV-IDC-2X7" device="" value="IDC 2x7"/>
<part name="LED1" library="seprx" deviceset="DEV-LED" device="" value="green, power"/>
<part name="LED2" library="seprx" deviceset="DEV-LED" device="" value="amber, window open"/>
<part name="LED3" library="seprx" deviceset="DEV-LED" device="" value="red, valve closed"/>
<part name="J7" library="seprx" deviceset="DEV-XH-5" device="" value="XH-5"/>
<part name="R24" library="seprx" deviceset="DEV-R" device="" value="1k"/>
<part name="R22" library="seprx" deviceset="DEV-R" device="" value="330"/>
<part name="R23" library="seprx" deviceset="DEV-R" device="" value="330"/>
<part name="BZ1" library="seprx" deviceset="DEV-5-V-ACTIVE" device="" value="5 V active"/>
<part name="Q8" library="seprx" deviceset="DEV-2N3904" device="" value="2N3904"/>
<part name="R21" library="seprx" deviceset="DEV-R" device="" value="1k"/>
<part name="U9" library="seprx" deviceset="DEV-AD8232-MODULE" device="" value="AD8232 module"/>
<part name="J6" library="seprx" deviceset="DEV-XH-3" device="" value="XH-3"/>
<part name="U3" library="seprx" deviceset="DEV-XGZP6847A040KPG" device="" value="XGZP6847A040KPG"/>
<part name="U2" library="seprx" deviceset="DEV-MPRLS-MODULE" device="" value="MPRLS module, 0x18"/>
<part name="R1" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R2" library="seprx" deviceset="DEV-R" device="" value="20k"/>
<part name="R3" library="seprx" deviceset="DEV-R" device="" value="100k"/>
<part name="R4" library="seprx" deviceset="DEV-R" device="" value="200k"/>
<part name="C8" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="RV1" library="seprx" deviceset="DEV-10K-25-TURNS" device="" value="10k 25 turns"/>
<part name="R5" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R6" library="seprx" deviceset="DEV-R" device="" value="1M"/>
<part name="U4" library="seprx" deviceset="DEV-LM393" device="" value="LM393"/>
<part name="R27" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R7" library="seprx" deviceset="DEV-R" device="" value="2.2k"/>
<part name="S1" library="seprx" deviceset="DEV-STOP" device="" value="STOP, 2 x NC"/>
<part name="J12" library="seprx" deviceset="DEV-XH-4" device="" value="XH-4"/>
<part name="R8" library="seprx" deviceset="DEV-R" device="" value="22k"/>
<part name="U5" library="seprx" deviceset="DEV-TLC555" device="" value="TLC555"/>
<part name="R12" library="seprx" deviceset="DEV-R" device="" value="1M"/>
<part name="C1" library="seprx" deviceset="DEV-C" device="" value="100 uF low leak"/>
<part name="C2" library="seprx" deviceset="DEV-C" device="" value="10 uF low leak"/>
<part name="C9" library="seprx" deviceset="DEV-C-2" device="" value="10 nF"/>
<part name="R10" library="seprx" deviceset="DEV-R" device="" value="4.7k"/>
<part name="R11" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="Q5" library="seprx" deviceset="DEV-2N3904" device="" value="2N3904"/>
<part name="R9" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="C15" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="R37" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="D6" library="seprx" deviceset="DEV-D" device="" value="1N5819"/>
<part name="R25" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R26" library="seprx" deviceset="DEV-R" device="" value="20k"/>
<part name="C4" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="C5" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="C14" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="M1" library="seprx" deviceset="DEV-MAP-AM-265" device="" value="MAP-AM-265"/>
<part name="J9" library="seprx" deviceset="DEV-XH-2" device="" value="XH-2"/>
<part name="D3" library="seprx" deviceset="DEV-D" device="" value="1N5819"/>
<part name="R32" library="seprx" deviceset="DEV-R" device="" value="27 0.5 W"/>
<part name="V1" library="seprx" deviceset="DEV-KSV05A" device="" value="KSV05A, open at rest"/>
<part name="J11" library="seprx" deviceset="DEV-XH-2" device="" value="XH-2"/>
<part name="D4" library="seprx" deviceset="DEV-D" device="" value="1N5819"/>
<part name="Q1" library="seprx" deviceset="DEV-IRLZ44N" device="" value="IRLZ44N"/>
<part name="Q2" library="seprx" deviceset="DEV-IRLZ44N" device="" value="IRLZ44N"/>
<part name="R33" library="seprx" deviceset="DEV-R" device="" value="100"/>
<part name="R28" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R29" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="Q3" library="seprx" deviceset="DEV-IRLZ44N" device="" value="IRLZ44N"/>
<part name="Q4" library="seprx" deviceset="DEV-IRLZ44N" device="" value="IRLZ44N"/>
<part name="R34" library="seprx" deviceset="DEV-R" device="" value="100"/>
<part name="R30" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R31" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="U11" library="seprx" deviceset="DEV-LM358" device="" value="LM358"/>
<part name="C6" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="R13" library="seprx" deviceset="DEV-R" device="" value="56k"/>
<part name="R14" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R15" library="seprx" deviceset="DEV-R" device="" value="1k"/>
<part name="Q6" library="seprx" deviceset="DEV-2N3904" device="" value="2N3904"/>
<part name="R16" library="seprx" deviceset="DEV-R" device="" value="10 1%"/>
<part name="R17" library="seprx" deviceset="DEV-R" device="" value="56k"/>
<part name="R18" library="seprx" deviceset="DEV-R" device="" value="10k"/>
<part name="R19" library="seprx" deviceset="DEV-R" device="" value="1k"/>
<part name="Q7" library="seprx" deviceset="DEV-2N3904" device="" value="2N3904"/>
<part name="R20" library="seprx" deviceset="DEV-R" device="" value="10 1%"/>
<part name="J3" library="seprx" deviceset="DEV-XH-10" device="" value="XH-10, cable to the optode"/>
<part name="U6" library="seprx" deviceset="DEV-ADS1256-MODULE" device="" value="ADS1256 module"/>
<part name="J4" library="seprx" deviceset="DEV-XH-8" device="" value="XH-8"/>
<part name="J5" library="seprx" deviceset="DEV-XH-3" device="" value="XH-3"/>
<part name="D1" library="seprx" deviceset="DEV-LED" device="" value="760 nm"/>
<part name="D2" library="seprx" deviceset="DEV-LED" device="" value="850 nm"/>
<part name="U7A" library="seprx" deviceset="DEV-OPT101P" device="" value="OPT101P, 15 mm"/>
<part name="R35" library="seprx" deviceset="DEV-R" device="" value="1M"/>
<part name="C10" library="seprx" deviceset="DEV-C-2" device="" value="10 pF"/>
<part name="C12" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="U7B" library="seprx" deviceset="DEV-OPT101P" device="" value="OPT101P, 30 mm"/>
<part name="R36" library="seprx" deviceset="DEV-R" device="" value="10M"/>
<part name="C11" library="seprx" deviceset="DEV-C-2" device="" value="10 pF"/>
<part name="C13" library="seprx" deviceset="DEV-C-2" device="" value="100 nF"/>
<part name="U8" library="seprx" deviceset="DEV-LIS3DH-MODULE" device="" value="LIS3DH module, 0x19"/>
<part name="U10A" library="seprx" deviceset="DEV-TMP117-MODULE" device="" value="TMP117 module, 0x48, skin side"/>
<part name="U10B" library="seprx" deviceset="DEV-TMP117-MODULE" device="" value="TMP117 module, 0x49, outer side"/>
</parts>
<sheets>
<sheet>
<description>Power, controller, lamps, ECG</description>
<plain>
<wire x1="3.81" y1="3.81" x2="316.23" y2="3.81" width="0.254" layer="94"/>
<wire x1="316.23" y1="3.81" x2="316.23" y2="222.25" width="0.254" layer="94"/>
<wire x1="316.23" y1="222.25" x2="3.81" y2="222.25" width="0.254" layer="94"/>
<wire x1="3.81" y1="222.25" x2="3.81" y2="3.81" width="0.254" layer="94"/>
<text x="10.16" y="39.37" size="2.54" layer="94">SepRx bench rig, power, controller, lamps, ECG</text>
<text x="10.16" y="32.512" size="1.778" layer="94">1. Battery only: a 5 V power bank on J10. Never a mains charger while the cuff or electrodes are on a person.</text>
<text x="10.16" y="27.432" size="1.778" layer="94">2. D5 stops the USB port of U1 from feeding the pump rail. The board of J10 carries the 5.1k resistors that C to C cables need.</text>
<text x="10.16" y="22.352" size="1.778" layer="94">3. GPIO38 also drives the RGB LED on the DevKit (board v1.1). It may light up, this does no harm.</text>
</plain>
<instances>
<instance part="J10" gate="G$1" x="22.86" y="187.96" smashed="yes">
<attribute name="NAME" x="21.336" y="193.2432" size="1.4" layer="95"/>
<attribute name="VALUE" x="15.24" y="191.2112" size="1.4" layer="96"/>
</instance>
<instance part="SW1" gate="G$1" x="50.8" y="187.96" smashed="yes">
<attribute name="NAME" x="49.276" y="190.5762" size="1.4" layer="95"/>
<attribute name="VALUE" x="48.26" y="184.9882" size="1.4" layer="96"/>
</instance>
<instance part="J8" gate="1" x="63.5" y="187.96" smashed="yes">
<attribute name="NAME" x="61.468" y="189.1792" size="1.4" layer="95"/>
</instance>
<instance part="F1" gate="G$1" x="76.2" y="187.96" smashed="yes">
<attribute name="NAME" x="75.184" y="189.8142" size="1.4" layer="95"/>
<attribute name="VALUE" x="71.12" y="184.7342" size="1.4" layer="96"/>
</instance>
<instance part="C3" gate="G$1" x="93.98" y="177.8" smashed="yes" rot="R270">
<attribute name="NAME" x="97.282" y="178.2572" size="1.4" layer="95"/>
<attribute name="VALUE" x="97.282" y="175.9712" size="1.4" layer="96"/>
</instance>
<instance part="D5" gate="G$1" x="116.84" y="187.96" smashed="yes">
<attribute name="NAME" x="115.824" y="190.0682" size="1.4" layer="95"/>
<attribute name="VALUE" x="113.792" y="184.4802" size="1.4" layer="96"/>
</instance>
<instance part="C7" gate="G$1" x="129.54" y="177.8" smashed="yes" rot="R270">
<attribute name="NAME" x="132.842" y="178.2572" size="1.4" layer="95"/>
<attribute name="VALUE" x="132.842" y="175.9712" size="1.4" layer="96"/>
</instance>
<instance part="J8" gate="2" x="63.5" y="182.88" smashed="yes">
<attribute name="NAME" x="61.468" y="184.0992" size="1.4" layer="95"/>
</instance>
<instance part="U1" gate="G$1" x="81.28" y="147.32" smashed="yes">
<attribute name="NAME" x="80.264" y="152.6032" size="1.4" layer="95"/>
<attribute name="VALUE" x="69.596" y="150.5712" size="1.4" layer="96"/>
</instance>
<instance part="J1" gate="G$1" x="190.5" y="147.32" smashed="yes">
<attribute name="NAME" x="189.484" y="152.6032" size="1.4" layer="95"/>
<attribute name="VALUE" x="186.944" y="150.5712" size="1.4" layer="96"/>
</instance>
<instance part="U9" gate="G$1" x="276.86" y="185.42" smashed="yes">
<attribute name="NAME" x="275.844" y="190.7032" size="1.4" layer="95"/>
<attribute name="VALUE" x="270.256" y="188.6712" size="1.4" layer="96"/>
</instance>
<instance part="J6" gate="1" x="246.38" y="185.42" smashed="yes">
<attribute name="NAME" x="244.348" y="186.6392" size="1.4" layer="95"/>
</instance>
<instance part="J6" gate="2" x="246.38" y="180.34" smashed="yes">
<attribute name="NAME" x="244.348" y="181.5592" size="1.4" layer="95"/>
</instance>
<instance part="J6" gate="3" x="246.38" y="175.26" smashed="yes">
<attribute name="NAME" x="244.348" y="176.4792" size="1.4" layer="95"/>
</instance>
<instance part="R24" gate="G$1" x="182.88" y="96.52" smashed="yes">
<attribute name="NAME" x="181.356" y="98.3742" size="1.4" layer="95"/>
<attribute name="VALUE" x="181.864" y="93.2942" size="1.4" layer="96"/>
</instance>
<instance part="J7" gate="2" x="195.58" y="96.52" smashed="yes">
<attribute name="NAME" x="193.548" y="97.7392" size="1.4" layer="95"/>
</instance>
<instance part="LED1" gate="G$1" x="208.28" y="96.52" smashed="yes">
<attribute name="NAME" x="206.248" y="100.1522" size="1.4" layer="95"/>
<attribute name="VALUE" x="202.184" y="93.0402" size="1.4" layer="96"/>
</instance>
<instance part="R22" gate="G$1" x="182.88" y="83.82" smashed="yes">
<attribute name="NAME" x="181.356" y="85.6742" size="1.4" layer="95"/>
<attribute name="VALUE" x="181.356" y="80.5942" size="1.4" layer="96"/>
</instance>
<instance part="J7" gate="3" x="195.58" y="83.82" smashed="yes">
<attribute name="NAME" x="193.548" y="85.0392" size="1.4" layer="95"/>
</instance>
<instance part="LED2" gate="G$1" x="208.28" y="83.82" smashed="yes">
<attribute name="NAME" x="206.248" y="87.4522" size="1.4" layer="95"/>
<attribute name="VALUE" x="199.136" y="80.3402" size="1.4" layer="96"/>
</instance>
<instance part="R23" gate="G$1" x="182.88" y="71.12" smashed="yes">
<attribute name="NAME" x="181.356" y="72.9742" size="1.4" layer="95"/>
<attribute name="VALUE" x="181.356" y="67.8942" size="1.4" layer="96"/>
</instance>
<instance part="J7" gate="4" x="195.58" y="71.12" smashed="yes">
<attribute name="NAME" x="193.548" y="72.3392" size="1.4" layer="95"/>
</instance>
<instance part="LED3" gate="G$1" x="208.28" y="71.12" smashed="yes">
<attribute name="NAME" x="206.248" y="74.7522" size="1.4" layer="95"/>
<attribute name="VALUE" x="199.644" y="67.6402" size="1.4" layer="96"/>
</instance>
<instance part="J7" gate="1" x="220.98" y="60.96" smashed="yes">
<attribute name="NAME" x="219.202" y="61.6458" size="1.4" layer="95" rot="R180"/>
</instance>
<instance part="J7" gate="5" x="228.6" y="60.96" smashed="yes">
<attribute name="NAME" x="226.568" y="62.1792" size="1.4" layer="95"/>
</instance>
<instance part="BZ1" gate="G$1" x="274.32" y="96.52" smashed="yes">
<attribute name="NAME" x="270.256" y="98.3488" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="270.256" y="96.0628" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="Q8" gate="G$1" x="271.78" y="78.74" smashed="yes">
<attribute name="NAME" x="277.114" y="79.1972" size="1.4" layer="95"/>
<attribute name="VALUE" x="277.114" y="76.9112" size="1.4" layer="96"/>
</instance>
<instance part="R21" gate="G$1" x="256.54" y="78.74" smashed="yes">
<attribute name="NAME" x="255.016" y="80.5942" size="1.4" layer="95"/>
<attribute name="VALUE" x="255.524" y="75.5142" size="1.4" layer="96"/>
</instance>
</instances>
<busses>
</busses>
<nets>
<net name="+3V3" class="0">
<segment>
<pinref part="U9" gate="G$1" pin="3.3V@2"/>
<pinref part="J6" gate="1" pin="1"/>
<wire x1="259.08" y1="185.42" x2="246.38" y2="185.42" width="0.1524" layer="91"/>
<wire x1="246.38" y1="185.42" x2="238.76" y2="185.42" width="0.1524" layer="91"/>
<label x="238.76" y="185.42" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="3V3@L1"/>
<wire x1="55.88" y1="147.32" x2="53.34" y2="147.32" width="0.1524" layer="91"/>
<label x="53.34" y="147.32" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="3V3@L2"/>
<wire x1="55.88" y1="144.78" x2="53.34" y2="144.78" width="0.1524" layer="91"/>
<label x="53.34" y="144.78" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="5"/>
<wire x1="180.34" y1="142.24" x2="177.8" y2="142.24" width="0.1524" layer="91"/>
<label x="177.8" y="142.24" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="+5V" class="0">
<segment>
<pinref part="F1" gate="G$1" pin="2"/>
<pinref part="C3" gate="G$1" pin="1"/>
<pinref part="D5" gate="G$1" pin="A"/>
<wire x1="81.28" y1="187.96" x2="93.98" y2="187.96" width="0.1524" layer="91"/>
<wire x1="93.98" y1="187.96" x2="106.68" y2="187.96" width="0.1524" layer="91"/>
<wire x1="106.68" y1="187.96" x2="114.3" y2="187.96" width="0.1524" layer="91"/>
<wire x1="93.98" y1="187.96" x2="93.98" y2="180.34" width="0.1524" layer="91"/>
<wire x1="106.68" y1="187.96" x2="106.68" y2="193.04" width="0.1524" layer="91"/>
<junction x="93.98" y="187.96"/>
<junction x="106.68" y="187.96"/>
<label x="106.68" y="193.04" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="1"/>
<wire x1="180.34" y1="147.32" x2="177.8" y2="147.32" width="0.1524" layer="91"/>
<label x="177.8" y="147.32" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="2"/>
<wire x1="200.66" y1="147.32" x2="203.2" y2="147.32" width="0.1524" layer="91"/>
<label x="203.2" y="147.32" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="R24" gate="G$1" pin="1"/>
<wire x1="177.8" y1="96.52" x2="175.26" y2="96.52" width="0.1524" layer="91"/>
<label x="175.26" y="96.52" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="BZ1" gate="G$1" pin="1"/>
<wire x1="274.32" y1="101.6" x2="274.32" y2="104.14" width="0.1524" layer="91"/>
<label x="274.32" y="104.14" size="1.4" layer="95" rot="R90"/>
</segment>
</net>
<net name="5V_MCU" class="0">
<segment>
<pinref part="D5" gate="G$1" pin="K"/>
<pinref part="C7" gate="G$1" pin="1"/>
<wire x1="119.38" y1="187.96" x2="129.54" y2="187.96" width="0.1524" layer="91"/>
<wire x1="129.54" y1="187.96" x2="137.16" y2="187.96" width="0.1524" layer="91"/>
<wire x1="129.54" y1="187.96" x2="129.54" y2="180.34" width="0.1524" layer="91"/>
<junction x="129.54" y="187.96"/>
<label x="137.16" y="187.96" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="5V@L21"/>
<wire x1="55.88" y1="96.52" x2="53.34" y2="96.52" width="0.1524" layer="91"/>
<label x="53.34" y="96.52" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="5V_SW" class="0">
<segment>
<pinref part="SW1" gate="G$1" pin="2"/>
<pinref part="J8" gate="1" pin="1"/>
<pinref part="F1" gate="G$1" pin="1"/>
<wire x1="55.88" y1="187.96" x2="63.5" y2="187.96" width="0.1524" layer="91"/>
<wire x1="63.5" y1="187.96" x2="71.12" y2="187.96" width="0.1524" layer="91"/>
</segment>
</net>
<net name="ADC_CS" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO10@L16"/>
<wire x1="55.88" y1="109.22" x2="53.34" y2="109.22" width="0.1524" layer="91"/>
<label x="53.34" y="109.22" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="ADC_DRDY" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO14@L20"/>
<wire x1="55.88" y1="99.06" x2="53.34" y2="99.06" width="0.1524" layer="91"/>
<label x="53.34" y="99.06" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="BUZZER" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO2@R5"/>
<wire x1="106.68" y1="137.16" x2="109.22" y2="137.16" width="0.1524" layer="91"/>
<label x="109.22" y="137.16" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="R21" gate="G$1" pin="1"/>
<wire x1="251.46" y1="78.74" x2="248.92" y2="78.74" width="0.1524" layer="91"/>
<label x="248.92" y="78.74" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="BUZZ_B" class="0">
<segment>
<pinref part="Q8" gate="G$1" pin="B@2"/>
<pinref part="R21" gate="G$1" pin="2"/>
<wire x1="261.62" y1="78.74" x2="266.7" y2="78.74" width="0.1524" layer="91"/>
</segment>
</net>
<net name="BUZZ_C" class="0">
<segment>
<pinref part="BZ1" gate="G$1" pin="2"/>
<pinref part="Q8" gate="G$1" pin="C@3"/>
<wire x1="274.32" y1="91.44" x2="274.32" y2="83.82" width="0.1524" layer="91"/>
</segment>
</net>
<net name="ECG_ADC" class="0">
<segment>
<pinref part="U9" gate="G$1" pin="OUTPUT@3"/>
<pinref part="J6" gate="3" pin="3"/>
<wire x1="259.08" y1="175.26" x2="246.38" y2="175.26" width="0.1524" layer="91"/>
<wire x1="246.38" y1="175.26" x2="238.76" y2="175.26" width="0.1524" layer="91"/>
<label x="238.76" y="175.26" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="GPIO3@L13"/>
<wire x1="55.88" y1="116.84" x2="53.34" y2="116.84" width="0.1524" layer="91"/>
<label x="53.34" y="116.84" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="GND" class="0">
<segment>
<pinref part="J10" gate="G$1" pin="GND@8"/>
<pinref part="J8" gate="2" pin="2"/>
<wire x1="35.56" y1="182.88" x2="63.5" y2="182.88" width="0.1524" layer="91"/>
<wire x1="63.5" y1="182.88" x2="71.12" y2="182.88" width="0.1524" layer="91"/>
<label x="71.12" y="182.88" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="U9" gate="G$1" pin="GND@1"/>
<pinref part="J6" gate="2" pin="2"/>
<wire x1="259.08" y1="180.34" x2="246.38" y2="180.34" width="0.1524" layer="91"/>
<wire x1="246.38" y1="180.34" x2="238.76" y2="180.34" width="0.1524" layer="91"/>
<label x="238.76" y="180.34" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="LED1" gate="G$1" pin="K"/>
<pinref part="LED2" gate="G$1" pin="K"/>
<pinref part="LED3" gate="G$1" pin="K"/>
<pinref part="J7" gate="1" pin="1"/>
<pinref part="J7" gate="5" pin="5"/>
<wire x1="210.82" y1="96.52" x2="220.98" y2="96.52" width="0.1524" layer="91"/>
<wire x1="210.82" y1="83.82" x2="220.98" y2="83.82" width="0.1524" layer="91"/>
<wire x1="210.82" y1="71.12" x2="220.98" y2="71.12" width="0.1524" layer="91"/>
<wire x1="220.98" y1="96.52" x2="220.98" y2="83.82" width="0.1524" layer="91"/>
<wire x1="220.98" y1="83.82" x2="220.98" y2="71.12" width="0.1524" layer="91"/>
<wire x1="220.98" y1="71.12" x2="220.98" y2="60.96" width="0.1524" layer="91"/>
<wire x1="220.98" y1="60.96" x2="228.6" y2="60.96" width="0.1524" layer="91"/>
<wire x1="220.98" y1="60.96" x2="220.98" y2="55.88" width="0.1524" layer="91"/>
<junction x="220.98" y="83.82"/>
<junction x="220.98" y="71.12"/>
<junction x="220.98" y="60.96"/>
<label x="220.98" y="55.88" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C3" gate="G$1" pin="2"/>
<wire x1="93.98" y1="175.26" x2="93.98" y2="172.72" width="0.1524" layer="91"/>
<label x="93.98" y="172.72" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C7" gate="G$1" pin="2"/>
<wire x1="129.54" y1="175.26" x2="129.54" y2="172.72" width="0.1524" layer="91"/>
<label x="129.54" y="172.72" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="G@L22"/>
<wire x1="55.88" y1="93.98" x2="53.34" y2="93.98" width="0.1524" layer="91"/>
<label x="53.34" y="93.98" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="G@R1"/>
<wire x1="106.68" y1="147.32" x2="109.22" y2="147.32" width="0.1524" layer="91"/>
<label x="109.22" y="147.32" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="G@R21"/>
<wire x1="106.68" y1="96.52" x2="109.22" y2="96.52" width="0.1524" layer="91"/>
<label x="109.22" y="96.52" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="U1" gate="G$1" pin="G@R22"/>
<wire x1="106.68" y1="93.98" x2="109.22" y2="93.98" width="0.1524" layer="91"/>
<label x="109.22" y="93.98" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="3"/>
<wire x1="180.34" y1="144.78" x2="177.8" y2="144.78" width="0.1524" layer="91"/>
<label x="177.8" y="144.78" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="4"/>
<wire x1="200.66" y1="144.78" x2="203.2" y2="144.78" width="0.1524" layer="91"/>
<label x="203.2" y="144.78" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="Q8" gate="G$1" pin="E@1"/>
<wire x1="274.32" y1="73.66" x2="274.32" y2="71.12" width="0.1524" layer="91"/>
<label x="274.32" y="71.12" size="1.4" layer="95" rot="R270"/>
</segment>
</net>
<net name="I2C_SCL" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO9@L15"/>
<wire x1="55.88" y1="111.76" x2="53.34" y2="111.76" width="0.1524" layer="91"/>
<label x="53.34" y="111.76" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="8"/>
<wire x1="200.66" y1="139.7" x2="203.2" y2="139.7" width="0.1524" layer="91"/>
<label x="203.2" y="139.7" size="1.4" layer="95"/>
</segment>
</net>
<net name="I2C_SDA" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO8@L12"/>
<wire x1="55.88" y1="119.38" x2="53.34" y2="119.38" width="0.1524" layer="91"/>
<label x="53.34" y="119.38" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="7"/>
<wire x1="180.34" y1="139.7" x2="177.8" y2="139.7" width="0.1524" layer="91"/>
<label x="177.8" y="139.7" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="LED1_A" class="0">
<segment>
<pinref part="R24" gate="G$1" pin="2"/>
<pinref part="J7" gate="2" pin="2"/>
<pinref part="LED1" gate="G$1" pin="A"/>
<wire x1="187.96" y1="96.52" x2="195.58" y2="96.52" width="0.1524" layer="91"/>
<wire x1="195.58" y1="96.52" x2="205.74" y2="96.52" width="0.1524" layer="91"/>
</segment>
</net>
<net name="LED2_A" class="0">
<segment>
<pinref part="R22" gate="G$1" pin="2"/>
<pinref part="J7" gate="3" pin="3"/>
<pinref part="LED2" gate="G$1" pin="A"/>
<wire x1="187.96" y1="83.82" x2="195.58" y2="83.82" width="0.1524" layer="91"/>
<wire x1="195.58" y1="83.82" x2="205.74" y2="83.82" width="0.1524" layer="91"/>
</segment>
</net>
<net name="LED3_A" class="0">
<segment>
<pinref part="R23" gate="G$1" pin="2"/>
<pinref part="J7" gate="4" pin="4"/>
<pinref part="LED3" gate="G$1" pin="A"/>
<wire x1="187.96" y1="71.12" x2="195.58" y2="71.12" width="0.1524" layer="91"/>
<wire x1="195.58" y1="71.12" x2="205.74" y2="71.12" width="0.1524" layer="91"/>
</segment>
</net>
<net name="LED_760" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO4@L4"/>
<wire x1="55.88" y1="139.7" x2="53.34" y2="139.7" width="0.1524" layer="91"/>
<label x="53.34" y="139.7" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="LED_850" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO5@L5"/>
<wire x1="55.88" y1="137.16" x2="53.34" y2="137.16" width="0.1524" layer="91"/>
<label x="53.34" y="137.16" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="LED_ARMED" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO38@R10"/>
<wire x1="106.68" y1="124.46" x2="109.22" y2="124.46" width="0.1524" layer="91"/>
<label x="109.22" y="124.46" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="R22" gate="G$1" pin="1"/>
<wire x1="177.8" y1="83.82" x2="175.26" y2="83.82" width="0.1524" layer="91"/>
<label x="175.26" y="83.82" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="LED_OCCL" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO39@R9"/>
<wire x1="106.68" y1="127" x2="109.22" y2="127" width="0.1524" layer="91"/>
<label x="109.22" y="127" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="R23" gate="G$1" pin="1"/>
<wire x1="177.8" y1="71.12" x2="175.26" y2="71.12" width="0.1524" layer="91"/>
<label x="175.26" y="71.12" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="OVERP_SENSE" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO21@R18"/>
<wire x1="106.68" y1="104.14" x2="109.22" y2="104.14" width="0.1524" layer="91"/>
<label x="109.22" y="104.14" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="13"/>
<wire x1="180.34" y1="132.08" x2="177.8" y2="132.08" width="0.1524" layer="91"/>
<label x="177.8" y="132.08" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="PUMP_EN" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO6@L6"/>
<wire x1="55.88" y1="134.62" x2="53.34" y2="134.62" width="0.1524" layer="91"/>
<label x="53.34" y="134.62" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="9"/>
<wire x1="180.34" y1="137.16" x2="177.8" y2="137.16" width="0.1524" layer="91"/>
<label x="177.8" y="137.16" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="P_SAFETY_ADC" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO1@R4"/>
<wire x1="106.68" y1="139.7" x2="109.22" y2="139.7" width="0.1524" layer="91"/>
<label x="109.22" y="139.7" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="14"/>
<wire x1="200.66" y1="132.08" x2="203.2" y2="132.08" width="0.1524" layer="91"/>
<label x="203.2" y="132.08" size="1.4" layer="95"/>
</segment>
</net>
<net name="SAFE_ARM" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO16@L9"/>
<wire x1="55.88" y1="127" x2="53.34" y2="127" width="0.1524" layer="91"/>
<label x="53.34" y="127" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="11"/>
<wire x1="180.34" y1="134.62" x2="177.8" y2="134.62" width="0.1524" layer="91"/>
<label x="177.8" y="134.62" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SAFE_OK_SENSE" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO17@L10"/>
<wire x1="55.88" y1="124.46" x2="53.34" y2="124.46" width="0.1524" layer="91"/>
<label x="53.34" y="124.46" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="12"/>
<wire x1="200.66" y1="134.62" x2="203.2" y2="134.62" width="0.1524" layer="91"/>
<label x="203.2" y="134.62" size="1.4" layer="95"/>
</segment>
</net>
<net name="SPI_MISO" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO13@L19"/>
<wire x1="55.88" y1="101.6" x2="53.34" y2="101.6" width="0.1524" layer="91"/>
<label x="53.34" y="101.6" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SPI_MOSI" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO11@L17"/>
<wire x1="55.88" y1="106.68" x2="53.34" y2="106.68" width="0.1524" layer="91"/>
<label x="53.34" y="106.68" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SPI_SCLK" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO12@L18"/>
<wire x1="55.88" y1="104.14" x2="53.34" y2="104.14" width="0.1524" layer="91"/>
<label x="53.34" y="104.14" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="STOP_SENSE" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO18@L11"/>
<wire x1="55.88" y1="121.92" x2="53.34" y2="121.92" width="0.1524" layer="91"/>
<label x="53.34" y="121.92" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="6"/>
<wire x1="200.66" y1="142.24" x2="203.2" y2="142.24" width="0.1524" layer="91"/>
<label x="203.2" y="142.24" size="1.4" layer="95"/>
</segment>
</net>
<net name="VALVE_EN" class="0">
<segment>
<pinref part="U1" gate="G$1" pin="GPIO7@L7"/>
<wire x1="55.88" y1="132.08" x2="53.34" y2="132.08" width="0.1524" layer="91"/>
<label x="53.34" y="132.08" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J1" gate="G$1" pin="10"/>
<wire x1="200.66" y1="137.16" x2="203.2" y2="137.16" width="0.1524" layer="91"/>
<label x="203.2" y="137.16" size="1.4" layer="95"/>
</segment>
</net>
<net name="VBUS" class="0">
<segment>
<pinref part="J10" gate="G$1" pin="VBUS@7"/>
<pinref part="SW1" gate="G$1" pin="1"/>
<wire x1="35.56" y1="187.96" x2="45.72" y2="187.96" width="0.1524" layer="91"/>
</segment>
</net>
</nets>
</sheet>
<sheet>
<description>Pressure sensors and the hardware safety chain</description>
<plain>
<wire x1="3.81" y1="3.81" x2="316.23" y2="3.81" width="0.254" layer="94"/>
<wire x1="316.23" y1="3.81" x2="316.23" y2="222.25" width="0.254" layer="94"/>
<wire x1="316.23" y1="222.25" x2="3.81" y2="222.25" width="0.254" layer="94"/>
<wire x1="3.81" y1="222.25" x2="3.81" y2="3.81" width="0.254" layer="94"/>
<text x="10.16" y="39.37" size="2.54" layer="94">SepRx bench rig, pressure sensors and the hardware safety chain</text>
<text x="10.16" y="32.512" size="1.778" layer="94">1. SAFE_OK is high only while the 120 s window runs, STOP is released with its wire intact and U3 reads below the limit.</text>
<text x="10.16" y="27.432" size="1.778" layer="94">2. RV1: set P_THR to 0.516 of the +5V rail (2.58 V at 5.00 V). The comparator then trips at 252 mmHg and releases at 247 mmHg.</text>
<text x="10.16" y="22.352" size="1.778" layer="94">3. Window: 1.1 x R12 x (C1 + C2) = 121 s. Time it with a stopwatch before every session, leaky capacitors make it longer.</text>
<text x="10.16" y="17.272" size="1.778" layer="94">4. C15 passes only the edge of SAFE_ARM. A processor that hangs with GPIO16 high cannot hold the window open.</text>
</plain>
<instances>
<instance part="U3" gate="G$1" x="25.4" y="182.88" smashed="yes">
<attribute name="NAME" x="24.384" y="188.1632" size="1.4" layer="95"/>
<attribute name="VALUE" x="17.78" y="186.1312" size="1.4" layer="96"/>
</instance>
<instance part="R1" gate="G$1" x="66.04" y="177.8" smashed="yes">
<attribute name="NAME" x="65.024" y="179.6542" size="1.4" layer="95"/>
<attribute name="VALUE" x="64.516" y="174.5742" size="1.4" layer="96"/>
</instance>
<instance part="R2" gate="G$1" x="78.74" y="167.64" smashed="yes" rot="R270">
<attribute name="NAME" x="82.042" y="168.0972" size="1.4" layer="95"/>
<attribute name="VALUE" x="82.042" y="165.8112" size="1.4" layer="96"/>
</instance>
<instance part="R3" gate="G$1" x="66.04" y="147.32" smashed="yes">
<attribute name="NAME" x="65.024" y="149.1742" size="1.4" layer="95"/>
<attribute name="VALUE" x="64.008" y="144.0942" size="1.4" layer="96"/>
</instance>
<instance part="R4" gate="G$1" x="78.74" y="137.16" smashed="yes" rot="R270">
<attribute name="NAME" x="82.042" y="137.6172" size="1.4" layer="95"/>
<attribute name="VALUE" x="82.042" y="135.3312" size="1.4" layer="96"/>
</instance>
<instance part="C8" gate="G$1" x="91.44" y="137.16" smashed="yes" rot="R270">
<attribute name="NAME" x="94.742" y="137.6172" size="1.4" layer="95"/>
<attribute name="VALUE" x="94.742" y="135.3312" size="1.4" layer="96"/>
</instance>
<instance part="U4" gate="A" x="142.24" y="175.26" smashed="yes">
<attribute name="NAME" x="141.224" y="179.9082" size="1.4" layer="95"/>
<attribute name="VALUE" x="140.208" y="169.2402" size="1.4" layer="96"/>
</instance>
<instance part="U4" gate="B" x="142.24" y="132.08" smashed="yes">
<attribute name="NAME" x="141.224" y="136.7282" size="1.4" layer="95"/>
<attribute name="VALUE" x="140.208" y="126.0602" size="1.4" layer="96"/>
</instance>
<instance part="RV1" gate="G$1" x="96.52" y="111.76" smashed="yes">
<attribute name="NAME" x="94.488" y="113.5888" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="94.488" y="111.3028" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="R5" gate="G$1" x="111.76" y="111.76" smashed="yes">
<attribute name="NAME" x="110.744" y="113.6142" size="1.4" layer="95"/>
<attribute name="VALUE" x="110.236" y="108.5342" size="1.4" layer="96"/>
</instance>
<instance part="R6" gate="G$1" x="142.24" y="157.48" smashed="yes">
<attribute name="NAME" x="141.224" y="159.3342" size="1.4" layer="95"/>
<attribute name="VALUE" x="141.224" y="154.2542" size="1.4" layer="96"/>
</instance>
<instance part="R7" gate="G$1" x="167.64" y="193.04" smashed="yes">
<attribute name="NAME" x="166.624" y="194.8942" size="1.4" layer="95"/>
<attribute name="VALUE" x="165.608" y="189.8142" size="1.4" layer="96"/>
</instance>
<instance part="J12" gate="1" x="177.8" y="193.04" smashed="yes">
<attribute name="NAME" x="175.26" y="194.2592" size="1.4" layer="95"/>
</instance>
<instance part="S1" gate="A" x="190.5" y="193.04" smashed="yes">
<attribute name="NAME" x="188.976" y="195.6562" size="1.4" layer="95"/>
<attribute name="VALUE" x="184.404" y="190.0682" size="1.4" layer="96"/>
</instance>
<instance part="J12" gate="2" x="203.2" y="193.04" smashed="yes">
<attribute name="NAME" x="200.66" y="194.2592" size="1.4" layer="95"/>
</instance>
<instance part="R8" gate="G$1" x="218.44" y="165.1" smashed="yes" rot="R270">
<attribute name="NAME" x="221.742" y="165.5572" size="1.4" layer="95"/>
<attribute name="VALUE" x="221.742" y="163.2712" size="1.4" layer="96"/>
</instance>
<instance part="U5" gate="G$1" x="254" y="121.92" smashed="yes">
<attribute name="NAME" x="252.984" y="127.2032" size="1.4" layer="95"/>
<attribute name="VALUE" x="250.952" y="125.1712" size="1.4" layer="96"/>
</instance>
<instance part="R27" gate="G$1" x="160.02" y="142.24" smashed="yes" rot="R270">
<attribute name="NAME" x="163.322" y="142.6972" size="1.4" layer="95"/>
<attribute name="VALUE" x="163.322" y="140.4112" size="1.4" layer="96"/>
</instance>
<instance part="R10" gate="G$1" x="157.48" y="91.44" smashed="yes">
<attribute name="NAME" x="155.956" y="93.2942" size="1.4" layer="95"/>
<attribute name="VALUE" x="155.448" y="88.2142" size="1.4" layer="96"/>
</instance>
<instance part="R11" gate="G$1" x="167.64" y="81.28" smashed="yes" rot="R270">
<attribute name="NAME" x="164.338" y="83.1088" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="164.338" y="80.8228" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="Q5" gate="G$1" x="177.8" y="91.44" smashed="yes">
<attribute name="NAME" x="183.134" y="91.8972" size="1.4" layer="95"/>
<attribute name="VALUE" x="183.134" y="89.6112" size="1.4" layer="96"/>
</instance>
<instance part="R9" gate="G$1" x="180.34" y="116.84" smashed="yes" rot="R270">
<attribute name="NAME" x="183.642" y="117.2972" size="1.4" layer="95"/>
<attribute name="VALUE" x="183.642" y="115.0112" size="1.4" layer="96"/>
</instance>
<instance part="C15" gate="G$1" x="193.04" y="106.68" smashed="yes">
<attribute name="NAME" x="191.516" y="109.2962" size="1.4" layer="95"/>
<attribute name="VALUE" x="189.992" y="102.6922" size="1.4" layer="96"/>
</instance>
<instance part="R37" gate="G$1" x="205.74" y="116.84" smashed="yes" rot="R270">
<attribute name="NAME" x="209.042" y="117.2972" size="1.4" layer="95"/>
<attribute name="VALUE" x="209.042" y="115.0112" size="1.4" layer="96"/>
</instance>
<instance part="D6" gate="G$1" x="218.44" y="116.84" smashed="yes" rot="R90">
<attribute name="NAME" x="221.742" y="117.2972" size="1.4" layer="95"/>
<attribute name="VALUE" x="221.742" y="115.0112" size="1.4" layer="96"/>
</instance>
<instance part="R12" gate="G$1" x="215.9" y="91.44" smashed="yes">
<attribute name="NAME" x="214.376" y="93.2942" size="1.4" layer="95"/>
<attribute name="VALUE" x="214.884" y="88.2142" size="1.4" layer="96"/>
</instance>
<instance part="C1" gate="G$1" x="231.14" y="73.66" smashed="yes" rot="R270">
<attribute name="NAME" x="234.442" y="74.1172" size="1.4" layer="95"/>
<attribute name="VALUE" x="234.442" y="71.8312" size="1.4" layer="96"/>
</instance>
<instance part="C2" gate="G$1" x="213.36" y="73.66" smashed="yes" rot="R270">
<attribute name="NAME" x="216.662" y="74.1172" size="1.4" layer="95"/>
<attribute name="VALUE" x="216.662" y="71.8312" size="1.4" layer="96"/>
</instance>
<instance part="C9" gate="G$1" x="284.48" y="88.9" smashed="yes" rot="R270">
<attribute name="NAME" x="287.782" y="89.3572" size="1.4" layer="95"/>
<attribute name="VALUE" x="287.782" y="87.0712" size="1.4" layer="96"/>
</instance>
<instance part="R25" gate="G$1" x="287.02" y="111.76" smashed="yes">
<attribute name="NAME" x="285.496" y="113.6142" size="1.4" layer="95"/>
<attribute name="VALUE" x="285.496" y="108.5342" size="1.4" layer="96"/>
</instance>
<instance part="R26" gate="G$1" x="297.18" y="101.6" smashed="yes" rot="R270">
<attribute name="NAME" x="293.878" y="103.4288" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="293.878" y="101.1428" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="U2" gate="G$1" x="35.56" y="96.52" smashed="yes">
<attribute name="NAME" x="34.544" y="101.8032" size="1.4" layer="95"/>
<attribute name="VALUE" x="26.416" y="99.7712" size="1.4" layer="96"/>
</instance>
<instance part="C4" gate="G$1" x="35.56" y="63.5" smashed="yes" rot="R270">
<attribute name="NAME" x="38.862" y="63.9572" size="1.4" layer="95"/>
<attribute name="VALUE" x="38.862" y="61.6712" size="1.4" layer="96"/>
</instance>
<instance part="C5" gate="G$1" x="53.34" y="63.5" smashed="yes" rot="R270">
<attribute name="NAME" x="56.642" y="63.9572" size="1.4" layer="95"/>
<attribute name="VALUE" x="56.642" y="61.6712" size="1.4" layer="96"/>
</instance>
<instance part="C14" gate="G$1" x="71.12" y="63.5" smashed="yes" rot="R270">
<attribute name="NAME" x="74.422" y="63.9572" size="1.4" layer="95"/>
<attribute name="VALUE" x="74.422" y="61.6712" size="1.4" layer="96"/>
</instance>
<instance part="U4" gate="P" x="93.98" y="63.5" smashed="yes">
<attribute name="NAME" x="98.044" y="63.9572" size="1.4" layer="95"/>
<attribute name="VALUE" x="98.044" y="61.6712" size="1.4" layer="96"/>
</instance>
</instances>
<busses>
</busses>
<nets>
<net name="+3V3" class="0">
<segment>
<pinref part="R27" gate="G$1" pin="1"/>
<wire x1="160.02" y1="147.32" x2="160.02" y2="149.86" width="0.1524" layer="91"/>
<label x="160.02" y="149.86" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="U2" gate="G$1" pin="VIN@1"/>
<wire x1="53.34" y1="96.52" x2="55.88" y2="96.52" width="0.1524" layer="91"/>
<label x="55.88" y="96.52" size="1.4" layer="95"/>
</segment>
</net>
<net name="+5V" class="0">
<segment>
<pinref part="U3" gate="G$1" pin="VDD@4"/>
<wire x1="40.64" y1="182.88" x2="43.18" y2="182.88" width="0.1524" layer="91"/>
<label x="43.18" y="182.88" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="RV1" gate="G$1" pin="1"/>
<wire x1="96.52" y1="116.84" x2="96.52" y2="119.38" width="0.1524" layer="91"/>
<label x="96.52" y="119.38" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="R7" gate="G$1" pin="1"/>
<wire x1="162.56" y1="193.04" x2="160.02" y2="193.04" width="0.1524" layer="91"/>
<label x="160.02" y="193.04" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U5" gate="G$1" pin="VDD@8"/>
<wire x1="269.24" y1="121.92" x2="271.78" y2="121.92" width="0.1524" layer="91"/>
<label x="271.78" y="121.92" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="R9" gate="G$1" pin="1"/>
<wire x1="180.34" y1="121.92" x2="180.34" y2="124.46" width="0.1524" layer="91"/>
<label x="180.34" y="124.46" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="R37" gate="G$1" pin="1"/>
<wire x1="205.74" y1="121.92" x2="205.74" y2="124.46" width="0.1524" layer="91"/>
<label x="205.74" y="124.46" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="D6" gate="G$1" pin="K"/>
<wire x1="218.44" y1="119.38" x2="218.44" y2="121.92" width="0.1524" layer="91"/>
<label x="218.44" y="121.92" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="R12" gate="G$1" pin="1"/>
<wire x1="210.82" y1="91.44" x2="208.28" y2="91.44" width="0.1524" layer="91"/>
<label x="208.28" y="91.44" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="C4" gate="G$1" pin="1"/>
<wire x1="35.56" y1="66.04" x2="35.56" y2="68.58" width="0.1524" layer="91"/>
<label x="35.56" y="68.58" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="C5" gate="G$1" pin="1"/>
<wire x1="53.34" y1="66.04" x2="53.34" y2="68.58" width="0.1524" layer="91"/>
<label x="53.34" y="68.58" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="C14" gate="G$1" pin="1"/>
<wire x1="71.12" y1="66.04" x2="71.12" y2="68.58" width="0.1524" layer="91"/>
<label x="71.12" y="68.58" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="U4" gate="P" pin="8"/>
<wire x1="93.98" y1="68.58" x2="93.98" y2="71.12" width="0.1524" layer="91"/>
<label x="93.98" y="71.12" size="1.4" layer="95" rot="R90"/>
</segment>
</net>
<net name="ARM_B" class="0">
<segment>
<pinref part="R10" gate="G$1" pin="2"/>
<pinref part="R11" gate="G$1" pin="1"/>
<pinref part="Q5" gate="G$1" pin="B@2"/>
<wire x1="162.56" y1="91.44" x2="167.64" y2="91.44" width="0.1524" layer="91"/>
<wire x1="167.64" y1="91.44" x2="172.72" y2="91.44" width="0.1524" layer="91"/>
<wire x1="167.64" y1="91.44" x2="167.64" y2="86.36" width="0.1524" layer="91"/>
<junction x="167.64" y="91.44"/>
</segment>
</net>
<net name="ARM_C" class="0">
<segment>
<pinref part="Q5" gate="G$1" pin="C@3"/>
<pinref part="R9" gate="G$1" pin="2"/>
<pinref part="C15" gate="G$1" pin="1"/>
<wire x1="180.34" y1="96.52" x2="180.34" y2="106.68" width="0.1524" layer="91"/>
<wire x1="180.34" y1="106.68" x2="180.34" y2="111.76" width="0.1524" layer="91"/>
<wire x1="180.34" y1="106.68" x2="190.5" y2="106.68" width="0.1524" layer="91"/>
<junction x="180.34" y="106.68"/>
</segment>
</net>
<net name="GND" class="0">
<segment>
<pinref part="U3" gate="G$1" pin="VSS@3"/>
<wire x1="40.64" y1="172.72" x2="43.18" y2="172.72" width="0.1524" layer="91"/>
<label x="43.18" y="172.72" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="R2" gate="G$1" pin="2"/>
<wire x1="78.74" y1="162.56" x2="78.74" y2="160.02" width="0.1524" layer="91"/>
<label x="78.74" y="160.02" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R4" gate="G$1" pin="2"/>
<wire x1="78.74" y1="132.08" x2="78.74" y2="129.54" width="0.1524" layer="91"/>
<label x="78.74" y="129.54" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C8" gate="G$1" pin="2"/>
<wire x1="91.44" y1="134.62" x2="91.44" y2="132.08" width="0.1524" layer="91"/>
<label x="91.44" y="132.08" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="RV1" gate="G$1" pin="3"/>
<wire x1="96.52" y1="106.68" x2="96.52" y2="104.14" width="0.1524" layer="91"/>
<label x="96.52" y="104.14" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R8" gate="G$1" pin="2"/>
<wire x1="218.44" y1="160.02" x2="218.44" y2="157.48" width="0.1524" layer="91"/>
<label x="218.44" y="157.48" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="U5" gate="G$1" pin="GND@1"/>
<wire x1="269.24" y1="86.36" x2="271.78" y2="86.36" width="0.1524" layer="91"/>
<label x="271.78" y="86.36" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="R11" gate="G$1" pin="2"/>
<wire x1="167.64" y1="76.2" x2="167.64" y2="73.66" width="0.1524" layer="91"/>
<label x="167.64" y="73.66" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="Q5" gate="G$1" pin="E@1"/>
<wire x1="180.34" y1="86.36" x2="180.34" y2="83.82" width="0.1524" layer="91"/>
<label x="180.34" y="83.82" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C1" gate="G$1" pin="2"/>
<wire x1="231.14" y1="71.12" x2="231.14" y2="68.58" width="0.1524" layer="91"/>
<label x="231.14" y="68.58" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C2" gate="G$1" pin="2"/>
<wire x1="213.36" y1="71.12" x2="213.36" y2="68.58" width="0.1524" layer="91"/>
<label x="213.36" y="68.58" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C9" gate="G$1" pin="2"/>
<wire x1="284.48" y1="86.36" x2="284.48" y2="83.82" width="0.1524" layer="91"/>
<label x="284.48" y="83.82" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R26" gate="G$1" pin="2"/>
<wire x1="297.18" y1="96.52" x2="297.18" y2="93.98" width="0.1524" layer="91"/>
<label x="297.18" y="93.98" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="U2" gate="G$1" pin="GND@3"/>
<wire x1="53.34" y1="93.98" x2="55.88" y2="93.98" width="0.1524" layer="91"/>
<label x="55.88" y="93.98" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="C4" gate="G$1" pin="2"/>
<wire x1="35.56" y1="60.96" x2="35.56" y2="58.42" width="0.1524" layer="91"/>
<label x="35.56" y="58.42" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C5" gate="G$1" pin="2"/>
<wire x1="53.34" y1="60.96" x2="53.34" y2="58.42" width="0.1524" layer="91"/>
<label x="53.34" y="58.42" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C14" gate="G$1" pin="2"/>
<wire x1="71.12" y1="60.96" x2="71.12" y2="58.42" width="0.1524" layer="91"/>
<label x="71.12" y="58.42" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="U4" gate="P" pin="4"/>
<wire x1="93.98" y1="58.42" x2="93.98" y2="55.88" width="0.1524" layer="91"/>
<label x="93.98" y="55.88" size="1.4" layer="95" rot="R270"/>
</segment>
</net>
<net name="I2C_SCL" class="0">
<segment>
<pinref part="U2" gate="G$1" pin="SCL@4"/>
<wire x1="53.34" y1="91.44" x2="55.88" y2="91.44" width="0.1524" layer="91"/>
<label x="55.88" y="91.44" size="1.4" layer="95"/>
</segment>
</net>
<net name="I2C_SDA" class="0">
<segment>
<pinref part="U2" gate="G$1" pin="SDA@5"/>
<wire x1="53.34" y1="88.9" x2="55.88" y2="88.9" width="0.1524" layer="91"/>
<label x="55.88" y="88.9" size="1.4" layer="95"/>
</segment>
</net>
<net name="OVERP_SENSE" class="0">
<segment>
<pinref part="U4" gate="B" pin="7"/>
<pinref part="R27" gate="G$1" pin="2"/>
<wire x1="149.86" y1="132.08" x2="160.02" y2="132.08" width="0.1524" layer="91"/>
<wire x1="160.02" y1="132.08" x2="167.64" y2="132.08" width="0.1524" layer="91"/>
<wire x1="160.02" y1="132.08" x2="160.02" y2="137.16" width="0.1524" layer="91"/>
<junction x="160.02" y="132.08"/>
<label x="167.64" y="132.08" size="1.4" layer="95"/>
</segment>
</net>
<net name="P_CMP" class="0">
<segment>
<pinref part="R1" gate="G$1" pin="2"/>
<pinref part="R2" gate="G$1" pin="1"/>
<pinref part="U4" gate="A" pin="-@2"/>
<pinref part="U4" gate="B" pin="-@6"/>
<wire x1="71.12" y1="177.8" x2="78.74" y2="177.8" width="0.1524" layer="91"/>
<wire x1="78.74" y1="177.8" x2="114.3" y2="177.8" width="0.1524" layer="91"/>
<wire x1="114.3" y1="177.8" x2="134.62" y2="177.8" width="0.1524" layer="91"/>
<wire x1="78.74" y1="177.8" x2="78.74" y2="172.72" width="0.1524" layer="91"/>
<wire x1="114.3" y1="177.8" x2="114.3" y2="134.62" width="0.1524" layer="91"/>
<wire x1="114.3" y1="134.62" x2="134.62" y2="134.62" width="0.1524" layer="91"/>
<junction x="78.74" y="177.8"/>
<junction x="114.3" y="177.8"/>
</segment>
</net>
<net name="P_SAFETY_ADC" class="0">
<segment>
<pinref part="R3" gate="G$1" pin="2"/>
<pinref part="R4" gate="G$1" pin="1"/>
<pinref part="C8" gate="G$1" pin="1"/>
<wire x1="71.12" y1="147.32" x2="78.74" y2="147.32" width="0.1524" layer="91"/>
<wire x1="78.74" y1="147.32" x2="91.44" y2="147.32" width="0.1524" layer="91"/>
<wire x1="91.44" y1="147.32" x2="99.06" y2="147.32" width="0.1524" layer="91"/>
<wire x1="78.74" y1="147.32" x2="78.74" y2="142.24" width="0.1524" layer="91"/>
<wire x1="91.44" y1="147.32" x2="91.44" y2="139.7" width="0.1524" layer="91"/>
<junction x="78.74" y="147.32"/>
<junction x="91.44" y="147.32"/>
<label x="99.06" y="147.32" size="1.4" layer="95" rot="R90"/>
</segment>
</net>
<net name="P_SAFE_RAW" class="0">
<segment>
<pinref part="U3" gate="G$1" pin="OUT@5"/>
<pinref part="R1" gate="G$1" pin="1"/>
<pinref part="R3" gate="G$1" pin="1"/>
<wire x1="40.64" y1="177.8" x2="53.34" y2="177.8" width="0.1524" layer="91"/>
<wire x1="53.34" y1="177.8" x2="60.96" y2="177.8" width="0.1524" layer="91"/>
<wire x1="53.34" y1="177.8" x2="53.34" y2="147.32" width="0.1524" layer="91"/>
<wire x1="53.34" y1="147.32" x2="60.96" y2="147.32" width="0.1524" layer="91"/>
<junction x="53.34" y="177.8"/>
</segment>
</net>
<net name="P_THR" class="0">
<segment>
<pinref part="U4" gate="A" pin="+@3"/>
<pinref part="U4" gate="B" pin="+@5"/>
<pinref part="R5" gate="G$1" pin="2"/>
<pinref part="R6" gate="G$1" pin="1"/>
<wire x1="116.84" y1="111.76" x2="124.46" y2="111.76" width="0.1524" layer="91"/>
<wire x1="124.46" y1="111.76" x2="124.46" y2="129.54" width="0.1524" layer="91"/>
<wire x1="124.46" y1="129.54" x2="124.46" y2="157.48" width="0.1524" layer="91"/>
<wire x1="124.46" y1="157.48" x2="124.46" y2="172.72" width="0.1524" layer="91"/>
<wire x1="124.46" y1="172.72" x2="134.62" y2="172.72" width="0.1524" layer="91"/>
<wire x1="124.46" y1="129.54" x2="134.62" y2="129.54" width="0.1524" layer="91"/>
<wire x1="124.46" y1="157.48" x2="137.16" y2="157.48" width="0.1524" layer="91"/>
<junction x="124.46" y="129.54"/>
<junction x="124.46" y="157.48"/>
</segment>
</net>
<net name="SAFE_ARM" class="0">
<segment>
<pinref part="R10" gate="G$1" pin="1"/>
<wire x1="152.4" y1="91.44" x2="149.86" y2="91.44" width="0.1524" layer="91"/>
<label x="149.86" y="91.44" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SAFE_OK" class="0">
<segment>
<pinref part="U5" gate="G$1" pin="OUT@3"/>
<pinref part="R25" gate="G$1" pin="1"/>
<wire x1="269.24" y1="111.76" x2="279.4" y2="111.76" width="0.1524" layer="91"/>
<wire x1="279.4" y1="111.76" x2="281.94" y2="111.76" width="0.1524" layer="91"/>
<wire x1="279.4" y1="111.76" x2="279.4" y2="119.38" width="0.1524" layer="91"/>
<junction x="279.4" y="111.76"/>
<label x="279.4" y="119.38" size="1.4" layer="95" rot="R90"/>
</segment>
</net>
<net name="SAFE_OK_SENSE" class="0">
<segment>
<pinref part="R25" gate="G$1" pin="2"/>
<pinref part="R26" gate="G$1" pin="1"/>
<wire x1="292.1" y1="111.76" x2="297.18" y2="111.76" width="0.1524" layer="91"/>
<wire x1="297.18" y1="111.76" x2="297.18" y2="106.68" width="0.1524" layer="91"/>
<wire x1="297.18" y1="111.76" x2="297.18" y2="119.38" width="0.1524" layer="91"/>
<junction x="297.18" y="111.76"/>
<label x="297.18" y="119.38" size="1.4" layer="95" rot="R90"/>
</segment>
</net>
<net name="STOP_1" class="0">
<segment>
<pinref part="R7" gate="G$1" pin="2"/>
<pinref part="J12" gate="1" pin="1"/>
<pinref part="S1" gate="A" pin="11"/>
<wire x1="172.72" y1="193.04" x2="177.8" y2="193.04" width="0.1524" layer="91"/>
<wire x1="177.8" y1="193.04" x2="185.42" y2="193.04" width="0.1524" layer="91"/>
</segment>
</net>
<net name="THR_W" class="0">
<segment>
<pinref part="RV1" gate="G$1" pin="2"/>
<pinref part="R5" gate="G$1" pin="1"/>
<wire x1="101.6" y1="111.76" x2="106.68" y2="111.76" width="0.1524" layer="91"/>
</segment>
</net>
<net name="WIN_CV" class="0">
<segment>
<pinref part="U5" gate="G$1" pin="CONT@5"/>
<pinref part="C9" gate="G$1" pin="1"/>
<wire x1="269.24" y1="96.52" x2="284.48" y2="96.52" width="0.1524" layer="91"/>
<wire x1="284.48" y1="96.52" x2="284.48" y2="91.44" width="0.1524" layer="91"/>
</segment>
</net>
<net name="WIN_RC" class="0">
<segment>
<pinref part="U5" gate="G$1" pin="DISCH@7"/>
<pinref part="U5" gate="G$1" pin="THRES@6"/>
<pinref part="R12" gate="G$1" pin="2"/>
<pinref part="C1" gate="G$1" pin="1"/>
<pinref part="C2" gate="G$1" pin="1"/>
<wire x1="220.98" y1="91.44" x2="231.14" y2="91.44" width="0.1524" layer="91"/>
<wire x1="231.14" y1="91.44" x2="238.76" y2="91.44" width="0.1524" layer="91"/>
<wire x1="231.14" y1="91.44" x2="231.14" y2="86.36" width="0.1524" layer="91"/>
<wire x1="231.14" y1="86.36" x2="231.14" y2="81.28" width="0.1524" layer="91"/>
<wire x1="231.14" y1="81.28" x2="231.14" y2="76.2" width="0.1524" layer="91"/>
<wire x1="231.14" y1="86.36" x2="238.76" y2="86.36" width="0.1524" layer="91"/>
<wire x1="231.14" y1="81.28" x2="213.36" y2="81.28" width="0.1524" layer="91"/>
<wire x1="213.36" y1="81.28" x2="213.36" y2="76.2" width="0.1524" layer="91"/>
<junction x="231.14" y="91.44"/>
<junction x="231.14" y="86.36"/>
<junction x="231.14" y="81.28"/>
</segment>
</net>
<net name="WIN_RESET" class="0">
<segment>
<pinref part="U4" gate="A" pin="1"/>
<pinref part="R6" gate="G$1" pin="2"/>
<pinref part="S1" gate="A" pin="12"/>
<pinref part="J12" gate="2" pin="2"/>
<pinref part="R8" gate="G$1" pin="1"/>
<pinref part="U5" gate="G$1" pin="RESET@4"/>
<wire x1="147.32" y1="157.48" x2="157.48" y2="157.48" width="0.1524" layer="91"/>
<wire x1="157.48" y1="157.48" x2="157.48" y2="175.26" width="0.1524" layer="91"/>
<wire x1="195.58" y1="193.04" x2="203.2" y2="193.04" width="0.1524" layer="91"/>
<wire x1="203.2" y1="193.04" x2="208.28" y2="193.04" width="0.1524" layer="91"/>
<wire x1="208.28" y1="193.04" x2="208.28" y2="175.26" width="0.1524" layer="91"/>
<wire x1="149.86" y1="175.26" x2="157.48" y2="175.26" width="0.1524" layer="91"/>
<wire x1="157.48" y1="175.26" x2="208.28" y2="175.26" width="0.1524" layer="91"/>
<wire x1="208.28" y1="175.26" x2="218.44" y2="175.26" width="0.1524" layer="91"/>
<wire x1="218.44" y1="175.26" x2="228.6" y2="175.26" width="0.1524" layer="91"/>
<wire x1="228.6" y1="175.26" x2="228.6" y2="121.92" width="0.1524" layer="91"/>
<wire x1="228.6" y1="121.92" x2="238.76" y2="121.92" width="0.1524" layer="91"/>
<wire x1="218.44" y1="175.26" x2="218.44" y2="170.18" width="0.1524" layer="91"/>
<junction x="157.48" y="175.26"/>
<junction x="208.28" y="175.26"/>
<junction x="218.44" y="175.26"/>
</segment>
</net>
<net name="WIN_TRIG" class="0">
<segment>
<pinref part="U5" gate="G$1" pin="TRIG@2"/>
<pinref part="C15" gate="G$1" pin="2"/>
<pinref part="R37" gate="G$1" pin="2"/>
<pinref part="D6" gate="G$1" pin="A"/>
<wire x1="195.58" y1="106.68" x2="205.74" y2="106.68" width="0.1524" layer="91"/>
<wire x1="205.74" y1="106.68" x2="218.44" y2="106.68" width="0.1524" layer="91"/>
<wire x1="218.44" y1="106.68" x2="238.76" y2="106.68" width="0.1524" layer="91"/>
<wire x1="205.74" y1="106.68" x2="205.74" y2="111.76" width="0.1524" layer="91"/>
<wire x1="218.44" y1="106.68" x2="218.44" y2="114.3" width="0.1524" layer="91"/>
<junction x="205.74" y="106.68"/>
<junction x="218.44" y="106.68"/>
</segment>
</net>
</nets>
</sheet>
<sheet>
<description>Pump, valve and STOP feedback</description>
<plain>
<wire x1="3.81" y1="3.81" x2="316.23" y2="3.81" width="0.254" layer="94"/>
<wire x1="316.23" y1="3.81" x2="316.23" y2="222.25" width="0.254" layer="94"/>
<wire x1="316.23" y1="222.25" x2="3.81" y2="222.25" width="0.254" layer="94"/>
<wire x1="3.81" y1="222.25" x2="3.81" y2="3.81" width="0.254" layer="94"/>
<text x="10.16" y="39.37" size="2.54" layer="94">SepRx bench rig, pump, valve and STOP feedback</text>
<text x="10.16" y="32.512" size="1.778" layer="94">1. Two transistors in series: the upper one belongs to the firmware, the lower one to the hardware window (SAFE_OK).</text>
<text x="10.16" y="27.432" size="1.778" layer="94">2. V1 is normally open: without current the cuff empties. R32 lowers the coil voltage to 3 V (75 mA).</text>
<text x="10.16" y="22.352" size="1.778" layer="94">3. The 10k pull-downs keep the pump off and the valve open while U1 restarts or when the ribbon cable is unplugged.</text>
<text x="10.16" y="17.272" size="1.778" layer="94">4. A 40 kPa mechanical relief valve sits next to the pump and needs no power.</text>
</plain>
<instances>
<instance part="M1" gate="G$1" x="91.44" y="157.48" smashed="yes">
<attribute name="NAME" x="87.376" y="159.3088" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="87.376" y="157.0228" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="J9" gate="1" x="91.44" y="167.64" smashed="yes">
<attribute name="NAME" x="93.218" y="166.9542" size="1.4" layer="95"/>
</instance>
<instance part="J9" gate="2" x="91.44" y="147.32" smashed="yes">
<attribute name="NAME" x="93.218" y="146.6342" size="1.4" layer="95"/>
</instance>
<instance part="D3" gate="G$1" x="109.22" y="157.48" smashed="yes" rot="R90">
<attribute name="NAME" x="112.522" y="157.9372" size="1.4" layer="95"/>
<attribute name="VALUE" x="112.522" y="155.6512" size="1.4" layer="96"/>
</instance>
<instance part="Q1" gate="G$1" x="88.9" y="127" smashed="yes">
<attribute name="NAME" x="94.234" y="127.4572" size="1.4" layer="95"/>
<attribute name="VALUE" x="94.234" y="125.1712" size="1.4" layer="96"/>
</instance>
<instance part="Q2" gate="G$1" x="88.9" y="96.52" smashed="yes">
<attribute name="NAME" x="94.234" y="96.9772" size="1.4" layer="95"/>
<attribute name="VALUE" x="94.234" y="94.6912" size="1.4" layer="96"/>
</instance>
<instance part="R33" gate="G$1" x="66.04" y="96.52" smashed="yes">
<attribute name="NAME" x="64.516" y="98.3742" size="1.4" layer="95"/>
<attribute name="VALUE" x="64.516" y="93.2942" size="1.4" layer="96"/>
</instance>
<instance part="R28" gate="G$1" x="71.12" y="116.84" smashed="yes" rot="R270">
<attribute name="NAME" x="67.818" y="118.6688" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="67.818" y="116.3828" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="R29" gate="G$1" x="76.2" y="86.36" smashed="yes" rot="R270">
<attribute name="NAME" x="72.898" y="88.1888" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="72.898" y="85.9028" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="V1" gate="G$1" x="193.04" y="157.48" smashed="yes">
<attribute name="NAME" x="188.976" y="159.3088" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="188.976" y="157.0228" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="J11" gate="1" x="193.04" y="167.64" smashed="yes">
<attribute name="NAME" x="194.818" y="166.9542" size="1.4" layer="95"/>
</instance>
<instance part="J11" gate="2" x="193.04" y="147.32" smashed="yes">
<attribute name="NAME" x="194.818" y="146.6342" size="1.4" layer="95"/>
</instance>
<instance part="D4" gate="G$1" x="210.82" y="157.48" smashed="yes" rot="R90">
<attribute name="NAME" x="214.122" y="157.9372" size="1.4" layer="95"/>
<attribute name="VALUE" x="214.122" y="155.6512" size="1.4" layer="96"/>
</instance>
<instance part="Q3" gate="G$1" x="190.5" y="127" smashed="yes">
<attribute name="NAME" x="195.834" y="127.4572" size="1.4" layer="95"/>
<attribute name="VALUE" x="195.834" y="125.1712" size="1.4" layer="96"/>
</instance>
<instance part="Q4" gate="G$1" x="190.5" y="96.52" smashed="yes">
<attribute name="NAME" x="195.834" y="96.9772" size="1.4" layer="95"/>
<attribute name="VALUE" x="195.834" y="94.6912" size="1.4" layer="96"/>
</instance>
<instance part="R34" gate="G$1" x="167.64" y="96.52" smashed="yes">
<attribute name="NAME" x="166.116" y="98.3742" size="1.4" layer="95"/>
<attribute name="VALUE" x="166.116" y="93.2942" size="1.4" layer="96"/>
</instance>
<instance part="R30" gate="G$1" x="172.72" y="116.84" smashed="yes" rot="R270">
<attribute name="NAME" x="169.418" y="118.6688" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="169.418" y="116.3828" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="R31" gate="G$1" x="177.8" y="86.36" smashed="yes" rot="R270">
<attribute name="NAME" x="174.498" y="88.1888" size="1.4" layer="95" rot="R180"/>
<attribute name="VALUE" x="174.498" y="85.9028" size="1.4" layer="96" rot="R180"/>
</instance>
<instance part="R32" gate="G$1" x="193.04" y="180.34" smashed="yes" rot="R270">
<attribute name="NAME" x="196.342" y="180.7972" size="1.4" layer="95"/>
<attribute name="VALUE" x="196.342" y="178.5112" size="1.4" layer="96"/>
</instance>
<instance part="J2" gate="G$1" x="269.24" y="167.64" smashed="yes">
<attribute name="NAME" x="268.224" y="172.9232" size="1.4" layer="95"/>
<attribute name="VALUE" x="265.684" y="170.8912" size="1.4" layer="96"/>
</instance>
<instance part="J12" gate="3" x="248.92" y="91.44" smashed="yes">
<attribute name="NAME" x="246.38" y="92.6592" size="1.4" layer="95"/>
</instance>
<instance part="S1" gate="B" x="261.62" y="91.44" smashed="yes">
<attribute name="NAME" x="260.096" y="94.0562" size="1.4" layer="95"/>
<attribute name="VALUE" x="255.524" y="88.4682" size="1.4" layer="96"/>
</instance>
<instance part="J12" gate="4" x="274.32" y="91.44" smashed="yes">
<attribute name="NAME" x="271.78" y="92.6592" size="1.4" layer="95"/>
</instance>
</instances>
<busses>
</busses>
<nets>
<net name="+3V3" class="0">
<segment>
<pinref part="J12" gate="3" pin="3"/>
<pinref part="S1" gate="B" pin="21"/>
<wire x1="243.84" y1="91.44" x2="248.92" y2="91.44" width="0.1524" layer="91"/>
<wire x1="248.92" y1="91.44" x2="256.54" y2="91.44" width="0.1524" layer="91"/>
<label x="243.84" y="91.44" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="5"/>
<wire x1="259.08" y1="162.56" x2="256.54" y2="162.56" width="0.1524" layer="91"/>
<label x="256.54" y="162.56" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="+5V" class="0">
<segment>
<pinref part="M1" gate="G$1" pin="1"/>
<pinref part="J9" gate="1" pin="1"/>
<pinref part="D3" gate="G$1" pin="K"/>
<wire x1="91.44" y1="167.64" x2="91.44" y2="162.56" width="0.1524" layer="91"/>
<wire x1="91.44" y1="167.64" x2="91.44" y2="172.72" width="0.1524" layer="91"/>
<wire x1="91.44" y1="172.72" x2="91.44" y2="177.8" width="0.1524" layer="91"/>
<wire x1="91.44" y1="172.72" x2="109.22" y2="172.72" width="0.1524" layer="91"/>
<wire x1="109.22" y1="172.72" x2="109.22" y2="160.02" width="0.1524" layer="91"/>
<junction x="91.44" y="172.72"/>
<label x="91.44" y="177.8" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="D4" gate="G$1" pin="K"/>
<wire x1="210.82" y1="160.02" x2="210.82" y2="187.96" width="0.1524" layer="91"/>
<label x="210.82" y="187.96" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="R32" gate="G$1" pin="1"/>
<wire x1="193.04" y1="185.42" x2="193.04" y2="187.96" width="0.1524" layer="91"/>
<label x="193.04" y="187.96" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="1"/>
<wire x1="259.08" y1="167.64" x2="256.54" y2="167.64" width="0.1524" layer="91"/>
<label x="256.54" y="167.64" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="2"/>
<wire x1="279.4" y1="167.64" x2="281.94" y2="167.64" width="0.1524" layer="91"/>
<label x="281.94" y="167.64" size="1.4" layer="95"/>
</segment>
</net>
<net name="GND" class="0">
<segment>
<pinref part="Q2" gate="G$1" pin="S@3"/>
<wire x1="91.44" y1="91.44" x2="91.44" y2="88.9" width="0.1524" layer="91"/>
<label x="91.44" y="88.9" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R28" gate="G$1" pin="2"/>
<wire x1="71.12" y1="111.76" x2="71.12" y2="109.22" width="0.1524" layer="91"/>
<label x="71.12" y="109.22" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R29" gate="G$1" pin="2"/>
<wire x1="76.2" y1="81.28" x2="76.2" y2="78.74" width="0.1524" layer="91"/>
<label x="76.2" y="78.74" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="Q4" gate="G$1" pin="S@3"/>
<wire x1="193.04" y1="91.44" x2="193.04" y2="88.9" width="0.1524" layer="91"/>
<label x="193.04" y="88.9" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R30" gate="G$1" pin="2"/>
<wire x1="172.72" y1="111.76" x2="172.72" y2="109.22" width="0.1524" layer="91"/>
<label x="172.72" y="109.22" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R31" gate="G$1" pin="2"/>
<wire x1="177.8" y1="81.28" x2="177.8" y2="78.74" width="0.1524" layer="91"/>
<label x="177.8" y="78.74" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="3"/>
<wire x1="259.08" y1="165.1" x2="256.54" y2="165.1" width="0.1524" layer="91"/>
<label x="256.54" y="165.1" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="4"/>
<wire x1="279.4" y1="165.1" x2="281.94" y2="165.1" width="0.1524" layer="91"/>
<label x="281.94" y="165.1" size="1.4" layer="95"/>
</segment>
</net>
<net name="I2C_SCL" class="0">
<segment>
<pinref part="J2" gate="G$1" pin="8"/>
<wire x1="279.4" y1="160.02" x2="281.94" y2="160.02" width="0.1524" layer="91"/>
<label x="281.94" y="160.02" size="1.4" layer="95"/>
</segment>
</net>
<net name="I2C_SDA" class="0">
<segment>
<pinref part="J2" gate="G$1" pin="7"/>
<wire x1="259.08" y1="160.02" x2="256.54" y2="160.02" width="0.1524" layer="91"/>
<label x="256.54" y="160.02" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="OVERP_SENSE" class="0">
<segment>
<pinref part="J2" gate="G$1" pin="13"/>
<wire x1="259.08" y1="152.4" x2="256.54" y2="152.4" width="0.1524" layer="91"/>
<label x="256.54" y="152.4" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="PUMP_D" class="0">
<segment>
<pinref part="M1" gate="G$1" pin="2"/>
<pinref part="J9" gate="2" pin="2"/>
<pinref part="D3" gate="G$1" pin="A"/>
<pinref part="Q1" gate="G$1" pin="D@2"/>
<wire x1="91.44" y1="152.4" x2="91.44" y2="147.32" width="0.1524" layer="91"/>
<wire x1="91.44" y1="147.32" x2="91.44" y2="142.24" width="0.1524" layer="91"/>
<wire x1="91.44" y1="142.24" x2="91.44" y2="132.08" width="0.1524" layer="91"/>
<wire x1="91.44" y1="142.24" x2="109.22" y2="142.24" width="0.1524" layer="91"/>
<wire x1="109.22" y1="142.24" x2="109.22" y2="154.94" width="0.1524" layer="91"/>
<junction x="91.44" y="142.24"/>
</segment>
</net>
<net name="PUMP_EN" class="0">
<segment>
<pinref part="Q1" gate="G$1" pin="G@1"/>
<pinref part="R28" gate="G$1" pin="1"/>
<wire x1="83.82" y1="127" x2="71.12" y2="127" width="0.1524" layer="91"/>
<wire x1="71.12" y1="127" x2="60.96" y2="127" width="0.1524" layer="91"/>
<wire x1="71.12" y1="127" x2="71.12" y2="121.92" width="0.1524" layer="91"/>
<junction x="71.12" y="127"/>
<label x="60.96" y="127" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="9"/>
<wire x1="259.08" y1="157.48" x2="256.54" y2="157.48" width="0.1524" layer="91"/>
<label x="256.54" y="157.48" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="PUMP_M" class="0">
<segment>
<pinref part="Q1" gate="G$1" pin="S@3"/>
<pinref part="Q2" gate="G$1" pin="D@2"/>
<wire x1="91.44" y1="121.92" x2="91.44" y2="101.6" width="0.1524" layer="91"/>
</segment>
</net>
<net name="P_SAFETY_ADC" class="0">
<segment>
<pinref part="J2" gate="G$1" pin="14"/>
<wire x1="279.4" y1="152.4" x2="281.94" y2="152.4" width="0.1524" layer="91"/>
<label x="281.94" y="152.4" size="1.4" layer="95"/>
</segment>
</net>
<net name="Q2_G" class="0">
<segment>
<pinref part="Q2" gate="G$1" pin="G@1"/>
<pinref part="R33" gate="G$1" pin="2"/>
<pinref part="R29" gate="G$1" pin="1"/>
<wire x1="71.12" y1="96.52" x2="76.2" y2="96.52" width="0.1524" layer="91"/>
<wire x1="76.2" y1="96.52" x2="83.82" y2="96.52" width="0.1524" layer="91"/>
<wire x1="76.2" y1="96.52" x2="76.2" y2="91.44" width="0.1524" layer="91"/>
<junction x="76.2" y="96.52"/>
</segment>
</net>
<net name="Q4_G" class="0">
<segment>
<pinref part="Q4" gate="G$1" pin="G@1"/>
<pinref part="R34" gate="G$1" pin="2"/>
<pinref part="R31" gate="G$1" pin="1"/>
<wire x1="172.72" y1="96.52" x2="177.8" y2="96.52" width="0.1524" layer="91"/>
<wire x1="177.8" y1="96.52" x2="185.42" y2="96.52" width="0.1524" layer="91"/>
<wire x1="177.8" y1="96.52" x2="177.8" y2="91.44" width="0.1524" layer="91"/>
<junction x="177.8" y="96.52"/>
</segment>
</net>
<net name="SAFE_ARM" class="0">
<segment>
<pinref part="J2" gate="G$1" pin="11"/>
<wire x1="259.08" y1="154.94" x2="256.54" y2="154.94" width="0.1524" layer="91"/>
<label x="256.54" y="154.94" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SAFE_OK" class="0">
<segment>
<pinref part="R33" gate="G$1" pin="1"/>
<wire x1="60.96" y1="96.52" x2="58.42" y2="96.52" width="0.1524" layer="91"/>
<label x="58.42" y="96.52" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="R34" gate="G$1" pin="1"/>
<wire x1="162.56" y1="96.52" x2="160.02" y2="96.52" width="0.1524" layer="91"/>
<label x="160.02" y="96.52" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SAFE_OK_SENSE" class="0">
<segment>
<pinref part="J2" gate="G$1" pin="12"/>
<wire x1="279.4" y1="154.94" x2="281.94" y2="154.94" width="0.1524" layer="91"/>
<label x="281.94" y="154.94" size="1.4" layer="95"/>
</segment>
</net>
<net name="STOP_SENSE" class="0">
<segment>
<pinref part="S1" gate="B" pin="22"/>
<pinref part="J12" gate="4" pin="4"/>
<wire x1="266.7" y1="91.44" x2="274.32" y2="91.44" width="0.1524" layer="91"/>
<wire x1="274.32" y1="91.44" x2="279.4" y2="91.44" width="0.1524" layer="91"/>
<label x="279.4" y="91.44" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="6"/>
<wire x1="279.4" y1="162.56" x2="281.94" y2="162.56" width="0.1524" layer="91"/>
<label x="281.94" y="162.56" size="1.4" layer="95"/>
</segment>
</net>
<net name="VALVE_D" class="0">
<segment>
<pinref part="V1" gate="G$1" pin="2"/>
<pinref part="J11" gate="2" pin="2"/>
<pinref part="D4" gate="G$1" pin="A"/>
<pinref part="Q3" gate="G$1" pin="D@2"/>
<wire x1="193.04" y1="152.4" x2="193.04" y2="147.32" width="0.1524" layer="91"/>
<wire x1="193.04" y1="147.32" x2="193.04" y2="142.24" width="0.1524" layer="91"/>
<wire x1="193.04" y1="142.24" x2="193.04" y2="132.08" width="0.1524" layer="91"/>
<wire x1="193.04" y1="142.24" x2="210.82" y2="142.24" width="0.1524" layer="91"/>
<wire x1="210.82" y1="142.24" x2="210.82" y2="154.94" width="0.1524" layer="91"/>
<junction x="193.04" y="142.24"/>
</segment>
</net>
<net name="VALVE_EN" class="0">
<segment>
<pinref part="Q3" gate="G$1" pin="G@1"/>
<pinref part="R30" gate="G$1" pin="1"/>
<wire x1="185.42" y1="127" x2="172.72" y2="127" width="0.1524" layer="91"/>
<wire x1="172.72" y1="127" x2="162.56" y2="127" width="0.1524" layer="91"/>
<wire x1="172.72" y1="127" x2="172.72" y2="121.92" width="0.1524" layer="91"/>
<junction x="172.72" y="127"/>
<label x="162.56" y="127" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J2" gate="G$1" pin="10"/>
<wire x1="279.4" y1="157.48" x2="281.94" y2="157.48" width="0.1524" layer="91"/>
<label x="281.94" y="157.48" size="1.4" layer="95"/>
</segment>
</net>
<net name="VALVE_M" class="0">
<segment>
<pinref part="Q3" gate="G$1" pin="S@3"/>
<pinref part="Q4" gate="G$1" pin="D@2"/>
<wire x1="193.04" y1="121.92" x2="193.04" y2="101.6" width="0.1524" layer="91"/>
</segment>
</net>
<net name="VALVE_P" class="0">
<segment>
<pinref part="V1" gate="G$1" pin="1"/>
<pinref part="J11" gate="1" pin="1"/>
<pinref part="R32" gate="G$1" pin="2"/>
<wire x1="193.04" y1="167.64" x2="193.04" y2="162.56" width="0.1524" layer="91"/>
<wire x1="193.04" y1="175.26" x2="193.04" y2="167.64" width="0.1524" layer="91"/>
</segment>
</net>
</nets>
</sheet>
<sheet>
<description>LED current drivers and the 24-bit converter</description>
<plain>
<wire x1="3.81" y1="3.81" x2="316.23" y2="3.81" width="0.254" layer="94"/>
<wire x1="316.23" y1="3.81" x2="316.23" y2="222.25" width="0.254" layer="94"/>
<wire x1="316.23" y1="222.25" x2="3.81" y2="222.25" width="0.254" layer="94"/>
<wire x1="3.81" y1="222.25" x2="3.81" y2="3.81" width="0.254" layer="94"/>
<text x="10.16" y="39.37" size="2.54" layer="94">SepRx bench rig, LED current drivers and the 24-bit converter</text>
<text x="10.16" y="32.512" size="1.778" layer="94">1. LED current = 3.3 V x 10k / (56k + 10k) / 10 Ohm = 50 mA. Measure it once as 0.50 V across R16 and R20.</text>
<text x="10.16" y="27.432" size="1.778" layer="94">2. The shield of the optode cable goes to GND at J3 only. Cut the cable to 37 cm, not longer.</text>
<text x="10.16" y="22.352" size="1.778" layer="94">3. AINCOM must be tied to GND. If the converter module has no such pin, check the link on the board with a multimeter.</text>
</plain>
<instances>
<instance part="U11" gate="A" x="81.28" y="167.64" smashed="yes">
<attribute name="NAME" x="79.756" y="172.2882" size="1.4" layer="95"/>
<attribute name="VALUE" x="79.248" y="161.6202" size="1.4" layer="96"/>
</instance>
<instance part="R13" gate="G$1" x="40.64" y="170.18" smashed="yes">
<attribute name="NAME" x="39.116" y="172.0342" size="1.4" layer="95"/>
<attribute name="VALUE" x="39.116" y="166.9542" size="1.4" layer="96"/>
</instance>
<instance part="R14" gate="G$1" x="53.34" y="160.02" smashed="yes" rot="R270">
<attribute name="NAME" x="56.642" y="160.4772" size="1.4" layer="95"/>
<attribute name="VALUE" x="56.642" y="158.1912" size="1.4" layer="96"/>
</instance>
<instance part="R15" gate="G$1" x="101.6" y="167.64" smashed="yes">
<attribute name="NAME" x="100.076" y="169.4942" size="1.4" layer="95"/>
<attribute name="VALUE" x="100.584" y="164.4142" size="1.4" layer="96"/>
</instance>
<instance part="Q6" gate="G$1" x="119.38" y="167.64" smashed="yes">
<attribute name="NAME" x="124.714" y="168.0972" size="1.4" layer="95"/>
<attribute name="VALUE" x="124.714" y="165.8112" size="1.4" layer="96"/>
</instance>
<instance part="R16" gate="G$1" x="121.92" y="144.78" smashed="yes" rot="R270">
<attribute name="NAME" x="125.222" y="145.2372" size="1.4" layer="95"/>
<attribute name="VALUE" x="125.222" y="142.9512" size="1.4" layer="96"/>
</instance>
<instance part="U11" gate="B" x="81.28" y="106.68" smashed="yes">
<attribute name="NAME" x="79.756" y="111.3282" size="1.4" layer="95"/>
<attribute name="VALUE" x="79.248" y="100.6602" size="1.4" layer="96"/>
</instance>
<instance part="R17" gate="G$1" x="40.64" y="109.22" smashed="yes">
<attribute name="NAME" x="39.116" y="111.0742" size="1.4" layer="95"/>
<attribute name="VALUE" x="39.116" y="105.9942" size="1.4" layer="96"/>
</instance>
<instance part="R18" gate="G$1" x="53.34" y="99.06" smashed="yes" rot="R270">
<attribute name="NAME" x="56.642" y="99.5172" size="1.4" layer="95"/>
<attribute name="VALUE" x="56.642" y="97.2312" size="1.4" layer="96"/>
</instance>
<instance part="R19" gate="G$1" x="101.6" y="106.68" smashed="yes">
<attribute name="NAME" x="100.076" y="108.5342" size="1.4" layer="95"/>
<attribute name="VALUE" x="100.584" y="103.4542" size="1.4" layer="96"/>
</instance>
<instance part="Q7" gate="G$1" x="119.38" y="106.68" smashed="yes">
<attribute name="NAME" x="124.714" y="107.1372" size="1.4" layer="95"/>
<attribute name="VALUE" x="124.714" y="104.8512" size="1.4" layer="96"/>
</instance>
<instance part="R20" gate="G$1" x="121.92" y="83.82" smashed="yes" rot="R270">
<attribute name="NAME" x="125.222" y="84.2772" size="1.4" layer="95"/>
<attribute name="VALUE" x="125.222" y="81.9912" size="1.4" layer="96"/>
</instance>
<instance part="U11" gate="P" x="35.56" y="66.04" smashed="yes">
<attribute name="NAME" x="39.624" y="66.4972" size="1.4" layer="95"/>
<attribute name="VALUE" x="39.624" y="64.2112" size="1.4" layer="96"/>
</instance>
<instance part="C6" gate="G$1" x="60.96" y="66.04" smashed="yes" rot="R270">
<attribute name="NAME" x="64.262" y="66.4972" size="1.4" layer="95"/>
<attribute name="VALUE" x="64.262" y="64.2112" size="1.4" layer="96"/>
</instance>
<instance part="J3" gate="G$1" x="170.18" y="167.64" smashed="yes">
<attribute name="NAME" x="169.164" y="172.9232" size="1.4" layer="95"/>
<attribute name="VALUE" x="156.972" y="170.8912" size="1.4" layer="96"/>
</instance>
<instance part="U6" gate="G$1" x="274.32" y="167.64" smashed="yes">
<attribute name="NAME" x="273.304" y="172.9232" size="1.4" layer="95"/>
<attribute name="VALUE" x="267.208" y="170.8912" size="1.4" layer="96"/>
</instance>
<instance part="J4" gate="1" x="243.84" y="167.64" smashed="yes">
<attribute name="NAME" x="241.808" y="168.8592" size="1.4" layer="95"/>
</instance>
<instance part="J4" gate="2" x="243.84" y="162.56" smashed="yes">
<attribute name="NAME" x="241.808" y="163.7792" size="1.4" layer="95"/>
</instance>
<instance part="J4" gate="3" x="243.84" y="157.48" smashed="yes">
<attribute name="NAME" x="241.808" y="158.6992" size="1.4" layer="95"/>
</instance>
<instance part="J4" gate="4" x="243.84" y="152.4" smashed="yes">
<attribute name="NAME" x="241.808" y="153.6192" size="1.4" layer="95"/>
</instance>
<instance part="J4" gate="5" x="243.84" y="147.32" smashed="yes">
<attribute name="NAME" x="241.808" y="148.5392" size="1.4" layer="95"/>
</instance>
<instance part="J4" gate="6" x="243.84" y="142.24" smashed="yes">
<attribute name="NAME" x="241.808" y="143.4592" size="1.4" layer="95"/>
</instance>
<instance part="J4" gate="7" x="243.84" y="137.16" smashed="yes">
<attribute name="NAME" x="241.808" y="138.3792" size="1.4" layer="95"/>
</instance>
<instance part="J4" gate="8" x="243.84" y="132.08" smashed="yes">
<attribute name="NAME" x="241.808" y="133.2992" size="1.4" layer="95"/>
</instance>
<instance part="J5" gate="1" x="243.84" y="127" smashed="yes">
<attribute name="NAME" x="241.808" y="128.2192" size="1.4" layer="95"/>
</instance>
<instance part="J5" gate="2" x="243.84" y="121.92" smashed="yes">
<attribute name="NAME" x="241.808" y="123.1392" size="1.4" layer="95"/>
</instance>
<instance part="J5" gate="3" x="243.84" y="116.84" smashed="yes">
<attribute name="NAME" x="241.808" y="118.0592" size="1.4" layer="95"/>
</instance>
</instances>
<busses>
</busses>
<nets>
<net name="+3V3" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="PDWN@8"/>
<pinref part="J4" gate="8" pin="8"/>
<wire x1="254" y1="132.08" x2="243.84" y2="132.08" width="0.1524" layer="91"/>
<wire x1="243.84" y1="132.08" x2="236.22" y2="132.08" width="0.1524" layer="91"/>
<label x="236.22" y="132.08" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="3.3_V@7"/>
<wire x1="193.04" y1="137.16" x2="195.58" y2="137.16" width="0.1524" layer="91"/>
<label x="195.58" y="137.16" size="1.4" layer="95"/>
</segment>
</net>
<net name="+5V" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="5V@1"/>
<pinref part="J4" gate="1" pin="1"/>
<wire x1="254" y1="167.64" x2="243.84" y2="167.64" width="0.1524" layer="91"/>
<wire x1="243.84" y1="167.64" x2="236.22" y2="167.64" width="0.1524" layer="91"/>
<label x="236.22" y="167.64" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U11" gate="P" pin="8"/>
<wire x1="35.56" y1="71.12" x2="35.56" y2="73.66" width="0.1524" layer="91"/>
<label x="35.56" y="73.66" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="C6" gate="G$1" pin="1"/>
<wire x1="60.96" y1="68.58" x2="60.96" y2="71.12" width="0.1524" layer="91"/>
<label x="60.96" y="71.12" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="+5V@1"/>
<wire x1="193.04" y1="167.64" x2="195.58" y2="167.64" width="0.1524" layer="91"/>
<label x="195.58" y="167.64" size="1.4" layer="95"/>
</segment>
</net>
<net name="ADC_CS" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="CS@7"/>
<pinref part="J4" gate="7" pin="7"/>
<wire x1="254" y1="137.16" x2="243.84" y2="137.16" width="0.1524" layer="91"/>
<wire x1="243.84" y1="137.16" x2="236.22" y2="137.16" width="0.1524" layer="91"/>
<label x="236.22" y="137.16" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="ADC_DRDY" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="DRDY@6"/>
<pinref part="J4" gate="6" pin="6"/>
<wire x1="254" y1="142.24" x2="243.84" y2="142.24" width="0.1524" layer="91"/>
<wire x1="243.84" y1="142.24" x2="236.22" y2="142.24" width="0.1524" layer="91"/>
<label x="236.22" y="142.24" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="BASE_760" class="0">
<segment>
<pinref part="R15" gate="G$1" pin="2"/>
<pinref part="Q6" gate="G$1" pin="B@2"/>
<wire x1="106.68" y1="167.64" x2="114.3" y2="167.64" width="0.1524" layer="91"/>
</segment>
</net>
<net name="BASE_850" class="0">
<segment>
<pinref part="R19" gate="G$1" pin="2"/>
<pinref part="Q7" gate="G$1" pin="B@2"/>
<wire x1="106.68" y1="106.68" x2="114.3" y2="106.68" width="0.1524" layer="91"/>
</segment>
</net>
<net name="DRV_760" class="0">
<segment>
<pinref part="U11" gate="A" pin="1"/>
<pinref part="R15" gate="G$1" pin="1"/>
<wire x1="88.9" y1="167.64" x2="96.52" y2="167.64" width="0.1524" layer="91"/>
</segment>
</net>
<net name="DRV_850" class="0">
<segment>
<pinref part="U11" gate="B" pin="7"/>
<pinref part="R19" gate="G$1" pin="1"/>
<wire x1="88.9" y1="106.68" x2="96.52" y2="106.68" width="0.1524" layer="91"/>
</segment>
</net>
<net name="GND" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="GND@2"/>
<pinref part="J4" gate="2" pin="2"/>
<wire x1="254" y1="162.56" x2="243.84" y2="162.56" width="0.1524" layer="91"/>
<wire x1="243.84" y1="162.56" x2="236.22" y2="162.56" width="0.1524" layer="91"/>
<label x="236.22" y="162.56" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U6" gate="G$1" pin="AINCOM@11"/>
<pinref part="J5" gate="3" pin="3"/>
<wire x1="254" y1="116.84" x2="243.84" y2="116.84" width="0.1524" layer="91"/>
<wire x1="243.84" y1="116.84" x2="236.22" y2="116.84" width="0.1524" layer="91"/>
<label x="236.22" y="116.84" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="R14" gate="G$1" pin="2"/>
<wire x1="53.34" y1="154.94" x2="53.34" y2="152.4" width="0.1524" layer="91"/>
<label x="53.34" y="152.4" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R16" gate="G$1" pin="2"/>
<wire x1="121.92" y1="139.7" x2="121.92" y2="137.16" width="0.1524" layer="91"/>
<label x="121.92" y="137.16" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R18" gate="G$1" pin="2"/>
<wire x1="53.34" y1="93.98" x2="53.34" y2="91.44" width="0.1524" layer="91"/>
<label x="53.34" y="91.44" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="R20" gate="G$1" pin="2"/>
<wire x1="121.92" y1="78.74" x2="121.92" y2="76.2" width="0.1524" layer="91"/>
<label x="121.92" y="76.2" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="U11" gate="P" pin="4"/>
<wire x1="35.56" y1="60.96" x2="35.56" y2="58.42" width="0.1524" layer="91"/>
<label x="35.56" y="58.42" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="C6" gate="G$1" pin="2"/>
<wire x1="60.96" y1="63.5" x2="60.96" y2="60.96" width="0.1524" layer="91"/>
<label x="60.96" y="60.96" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="GND@2"/>
<wire x1="193.04" y1="162.56" x2="195.58" y2="162.56" width="0.1524" layer="91"/>
<label x="195.58" y="162.56" size="1.4" layer="95"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="shield@10"/>
<wire x1="193.04" y1="121.92" x2="195.58" y2="121.92" width="0.1524" layer="91"/>
<label x="195.58" y="121.92" size="1.4" layer="95"/>
</segment>
</net>
<net name="I2C_SCL" class="0">
<segment>
<pinref part="J3" gate="G$1" pin="SCL@9"/>
<wire x1="193.04" y1="127" x2="195.58" y2="127" width="0.1524" layer="91"/>
<label x="195.58" y="127" size="1.4" layer="95"/>
</segment>
</net>
<net name="I2C_SDA" class="0">
<segment>
<pinref part="J3" gate="G$1" pin="SDA@8"/>
<wire x1="193.04" y1="132.08" x2="195.58" y2="132.08" width="0.1524" layer="91"/>
<label x="195.58" y="132.08" size="1.4" layer="95"/>
</segment>
</net>
<net name="LED760_K" class="0">
<segment>
<pinref part="Q6" gate="G$1" pin="C@3"/>
<wire x1="121.92" y1="172.72" x2="121.92" y2="177.8" width="0.1524" layer="91"/>
<label x="121.92" y="177.8" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="LED_760_cathode@3"/>
<wire x1="193.04" y1="157.48" x2="195.58" y2="157.48" width="0.1524" layer="91"/>
<label x="195.58" y="157.48" size="1.4" layer="95"/>
</segment>
</net>
<net name="LED850_K" class="0">
<segment>
<pinref part="Q7" gate="G$1" pin="C@3"/>
<wire x1="121.92" y1="111.76" x2="121.92" y2="116.84" width="0.1524" layer="91"/>
<label x="121.92" y="116.84" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="LED_850_cathode@4"/>
<wire x1="193.04" y1="152.4" x2="195.58" y2="152.4" width="0.1524" layer="91"/>
<label x="195.58" y="152.4" size="1.4" layer="95"/>
</segment>
</net>
<net name="LED_760" class="0">
<segment>
<pinref part="R13" gate="G$1" pin="1"/>
<wire x1="35.56" y1="170.18" x2="33.02" y2="170.18" width="0.1524" layer="91"/>
<label x="33.02" y="170.18" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="LED_850" class="0">
<segment>
<pinref part="R17" gate="G$1" pin="1"/>
<wire x1="35.56" y1="109.22" x2="33.02" y2="109.22" width="0.1524" layer="91"/>
<label x="33.02" y="109.22" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="PD1" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="AIN0@9"/>
<pinref part="J5" gate="1" pin="1"/>
<wire x1="254" y1="127" x2="243.84" y2="127" width="0.1524" layer="91"/>
<wire x1="243.84" y1="127" x2="236.22" y2="127" width="0.1524" layer="91"/>
<label x="236.22" y="127" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="PD1_signal@5"/>
<wire x1="193.04" y1="147.32" x2="195.58" y2="147.32" width="0.1524" layer="91"/>
<label x="195.58" y="147.32" size="1.4" layer="95"/>
</segment>
</net>
<net name="PD2" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="AIN1@10"/>
<pinref part="J5" gate="2" pin="2"/>
<wire x1="254" y1="121.92" x2="243.84" y2="121.92" width="0.1524" layer="91"/>
<wire x1="243.84" y1="121.92" x2="236.22" y2="121.92" width="0.1524" layer="91"/>
<label x="236.22" y="121.92" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="J3" gate="G$1" pin="PD2_signal@6"/>
<wire x1="193.04" y1="142.24" x2="195.58" y2="142.24" width="0.1524" layer="91"/>
<label x="195.58" y="142.24" size="1.4" layer="95"/>
</segment>
</net>
<net name="SENSE_760" class="0">
<segment>
<pinref part="U11" gate="A" pin="-@2"/>
<pinref part="Q6" gate="G$1" pin="E@1"/>
<pinref part="R16" gate="G$1" pin="1"/>
<wire x1="121.92" y1="162.56" x2="121.92" y2="154.94" width="0.1524" layer="91"/>
<wire x1="121.92" y1="154.94" x2="121.92" y2="149.86" width="0.1524" layer="91"/>
<wire x1="121.92" y1="154.94" x2="68.58" y2="154.94" width="0.1524" layer="91"/>
<wire x1="68.58" y1="154.94" x2="68.58" y2="165.1" width="0.1524" layer="91"/>
<wire x1="68.58" y1="165.1" x2="73.66" y2="165.1" width="0.1524" layer="91"/>
<junction x="121.92" y="154.94"/>
</segment>
</net>
<net name="SENSE_850" class="0">
<segment>
<pinref part="U11" gate="B" pin="-@6"/>
<pinref part="Q7" gate="G$1" pin="E@1"/>
<pinref part="R20" gate="G$1" pin="1"/>
<wire x1="121.92" y1="101.6" x2="121.92" y2="93.98" width="0.1524" layer="91"/>
<wire x1="121.92" y1="93.98" x2="121.92" y2="88.9" width="0.1524" layer="91"/>
<wire x1="121.92" y1="93.98" x2="68.58" y2="93.98" width="0.1524" layer="91"/>
<wire x1="68.58" y1="93.98" x2="68.58" y2="104.14" width="0.1524" layer="91"/>
<wire x1="68.58" y1="104.14" x2="73.66" y2="104.14" width="0.1524" layer="91"/>
<junction x="121.92" y="93.98"/>
</segment>
</net>
<net name="SET_760" class="0">
<segment>
<pinref part="U11" gate="A" pin="+@3"/>
<pinref part="R13" gate="G$1" pin="2"/>
<pinref part="R14" gate="G$1" pin="1"/>
<wire x1="45.72" y1="170.18" x2="53.34" y2="170.18" width="0.1524" layer="91"/>
<wire x1="53.34" y1="170.18" x2="73.66" y2="170.18" width="0.1524" layer="91"/>
<wire x1="53.34" y1="170.18" x2="53.34" y2="165.1" width="0.1524" layer="91"/>
<junction x="53.34" y="170.18"/>
</segment>
</net>
<net name="SET_850" class="0">
<segment>
<pinref part="U11" gate="B" pin="+@5"/>
<pinref part="R17" gate="G$1" pin="2"/>
<pinref part="R18" gate="G$1" pin="1"/>
<wire x1="45.72" y1="109.22" x2="53.34" y2="109.22" width="0.1524" layer="91"/>
<wire x1="53.34" y1="109.22" x2="73.66" y2="109.22" width="0.1524" layer="91"/>
<wire x1="53.34" y1="109.22" x2="53.34" y2="104.14" width="0.1524" layer="91"/>
<junction x="53.34" y="109.22"/>
</segment>
</net>
<net name="SPI_MISO" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="DOUT@5"/>
<pinref part="J4" gate="5" pin="5"/>
<wire x1="254" y1="147.32" x2="243.84" y2="147.32" width="0.1524" layer="91"/>
<wire x1="243.84" y1="147.32" x2="236.22" y2="147.32" width="0.1524" layer="91"/>
<label x="236.22" y="147.32" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SPI_MOSI" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="DIN@4"/>
<pinref part="J4" gate="4" pin="4"/>
<wire x1="254" y1="152.4" x2="243.84" y2="152.4" width="0.1524" layer="91"/>
<wire x1="243.84" y1="152.4" x2="236.22" y2="152.4" width="0.1524" layer="91"/>
<label x="236.22" y="152.4" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="SPI_SCLK" class="0">
<segment>
<pinref part="U6" gate="G$1" pin="SCLK@3"/>
<pinref part="J4" gate="3" pin="3"/>
<wire x1="254" y1="157.48" x2="243.84" y2="157.48" width="0.1524" layer="91"/>
<wire x1="243.84" y1="157.48" x2="236.22" y2="157.48" width="0.1524" layer="91"/>
<label x="236.22" y="157.48" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
</nets>
</sheet>
<sheet>
<description>Optode head and temperature pod</description>
<plain>
<wire x1="3.81" y1="3.81" x2="316.23" y2="3.81" width="0.254" layer="94"/>
<wire x1="316.23" y1="3.81" x2="316.23" y2="222.25" width="0.254" layer="94"/>
<wire x1="316.23" y1="222.25" x2="3.81" y2="222.25" width="0.254" layer="94"/>
<wire x1="3.81" y1="222.25" x2="3.81" y2="3.81" width="0.254" layer="94"/>
<text x="10.16" y="39.37" size="2.54" layer="94">SepRx bench rig, optode head and temperature pod</text>
<text x="10.16" y="32.512" size="1.778" layer="94">1. All wires on this sheet come from J3 on the main board. The temperature pod hangs on the same I2C wires.</text>
<text x="10.16" y="27.432" size="1.778" layer="94">2. Leave pin 4 of the OPT101 open: R35 (1 MOhm, near) and R36 (10 MOhm, far) set the gain. Keep them and C10, C11 right at the pins.</text>
<text x="10.16" y="22.352" size="1.778" layer="94">3. I2C addresses: MPRLS 0x18, LIS3DH 0x19 (SDO to 3.3 V), TMP117 0x48 and 0x49.</text>
</plain>
<instances>
<instance part="U7A" gate="G$1" x="101.6" y="172.72" smashed="yes">
<attribute name="NAME" x="100.076" y="178.0032" size="1.4" layer="95"/>
<attribute name="VALUE" x="94.488" y="175.9712" size="1.4" layer="96"/>
</instance>
<instance part="R35" gate="G$1" x="134.62" y="162.56" smashed="yes" rot="R270">
<attribute name="NAME" x="137.922" y="163.0172" size="1.4" layer="95"/>
<attribute name="VALUE" x="137.922" y="160.7312" size="1.4" layer="96"/>
</instance>
<instance part="C10" gate="G$1" x="152.4" y="162.56" smashed="yes" rot="R270">
<attribute name="NAME" x="155.702" y="163.0172" size="1.4" layer="95"/>
<attribute name="VALUE" x="155.702" y="160.7312" size="1.4" layer="96"/>
</instance>
<instance part="C12" gate="G$1" x="55.88" y="162.56" smashed="yes" rot="R270">
<attribute name="NAME" x="59.182" y="163.0172" size="1.4" layer="95"/>
<attribute name="VALUE" x="59.182" y="160.7312" size="1.4" layer="96"/>
</instance>
<instance part="U7B" gate="G$1" x="101.6" y="116.84" smashed="yes">
<attribute name="NAME" x="100.076" y="122.1232" size="1.4" layer="95"/>
<attribute name="VALUE" x="94.488" y="120.0912" size="1.4" layer="96"/>
</instance>
<instance part="R36" gate="G$1" x="134.62" y="106.68" smashed="yes" rot="R270">
<attribute name="NAME" x="137.922" y="107.1372" size="1.4" layer="95"/>
<attribute name="VALUE" x="137.922" y="104.8512" size="1.4" layer="96"/>
</instance>
<instance part="C11" gate="G$1" x="152.4" y="106.68" smashed="yes" rot="R270">
<attribute name="NAME" x="155.702" y="107.1372" size="1.4" layer="95"/>
<attribute name="VALUE" x="155.702" y="104.8512" size="1.4" layer="96"/>
</instance>
<instance part="C13" gate="G$1" x="55.88" y="106.68" smashed="yes" rot="R270">
<attribute name="NAME" x="59.182" y="107.1372" size="1.4" layer="95"/>
<attribute name="VALUE" x="59.182" y="104.8512" size="1.4" layer="96"/>
</instance>
<instance part="D1" gate="G$1" x="35.56" y="66.04" smashed="yes">
<attribute name="NAME" x="34.544" y="69.6722" size="1.4" layer="95"/>
<attribute name="VALUE" x="32.512" y="62.5602" size="1.4" layer="96"/>
</instance>
<instance part="D2" gate="G$1" x="91.44" y="66.04" smashed="yes">
<attribute name="NAME" x="90.424" y="69.6722" size="1.4" layer="95"/>
<attribute name="VALUE" x="88.392" y="62.5602" size="1.4" layer="96"/>
</instance>
<instance part="U8" gate="G$1" x="248.92" y="172.72" smashed="yes">
<attribute name="NAME" x="247.904" y="178.0032" size="1.4" layer="95"/>
<attribute name="VALUE" x="239.268" y="175.9712" size="1.4" layer="96"/>
</instance>
<instance part="U10A" gate="G$1" x="248.92" y="132.08" smashed="yes">
<attribute name="NAME" x="246.888" y="137.3632" size="1.4" layer="95"/>
<attribute name="VALUE" x="233.68" y="135.3312" size="1.4" layer="96"/>
</instance>
<instance part="U10B" gate="G$1" x="248.92" y="91.44" smashed="yes">
<attribute name="NAME" x="246.888" y="96.7232" size="1.4" layer="95"/>
<attribute name="VALUE" x="233.172" y="94.6912" size="1.4" layer="96"/>
</instance>
</instances>
<busses>
</busses>
<nets>
<net name="+3V3" class="0">
<segment>
<pinref part="U8" gate="G$1" pin="VIN@1"/>
<wire x1="231.14" y1="172.72" x2="228.6" y2="172.72" width="0.1524" layer="91"/>
<label x="228.6" y="172.72" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U8" gate="G$1" pin="SDO@11"/>
<wire x1="231.14" y1="162.56" x2="228.6" y2="162.56" width="0.1524" layer="91"/>
<label x="228.6" y="162.56" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10A" gate="G$1" pin="VIN@1"/>
<wire x1="231.14" y1="132.08" x2="228.6" y2="132.08" width="0.1524" layer="91"/>
<label x="228.6" y="132.08" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10B" gate="G$1" pin="VIN@1"/>
<wire x1="231.14" y1="91.44" x2="228.6" y2="91.44" width="0.1524" layer="91"/>
<label x="228.6" y="91.44" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10B" gate="G$1" pin="ADDR@6"/>
<wire x1="231.14" y1="81.28" x2="228.6" y2="81.28" width="0.1524" layer="91"/>
<label x="228.6" y="81.28" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="+5V" class="0">
<segment>
<pinref part="U7A" gate="G$1" pin="VS@1"/>
<wire x1="83.82" y1="172.72" x2="81.28" y2="172.72" width="0.1524" layer="91"/>
<label x="81.28" y="172.72" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="C12" gate="G$1" pin="1"/>
<wire x1="55.88" y1="165.1" x2="55.88" y2="167.64" width="0.1524" layer="91"/>
<label x="55.88" y="167.64" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="U7B" gate="G$1" pin="VS@1"/>
<wire x1="83.82" y1="116.84" x2="81.28" y2="116.84" width="0.1524" layer="91"/>
<label x="81.28" y="116.84" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="C13" gate="G$1" pin="1"/>
<wire x1="55.88" y1="109.22" x2="55.88" y2="111.76" width="0.1524" layer="91"/>
<label x="55.88" y="111.76" size="1.4" layer="95" rot="R90"/>
</segment>
<segment>
<pinref part="D1" gate="G$1" pin="A"/>
<wire x1="33.02" y1="66.04" x2="30.48" y2="66.04" width="0.1524" layer="91"/>
<label x="30.48" y="66.04" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="D2" gate="G$1" pin="A"/>
<wire x1="88.9" y1="66.04" x2="86.36" y2="66.04" width="0.1524" layer="91"/>
<label x="86.36" y="66.04" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="GND" class="0">
<segment>
<pinref part="U7A" gate="G$1" pin="COM@8"/>
<wire x1="83.82" y1="162.56" x2="81.28" y2="162.56" width="0.1524" layer="91"/>
<label x="81.28" y="162.56" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U7A" gate="G$1" pin="-V@3"/>
<wire x1="83.82" y1="152.4" x2="81.28" y2="152.4" width="0.1524" layer="91"/>
<label x="81.28" y="152.4" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="C12" gate="G$1" pin="2"/>
<wire x1="55.88" y1="160.02" x2="55.88" y2="157.48" width="0.1524" layer="91"/>
<label x="55.88" y="157.48" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="U7B" gate="G$1" pin="COM@8"/>
<wire x1="83.82" y1="106.68" x2="81.28" y2="106.68" width="0.1524" layer="91"/>
<label x="81.28" y="106.68" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U7B" gate="G$1" pin="-V@3"/>
<wire x1="83.82" y1="96.52" x2="81.28" y2="96.52" width="0.1524" layer="91"/>
<label x="81.28" y="96.52" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="C13" gate="G$1" pin="2"/>
<wire x1="55.88" y1="104.14" x2="55.88" y2="101.6" width="0.1524" layer="91"/>
<label x="55.88" y="101.6" size="1.4" layer="95" rot="R270"/>
</segment>
<segment>
<pinref part="U8" gate="G$1" pin="GND@3"/>
<wire x1="231.14" y1="170.18" x2="228.6" y2="170.18" width="0.1524" layer="91"/>
<label x="228.6" y="170.18" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10A" gate="G$1" pin="GND@2"/>
<wire x1="231.14" y1="129.54" x2="228.6" y2="129.54" width="0.1524" layer="91"/>
<label x="228.6" y="129.54" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10A" gate="G$1" pin="ADDR@6"/>
<wire x1="231.14" y1="121.92" x2="228.6" y2="121.92" width="0.1524" layer="91"/>
<label x="228.6" y="121.92" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10B" gate="G$1" pin="GND@2"/>
<wire x1="231.14" y1="88.9" x2="228.6" y2="88.9" width="0.1524" layer="91"/>
<label x="228.6" y="88.9" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="I2C_SCL" class="0">
<segment>
<pinref part="U8" gate="G$1" pin="SCL@4"/>
<wire x1="231.14" y1="167.64" x2="228.6" y2="167.64" width="0.1524" layer="91"/>
<label x="228.6" y="167.64" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10A" gate="G$1" pin="SCL@3"/>
<wire x1="231.14" y1="127" x2="228.6" y2="127" width="0.1524" layer="91"/>
<label x="228.6" y="127" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10B" gate="G$1" pin="SCL@3"/>
<wire x1="231.14" y1="86.36" x2="228.6" y2="86.36" width="0.1524" layer="91"/>
<label x="228.6" y="86.36" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="I2C_SDA" class="0">
<segment>
<pinref part="U8" gate="G$1" pin="SDA@5"/>
<wire x1="231.14" y1="165.1" x2="228.6" y2="165.1" width="0.1524" layer="91"/>
<label x="228.6" y="165.1" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10A" gate="G$1" pin="SDA@4"/>
<wire x1="231.14" y1="124.46" x2="228.6" y2="124.46" width="0.1524" layer="91"/>
<label x="228.6" y="124.46" size="1.4" layer="95" rot="R180"/>
</segment>
<segment>
<pinref part="U10B" gate="G$1" pin="SDA@4"/>
<wire x1="231.14" y1="83.82" x2="228.6" y2="83.82" width="0.1524" layer="91"/>
<label x="228.6" y="83.82" size="1.4" layer="95" rot="R180"/>
</segment>
</net>
<net name="LED760_K" class="0">
<segment>
<pinref part="D1" gate="G$1" pin="K"/>
<wire x1="38.1" y1="66.04" x2="40.64" y2="66.04" width="0.1524" layer="91"/>
<label x="40.64" y="66.04" size="1.4" layer="95"/>
</segment>
</net>
<net name="LED850_K" class="0">
<segment>
<pinref part="D2" gate="G$1" pin="K"/>
<wire x1="93.98" y1="66.04" x2="96.52" y2="66.04" width="0.1524" layer="91"/>
<label x="96.52" y="66.04" size="1.4" layer="95"/>
</segment>
</net>
<net name="PD1" class="0">
<segment>
<pinref part="U7A" gate="G$1" pin="OUT@5"/>
<pinref part="R35" gate="G$1" pin="2"/>
<pinref part="C10" gate="G$1" pin="2"/>
<wire x1="119.38" y1="152.4" x2="134.62" y2="152.4" width="0.1524" layer="91"/>
<wire x1="134.62" y1="152.4" x2="152.4" y2="152.4" width="0.1524" layer="91"/>
<wire x1="152.4" y1="152.4" x2="170.18" y2="152.4" width="0.1524" layer="91"/>
<wire x1="134.62" y1="152.4" x2="134.62" y2="157.48" width="0.1524" layer="91"/>
<wire x1="152.4" y1="152.4" x2="152.4" y2="160.02" width="0.1524" layer="91"/>
<junction x="134.62" y="152.4"/>
<junction x="152.4" y="152.4"/>
<label x="170.18" y="152.4" size="1.4" layer="95"/>
</segment>
</net>
<net name="PD1_IN" class="0">
<segment>
<pinref part="U7A" gate="G$1" pin="-IN@2"/>
<pinref part="R35" gate="G$1" pin="1"/>
<pinref part="C10" gate="G$1" pin="1"/>
<wire x1="119.38" y1="172.72" x2="134.62" y2="172.72" width="0.1524" layer="91"/>
<wire x1="134.62" y1="172.72" x2="152.4" y2="172.72" width="0.1524" layer="91"/>
<wire x1="152.4" y1="172.72" x2="152.4" y2="165.1" width="0.1524" layer="91"/>
<wire x1="134.62" y1="172.72" x2="134.62" y2="167.64" width="0.1524" layer="91"/>
<junction x="134.62" y="172.72"/>
</segment>
</net>
<net name="PD2" class="0">
<segment>
<pinref part="U7B" gate="G$1" pin="OUT@5"/>
<pinref part="R36" gate="G$1" pin="2"/>
<pinref part="C11" gate="G$1" pin="2"/>
<wire x1="119.38" y1="96.52" x2="134.62" y2="96.52" width="0.1524" layer="91"/>
<wire x1="134.62" y1="96.52" x2="152.4" y2="96.52" width="0.1524" layer="91"/>
<wire x1="152.4" y1="96.52" x2="170.18" y2="96.52" width="0.1524" layer="91"/>
<wire x1="134.62" y1="96.52" x2="134.62" y2="101.6" width="0.1524" layer="91"/>
<wire x1="152.4" y1="96.52" x2="152.4" y2="104.14" width="0.1524" layer="91"/>
<junction x="134.62" y="96.52"/>
<junction x="152.4" y="96.52"/>
<label x="170.18" y="96.52" size="1.4" layer="95"/>
</segment>
</net>
<net name="PD2_IN" class="0">
<segment>
<pinref part="U7B" gate="G$1" pin="-IN@2"/>
<pinref part="R36" gate="G$1" pin="1"/>
<pinref part="C11" gate="G$1" pin="1"/>
<wire x1="119.38" y1="116.84" x2="134.62" y2="116.84" width="0.1524" layer="91"/>
<wire x1="134.62" y1="116.84" x2="152.4" y2="116.84" width="0.1524" layer="91"/>
<wire x1="152.4" y1="116.84" x2="152.4" y2="109.22" width="0.1524" layer="91"/>
<wire x1="134.62" y1="116.84" x2="134.62" y2="111.76" width="0.1524" layer="91"/>
<junction x="134.62" y="116.84"/>
</segment>
</net>
</nets>
</sheet>
</sheets>
</schematic>
</drawing>
</eagle>

# decker

A wireless 40-key ortholinear keyboard that sits on top of a 14" MacBook Pro's own keyboard (hence the name).

![decker on a MacBook Pro](docs/images/on-macbook.jpg)

- Unibody split, 4 x 10 keys at 19.0 mm pitch: two 5 x 4 halves with a narrow centre column for the controller and battery
- Gateron low profile 3.0 switches
- nice!nano v2 running ZMK: Bluetooth and USB, ZMK Studio, power switch
- 214 x 76 mm, two identical PCBs stacked, the second as the bottom cover, like [xiao_256](https://github.com/tungvu-wanderer/xiao_256)
- 3D-printed cover and MacBook foot bars

Status: built, with every key, USB and Bluetooth tested. Battery power is not tested yet.

| | |
|---|---|
| ![Top view](docs/images/top.jpg) | ![Side view over the MacBook keys](docs/images/side.jpg) |

## Parts

| Qty | Part |
|---|---|
| 2 | PCB, from `kicad/fab/decker-gerbers.zip` ([ordering](kicad/README.md#ordering)) |
| 1 | nice!nano v2 or a compatible board, on low-profile sockets (USB-C top 8 mm above the PCB) |
| 40 | Gateron low profile 3.0 switch |
| 40 | 1N4148 diode, DO-35 |
| 1 | SK12D07VG4 power switch |
| 1 | LiPo battery, about 20 x 25 mm |
| 40 | Keycap: [Cherry MX low profile](https://www.printables.com/model/109679-cherry-mx-low-profile-keycap), with [homing-groove remixes](https://www.printables.com/model/1951619-low-profile-keycap-with-homing-groove-cherry-mx-lp) where wanted |
| 1 | Cover, `case/build/cover.stl` |
| 2 | Foot bar, `case/build/foot_bars.stl` |
| 4 | Brass M2 female-female round standoff, Ø3.15 x 8 mm |
| 12 | M2 spacer, 1 mm thick, about Ø4 |
| 16 | M2 x 6 mm bolt, pan or low-profile head |
| 8 | Thin M2 nut, about 1.2 mm |

## Build

![Main board before the cover](docs/images/build-no-cover.jpg)

1. Solder the diodes (cathode toward the front), the switches, the nano's sockets and the power switch on one board. Trim the leads short, then plug in the nano.
2. Solder the battery leads straight into J1's two holes (+ right, − left) and cut them flush on top.
3. [Flash the firmware](zmk/README.md#flashing) and check every key.
4. Put a 1 mm spacer at each of the 12 M2 holes, between the two boards.
5. At the 8 holes between the switches, bolt through both boards from below, with a thin nut on top.
6. At the 4 centre holes, bolt from below into a standoff.
7. Set the cover over the standoffs and bolt it from above.
8. Glue the foot bars under the bottom board with CA, under the outermost key columns.

| | |
|---|---|
| ![Underside with bolts and foot bars](docs/images/underside.jpg) | ![USB end of the cover](docs/images/usb-end.jpg) |

PLA feet are hard: a layer of thin tape on the contact face protects the MacBook.

## Repository

| Path | What |
|---|---|
| [`kicad/`](kicad/README.md) | KiCad project and fabrication files; board, routing, footprints, 3D models |
| `kicad-libraries/` | decker's symbols, footprints and 3D models |
| [`case/`](case/README.md) | printed parts (CadQuery) and the assembly check |
| [`zmk/`](zmk/README.md) | firmware: keymap, flashing, pinout, bench test |
| `scripts/` | generate the schematic, board, routing, footprints and models; assembly check |
| `assembly/decker.step` | the whole keyboard, for viewing |
| `.github/workflows/build.yml` | builds the firmware on push |

## License

Copyright (c) 2026 Tung Vu. Licensed under [CC BY-SA 4.0](LICENSE).

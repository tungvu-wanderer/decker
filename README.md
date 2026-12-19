# decker

A wireless 40-key ortholinear keyboard that sits on top of a 14" MacBook Pro's own keyboard (hence the name).

![decker on a MacBook Pro](docs/images/on-macbook.jpg)

- Unibody split, 4 x 10 keys at 19.0 mm pitch: two 5 x 4 halves with a narrow centre column for the controller and battery
- Gateron low profile 3.0 switches
- nice!nano v2 running ZMK: Bluetooth and USB, ZMK Studio, power switch
- 214 x 76 mm, one PCB; the feet end 5.0 mm below the PCB's underside
- 3D-printed cover and bottom plate; the plate's feet rest on the MacBook's key rows

Status: built and in use on battery, with every key, USB, Bluetooth and charging tested.

![Side view over the MacBook keys](docs/images/side.jpg)

## Parts

| Qty | Part |
|---|---|
| 1 | PCB, from `kicad/fab/decker-gerbers.zip` ([ordering](kicad/README.md#ordering)) |
| 1 | nice!nano v2 or a compatible board, on low-profile sockets (USB-C top 8 mm above the PCB) |
| 40 | Gateron low profile 3.0 switch |
| 40 | 1N4148 diode, DO-35 |
| 1 | SK12D07VG4 power switch |
| 1 | LiPo battery, about 20 x 25 mm |
| 40 | Keycap: [Cherry MX low profile](https://www.printables.com/model/109679-cherry-mx-low-profile-keycap), with [homing-groove remixes](https://www.printables.com/model/1951619-low-profile-keycap-with-homing-groove-cherry-mx-lp) where wanted |
| 1 | Bottom plate, `case/build/plate.stl` ([print notes](case/README.md#bottom-plate)) |
| 1 | Cover, `case/build/cover.stl` |
| 8 | M2 x 6 mm flat-head bolt (head Ø4.0 x 1.0 mm), for the 8 holes between the switches |
| 4 | M2 x 8 mm flat-head bolt, same head, for the 4 cover pillars |
| 12 | Thin M2 nut, 1.2 mm (8 on the PCB between the switches, 4 in the cover's pillars) |

## Build

![Main board before the cover](docs/images/build-no-cover.jpg)

1. Solder the diodes (cathode toward the front), the switches, the nano's sockets and the power switch on one board. Trim the leads short, then plug in the nano.
2. Solder the battery leads straight into J1's two holes (+ right, − left) and cut them flush on top.
3. [Flash the firmware](zmk/README.md#flashing) and check every key.
4. Lay the plate on the underside of the board, pockets against the PCB, feet facing out.
5. With the cover upside down, slide a thin nut into each of its 4 pillar slots, from the end nearest the USB opening.
6. At the 8 holes between the switches, bolt from the plate's side with the 6 mm bolts, and a thin nut on top.
7. Set the cover on the board and, from the plate's side, bolt the 4 centre holes up into the cover's nuts with the 8 mm bolts. No screw heads show on top.

![Underside](docs/images/underside.jpg)

## Repository

| Path | What |
|---|---|
| [`kicad/`](kicad/README.md) | KiCad project and fabrication files; board, routing, footprints, 3D models |
| `kicad-libraries/` | decker's symbols, footprints and 3D models |
| [`case/`](case/README.md) | printed parts (CadQuery): bottom plate, cover; the assembly check |
| [`zmk/`](zmk/README.md) | firmware: keymap, flashing, pinout, bench test |
| `scripts/` | generate the schematic, board, routing, footprints and models; assembly check |
| `assembly/decker_plate.step` | the whole keyboard, for viewing (`decker.step`: the second-PCB alternative) |
| `.github/workflows/build.yml` | builds the firmware on push |

## License

Copyright (c) 2026 Tung Vu. Licensed under [CC BY-SA 4.0](LICENSE).

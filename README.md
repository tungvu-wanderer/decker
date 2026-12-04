# decker

Unibody split ortholinear keyboard, 4 x 10 keys, built to sit on top of a 14" MacBook Pro's own keyboard (hence the name).

- 19.0 mm pitch, two 5 x 4 halves with a narrow centre column for the controller and battery
- Gateron low profile 3.0 switches (MX pin layout, larger centre post)
- nice!nano v2 on sockets, LiPo battery next to it, power switch
- Two identical PCBs stacked, one carrying the parts and one as the bottom cover, like [xiao_256](https://github.com/vuanhtung/xiao_256)
- 3D-printed cover over the controller and battery, and printed foot bars glued under the bottom PCB (foot geometry from banime40-case, tested on the MacBook)

Status: firmware and pin plan first, to bench-test the controllers. PCB and printed parts come next.

## Repository

| Path | What |
|---|---|
| `zmk/config/` | ZMK config: `west.yml` (ZMK v0.3), the `decker` shield and keymap |
| `zmk/build.sh` | firmware build, shared by CI and local builds |
| `.github/workflows/build.yml` | builds the firmware on push; the `.uf2` is in the run's `firmware` artifact |

## Pinout

nice!nano v2 has 2 x 13 pins: a Pro Micro's 2 x 12 plus one more row at the USB end (B− and B+). Seen from the component side, USB at the back edge of the keyboard:

```
                 ┌──── USB-C ────┐
          B−     │               │  B+          battery + (from the power switch)
  R0      D1     │               │  RAW         same net as B+
  R1      D0     │               │  GND
          GND    │               │  RST
          GND    │               │  VCC         unused
  R2      D2     │               │  D21   C9
  R3      D3     │               │  D20   C8
  C0      D4     │               │  D19   C7
  C1      D5     │               │  D18   C6
  C2      D6     │               │  D15   C5
  C3      D7     │               │  D14   spare
  C4      D8     │               │  D16   unused (NFC)
  spare   D9     │               │  D10   unused (NFC)
                 └───────────────┘
```

| Role | Pin | nRF | | Role | Pin | nRF |
|---|---|---|---|---|---|---|
| R0 | D1 | P0.06 | | C5 | D15 | P1.13 |
| R1 | D0 | P0.08 | | C6 | D18 | P1.15 |
| R2 | D2 | P0.17 | | C7 | D19 | P0.02 |
| R3 | D3 | P0.20 | | C8 | D20 | P0.29 |
| C0 | D4 | P0.22 | | C9 | D21 | P0.31 |
| C1 | D5 | P0.24 | | spare | D9 | P1.06 |
| C2 | D6 | P1.00 | | spare | D14 | P1.11 |
| C3 | D7 | P0.11 | | unused | D10, D16 | P0.09, P0.10 (NFC) |
| C4 | D8 | P1.04 | | | | |

- Matrix: 4 rows x 10 columns, `col2row` (diode anode on the column, cathode on the row; rows pulled down).
- Columns run left to right: C0-C4 the left half, C5-C9 the right half.
- D10 and D16 are the NFC pins, which ZMK v0.3 does not switch to GPIO on the nice!nano v2, so they stay unused.
- Battery: battery + → power switch → B+, battery − → B−.
- Pin map source: ZMK v0.3 `app/boards/arm/nice_nano/arduino_pro_micro_pins.dtsi`.
- Pins may still be swapped while routing the PCB; `zmk/config/boards/shields/decker/decker.overlay` follows the final routing.

## Bench test (bare nice!nano)

The firmware currently ships a test keymap: every matrix position types a different character.

```
        C0 C1 C2 C3 C4 | C5 C6 C7 C8 C9
  R0     q  w  e  r  t |  y  u  i  o  p
  R1     a  s  d  f  g |  h  j  k  l  ;
  R2     z  x  c  v  b |  n  m  ,  .  /
  R3     1  2  3  4  5 |  6  7  8  9  0
```

Touch a column pin to a row pin with a jumper wire; with one pair at a time no diode is needed. Never short two column pins together: they are driven outputs.

| Step | What | Pass if |
|---|---|---|
| 1 | Double-tap RST to GND, copy `decker-nice_nano_v2-zmk.uf2` onto the `NICENANO` drive | the Mac sees a keyboard |
| 2 | Ten shorts, each pin used at least once: C0-R0, C1-R1, C2-R2, C3-R3, C4-R0, C5-R1, C6-R2, C7-R3, C8-R0, C9-R1 | types `q s c 4 t h m 8 o l` |
| 3 | Optional: all 40 positions | the grid above |
| 4 | Unplug USB, connect a battery to B+ / B−, pair over Bluetooth | pairs, battery level shows on the Mac, step 2 still works |
| 5 | Plug USB back in with the battery connected | charging LED on |

## Firmware

Built by GitHub Actions on push, in ZMK's build image. ZMK Studio is enabled (USB).

ZMK's reusable workflow can't build from a nested config folder, so `zmk/build.sh` copies `zmk/config` into a separate west workspace and builds there. The same script builds locally, from the repository root:

    docker run --rm -v "$PWD:/repo" -v decker-zmk-ws:/ws -e ZMK_WS=/ws \
      zmkfirmware/zmk-build-arm:stable /repo/zmk/build.sh /repo/zmk/build

The `decker-zmk-ws` volume keeps the west workspace between runs. The `.uf2` lands in `zmk/build/`.

## License

Copyright (c) 2026 Tung Vu. Licensed under [CC BY-SA 4.0](LICENSE).

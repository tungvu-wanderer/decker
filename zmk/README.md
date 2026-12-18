# Firmware

ZMK v0.3. `config/` holds the `decker` shield and keymap; `build.sh` builds it, in CI and locally.

## Keymap

`config/boards/shields/decker/decker.keymap` has three layers, with 200 ms hold-taps (`balanced`: a key pressed and released inside the tap decides for the hold). `a/b` is tap `a`, hold `b`; `▽` passes through to the base layer.

Base:

```
 Q       W        E        R     T      |   Y       U     I     O     P
 A       S        D        F     G      |   H       J     K     L     ;
 Z/Sft   X        C        V     B      |   N       M     ,     .     //Sft
 Tab/Fn1 Esc/Ctl  Bsp/Alt  Cmd   Spc    |   Bsp     Fn1   Fn2   Ctl   Enter
```

Fn1 (hold Tab, or the right thumb key):

```
 1     2     3     4     5        |   6      7      8      9      0
 ←     ↓     ↑     →     =        |   ⌥←     ⌘←     ⌘→     ⌥→     \
 ▽     MClk  [     ]     -        |   `      '      ▽      ▽      ▽
 ▽     ▽     ▽     ▽     Enter    |   Del    ▽      ▽      ▽      ▽
```

Fn2:

```
 Boot  ▽     ⇧⌘3   ⇧⌘4   ⇧⌘5      |   ▽        ▽       ▽      ▽      ▽
 Bri-  Bri+  ⌃↓    ⌃↑    Prev     |   Play     Next    Mute   Vol-   Vol+
 BT1   BT2   BT3   ▽     ▽        |   USB/BT   ▽       ▽      BTclr  Studio
 ▽     ▽     ▽     ▽     ▽        |   ▽        ▽       ▽      ▽      ▽
```

There is no reset button: `Boot` (Fn2 + Q) starts the bootloader. The keyboard sleeps after 30 minutes idle (`zmk/config/decker.conf`).

## Flashing

Download the `firmware` artifact from the latest [Build firmware](../../../actions/workflows/build.yml) run, start the bootloader, and copy `decker-nice_nano_v2-zmk.uf2` onto the `NICENANO` drive. On a bare nano, or the first time, double-tap RST to GND; after that use `Boot`.

## Building

Built by GitHub Actions on push, in ZMK's build image. ZMK Studio is enabled (USB).

ZMK's reusable workflow can't build from a nested config folder, so `zmk/build.sh` copies `zmk/config` into a separate west workspace and builds there. The same script builds locally, from the repository root:

    docker run --rm -v "$PWD:/repo" -v decker-zmk-ws:/ws -e ZMK_WS=/ws \
      zmkfirmware/zmk-build-arm:stable /repo/zmk/build.sh /repo/zmk/build

The `decker-zmk-ws` volume keeps the west workspace between runs. The `.uf2` lands in `zmk/build/`.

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
- Battery: battery + → J1 → power switch → B+, battery − → J1 → B−.
- Pin map source: ZMK v0.3 `app/boards/arm/nice_nano/arduino_pro_micro_pins.dtsi`.
- The same pins are set in `config/boards/shields/decker/decker.overlay`.

## Bench test (bare nice!nano)

This needs the test keymap, where every matrix position types a different character, in place of the real one. It is in git history:

```
# from the repository root
git show 5be3f17:zmk/config/boards/shields/decker/decker.keymap > zmk/config/boards/shields/decker/decker.keymap
```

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

# First checks for a used Ender 3

> **Not yet run on a real printer.** The files were checked against Marlin's command documentation and played on our pretend printer.

These checks tell you whether a used Ender 3 is good enough to convert. Nothing gets hot, and it doesn't need to print. Allow about 20 minutes. Do them **before** you take the printer apart, or before you pay for it if the seller agrees.

These checks wait until there is a candidate printer. Don't buy a printer just to start them. A printer that prints badly can still be used, because lab parts are printed on a Bambu Lab P1S. The Ender is only the motion platform.

They're written for an **Ender 3 Pro with a 4.2.2 or 4.2.7 board**. Differences for the Ender 3 and V2 are at the end.

## Bring

- A microSD card, 32 GB or smaller, formatted as FAT32, with the three files from the [`checks`](../checks) folder copied to its top level
- A ruler, a pen and some tape
- Optional: a laptop with this project installed ([how](ender-3-code.md#try-the-demo-no-printer-needed)) and a USB cable that carries data

## When to stop

**Turn the power switch off straight away** if you hear grinding or loud repeated clicking, a motor keeps pushing after it hits something, a move goes the wrong way, or you see smoke, sparks or a hot smell. The "Stop print" menu is slower than the switch.

## 1. Look before you plug it in

- The mains cable and socket aren't cracked, and no bare wire shows.
- The yellow plug between the power supply and the frame isn't brown or melted.
- The red voltage switch on the power supply matches your country: 115 in the US, 230 in most others.
- The head and bed slide freely by hand, and the frame doesn't wobble.
- No filament is loaded. If some is stuck in the extruder, skip check 3. Don't pull hard.

## 2. Turn it on and read the temperatures

Let the printer cool fully first. The screen should show **both the nozzle and the bed at about room temperature**, 15–30 °C, with the targets at 0.

| Screen shows | Likely meaning |
|---|---|
| 0 °C or a negative number | That sensor is unplugged or broken |
| Very high number, or MAXTEMP | The sensor's wires are touching each other |
| MINTEMP | A sensor is unplugged or broken |
| Blank or frozen | Board or screen problem |

**No error isn't proof that the sensors work.** In the firmware we read, an unplugged sensor only raises MINTEMP once that heater is turned on. Read the numbers. A bad sensor is usually a cheap part to replace, so use it to bargain, but don't convert the printer until it's fixed.

If the printer offers to resume an old print, say **no**.

## 3. Find the board and firmware

- **USB port:** micro-USB almost certainly means a newer 4.2.x board, which is what you want. Mini-USB means an older 1.1.x board.
- **Firmware:** look for "About printer" or "Info" on the screen and write down the version.
- **To be sure:** unplug the printer, open the electronics box and read the number printed on the board under the Creality logo. Also note the letter written on the SD card slot, which shows [which motor driver chips it has](https://th3dstudio.com/support/help-guides/article/creality-v4-2-x-board-driver-codes/).

Either 4.2.2 or 4.2.7 is fine. Don't install new firmware yet: the two boards need different files, and nothing in this project needs a firmware change.

## 4. Homing: `1-home.gcode`

Clear the bed and keep a hand near the power switch. Choose the file from the "Print from SD" menu. It takes a minute or two.

**You should see:** the head goes left and clicks its switch. The bed goes to the back and clicks. The head goes down and clicks. Then it rises 10 mm.

**Turn it off if** any part hits the end and keeps pushing, or if the nozzle reaches the bed before the switch clicks. The usual cause is a loose plug or a switch out of place. Don't run the next file until this one works.

## 5. Movement: `2-move.gcode`

It takes about 3 minutes and pauses so you can measure. Put tape beside the head, bed and frame, and mark where each one starts.

| Move | Should be | Then |
|---|---|---|
| Head goes right | 100 mm | Goes 100 mm more, then all the way back |
| Bed comes toward the front | 100 mm | Goes 100 mm more, then all the way back |
| Head goes up | 100 mm | Goes back down |

Within 1 mm by ruler is good. At the end it homes again and should click in the same places.

**Turn it off if** something goes the opposite way or hits the frame. A printer that has been given the wrong firmware can move backward.

## 6. Extruder motor: `3-extruder-motor.gcode`

**Take the filament out first.** Put a pen mark on the extruder's gear or knob, at the left end of the crossbar. The file waits 10 seconds, then turns the motor one full turn, back, and repeats.

- **One full turn each way:** good. The board also uses the step size our slide settings assume.
- **Half a turn or two turns:** the motor works, but this board uses a different step size. Write it down. You'll correct `steps_per_mm` when you measure the slide.
- **Buzzes or twitches:** a loose plug, a broken wire or a bad driver.
- **Nothing moves:** the same causes, or this firmware refuses to turn a cold extruder. The laptop check can tell you more.

This check matters most: the extruder's motor output will drive the slide that presses the pipette.

**Turn the printer off and on again afterward.** That clears the temporary settings.

## 7. Optional: laptop check

Find the port name in Device Manager on Windows (such as `COM3`), or with `ls /dev/cu.*` on a Mac. Then run:

```
python -m berrylab check --port COM3
```

Nothing moves. It shows the firmware, the three end switches and both temperatures. Move the head and bed away from the ends, then run it while holding each switch down by hand. That switch should change from `open` to `TRIGGERED`.

## Buy it or not

| Result | Suggestion |
|---|---|
| Everything passes | Good to convert |
| One sensor, switch or cable is bad | Fine at a lower price |
| Nozzle clogged, bed scratched or prints badly | Doesn't matter; we don't print with it |
| One of the four motor outputs is dead | Needs a new board, so pass unless it's very cheap |
| Damaged mains wiring or power supply | Pass |

## After you remove the hot end

- **Unplug the nozzle heater** from the board.
- **Keep both temperature sensors plugged in.** Leave the nozzle sensor on its wires, cover its bare end so the wires can't touch metal or each other, and fix it somewhere dry. If it's missing, the firmware may stop with an error.
- **Keep all three end switches plugged in.** Without them the printer can't find its position.
- The fans can stay plugged in. The one that cools the board must keep working.

## Other models

- **Ender 3 (original).** The same checks apply. Many have an older 1.1.x board with a mini-USB port. It may work as it is, but it's harder to update. Look closely at the yellow power plug, because owners of early units reported bad ones.
- **Ender 3 V2.** The same files and distances apply. It has a color screen with different menus, a glass bed, and a 4.2.2 board from the factory.

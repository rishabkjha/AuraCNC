# Old code: first gyro-mirror laser engraver (Anvaya, SIH 2025)

This is the first version of the AuraCNC hardware, built as "Anvaya" for Smart India Hackathon 2025. A laser is steered by two stepper-driven mirrors (X and Y), and the image to engrave is turned into short G-code lines that the microcontroller firmware runs.

It is kept here for reference. The current AuraCNC pipeline is described in the main [README](../../README.md).

| Folder | What is in it |
|---|---|
| `firmware/anvaya_ard_code.ino` | Arduino firmware (AccelStepper). Homes both mirrors, reads G-code over serial (G0 to G3, G28, M3, M5; it answers `OK` after each), and converts X/Y targets to mirror angles. Commands are at most 20 characters (`INPUT_SIZE`). |
| `desktop_app/` | Java Swing app (`MainGUI`, `GcodeCreator`, NetBeans `.form` files). Picks an image, makes G-code and streams it over serial with jSerialComm. |
| `scripts/img.py` | Converts a black-and-white image into compact G-code for this firmware. |
| `scripts/gcode_creator.py` | Image to G-code with OpenCV, scaled to a chosen width in mm. |
| `scripts/print.py` | Streams a `.gcode` file to the board over serial and waits for `OK` after each line. Set `PORT` and `FILE` at the top before running. |

## Running it

1. Flash `firmware/anvaya_ard_code.ino` with the Arduino IDE and the AccelStepper library.
2. Tune `homePosX` and `homePosY` so the mirrors sit at 45 degrees after homing.
3. Make G-code from an image with `scripts/img.py` or `scripts/gcode_creator.py`.
4. Send it with `scripts/print.py` (needs `pyserial`), or use the Java desktop app.

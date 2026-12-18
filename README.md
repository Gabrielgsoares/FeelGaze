# FeelGaze

🌐 **English** | [Português](README.pt-BR.md)

**Control your computer with your eyes and mouth, no hands needed.**

FeelGaze is assistive technology for people with severe motor impairments. It only needs the computer's webcam: your gaze moves the cursor, and opening your mouth turns clicking on or off.

> Created as an undergraduate thesis (TCC) project and presented at FEMIC. Still in testing.

---

## How it works

1. **Calibration**: the first time, FeelGaze shows 9 dots on the screen, one at a time. You look at each dot and the program learns how your eyes move. It takes about 20 seconds.
2. **Cursor**: from then on, the cursor goes where you look.
3. **Click**: open your mouth briefly to turn clicking on. With clicking on, a blue ring appears around the cursor when you hold your gaze still; when the ring fills, FeelGaze clicks.

| What the user does | What happens |
|---|---|
| Look at a spot on the screen | The cursor goes there |
| Open your mouth (for half a second) | Turns clicking on or off (with a sound) |
| Hold your gaze still | The ring fills and FeelGaze clicks there |
| Blink | The cursor stays put |
| Look at the top-right corner (with clicking on) | Opens the settings window |

A label in the corner of the screen shows whether clicking is **ON** or **OFF**, and warns when your face is not visible to the camera.

### Modes: eyes or head

- **Eyes** (default): the cursor follows your gaze. It measures the iris position relative to the eye corners, so moving your head sideways does not move the cursor.
- **Head**: the cursor follows where your nose points. More stable, good for people who can move their head a little. During calibration, actually turn your head toward each dot (not just your eyes).

Each mode has its own calibration.

### Keys (with the camera window focused)

| Key | What it does |
|---|---|
| `Q` or `Esc` | Quits FeelGaze |
| `C` | Calibrates again |
| `Space` | Pauses or resumes cursor control |

The keys are for a caregiver. A person using only their eyes can do everything from the settings window, including recalibrating and quitting.

### Settings window

Large buttons, designed to be clicked with your eyes: eyes or head mode, cursor speed, dwell time, click tolerance, cursor smoothness, mouth sensitivity, sounds, **Calibrate again** and **Quit FeelGaze**.

Preferences are saved in `settings/config.json` and the calibration in `settings/calibration.json`.

## Technologies

- **Python**: core logic
- **MediaPipe Face Landmarker**: finds 478 face points, including the irises
- **OpenCV**: reads the webcam and draws the calibration screen
- **PyAutoGUI**: moves the cursor and clicks
- **PyQt5**: settings window
- **Electron**: on-screen label and dwell-click ring

## Requirements

- macOS (only tested on Mac for now)
- Python 3.10 or newer
- Node.js 18 or newer (for the on-screen label)
- A webcam

## Installation

```bash
git clone https://github.com/Gabrielgsoares/FeelGaze.git
cd FeelGaze
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd overlay && npm install && cd ..
```

## Usage

```bash
python src/tracking.py
```

The first time, macOS asks for two permissions for Terminal (or whichever app you run the code from). Allow both in **System Settings → Privacy & Security**:

- **Camera**: to see your face.
- **Accessibility**: to move the cursor and click. FeelGaze warns in the Terminal if it is missing.

Tips: light facing you (no window behind you), sit about 50 cm from the screen, and recalibrate if you change position a lot.

## Tests

The tests check FeelGaze's logic (calibration, cursor filter, clicking, settings) without a camera:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

They also run automatically on GitHub for every pull request.

## Known limitations

- Accuracy depends on the webcam and lighting. With a regular webcam you can hit medium and large buttons; very small icons are still hard.
- There is no Mac `.app` yet; for now FeelGaze runs from Python.
- Uses the main screen only.

## Roadmap

- [x] Gaze calibration
- [ ] Mac app (`.app`)
- [ ] Windows support

## Author

**Gabriel Gonçalves Soares**

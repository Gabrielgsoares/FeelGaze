# FeelGaze

🌐 **English** | [Português](README.pt-BR.md)

**Control your computer with your eyes and mouth, no hands needed.**

FeelGaze is assistive technology for people with severe motor impairments. It only needs the computer's webcam: eye movement moves the cursor, and opening your mouth turns clicking on or off.

> Created as an undergraduate thesis (TCC) project and presented at FEMIC. Still in testing.

---

## How it works

| What the user does | What happens |
|---|---|
| Move your eyes | The mouse cursor follows |
| Open your mouth | Turns automatic clicking on or off |
| Hold your gaze on one spot | After the dwell time, FeelGaze clicks there |
| Look at the top-right corner for 3 seconds | Opens the settings window (with clicking on) |
| Press `q` in the camera window | Quits the program |

A small label in the corner of the screen shows whether clicking is **ON** or **OFF**.

In the settings window you can change:

- **Sensitivity**: how far the cursor moves for each eye movement.
- **Dwell time**: how long you need to look at a spot before it is clicked.

Preferences are saved in `settings/config.json`.

## Technologies

- **Python**: core logic
- **MediaPipe Face Mesh**: finds the face, eyes and mouth in the camera image
- **OpenCV**: reads the webcam
- **PyAutoGUI**: moves the cursor and clicks
- **PyQt5**: settings window and progress indicator
- **Electron**: on-screen label showing whether clicking is on

## Requirements

- macOS (Mac only for now)
- Python 3.10 or newer
- Node.js 18 or newer (for the on-screen label)
- A webcam

## Installation

1. Download the project:

   ```bash
   git clone https://github.com/Gabrielgsoares/FeelGaze.git
   cd FeelGaze
   ```

2. Create and activate a Python virtual environment:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install the Python dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Install the on-screen label's dependencies (Electron):

   ```bash
   cd overlay
   npm install
   cd ..
   ```

## Usage

```bash
python src/tracking.py
```

The first time, macOS will ask for two permissions for Terminal (or whichever app you use to run the code). Allow both in **System Settings → Privacy & Security**:

- **Camera**: to see your face.
- **Accessibility**: to move the cursor and click.

## Project structure

```
FeelGaze/
├── src/
│   ├── tracking.py          # Main program: camera, eyes, mouth and clicking
│   ├── settings_window.py   # Settings window (sensitivity and dwell time)
│   └── menu_indicator.py    # Progress ring shown while opening settings
├── overlay/                 # On-screen "click ON/OFF" label (Electron)
│   ├── main.js
│   ├── index.html
│   └── package.json
├── settings/                # User preferences (created when you use the program)
├── requirements.txt         # Python dependencies
├── README.md                # This file (English)
└── README.pt-BR.md          # Portuguese version
```

## Known limitations

- The cursor follows the eye's position in the camera image, so head movement also moves the cursor. A calibration step is planned.
- There is no Mac `.app` yet: packaging runs into MediaPipe limitations. For now, FeelGaze runs directly with Python.
- Only tested on macOS.

## Roadmap

- [ ] Gaze calibration
- [ ] Mac app (`.app`)
- [ ] Windows support

## Author

**Gabriel Gonçalves Soares**

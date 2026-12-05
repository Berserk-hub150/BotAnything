# Screenshot-based bots (experimental)

Use this adapter with your own local applications or games you have permission to automate. It uses OpenCV template matching on a manually configured primary-screen region. No process memory access or anti-cheat bypass is used.

Install optional dependencies:

    python -m pip install -e ".[desktop]"

Copy examples/desktop/rules.json to a new directory. Capture your own small template images from the authorized target application and put them beside the JSON. The example image names are placeholders, not bundled assets. Set region to the app's coordinates and dimensions. Each rule maps a template match to a click or an allowlisted keypress; rules are evaluated in order.

Preview detections without sending input:

    python -m botanything.desktop path/to/rules.json --steps 100

After verifying the detected coordinates, enable input:

    python -m botanything.desktop path/to/rules.json --execute

Type RUN to confirm. Focus the target application during the countdown. Stop with Ctrl+C or the PyAutoGUI corner failsafe. The runner is bounded, uses cooldowns, and defaults to no input. Do not use it to enter sensitive information or in competitive games. Coordinates may require adjustment for display scaling. The adapter does not track window focus, so keep the intended application foregrounded and do not leave it unattended.

This is generic template-based automation, not a fully autonomous universal game solver. Fast games such as Geometry Dash may require predictive tracking and a dedicated timing adapter.

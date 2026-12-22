# Audient EVO Control GUI for Linux

![Audient EVO Control GUI](screenshots/evo4-gui.png)

A lightweight, dark-mode desktop mixer and preamp controller for **Audient EVO 4** and **EVO 8** USB audio interfaces on Linux (tested on Zorin OS / Ubuntu).

## Features
- **Auto-Detects EVO 4 & EVO 8** (plus built-in offline Demo preview modes)
- **Live Hardware Sync** when turning the physical dial or pressing buttons on the interface
- **Real-Time Peak Level Meters** for all mic/line inputs and stereo loopback output
- **Stereo Channel Linking (`1+2` / `3+4`)** with independent `+48V` phantom power per channel
- **Loopback / Artist Mixer** with automatic stereo L/R panning when linked
- **Hover-Scroll Sliders** and keyboard arrow control
- **Custom `.json` Presets** with dedicated `Load Default` support per device

## Prerequisites
This GUI uses the kernel module and `EVOController` backend from **vanzaho/audient-evo-py** on GitHub (`https://github.com/vanzaho/audient-evo-py`). Make sure you have installed its kernel module (`kmod/install.sh`) and added your user to the `audio` group first so `/dev/evo4` or `/dev/evo8` is accessible.

## Installation
```bash
git clone https://github.com/thegingsta-ux/audient-evo-gui.git
cd audient-evo-gui
./install.sh
```

## License
Released under the [MIT License](LICENSE).

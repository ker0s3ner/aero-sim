# AeroSim

A native macOS paper-aircraft flight simulator. The interface uses AppKit through a small Objective-C++ adapter, and the flight model is a standalone C++17 library. The app has no Python runtime or Python package dependencies.

## Features

- Edit the aircraft outline by dragging control points.
- Set paper mass, launch speed and angle, temperature, pressure, and wind.
- Run one flight or a 10-flight batch and review distance, peak height, and flight time.
- View the altitude profile.
- Load and save aircraft design JSON files.

## Build on macOS

Install Xcode Command Line Tools and CMake 3.20 or newer, then run:

```sh
./scripts/build_macos.sh
```

This creates `dist/AeroSim.app` with universal2 executables for Apple Silicon (`arm64`) and Intel (`x86_64`). Build a single architecture with:

```sh
./scripts/build_macos.sh arm64
./scripts/build_macos.sh x86_64
```

The app uses only macOS AppKit and the C++ standard library. CMake build files are kept under `build/macos-<architecture>/`.

## Project layout

- `src/macos_app.mm` — native interface, chart, outline editor, and JSON design handling
- `native/include/aerosim/flight_model.hpp`, `src/flight_model.cpp` — C++ flight engine
- `CMakeLists.txt` — native app and library targets
- `macos/Info.plist` — app bundle metadata
- `scripts/build_macos.sh` — universal2 or per-architecture build

The app saves designs as JSON with `formatVersion`, `outline`, and `aircraft` fields. It can load the repository's earlier point-array JSON designs. Legacy `.pkl` files are not read by the native app.

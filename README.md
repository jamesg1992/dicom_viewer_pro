# DICOM Viewer Pro

[![Release](https://img.shields.io/badge/release-v2.1.0-2ea44f?logo=github)](https://github.com/jamesg1992/dicom_viewer_pro/releases)
[![Platform](https://img.shields.io/badge/platform-Windows-0078d7?logo=windows)](https://github.com/jamesg1992/dicom_viewer_pro/releases)
[![Python](https://img.shields.io/badge/python-3.13-blue?logo=python)](https://www.python.org)
[![License](https://img.shields.io/badge/license-MIT-lightgrey?logo=opensource)](LICENSE)
[![Last Commit](https://img.shields.io/github/last-commit/jamesg1992/dicom_viewer_pro?logo=git)](https://github.com/jamesg1992/dicom_viewer_pro)

Modern DICOM viewer for Windows, rewritten from scratch on PySide6: multi-viewport layouts, measurement/annotation tools, light/dark theme, bulk exports, professional PDF reports, and an optional AI-assisted report draft.

## Download
Download the Windows installer (`DICOM_Viewer_Pro_Setup_x.y.z.exe`) from the **[Releases](https://github.com/jamesg1992/dicom_viewer_pro/releases)** page.

## Features
- Open single DICOM files, folders, and ZIP archives, with thumbnail previews and filters by patient name, ID, study period, and modality (CT, MR, CR, DR, US, etc.)
- Windowing (right mouse), pan (left mouse), and zoom (mouse wheel), with smooth-zoom and grayscale-invert options
- Multi-viewport layouts: 1, 2, or 4 images side by side
- Measurement tools: distance, rectangular area, and free-form annotation, each with its own color; delete a single measurement or clear all
- Light and dark theme, switchable at any time
- Bulk export of a whole series to JPG/DICOM
- Single-image export to JPG or PNG (both with measurements/annotations burned in) or DICOM, with the filename pre-filled from the patient's name
- Report builder ("Crea referto"): pick images, write findings, and export a professional PDF with patient data, embedded images (with measurements burned in), and a colored list of measurements/annotations
- Optional AI-assisted report drafting (Claude, ChatGPT, or Gemini — your choice of service and model): generates a draft from the study context and your own notes for you to review and correct; never replaces the clinician's judgment. Your own API key is entered in Preferences and stored only on your machine
- DICOM RT Structure Set (RTSTRUCT) support: loaded structures are overlaid as colored contours on the matching slice, each one individually shown/hidden from the "Strutture RT" panel
- Recently opened folders are remembered under File > "Apri recenti" for quick reopening

## Installation
1. Download the installer from the **[Releases](https://github.com/jamesg1992/dicom_viewer_pro/releases)** page.
2. Run `DICOM_Viewer_Pro_Setup_x.y.z.exe` and follow the setup wizard (Start Menu shortcut, optional Desktop shortcut).
3. Launch "DICOM Viewer Pro" from the Start Menu or Desktop.

The app can be removed cleanly at any time from Windows Settings > Apps.

## Quick Usage Guide
- **Left mouse**: pan image
- **Mouse wheel**: zoom in/out
- **Right mouse**: windowing (WW/WC)
- **Measurements**: select "Distanza", "Area" or "Annotazione" from the toolbar, then drag (or click, for annotations) on the image
- **Crea referto**: pick the open viewports to include, write your findings, optionally click "Assisti con AI" for a draft, then "Genera PDF..."

## Technical Notes
- Built with Python 3.13 and PySide6 (Qt for Python)
- Uses: pydicom, numpy, Pillow, fpdf2, requests

## Roadmap

### Future Enhancements
- Network DICOM (DICOMweb)
- Plugin system for custom filters
- Mobile viewer companion app

## Reporting Issues
Open an issue if you find bugs or want to suggest improvements.

## License
Open source project under the MIT License. See the `LICENSE` file in this repository.

## Acknowledgments
Built with open source components:
- Python
- PySide6 (Qt for Python)
- pydicom
- numpy
- Pillow
- fpdf2
- requests

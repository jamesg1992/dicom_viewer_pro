#!/bin/sh
# Builds the Linux x86_64 AppImage in Docker and copies it to installer_output/.
# Run from the project root: build_scripts/linux/build.sh
set -e
PROJECT_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_ROOT"

VERSION="$(python3 -c "import sys; sys.path.insert(0, '.'); from app.version import __version__; print(__version__)" 2>/dev/null || true)"
if [ -z "$VERSION" ]; then
    VERSION="$(grep -oP '__version__ = "\K[^"]+' app/version.py)"
fi

docker build -f build_scripts/linux/Dockerfile -t dicom-viewer-pro-appimage-build .

mkdir -p installer_output
CID=$(docker create dicom-viewer-pro-appimage-build)
docker cp "$CID:/out/DICOM_Viewer_Pro-x86_64.AppImage" \
    "installer_output/DICOM_Viewer_Pro_${VERSION}-x86_64.AppImage"
docker rm "$CID" >/dev/null

echo "Created installer_output/DICOM_Viewer_Pro_${VERSION}-x86_64.AppImage"

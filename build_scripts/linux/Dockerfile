# Build the Linux AppImage of DICOM Viewer Pro inside a container, so the result
# doesn't depend on whatever happens to be installed on the host building it.
FROM python:3.13-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libegl1 libopengl0 \
        libxkbcommon0 libxkbcommon-x11-0 \
        libxcb1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \
        libxcb-randr0 libxcb-render-util0 libxcb-shape0 libxcb-shm0 \
        libxcb-xfixes0 libxcb-xinerama0 libxcb-xkb1 libx11-6 libx11-xcb1 \
        libxext6 libxrender1 libsm6 libice6 \
        libfontconfig1 libfreetype6 libglib2.0-0 \
        libdbus-1-3 libnss3 libnspr4 libgssapi-krb5-2 \
        binutils wget file \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt pyinstaller

COPY . .

RUN python -m PyInstaller build_scripts/dicom_viewer_pro.spec --noconfirm --clean \
        --distpath /build/dist --workpath /build/work

RUN wget -q -O /usr/local/bin/appimagetool \
        https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage \
    && chmod +x /usr/local/bin/appimagetool

RUN mkdir -p /build/AppDir/usr/bin \
    && cp -r "/build/dist/DICOM Viewer Pro"/* /build/AppDir/usr/bin/ \
    && python - <<'PY'
from PIL import Image
im = Image.open("assets/app_icon.ico").convert("RGBA").resize((256, 256))
im.save("/build/AppDir/dicom-viewer-pro.png")
PY

COPY build_scripts/linux/AppRun /build/AppDir/AppRun
COPY build_scripts/linux/dicom-viewer-pro.desktop /build/AppDir/dicom-viewer-pro.desktop
RUN chmod +x /build/AppDir/AppRun

RUN mkdir -p /out && cd /build \
    && appimagetool --appimage-extract-and-run AppDir /out/DICOM_Viewer_Pro-x86_64.AppImage

CMD ["true"]

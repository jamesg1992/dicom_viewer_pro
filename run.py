"""Entry point per PyInstaller: 'app/main.py' vive dentro il pacchetto 'app', quindi
PyInstaller deve partire da uno script nella root del progetto perche' gli import
assoluti ('from app.core...') restino risolvibili sia in sviluppo sia nel bundle."""
import sys

from app.main import main

if __name__ == "__main__":
    sys.exit(main())

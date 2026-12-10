"""Supporto bilingue (italiano/inglese) leggero: tr(testo) ritorna il testo italiano
stesso se la lingua corrente e' l'italiano, altrimenti la sua traduzione inglese dal
dizionario sottostante (il testo italiano e' usato come chiave, cosi' non serve
inventare identificatori separati). Il cambio lingua richiede un riavvio dell'app,
perche' i menu/finestre sono costruiti una sola volta all'avvio."""
from __future__ import annotations

_current_language = "it"

LANGUAGES = {"it": "Italiano", "en": "English"}


def set_language(lang: str) -> None:
    global _current_language
    _current_language = lang if lang in LANGUAGES else "it"


def current_language() -> str:
    return _current_language


def tr(text: str) -> str:
    if _current_language == "en":
        return _EN.get(text, text)
    return text


# Dizionario italiano -> inglese. Una voce mancante ritorna semplicemente il testo
# italiano (nessun errore), cosi' si puo' ampliare gradualmente senza rompere nulla.
_EN: dict[str, str] = {
    # Menu File
    "File": "File",
    "Apri file...": "Open file...",
    "Apri cartella...": "Open folder...",
    "Apri archivio ZIP...": "Open ZIP archive...",
    "Connetti a server DICOM (DICOMweb)...": "Connect to DICOM server (DICOMweb)...",
    "Apri recenti": "Open recent",
    "Esporta immagine in JPG...": "Export image as JPG...",
    "Esporta immagine in PNG (con misure)...": "Export image as PNG (with measurements)...",
    "Esporta tutte le immagini della serie in JPG...": "Export all series images as JPG...",
    "Esporta in DICOM...": "Export as DICOM...",
    "Crea referto...": "Create report...",
    "Esci": "Exit",
    # Menu Strumenti
    "Strumenti": "Tools",
    "Naviga": "Navigate",
    "Distanza": "Distance",
    "Area": "Area",
    "Annotazione": "Annotation",
    "Colore": "Color",
    "Pulisci": "Clear",
    "Pulisci misure": "Clear measurements",
    "Apri cartella plugin filtri...": "Open filter plugins folder...",
    "Ricarica plugin filtri": "Reload filter plugins",
    # Menu Vista
    "Vista": "View",
    "1 immagine": "1 image",
    "2 affiancate": "2 side by side",
    "4 riquadri": "4 panes",
    # Menu Impostazioni
    "Impostazioni": "Settings",
    "Preferenze...": "Preferences...",
    "Guida all'uso": "User guide",
    "Informazioni su DICOM Viewer Pro": "About DICOM Viewer Pro",
    # Pannelli
    "Filtri": "Filters",
    "Paziente": "Patient",
    "Cognome o nome": "Last or first name",
    "ID": "ID",
    "ID paziente": "Patient ID",
    "Modalita'": "Modality",
    "Tutte le modalita'": "All modalities",
    "Filtra per periodo": "Filter by date range",
    "Azzera filtri": "Clear filters",
    "Studi / Serie": "Studies / Series",
    "Nessuno studio caricato": "No study loaded",
    "Informazioni": "Information",
    "Apri un file, una cartella o un archivio ZIP per iniziare.": "Open a file, folder or ZIP archive to get started.",
    "Seleziona una serie dall'elenco a sinistra.": "Select a series from the list on the left.",
    "Misure e annotazioni": "Measurements and annotations",
    "Elimina": "Delete",
    "Esporta...": "Export...",
    "Strutture RT": "RT structures",
    "(nessuna struttura RT caricata)": "(no RT structure loaded)",
    "Nessuna immagine": "No image",
    "Seleziona una serie dall'elenco a sinistra": "Select a series from the list on the left",
    # Toolbar/azioni
    "Apri cartella": "Open folder",
    "Crea referto": "Create report",
    "Adatta alla finestra": "Fit to window",
    "Inverti scala di grigi": "Invert grayscale",
    "Filtro immagine": "Image filter",
    "Nessuno": "None",
    "Modifica parametri filtro...": "Edit filter parameters...",
    # Dialoghi comuni
    "OK": "OK",
    "Annulla": "Cancel",
    "Chiudi": "Close",
    # DICOMweb
    "Connetti a server DICOM (DICOMweb)": "Connect to DICOM server (DICOMweb)",
    "Indirizzo server": "Server address",
    "Nome utente": "Username",
    "Password": "Password",
    "Filtra per cognome": "Filter by last name",
    "(opzionale)": "(optional)",
    "(opzionale) cognome del paziente": "(optional) patient's last name",
    "Inserisci l'indirizzo del server DICOMweb (QIDO-RS/WADO-RS), ad es.\n"
    "http://host:8042/dicom-web. Senza filtro sul cognome verranno cercati\n"
    "tutti gli studi disponibili: su un archivio grande puo' essere lento.":
        "Enter the DICOMweb server address (QIDO-RS/WADO-RS), e.g.\n"
        "http://host:8042/dicom-web. Without a last-name filter, every\n"
        "available study is searched: this can be slow on a large archive.",
    # Settings dialog
    "Aspetto": "Appearance",
    "Tema": "Theme",
    "Scuro": "Dark",
    "Chiaro": "Light",
    "Lingua": "Language",
    "Dimensione miniature studio/serie (px)": "Study/series thumbnail size (px)",
    "Dimensione miniature striscia immagini (px)": "Filmstrip thumbnail size (px)",
    "Visualizzazione": "Display",
    "Cifre decimali nelle misure": "Decimal places in measurements",
    "Adatta zoom ad ogni immagine della serie": "Fit zoom on every series image",
    "Interpolazione fluida durante lo zoom": "Smooth interpolation while zooming",
    "Inverti la scala di grigi di default": "Invert grayscale by default",
    "Mostra dati paziente sovrapposti all'immagine": "Show patient data overlaid on the image",
    "Esportazione": "Export",
    "Cartella proposta per JPG / DICOM / PDF": "Suggested folder for JPG / DICOM / PDF",
    "Sfoglia...": "Browse...",
    "Cartella di esportazione predefinita": "Default export folder",
    "Assistente AI per il referto (opzionale)": "AI report assistant (optional)",
    "Nota": "Note",
    "La bozza e' solo un aiuto: testo e immagini scelte vengono inviati al servizio selezionato.":
        "The draft is just an aid: the chosen text and images are sent to the selected service.",
    "Servizio da usare": "Service to use",
    "Chiave API Claude": "Claude API key",
    "Modello Claude": "Claude model",
    "Chiave API ChatGPT": "ChatGPT API key",
    "Modello ChatGPT": "ChatGPT model",
    "Chiave API Gemini": "Gemini API key",
    "Modello Gemini": "Gemini model",
    "Cambiare la lingua richiede di riavviare l'app per avere effetto.":
        "Changing the language requires restarting the app to take effect.",
    # Filtri plugin
    "Parametri filtro: ": "Filter parameters: ",
    "Plugin filtri": "Filter plugins",
    "Caricati {n} filtri.": "Loaded {n} filters.",
    "Alcuni file non sono validi:": "Some files are not valid:",
    # Misure/annotazioni
    "Testo dell'annotazione:": "Annotation text:",
    "Modifica annotazione": "Edit annotation",
    "Esporta misure": "Export measurements",
    "Non ci sono misure o annotazioni da esportare.": "There are no measurements or annotations to export.",
    "Esporta misure e annotazioni": "Export measurements and annotations",
    "Esportato: {path}": "Exported: {path}",
    "Colore misure e annotazioni": "Measurements and annotations color",
    # Apertura file
    "Apri file DICOM": "Open DICOM file",
    "(nessuna cartella recente)": "(no recent folder)",
    "Svuota elenco": "Clear list",
    "La cartella non e' piu' disponibile:": "The folder is no longer available:",
    "Archivi ZIP (*.zip)": "ZIP archives (*.zip)",
    "Connetti a server DICOM": "Connect to DICOM server",
    "Inserisci l'indirizzo del server.": "Enter the server address.",
    "Trovate {n} immagini DICOM.": "Found {n} DICOM images.",
    "Strutture RT caricate da {source}: {n} ROI.": "RT structures loaded from {source}: {n} ROI.",
    "Errore nel caricamento di un'immagine.": "Error loading an image.",
    # Pannello informazioni
    "Data studio": "Study date",
    "Descrizione studio": "Study description",
    "Descrizione serie": "Series description",
    "Dimensioni": "Dimensions",
    "Finestra: centro {wc:.0f}  ampiezza {ww:.0f}": "Window: center {wc:.0f}  width {ww:.0f}",
    # Export
    "Esporta JPG": "Export JPG",
    "Immagini JPG (*.jpg)": "JPG images (*.jpg)",
    "Esporta PNG": "Export PNG",
    "Immagini PNG (*.png)": "PNG images (*.png)",
    "Esporta DICOM": "Export DICOM",
    "File DICOM (*.dcm)": "DICOM files (*.dcm)",
    "Crea referto": "Create report",
    "Seleziona prima una serie da inserire nel referto.": "First select a series to include in the report.",
    "Esporta tutte le immagini": "Export all images",
    "Seleziona prima una serie da esportare.": "First select a series to export.",
    "Cartella di destinazione per l'esportazione massiva": "Destination folder for bulk export",
    "Esportate {count} immagini in {dest_dir}": "Exported {count} images to {dest_dir}",
    "Esportazione serie {si}/{st}  —  immagine {i}/{it}": "Exporting series {si}/{st}  —  image {i}/{it}",
    "Esportate {ci} immagini da {cs} serie in {dest_dir}": "Exported {ci} images from {cs} series to {dest_dir}",
}

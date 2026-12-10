"""Finestra "Guida all'uso": panoramica dell'app con indice, in italiano e in inglese."""
from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

from app.core import i18n
from app.core.i18n import tr

_HELP_IT = """
<h1>Guida all'uso di DICOM Viewer Pro</h1>
<p><b>Indice</b></p>
<ul>
<li><a href="#apertura">1. Apertura delle immagini</a></li>
<li><a href="#lista">2. Lista studi/serie e filtri</a></li>
<li><a href="#visualizzazione">3. Visualizzazione: zoom, pan, luminosita'/contrasto</a></li>
<li><a href="#misure">4. Misure e annotazioni</a></li>
<li><a href="#layout">5. Griglia multi-immagine</a></li>
<li><a href="#rt">6. Strutture RT</a></li>
<li><a href="#export">7. Esportazione immagini</a></li>
<li><a href="#referto">8. Creazione referto PDF con assistente AI</a></li>
<li><a href="#plugin">9. Plugin filtri immagine personalizzati</a></li>
<li><a href="#dicomweb">10. Connessione a server DICOM (DICOMweb)</a></li>
<li><a href="#impostazioni">11. Impostazioni</a></li>
</ul>

<h2 id="apertura">1. Apertura delle immagini</h2>
<p>Dal menu <b>File</b> si puo' aprire un singolo file DICOM, un'intera cartella (anche con
sottocartelle) o un archivio ZIP che le contiene. Le cartelle aperte di recente restano
disponibili in <b>File &gt; Apri recenti</b>. E' anche possibile collegarsi a un server DICOM
in rete, vedi il paragrafo 10.</p>

<h2 id="lista">2. Lista studi/serie e filtri</h2>
<p>Le immagini caricate vengono raggruppate per studio e serie nel pannello <b>Studi / Serie</b>
a sinistra, con una miniatura per ogni serie. Un clic su una serie la carica nel visualizzatore
attivo. Il pannello <b>Filtri</b> permette di restringere l'elenco per cognome/nome del paziente,
ID paziente, modalita' (CT, MR, ...) e per periodo della data dello studio. Il tasto destro su
una o piu' serie selezionate apre l'esportazione massiva in JPG.</p>

<h2 id="visualizzazione">3. Visualizzazione: zoom, pan, luminosita'/contrasto</h2>
<p>Con lo strumento <b>Naviga</b> attivo (scorciatoia N): la rotella del mouse esegue lo zoom,
il clic sinistro trascinato sposta l'immagine (pan), il clic destro trascinato regola la
finestra di luminosita'/contrasto. Lo slider in basso al visualizzatore scorre le immagini
della serie (le slice). Dal menu contestuale (tasto destro) si puo' invertire la scala di
grigi, adattare l'immagine alla finestra e applicare un filtro immagine.</p>

<h2 id="misure">4. Misure e annotazioni</h2>
<p>Tre strumenti sono disponibili nel menu <b>Strumenti</b> e nella barra degli strumenti:</p>
<ul>
<li><b>Distanza</b> (D): clic e trascina per misurare una distanza in millimetri (se l'immagine
ha la spaziatura pixel) o in pixel.</li>
<li><b>Area</b> (A): clic e trascina per misurare un'area rettangolare.</li>
<li><b>Annotazione</b> (T): clic per aggiungere una nota di testo libera in un punto
dell'immagine.</li>
</ul>
<p>Una volta creata, ogni misura o annotazione si puo' <b>modificare senza ricrearla</b>: tornando
allo strumento <b>Naviga</b>, si puo' trascinare col mouse una delle due maniglie agli estremi di
una distanza o area per ridimensionarla, oppure trascinare il corpo della misura (la linea o il
rettangolo) per spostarla tutta intera. Un'annotazione si sposta trascinando il suo pallino o il
suo testo; un doppio clic sul testo dell'annotazione ne apre la modifica. L'elenco delle misure
dell'immagine attiva e' visibile nel pannello <b>Misure e annotazioni</b> a destra, da cui si puo'
eliminare la misura selezionata o esportare tutte le misure in un file JSON. Il colore usato per
le nuove misure si cambia con il pulsante <b>Colore</b>; <b>Pulisci</b> elimina tutte le misure
dell'immagine attiva.</p>

<h2 id="layout">5. Griglia multi-immagine</h2>
<p>Dal menu <b>Vista</b> si puo' passare da un solo riquadro di visualizzazione a due affiancati
o a quattro, per confrontare piu' immagini (anche di studi diversi) nella stessa finestra.</p>

<h2 id="rt">6. Strutture RT</h2>
<p>Se tra i file aperti e' presente un oggetto RTSTRUCT (contorni di radioterapia), le sue
strutture compaiono nel pannello <b>Strutture RT</b> a destra: ogni struttura si puo' mostrare o
nascondere spuntando la relativa casella, e viene sovrapposta con il proprio colore
all'immagine corrispondente.</p>

<h2 id="export">7. Esportazione immagini</h2>
<p>Dal menu <b>File</b> (o dal menu contestuale del visualizzatore) si puo' esportare l'immagine
corrente in JPG, in PNG (con le misure disegnate sopra) o in DICOM. <b>Esporta tutte le immagini
della serie in JPG</b> esporta in blocco tutte le immagini di una o piu' serie in una cartella a
scelta.</p>

<h2 id="referto">8. Creazione referto PDF con assistente AI</h2>
<p><b>File &gt; Crea referto...</b> apre una finestra per comporre un referto PDF con le
immagini aperte nei riquadri. E' possibile, se configurato nelle Impostazioni, farsi preparare
una bozza di testo del referto da un assistente AI (Claude, ChatGPT o Gemini, a scelta): la
bozza resta sempre un aiuto da rivedere, non e' un referto definitivo.</p>

<h2 id="plugin">9. Plugin filtri immagine personalizzati</h2>
<p>Oltre ai filtri gia' inclusi, si possono aggiungere filtri immagine personalizzati come
semplici file Python: <b>Strumenti &gt; Apri cartella plugin filtri...</b> apre la cartella dove
posizionarli, e <b>Strumenti &gt; Ricarica plugin filtri</b> li carica senza dover riavviare
l'app. Un filtro con parametri regolabili (es. intensita') mostra una finestra con gli slider
quando viene applicato.</p>

<h2 id="dicomweb">10. Connessione a server DICOM (DICOMweb)</h2>
<p><b>File &gt; Connetti a server DICOM (DICOMweb)...</b> permette di cercare e caricare studi
da un server DICOMweb in rete (protocollo QIDO-RS/WADO-RS), inserendo l'indirizzo del server e,
se richiesto, nome utente e password. Si puo' filtrare la ricerca per cognome del paziente.</p>

<h2 id="impostazioni">11. Impostazioni</h2>
<p><b>Impostazioni &gt; Preferenze...</b> raccoglie tutte le opzioni dell'app: aspetto (tema
chiaro/scuro e lingua), dimensione delle miniature, cifre decimali nelle misure, comportamento
dello zoom, cartella predefinita per le esportazioni e configurazione dell'assistente AI per i
referti. <b>Il cambio di lingua richiede di riavviare l'app</b> per avere effetto su tutte le
finestre.</p>
"""

_HELP_EN = """
<h1>DICOM Viewer Pro User Guide</h1>
<p><b>Table of contents</b></p>
<ul>
<li><a href="#apertura">1. Opening images</a></li>
<li><a href="#lista">2. Studies/series list and filters</a></li>
<li><a href="#visualizzazione">3. Viewing: zoom, pan, brightness/contrast</a></li>
<li><a href="#misure">4. Measurements and annotations</a></li>
<li><a href="#layout">5. Multi-image grid</a></li>
<li><a href="#rt">6. RT structures</a></li>
<li><a href="#export">7. Exporting images</a></li>
<li><a href="#referto">8. Creating a PDF report with AI assistant</a></li>
<li><a href="#plugin">9. Custom image filter plugins</a></li>
<li><a href="#dicomweb">10. Connecting to a DICOM server (DICOMweb)</a></li>
<li><a href="#impostazioni">11. Settings</a></li>
</ul>

<h2 id="apertura">1. Opening images</h2>
<p>From the <b>File</b> menu you can open a single DICOM file, an entire folder (including
subfolders), or a ZIP archive containing them. Recently opened folders stay available under
<b>File &gt; Open recent</b>. You can also connect to a DICOM server over the network, see
section 10.</p>

<h2 id="lista">2. Studies/series list and filters</h2>
<p>Loaded images are grouped by study and series in the <b>Studies / Series</b> panel on the
left, with a thumbnail for each series. Clicking a series loads it into the active viewer. The
<b>Filters</b> panel lets you narrow the list by patient last/first name, patient ID, modality
(CT, MR, ...) and by study date range. Right-clicking one or more selected series opens bulk
export to JPG.</p>

<h2 id="visualizzazione">3. Viewing: zoom, pan, brightness/contrast</h2>
<p>With the <b>Navigate</b> tool active (shortcut N): the mouse wheel zooms, dragging with the
left button pans the image, and dragging with the right button adjusts the
brightness/contrast window. The slider below the viewer scrolls through the series images
(slices). The right-click context menu lets you invert the grayscale, fit the image to the
window and apply an image filter.</p>

<h2 id="misure">4. Measurements and annotations</h2>
<p>Three tools are available in the <b>Tools</b> menu and toolbar:</p>
<ul>
<li><b>Distance</b> (D): click and drag to measure a distance in millimeters (if the image has
pixel spacing) or in pixels.</li>
<li><b>Area</b> (A): click and drag to measure a rectangular area.</li>
<li><b>Annotation</b> (T): click to add a free text note at a point on the image.</li>
</ul>
<p>Once created, any measurement or annotation can be <b>edited without recreating it</b>:
switching back to the <b>Navigate</b> tool, you can drag one of the two handles at the ends of
a distance or area to resize it, or drag the body of the measurement (the line or rectangle) to
move it as a whole. An annotation is moved by dragging its dot or its text; double-clicking the
annotation's text opens it for editing. The list of measurements on the active image is shown
in the <b>Measurements and annotations</b> panel on the right, from which you can delete the
selected measurement or export all measurements to a JSON file. The color used for new
measurements is changed with the <b>Color</b> button; <b>Clear</b> removes all measurements on
the active image.</p>

<h2 id="layout">5. Multi-image grid</h2>
<p>From the <b>View</b> menu you can switch from a single viewing pane to two side by side or
four, to compare several images (even from different studies) in the same window.</p>

<h2 id="rt">6. RT structures</h2>
<p>If an RTSTRUCT object (radiotherapy contours) is among the opened files, its structures
appear in the <b>RT structures</b> panel on the right: each structure can be shown or hidden by
checking its box, and is overlaid in its own color on the matching image.</p>

<h2 id="export">7. Exporting images</h2>
<p>From the <b>File</b> menu (or the viewer's context menu) you can export the current image as
JPG, as PNG (with measurements drawn on top) or as DICOM. <b>Export all series images as
JPG</b> bulk-exports every image of one or more series to a folder of your choice.</p>

<h2 id="referto">8. Creating a PDF report with AI assistant</h2>
<p><b>File &gt; Create report...</b> opens a window to compose a PDF report from the images open
in the panes. If configured in Settings, you can have a draft report text prepared by an AI
assistant (Claude, ChatGPT or Gemini, your choice): the draft is always just an aid to review,
not a final report.</p>

<h2 id="plugin">9. Custom image filter plugins</h2>
<p>Besides the filters already included, you can add custom image filters as simple Python
files: <b>Tools &gt; Open filter plugins folder...</b> opens the folder where to place them, and
<b>Tools &gt; Reload filter plugins</b> loads them without restarting the app. A filter with
adjustable parameters (e.g. intensity) shows a window with sliders when applied.</p>

<h2 id="dicomweb">10. Connecting to a DICOM server (DICOMweb)</h2>
<p><b>File &gt; Connect to DICOM server (DICOMweb)...</b> lets you search and load studies from
a DICOMweb server on the network (QIDO-RS/WADO-RS protocol), by entering the server address and,
if required, a username and password. The search can be filtered by patient last name.</p>

<h2 id="impostazioni">11. Settings</h2>
<p><b>Settings &gt; Preferences...</b> gathers every app option: appearance (light/dark theme
and language), thumbnail size, decimal places in measurements, zoom behavior, the default export
folder and the AI assistant configuration for reports. <b>Changing the language requires
restarting the app</b> for it to take effect on every window.</p>
"""


class HelpDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Guida all'uso"))
        self.resize(760, 640)

        layout = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setOpenLinks(False)
        browser.anchorClicked.connect(lambda url: browser.scrollToAnchor(url.toString().lstrip("#")))
        html = _HELP_EN if i18n.current_language() == "en" else _HELP_IT
        browser.setHtml(html)
        layout.addWidget(browser)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.Close).clicked.connect(self.accept)
        layout.addWidget(buttons)

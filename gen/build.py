#!/usr/bin/env python3
"""Genera il sito serenainmente.it da gen/dati.json — direzione «Luce» (2035).
Il gestionale NON si rigenera qui: python3 gen/gestionale.py e poi ricalcolo con LibreOffice.
Le miniature (assets/mini, assets/ig) si creano con python3 gen/miniature.py quando arriva una foto nuova.
Uso:
  ANTEPRIMA:  OUT=/percorso/anteprima LINKS=rel python3 gen/build.py
  SITO:       python3 gen/build.py            (scrive nella cartella del sito)
Stile: assets/stile3.css · Script: assets/sito.js · Indice della ricerca: assets/cerca-dati.js (generato qui)."""
import glob, json, os, re, html, datetime, shutil, urllib.parse, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('OUT', ROOT)
REL = os.environ.get('LINKS') == 'rel'
PREVIEW = OUT != ROOT
D = json.load(open(os.path.join(ROOT, 'gen', 'dati.json'), encoding='utf-8'))
# Contenuti in più, un file per area in gen/contenuti/*.json: {"fonti": [...], "guide": [...], "domande": [...], "gruppi": [...]}.
# Così più redattori lavorano insieme senza toccare dati.json. Le fonti hanno id unici con il prefisso dell'area (es. "AT-01").
# Campi in più nelle guide (al posto dei dizionari qui sotto): "per": ["bambino"|"anziano"|"bambino anziano", [età]],
# "frasi": [espressioni regolari della ricerca], "chiavi_ricerca": "parole in più", "perche_titolo": "titolo della sezione perché".
EXTRA = []
for _f in sorted(glob.glob(os.path.join(ROOT, 'gen', 'contenuti', '*.json'))):
    _x = json.load(open(_f, encoding='utf-8')); EXTRA.append(_x)
    # le guide delle aree non le ha lette il presidente: le ha controllate un revisore indipendente (IA), fonte per fonte.
    # «area» lo ricorda, e la pagina lo dice («Come è stata fatta questa guida»).
    for _g in _x.get('guide', []): _g['area'] = os.path.basename(_f)[:-5]
    D['fonti'] += _x.get('fonti', []); D['guide'] += _x.get('guide', [])
_ids = [f['id'] for f in D['fonti']]
assert len(_ids) == len(set(_ids)), 'id di fonte ripetuto: ' + str([i for i in _ids if _ids.count(i) > 1][:5])
_sl = [g['slug'] for g in D['guide']]
assert len(_sl) == len(set(_sl)), 'slug di guida ripetuto: ' + str([i for i in _sl if _sl.count(i) > 1][:5])
SITE = 'https://serenainmente.it'
IG = 'https://www.instagram.com/serenainmente/'
MAIL = 'serena@serenainmente.it'   # indirizzo di contatto generale (deciso dal presidente il 20/11/2026); privacy@ resta solo nell'informativa privacy
e = html.escape
MESI = ['gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto','settembre','ottobre','novembre','dicembre']
def data_it(s):
    d = datetime.date.fromisoformat(s); return f"{d.day}{'°' if d.day == 1 else ''} {MESI[d.month-1]} {d.year}"
def esiste(*p): return os.path.exists(os.path.join(ROOT, *p))
def ver(*p):
    """?v=… dall'impronta del file: cambia solo se cambia il contenuto (così la ricostruzione del mattino non tocca tutte le pagine)"""
    return hashlib.md5(open(os.path.join(ROOT, *p), 'rb').read()).hexdigest()[:8]
INDICE_V = '@@INDICE@@'  # si riempie in fondo con l'impronta dell'indice
# La pagina «Installa Serena» (/installa/). Finché INSTALLA_APERTA è False la pagina è online ma nascosta: noindex,
# fuori da sitemap e ricerca, nessun collegamento dal sito (decisione del presidente, 3 dic: «la pubblichiamo oggi e
# la facciamo uscire il 7»). Il giorno dell'uscita basta True: collegamento da /scopri/#installa, ricerca e sitemap.
INSTALLA = '/installa/'
INSTALLA_APERTA = False
os.makedirs(os.path.join(OUT, 'assets'), exist_ok=True)

# ---------- argomenti ----------
ARG = [
    ('salute', 'Salute e visite', 'Pediatra, specialisti, ricette e prenotazioni', 'steth'),
    ('documenti', 'Documenti', 'Fascicolo sanitario, scelte, cambi e moduli', 'folder'),
    ('organizzazione', 'Organizzarsi', 'Cartellina, scadenze e settimana di famiglia', 'calendar'),
    ('crescita', 'Bambini e crescita', 'Sonno, routine e piccoli passi', 'sprout'),
    ('attesa', 'Attesa e primi mesi', 'Gravidanza, parto e il primo anno', 'leaf'),
    ('anziani', 'Genitori anziani', 'Assistenza, aiuti e pratiche', 'home'),
    ('soldi', 'Soldi e agevolazioni', 'Bonus, assegni, ISEE e detrazioni', 'list'),
]
ARGN = {a[0]: a for a in ARG}
GUIDA_ARG = {'indennita-di-accompagnamento': 'documenti', 'esenzione-ticket': 'documenti', 'risvegli-notturni': 'crescita', 'certificato-sport-bambini': 'salute', 'domande-per-il-pediatra': 'salute', 'visita-specialistica-come-funziona': 'salute',
             'spostare-disdire-pagare-visita': 'salute', 'documenti-sanitari-dove-trovarli': 'documenti',
             'pediatra-e-medico-di-base': 'documenti', 'cartellina-di-famiglia': 'organizzazione',
             'routine-della-nanna': 'crescita'}
# per chi è utile ogni pagina («Di chi ti prendi cura?» in home). Non è contenuto: è un'etichetta per ordinare.
TUTTE_ETA = ['0-1', '1-3', '3-6', '6-12', '13-18']
PER = {'routine-della-nanna': ('bambino', ['0-1', '1-3', '3-6']), 'risvegli-notturni': ('bambino', ['1-3']),
       'quanto-dorme-un-bambino': ('bambino', TUTTE_ETA), 'domande-per-il-pediatra': ('bambino', TUTTE_ETA),
       'iscrizioni-nido-e-scuola': ('bambino', ['0-1', '1-3', '3-6']), 'carta-identita-bambini': ('bambino', TUTTE_ETA),
       'certificato-vaccinale': ('bambino', ['0-1', '1-3', '3-6']), 'visita-specialistica-come-funziona': ('bambino', TUTTE_ETA),
       'certificato-sport-bambini': ('bambino', ['6-12', '13-18']), 'lista-medicine-genitore-anziano': ('anziano', []),
       'indennita-di-accompagnamento': ('anziano', []), 'esenzione-ticket': ('bambino anziano', ['0-1', '1-3', '3-6']),
       'bonus-asilo-nido': ('bambino', ['0-1', '1-3']), 'congedo-parentale': ('bambino', TUTTE_ETA),
       'permessi-legge-104': ('anziano', []), 'invalidita-civile-anziani': ('anziano', []), 'badante-in-regola': ('anziano', []),
       'amministratore-di-sostegno': ('anziano', []), 'pratiche-online-per-un-genitore': ('anziano', []),
       'svezzamento': ('bambino', ['0-1']), 'neonato-documenti-primi-giorni': ('bambino', ['0-1'])}
def per(slug): return PER.get(slug, ('bambino anziano', TUTTE_ETA))
# guide che danno numeri e regole (le altre dicono cosa fare): la ricerca mette prima il «cosa fare» quando chi scrive ha un problema
DATI = {'quanto-dorme-un-bambino'}
# modi di dire che portano dritti a una guida (espressioni regolari, sul testo senza accenti)
FRASI_GUIDA = {'esenzione-ticket': ['non (si |devo |deve |voglio |vuole )?pag', 'chi non paga', 'senza pagare', 'gratis'], 'spostare-disdire-pagare-visita': ['(devo|dove|come) (si )?pag'],
               # «nido» da solo porta all'iscrizione; con bonus, contributo, rimborso, retta, ricevute o ISEE porta al bonus nido
               'iscrizioni-nido-e-scuola': ['nido'], 'bonus-asilo-nido': ['bonus', 'contribut', 'rimbors', 'spett', 'rett[ae] ', 'ricevut'],
               'pratiche-online-per-un-genitore': ['deleg', 'per conto', 'al posto d'], 'neonato-documenti-primi-giorni': ['nuovi nati', 'appena nat', 'atto di nascita', 'dichiar\\w* (la )?nascita'],
               # «quanto sport deve fare» chiede del movimento, non delle detrazioni (unione del 13/11/2026)
               'certificato-sport-bambini': ['quant\\w* (sport|moviment|attivita fisica)']}
# quando una guida ha la precedenza sulle altre dello stesso argomento per un'età (es. sonno a 1-3 anni)
# parole in più per la ricerca (come le dice chi cerca), non compaiono nella pagina
CHIAVI = {
 'routine-della-nanna': 'non dorme non vuole dormire addormentare addormenta sera nanna sonno letto capricci',
 'indennita-di-accompagnamento': 'invalidità civile accompagnamento indennità inps assegno invalido non autosufficiente patronato verbale commissione 104 aiuto economico soldi',
 'esenzione-ticket': 'pago paga pagano pagato esenzione ticket esente non pagare reddito e01 e02 e03 e04 over 65 pensione minima disoccupato autocertificazione costo visite esami',
 'risvegli-notturni': 'si sveglia risvegli notturni notte piange non dorme sonno svegliarsi dormire 18 mesi due anni',
 'certificato-sport-bambini': 'sport certificato medico sportivo non agonistico palestra piscina calcio nuoto danza ginnastica attività fisica movimento elettrocardiogramma',
 'quanto-dorme-un-bambino': 'quante ore dorme poco troppo sonnellino pisolino sveglia notte neonato',
 'domande-per-il-pediatra': 'visita pediatra domande dottore bilancio di salute controllo domani appuntamento chiedo chiedere chiedergli',
 'visita-specialistica-come-funziona': 'specialista impegnativa ricetta cup prenotare lista d\'attesa',
 'spostare-disdire-pagare-visita': 'pago paga pagato spostare disdire annullare rimandare cancellare visita cup ticket pagare',
 'documenti-sanitari-dove-trovarli': 'referto esami analisi fascicolo sanitario fse spid gruppo sanguigno',
 'pediatra-e-medico-di-base': 'cambiare scegliere pediatra medico di famiglia medico di base dottore trasferimento',
 'cartellina-di-famiglia': 'documenti tessera sanitaria libretto dove tenere ordine',
 'certificato-vaccinale': 'vaccino vaccini vaccinazioni libretto certificato scaricare fatti fatte obbligatori obbligatorie',
 'iscrizioni-nido-e-scuola': 'iscrivere iscrizione nido asilo materna scuola elementare primaria',
 'lista-medicine-genitore-anziano': 'medicine farmaci pastiglie pillole compresse terapia mamma papà nonna nonno anziano anziana badante',
 'carta-identita-bambini': 'carta d\'identità cie documento espatrio viaggio passaporto',
 'bonus-asilo-nido': 'bonus nido asilo contributo retta rette rimborso inps spetta importo ricevute micronido sezione primavera',
 'congedo-parentale': 'congedo parentale maternità facoltativa paternità obbligatorio mesi 80% 30% stipendio pagato pagano retribuzione lavoro astensione dipendente',
 'permessi-legge-104': 'legge 104 permessi permesso giorni assistere assistenza familiare disabile disabilità grave handicap lavoro retribuito referente fratelli caregiver',
 'invalidita-civile-anziani': 'invalidità civile invalido percentuale verbale commissione visita inps pensione inabilità ricorso aggravamento revisione',
 'badante-in-regola': 'badante colf assistente familiare assumere assunzione contratto ccnl lavoro domestico contributi livello stipendio regola regolare',
 'amministratore-di-sostegno': 'amministratore sostegno tutore giudice tutelare tribunale ricorso delega procura firmare banca gestire soldi',
 'pratiche-online-per-un-genitore': 'delega deleghe delegare delegato identità digitale inps myinps online conto genitore persona fiducia pratiche',
 'prenotare-con-il-cup': 'cup prenotare prenotazione ricetta elettronica impegnativa nre priorità codice tempi attesa lista d\'attesa percorso tutela',
 'svezzamento': 'svezzamento autosvezzamento pappa pappe alimentazione complementare cibi solidi primi cibi miele seggiolone',
 'neonato-documenti-primi-giorni': 'nascita dichiarazione anagrafe documenti primi giorni nuovi nati',
}
for g in D['guide']:
    if g.get('per'): PER[g['slug']] = (g['per'][0], g['per'][1])
    if g.get('frasi'): FRASI_GUIDA[g['slug']] = g['frasi']
    if g.get('chiavi_ricerca'): CHIAVI[g['slug']] = g['chiavi_ricerca']
for g in D['guide']:
    g['arg'] = g.get('argomento') or GUIDA_ARG.get(g['slug'], 'organizzazione')
    testo = ' '.join([g['titolo'], g['sommario']] + g['perche'] + [a + ' ' + b for a, b in g['passi']] + g.get('errori', []) + g.get('checklist', []))
    g['min'] = max(2, round(len(testo.split()) / 200))
    g['fonti'] = list(dict.fromkeys(g.get('fonti', [])))  # una fonte si cita una volta sola
    g['agg'] = g.get('aggiornata', g['data'])
GUIDE = sorted(D['guide'], key=lambda g: g['data'], reverse=True)
GN = {g['slug']: g for g in GUIDE}
OGGI = datetime.date.today().isoformat()
# i post compaiono (fonti, home, sitemap) solo dal giorno in cui escono su Instagram
D['post'] = [x for x in D['post'] if x['data'] <= OGGI]
FRASI = sorted([f for f in D.get('frasi', []) if f['data'] <= OGGI], key=lambda f: f['data'], reverse=True)
FRASI_ON = len(FRASI) >= 5  # la pagina entra nei menu quando ha almeno 5 frasi
FRASI_LI = '<li><a href="~/frasi/">Le frasi da mandare</a></li>' if FRASI_ON else ''

# ---------- icone (linea, 24px) ----------
P = {
 'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 'close': '<path d="M6 6l12 12M18 6 6 18"/>',
 'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
 'insta': '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".8" fill="currentColor"/>',
 'book': '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/>',
 'list': '<path d="M11 6h10M11 12h10M11 18h10"/><path d="m3 6 1.5 1.5L7 5M3 12l1.5 1.5L7 11M3 18l1.5 1.5L7 17"/>',
 'lock': '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
 'leaf': '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10Z"/><path d="M2 21c0-3 1.9-5.4 5.1-6 2.4-.5 4.9-2 5.9-3"/>',
 'steth': '<path d="M5 3v6a5 5 0 0 0 10 0V3"/><path d="M10 14v2a5 5 0 0 0 10 0v-2"/><circle cx="20" cy="12" r="2"/>',
 'folder': '<path d="M3 6.5A2.5 2.5 0 0 1 5.5 4H9l2 2.5h7.5A2.5 2.5 0 0 1 21 9v8.5a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/>',
 'calendar': '<rect x="3" y="5" width="18" height="16" rx="2.5"/><path d="M16 3v4M8 3v4M3 10h18"/>',
 'sprout': '<path d="M7 21h10M12 21v-9"/><path d="M12 12c0-3.5 2.3-6 7-6 0 3.5-2.3 6-7 6Z"/><path d="M12 14c0-2.8-1.9-4.5-5.5-4.5 0 2.8 1.9 4.5 5.5 4.5Z"/>',
 'download': '<path d="M12 3v12M7 10l5 5 5-5M5 21h14"/>',
 'check': '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
 'home': '<path d="M4 11.5 12 4l8 7.5"/><path d="M6 10v9.5h12V10"/>',
 'tools': '<rect x="3.5" y="3.5" width="7" height="7" rx="2"/><rect x="13.5" y="3.5" width="7" height="7" rx="2"/><rect x="3.5" y="13.5" width="7" height="7" rx="2"/><rect x="13.5" y="13.5" width="7" height="7" rx="2"/>',
 'sun': '<path d="M5 17h14M8 21h8"/><path d="M6 17a6 6 0 0 1 12 0"/><path d="M12 5v2M4.5 9.5 6 11M19.5 9.5 18 11"/>',
 'moon': '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5Z"/>',
 'bookmark': '<path d="M6 4h12v17l-6-4.5L6 21z"/>',
 'sound': '<path d="M4 10v4h3l5 4V6L7 10z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/>',
 'zoom': '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M11 8v6M8 11h6"/>',
 'menu': '<path d="M4 6.5h16M4 12h16M4 17.5h16"/>',
 'chev': '<path d="m9 6 6 6-6 6"/>',
 'esterno': '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
 'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5"/><path d="M12 7.6v.01" stroke-width="2.4"/>',
 'print': '<path d="M7 9V4h10v5"/><rect x="3.5" y="9" width="17" height="8" rx="2"/><path d="M7 14h10v6H7z"/>',
}
def ic(n, cls='ic'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{P[n]}</svg>'

def foto(key, alt, cls='', eager=False, sizes='(min-width:900px) 50vw, 100vw'):
    if not esiste('assets', 'foto', f'{key}.webp'): return ''
    xs = f'~/assets/foto/{key}-xs.webp 480w, ' if esiste('assets', 'foto', f'{key}-xs.webp') else ''  # 480 px: telefoni e schede piccole
    return (f'<img class="ph {cls}" src="~/assets/foto/{key}-sm.webp" srcset="{xs}~/assets/foto/{key}-sm.webp 768w, ~/assets/foto/{key}.webp 1536w" '
            f'sizes="{sizes}" width="1536" height="1024" alt="{e(alt)}" {"" if eager else "loading=lazy"} decoding="async">')
def mini(nome):
    """miniatura quadrata da 160 px, se c'è"""
    return f'/assets/mini/{nome}.webp' if esiste('assets', 'mini', f'{nome}.webp') else None
def riga(href, titolo, sotto, img=None, icona='arrow', attr='', li=''):
    # icona=None: niente riquadro. Le schede «Da sapere» non hanno foto: il quadretto con l'icona
    # sembrava un'immagine non caricata (5 dic 2026), e una card senza contenuto non si mostra.
    im = f'<img src="~{img}" alt="" width="64" height="64" loading="lazy" decoding="async">' if img else (f'<span class="tic">{ic(icona)}</span>' if icona else '')
    return f'<li{li}><a class="rowl" href="{href}"{attr}>{im}<span class="t"><b>{e(titolo)}</b><small>{e(sotto)}</small></span></a></li>'
def riga_guida(g, li=''):
    return riga(f"~/guide/{g['slug']}/", g['titolo'], f"Guida · {g['min']} min · {ARGN[g['arg']][1]}", mini(g['slug']), 'book', li=li)

# ---------- «Da sapere»: schede brevi (testi approvati dal presidente il 12/11/2026, riportati parola per parola) ----------
# In dati.json, «schede»: titolo, sotto (il sottotitolo in corsivo), righe [{t: frase, f: [indici delle fonti]}] (f vuoto = frase di Serena,
# senza numero), elenco (facoltativo, numerato), limiti (facoltativo), fonti [{ente, pagina, url, data}], aggiornata, revisione,
# medico (true = la frase fissa in fondo), guide (le guide correlate, che rimandano alla scheda e viceversa).
# I testi non si toccano qui: si mostrano come sono. L'unico adattamento: i rimandi diventano piccoli numeri che portano alla fonte.
DS = D.get('schede', [])
DSN = {s['slug']: s for s in DS}
DS_MEDICO = D.get('frase_medico_schede', '')
def data_ds(s):
    """«2026-05-20» → «20 maggio 2026»; «2022-06» → «giugno 2022»; il resto («pagina senza data») resta com'è"""
    m = re.match(r'^(\d{4})-(\d{2})(?:-(\d{2}))?$', s or '')
    if not m: return s
    return data_it(s) if m.group(3) else f"{MESI[int(m.group(2)) - 1]} {m.group(1)}"
# Schede lunghe fatte solo di citazioni (es. «La casa sicura», 20/11/2026): «sezioni» [{id, titolo, blocchi: [{titolo?, righe?, tabella?, elenco?}]}].
# Ogni riga è una citazione fra «» con il suo rimando; accanto compare la fonte in breve («breve» nella fonte). I titoletti sono l'unica parte nostra.
# «emergenza» {titolo, guida, passo}: il riquadro del 112 in fondo, con il rimando al passo della guida (il Centro antiveleni). «eta»: le età della scheda.
def ds_parole(s):
    """il testo delle sezioni, per il tempo di lettura e per la ricerca"""
    out = []
    for z in s.get('sezioni', []):
        for b in z['blocchi']:
            out += [r['t'] for r in b.get('righe', [])] + b.get('elenco', []) + [c for r in b.get('tabella', {}).get('righe', []) for c in r]
    return out
for s in DS:
    s['min'] = max(1, round(len(' '.join([r['t'] for r in s['righe']] + s.get('elenco', []) + ds_parole(s)).split()) / 200))
def riga_scheda(s, li=''):
    return riga(f"~/da-sapere/{s['slug']}/", s['titolo'], f"Scheda · {s['min']} min · {s['sotto']}", icona=None, li=li)
def schede_di_guida(slug):
    return [s for s in DS if slug in s.get('guide', [])]
exec(open(os.path.join(ROOT, 'gen', 'domande.py'), encoding='utf-8').read())  # domande: «Domande rapide» e «Il vocabolario di Serena» (gen/domande.py)

# ---------- pagina ----------
UMAMI = '<script defer src="https://cloud.umami.is/script.js" data-website-id="301edcb4-f5b2-444e-a1e5-8b8614d0100a" data-domains="serenainmente.it" data-do-not-track="true" data-exclude-search="true" data-exclude-hash="true"></script>'
# il logo vero (assets/brand/profilo-serena.svg, con la s), copiato dentro la pagina: niente richiesta in più
_LOGO_SVG = open(os.path.join(ROOT, 'assets', 'brand', 'profilo-serena.svg'), encoding='utf-8').read().strip()
def logo_svg(uid, cls='logo-mark', lato=44):
    t = _LOGO_SVG.replace('id="c"', f'id="lc{uid}"').replace('url(#c)', f'url(#lc{uid})').replace('\n', '')
    return t.replace('width="1080" height="1080"', f'width="{lato}" height="{lato}" class="{cls}" aria-hidden="true" focusable="false"', 1)
LOGO = logo_svg('h') + '<span>serenainmente</span>'
LOGO_PIEDE = logo_svg('f') + '<span>serenainmente</span>'
NAV = [('/guide/', 'Guide'), ('/da-sapere/', 'Da sapere'), ('/risorse/', 'Strumenti'), ('/#libro-app', 'Libro e app'), ('/chi-e-serena/', 'Chi è Serena'), ('/metodo/', 'Il metodo'), ('/fonti/', 'Le fonti')]
ZONE = {'/risorse/': ('/risorse/', '/scopri/', '/gestionale/', '/stampabili/', '/strumenti/'), '/chi-e-serena/': ('/chi-e-serena/', '/metodo/', '/fonti/', '/privacy/', '/note-legali/', '/frasi/')}
def qui(path, h):
    return path == h if h == '/' else any(path.startswith(z) for z in ZONE.get(h, (h,)))
# la luce dell'ora, l'aspetto e la grandezza del testo si decidono prima che la pagina compaia (niente lampi)
PRIMA = ("<script>(function(){var d=document.documentElement,h=new Date().getHours(),s=location.search,m=/[?&]ora=(mattino|giorno|sera|notte)/.exec(s),f=/[?&]tema=(chiaro|scuro)/.exec(s),"
         "o=m?m[1]:h<5?'notte':h<12?'mattino':h<18?'giorno':h<22?'sera':'notte',t=null,z=0;try{t=localStorage.getItem('serena:aspetto');z=+localStorage.getItem('serena:testo')||0}catch(e){}"
         "if(f)t=f[1];d.className='js';d.dataset.ora=o;d.dataset.tema=(t==='scuro'||(t!=='chiaro'&&(o==='notte'||matchMedia('(prefers-color-scheme: dark)').matches)))?'scuro':'chiaro';"
         "if(z){d.style.fontSize=['','112.5%','128%'][z];d.dataset.testo=z}})()</script>")
# il numero accanto a «I tuoi salvati» lo scrive assets/sito.js leggendo il browser; senza niente salvato non compare
CONTA = '<em class="conta" data-conta hidden></em>'
AA_SCELTE = ''.join(f'<button type="button" data-aa-v="{i}" aria-pressed="false"><b aria-hidden="true">{a}</b><span>{t}</span></button>' for i, (a, t) in enumerate([('A', 'Normale'), ('A+', 'Grande'), ('A++', 'Molto grande')]))
ESEMPI = ['non vuole dormire', 'domani ho il pediatra', 'spostare una visita', 'le medicine di mamma', 'iscrizione al nido', 'dove trovo un referto']

# Lo stile sta dentro ogni pagina (10 KB compressi): la pagina compare senza aspettare un secondo file. La fonte resta assets/stile3.css.
STILE = re.sub(r'\s*([{};,])\s*', r'\1', re.sub(r'/\*.*?\*/', '', open(os.path.join(ROOT, 'assets', 'stile3.css'), encoding='utf-8').read(), flags=re.S)).replace(';}', '}').strip()
SCRITTI = []
def page(path, title, desc, body, ld=None, cls='', seo=None, og=None, pre='', canon=None, stile='', cerca=True):
    # cerca=False: niente casella «Cerca» in testata (su /ig/ in cima c'è l'app, la ricerca non serve alla pagina)
    canon = canon or SITE + path   # canon: per una pagina scritta a due indirizzi (/gestionale/ → /scopri/)
    t = 'serenainmente · Serena, parole e idee per chi si prende cura della famiglia' if path == '/' else f'{seo or title} · serenainmente'
    if path == '/' and not ld:
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebSite", "name": "serenainmente", "alternateName": ["Serena", "Serena in mente"], "url": SITE + "/",
             "potentialAction": {"@type": "SearchAction", "target": SITE + "/guide/?q={q}", "query-input": "required name=q"}},
            {"@type": "Organization", "name": "Serena", "alternateName": "serenainmente", "url": SITE + "/",
             "logo": SITE + "/assets/brand/avatar-320.png", "sameAs": [IG, "https://www.pinterest.com/serenainmente/"]}]}
    ldj = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ''
    navl = ''.join(f'<a href="~{h}"{" aria-current=page" if qui(path, h) else ""}>{l}</a>' for h, l in NAV)
    sv_cur = ' aria-current=page' if path == '/salvati/' else ''
    navl += f'<a class="nav-salvati" href="~/salvati/"{sv_cur}>{ic("bookmark","ic-s")}<span>I tuoi salvati</span>{CONTA}</a>'
    navl_m = ''.join(f'<a href="~{h}"{" aria-current=page" if qui(path, h) else ""}><span>{l}</span>{ic("chev","ic-s")}</a>' for h, l in [('/', 'Inizio')] + NAV[:2] + MENU_M + NAV[2:])
    navl_m += f'<a class="menu-salvati" href="~/salvati/"{sv_cur}><span>I tuoi salvati{CONTA}</span>{ic("chev","ic-s")}</a>'
    navl_m += f'<button class="menu-tema" type="button" data-tema-btn aria-label="Cambia aspetto"><span>Aspetto chiaro o scuro</span><span class="luna">{ic("moon")}</span><span class="sole">{ic("sun")}</span></button>'
    banner = '<div class="preview-bar">Anteprima del nuovo sito · non ancora pubblicata</div>' if PREVIEW else ''
    rel = '../' * len([x for x in path.strip('/').split('/') if x])
    out = f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(t)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">{'<meta name="robots" content="noindex">' if path in ('/privacy/', '/404/', '/salvati/', '/senza-rete/') or path.startswith(('/libri/', '/n/')) or (path == INSTALLA and not INSTALLA_APERTA) else ''}
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:type" content="{'article' if (path.startswith('/guide/') and path != '/guide/') or (path.startswith('/da-sapere/') and path != '/da-sapere/') else 'website'}">
<meta property="og:image" content="{SITE}/{og or "assets/og.png"}">
<meta name="p:domain_verify" content="82dca4ec0359bf826162f0392b29bb0c"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta property="og:locale" content="it_IT">
<meta name="theme-color" content="#7F4E5C">
<meta name="google-site-verification" content="urb5XcUNd0QsSnqqtO49dSjLHeByMvfosPu2Gs2IMlY">
<link rel="icon" type="image/png" href="~/assets/brand/favicon-48.png">
<link rel="apple-touch-icon" href="~/assets/brand/apple-touch-icon.png">
<link rel="preload" href="{rel if REL else '/'}assets/fonts/fraunces-it-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{rel if REL else '/'}assets/fonts/dm-sans-it-400.woff2" as="font" type="font/woff2" crossorigin>{f'<link rel="preload" href="{rel if REL else "/"}assets/fonts/fraunces-it-400-corsivo.woff2" as="font" type="font/woff2" crossorigin>' if re.search(r'<h1[^>]*>(?:(?!</h1>).)*<em>', body, re.S) else ''}
{pre}<style>{STILE.replace('url(fonts/', 'url(' + (rel if REL else '/') + 'assets/fonts/')}</style>{stile}
{PRIMA}
{'' if PREVIEW else UMAMI}
{ldj}
</head>
<body class="{cls}" data-base="{rel if REL else '/'}"{' data-rel="1"' if REL else ''}>
{banner}
<a class="skip" href="#contenuto">Vai al contenuto</a>
<header class="hd">
<div class="hd-in">
<a class="brand" href="~/" aria-label="serenainmente, pagina iniziale">{LOGO}</a>
{f'<a class="campo-hd" href="~/guide/#cerca" data-cerca role="button" data-umami-event="cerca-apri-casella"><span>Cerca: scrivi cosa ti serve</span><i>{ic("search")}<b>Cerca</b></i></a>' if cerca else ''}
<div class="hd-act">
<button class="icbtn aa" type="button" data-aa aria-expanded="false" aria-controls="aa-p" aria-label="Grandezza del testo: normale. Tocca per cambiarla"><b aria-hidden="true"></b><small aria-hidden="true">Testo</small></button>
<button class="icbtn tema" type="button" data-tema-btn aria-label="Cambia aspetto"><span class="luna">{ic('moon')}</span><span class="sole">{ic('sun')}</span></button>
<details class="menu-m"><summary class="icbtn" aria-label="Menu"><span class="ap">{ic('menu')}<span>Menu</span></span><span class="ch">{ic('close')}<span>Chiudi</span></span></summary>
<nav class="menu-p" aria-label="Menu">{navl_m}</nav></details>
</div>
<div class="aa-p" id="aa-p" role="group" aria-labelledby="aa-t" hidden><p id="aa-t">Grandezza del testo</p><div class="aa-s">{AA_SCELTE}</div></div>
</div>
<nav class="nav-d" aria-label="Menu principale"><div class="nav-in">{navl}</div></nav>
</header>
<main id="contenuto">
{body}
</main>
<footer class="ft">
<div class="ft-in">
<div class="ft-brand"><a class="brand" href="~/">{LOGO_PIEDE}</a><p>Guide brevi con le loro fonti, strumenti gratuiti e parole in cui ritrovarsi, per chi si prende cura della famiglia.</p>
<a class="ft-ig" href="{IG}" rel="noopener" data-umami-event="instagram">{ic('insta')} Segui @serenainmente</a></div>
<nav aria-label="Esplora"><h2>Esplora</h2><ul><li><a href="~/guide/">Guide</a></li><li><a href="~/da-sapere/">Da sapere</a></li><li><a href="~/domande/">Domande rapide</a></li><li><a href="~/vocabolario/">Il vocabolario di Serena</a></li><li><a href="~/risorse/">Strumenti gratuiti</a></li>{FRASI_LI}</ul></nav>
<nav aria-label="Il libro e l'app"><h2>Il libro e l'app</h2><ul><li><a href="~/il-libro/" data-umami-event="piede-libro"><span>Il libro <em>Nascita</em></span></a></li><li><a href="~/scopri/" data-umami-event="piede-app">L'app di Serena</a></li></ul></nav>
<nav aria-label="Serena"><h2>Serena</h2><ul><li><a href="~/chi-e-serena/">Chi è Serena</a></li><li><a href="~/metodo/">Il metodo</a></li><li><a href="~/fonti/">Le fonti</a></li><li><a href="~/correzioni/">Correzioni</a></li><li><a href="~/salvati/">I tuoi salvati</a></li><li><a href="~/privacy/">Privacy</a></li><li><a href="~/note-legali/">Note legali</a></li><li><a href="mailto:{MAIL}?subject=Segnalazione">Scrivi o segnala un errore</a></li></ul></nav>
</div>
<div class="ft-low"><p>Serena è ideata e curata da una persona, con il supporto dell'intelligenza artificiale per testi, immagini e verifica delle fonti. Informazioni generali: non sostituiscono il parere del pediatra o del medico.</p>
<p>Questo sito non usa cookie e non ti chiede dati. Come contiamo le visite: <a href="~/privacy/">Privacy</a>. © {datetime.date.today().year} serenainmente.it <button class="btn btn-line btn-sm" type="button" data-tema-auto hidden>Torna all'aspetto che segue l'ora</button></p></div>
</footer>
<dialog class="foglio" id="cerca" data-src="~/assets/cerca-dati.js?v={INDICE_V}" aria-label="Cerca nel sito">
<div class="fg-in"><form class="fg-top" role="search">{ic('search')}<label class="sr" for="q">Cerca nelle guide di Serena</label><input id="q" type="search" placeholder="Che cosa cerchi?" autocomplete="off" enterkeyhint="search"><button type="button" class="icbtn" data-chiudi aria-label="Chiudi la ricerca">{ic('close')}</button></form>
<div class="fg-body"><div data-prima><h2>Per esempio</h2><ul class="esempi">{''.join(f'<li><button type="button" data-q="{e(x)}">{e(x)}</button></li>' for x in ESEMPI)}</ul><p class="small" style="margin-top:14px">La ricerca guarda nelle guide, nelle schede e negli strumenti di Serena. Quello che scrivi resta su questo telefono o computer.</p></div>
<div class="fg-esiti" data-esiti aria-live="polite"></div></div></div>
</dialog>
<script defer src="~/assets/sito.js?v={ver('assets', 'sito.js')}"></script>
</body>
</html>
'''
    def fix(m):
        attr, p = m.group(1), m.group(2)
        if not REL:
            return f'{attr}="/{p}'
        if p == '' or p.startswith('#'):
            return f'{attr}="{rel}index.html{p}'
        if re.match(r'[^?#]*/(\?|#|$)', p):
            base, _, tail = re.match(r'([^?#]*/)([?#]?)(.*)', p).groups()
            return f'{attr}="{rel}{base}index.html{_}{tail}'
        return f'{attr}="{rel}{p}'
    out = re.sub(r'(href|srcset|src|poster)="~/([^"]*)', fix, out)
    out = out.replace(' ~/assets/', ' ' + (rel if REL else '/') + 'assets/')
    if path == '/404/': full = os.path.join(OUT, '404.html')
    else: full = os.path.join(OUT, path.strip('/'), 'index.html') if path != '/' else os.path.join(OUT, 'index.html')
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(out); SCRITTI.append(full)
    return path

FONTI = {f['id']: f for f in D['fonti']}
def src_block(fid):
    f = FONTI[fid]; dom = f['url'].split('/')[2].replace('www.', '')
    # «pagina in inglese» solo se la pagina è davvero in inglese: campo «lingua»: "en" nella fonte, oppure /en/ o /English/ nell'indirizzo
    # (non basta il dominio: europa.eu, AT-32, è una pagina in italiano)
    it = f.get('lingua', 'en' if re.search(r'/(en|english)/', f['url'], re.I) else 'it') != 'en'
    nota = f'<span class="type">{e(f["nota"])}</span>' if f.get('nota') else ''
    return f'''<li class="src"><span class="org">{e(f['ente'])}, {e(str(f['anno']))}</span><span class="ttl">{e(f['titolo'])}</span><span class="type">{e(f['tipo'])}{'' if it else ' · pagina in inglese'}</span>{nota}<a href="{e(f['url'])}" target="_blank" rel="noopener">Apri la fonte su {e(dom)}<span class="sr"> (si apre in una nuova scheda)</span> {ic('esterno','ic-s')}</a></li>'''

def share(path, title, domanda='Ti è utile? Mandala a chi ne ha bisogno.'):
    url = SITE + path
    wa = 'https://wa.me/?text=' + e(urllib.parse.quote(f"{title} {url}"))
    return f'''<div class="share noprint"><p>{domanda}</p>
<div class="row"><button class="btn" type="button" hidden data-share data-umami-event="condividi" data-title="{e(title)}" data-url="{url}">Manda o salva in Note</button><a class="btn btn-line" href="{wa}" rel="noopener" data-umami-event="whatsapp">Manda su WhatsApp</a><button class="btn btn-line" type="button" data-copytext="{url}" data-done="Indirizzo copiato" data-umami-event="copia-link">Copia l'indirizzo</button></div></div>'''
def salva(path, title):
    return (f'<button class="btn btn-line btn-sm" type="button" hidden data-salva="{path}" data-title="{e(title)}" aria-pressed="false" data-umami-event="salva-per-dopo">{ic("bookmark","ic-s")}<span>Salva per dopo</span></button>'
            f'<button class="btn btn-line btn-sm" type="button" hidden data-ricorda="{path}" data-title="{e(title)}" data-umami-event="ricorda-domattina">{ic("calendar","ic-s")}<span>Ricordamelo domattina</span></button>')

VALORI = [('book', 'Fonti aperte', 'Ogni dato con la sua fonte, da aprire'),
          ('list', 'Cose pratiche', 'Da fare oggi, in pochi minuti'),
          ('lock', 'Niente dati', 'Nessun cookie, nessun account'),
          ('leaf', 'Nessuna pubblicità', 'Nessuno sponsor dietro i consigli')]
def valori():
    return '<ul class="values" aria-label="I valori di Serena">' + ''.join(f'<li><span class="tic">{ic(i)}</span><span><b>{t}</b><small>{s}</small></span></li>' for i, t, s in VALORI) + '</ul>'

IGCARD = f'''<a class="igcard vetro" href="{IG}" rel="noopener" data-umami-event="instagram"><img src="~/assets/brand/avatar-160.png" alt="" width="52" height="52" loading="lazy"><span><b>@serenainmente</b><small>Ogni mattina alle 10, una cosa utile</small></span><span class="go">Segui {ic('arrow','ic-s')}</span></a>'''

GEST = '~/scarica/gestionale-di-famiglia.xlsx'
SHEETS = D.get('gestionale_sheets_url')
GEST_PUNTI = ['Prima gli impegni: cosa, quando e per chi', 'Scrivi una volta, si aggiorna ovunque',
              'Funziona con Excel, Fogli Google e Numbers', 'Gratuito, e i tuoi dati restano tuoi']

pages = []

STAMPABILI = [('settimana-sul-frigo', 'La settimana di tutti', 'Un foglio da attaccare al frigo: chi va dove, visite, chi accompagna'),
              ('domande-per-il-pediatra', 'Prima della visita dal pediatra', 'Cosa hai notato, le domande in ordine, cosa ha detto il medico'),
              ('lista-delle-medicine', 'La lista delle medicine, scritta insieme', 'Per chi segue un genitore o un nonno: da compilare a quattro mani')]
STN = {f: (t, d) for f, t, d in STAMPABILI}
ST_PER = {'settimana-sul-frigo': 'bambino anziano', 'domande-per-il-pediatra': 'bambino', 'lista-delle-medicine': 'anziano'}
# pagine dedicate ai fogli da stampare: /stampabili/<slug>/
SP_INFO = {
 'settimana-sul-frigo': dict(
   seo='Planner settimanale per la famiglia da stampare (PDF gratis)', h1='La settimana di tutti: il foglio da stampare',
   intro='Un foglio A4 orizzontale da attaccare al frigo: chi va dove, le visite, chi accompagna e chi va a prendere, cosa preparare. Lo vede tutta la famiglia, così non lo deve ricordare una persona sola.',
   contiene=['I sette giorni, dal lunedì alla domenica', 'Chi va dove: scuola, lavoro, sport', 'Visite e appuntamenti', 'Chi accompagna, chi va a prendere', 'Cosa preparare o portare, e cosa c\'è a tavola'],
   come=['Stampalo la domenica sera, anche in bianco e nero.', 'Scrivetelo insieme, a matita: le settimane cambiano, e va bene così.', 'Attaccalo dove passano tutti: il frigo, la porta d\'ingresso.'],
   orient='orizzontale', guida='cartellina-di-famiglia', tool='gestionale'),
 'domande-per-il-pediatra': dict(
   seo='Domande da fare al pediatra: il foglio da stampare (PDF gratis)', h1='Prima della visita dal pediatra: il foglio da stampare',
   intro='Un foglio A4 da compilare a casa, con calma. In ambulatorio i minuti volano: qui le domande non si perdono, e c\'è lo spazio per scrivere cosa ha detto il medico.',
   contiene=['Per chi, quando, quale medico', 'Perché andate e cosa hai notato', 'Le domande, la più importante per prima', 'Cosa fare a casa e quando richiamare', 'Cosa portare e cosa sapere prima di uscire'],
   come=['Compilalo la sera prima, in cinque minuti.', 'Mettilo con la tessera sanitaria e il libretto.', 'In ambulatorio leggi le domande in ordine e scrivi le risposte.'],
   orient='verticale', guida='domande-per-il-pediatra', tool='preparo'),
 'lista-delle-medicine': dict(
   seo='Lista dei farmaci da stampare per anziani e familiari (PDF gratis)', h1='La lista delle medicine, scritta insieme',
   intro='Un foglio A4 verticale, a caratteri grandi, per chi segue un genitore o un nonno: le medicine di ogni giorno, quelle solo al bisogno, il medico e la farmacia. Si compila a quattro mani, con chi le prende: serve a ricordare, non a decidere.',
   contiene=['Nome, medico di famiglia e farmacia', 'Allergie o medicine da evitare', 'Dodici righe per le medicine di ogni giorno: quanto e quando', 'Dietro: le medicine solo quando servono', 'Le domande per la prossima visita'],
   come=['Scrivetela insieme, con le confezioni davanti.', 'Stampala fronte e retro: sono due pagine.', 'Una copia nel portafoglio, una sul frigo.', 'Portatela a ogni visita e aggiornatela quando il medico cambia qualcosa.'],
   orient='verticale', guida='lista-medicine-genitore-anziano', tool='medicine'),
}
def eta_mesi(s):
    """«0-3 mesi» → (0, 3); «1-2 anni» → (12, 35); «Meno di 3 anni» → (0, 35); «Da 3 a 18 anni» → (36, 227). Serve a trovare la riga giusta."""
    m = re.match(r'\s*(\d+)\s*-\s*(\d+)\s*(mesi|anni)\s*$', s)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return (a, b) if m.group(3) == 'mesi' else (a * 12, b * 12 + 11)
    m = re.match(r'\s*Meno di (\d+) anni\s*$', s)
    if m: return (0, int(m.group(1)) * 12 - 1)
    m = re.match(r'\s*Da (\d+) a (\d+) anni\s*$', s)
    if m: return (int(m.group(1)) * 12, int(m.group(2)) * 12 - 1)
    if s.strip().startswith('Maggiorenni'): return (216, 1439)
    return None
def per_eta(t): return bool(t) and all(eta_mesi(r[0]) for r in t['righe'])
def tabella(t):
    if not t: return ''
    pe = per_eta(t)
    th = ''.join(f'<th scope="col">{e(c)}</th>' for c in t['colonne'])
    pila = t.get('pila') or max(len(c) for r in t['righe'] for c in r) > 34  # «pila»: true in dati.json impila le righe anche con celle brevi (tabelle a 3 colonne sul telefono)
    def tr(r):
        at = ' data-eta="%d-%d"' % eta_mesi(r[0]) if pe else ''
        return f'<tr{at}>' + ''.join((f'<th scope="row">{e(c)}</th>' if i == 0 else f'<td data-l="{e(t["colonne"][i])}">{e(c)}</td>') for i, c in enumerate(r)) + '</tr>'
    nota = '<p class="tua-n" data-tua-n hidden>In evidenza le righe delle età che hai indicato nella pagina iniziale.</p>' if pe else ''
    return f'<section><h2>{e(t["titolo"])}</h2><div class="tbl{' pila' if pila else ''}"><table><thead><tr>{th}</tr></thead><tbody>{"".join(tr(r) for r in t["righe"])}</tbody></table></div>{nota}</section>'
def strumento_breve(key):
    if not key: return ''
    h, t = {'gestionale': ('/scopri/', 'L\'app di Serena'), 'preparo': ('/strumenti/preparo-la-visita/', 'Apri «Preparo la visita»'), 'medicine': ('/strumenti/medicine-di-casa/', 'Apri «Medicine di casa»')}.get(key, (None, None))
    if key == 'gestionale': return ''
    if not h: f = key.split(':', 1)[1]; h, t = f'/stampabili/{f}/', 'Guarda il foglio da stampare'
    return f'<a class="btn btn-full" href="~{h}" data-umami-event="guida-strumento-alto">{t} {ic("arrow","ic-s")}</a>'
def strumento_box(key):
    if not key: return ''
    if key == 'gestionale':
        return f'''<aside class="tool"><span class="chip">Gratis, sul telefono</span><h2>L'app di Serena</h2><p>Visite, scadenze, medicine e documenti di tutta la famiglia, in un posto solo. Quello che scrivi resta sul tuo telefono.</p><a class="btn" href="~/scopri/" data-umami-event="guida-strumento" data-umami-event-tool="gestionale">Scopri l'app {ic('arrow','ic-s')}</a></aside>'''
    if key == 'preparo':
        return f'''<aside class="tool"><span class="chip">Strumento gratuito, dal telefono</span><h2>Preparo la visita</h2><p>Scrivi a casa cosa hai notato e le domande in ordine; in ambulatorio le hai davanti, con lo spazio per le risposte. Resta solo sul tuo telefono.</p><a class="btn" href="~/strumenti/preparo-la-visita/" data-umami-event="guida-strumento" data-umami-event-tool="preparo">Apri lo strumento {ic('arrow','ic-s')}</a></aside>'''
    if key == 'medicine':
        return f'''<aside class="tool"><span class="chip">Strumento gratuito, dal telefono o dal computer</span><h2>Medicine di casa</h2><p>Scrivi la lista una volta: la stampi grande, la mandi a un familiare o al medico, e il calendario ti ricorda gli orari. Resta solo sul tuo telefono o computer.</p><div class="row"><a class="btn" href="~/strumenti/medicine-di-casa/" data-umami-event="guida-strumento" data-umami-event-tool="medicine">Apri lo strumento {ic('arrow','ic-s')}</a><a class="btn btn-line" href="~/stampabili/lista-delle-medicine/">Oppure il foglio da stampare</a></div></aside>'''
    f = key.split(':', 1)[1]; t, d = STN[f]
    return f'''<aside class="tool"><span class="chip">Foglio da stampare, gratis</span><h2>{e(t)}</h2><p>{e(d)}. Un foglio da compilare a penna.</p><div class="row"><a class="btn" href="~/scarica/{f}.pdf" download data-umami-event="stampabile" data-umami-event-file="{f}">{ic('download','ic-s')} Scarica il foglio (PDF)</a><a class="btn btn-line" href="~/stampabili/{f}/">Guardalo prima</a></div></aside>'''
# (indirizzo, titolo, descrizione, icona, chiave, per chi, miniatura, etichetta)
TOOLS = [('/strumenti/preparo-la-visita/', 'Preparo la visita', 'Le domande in ordine e lo spazio per le risposte. Si usa dal telefono.', 'list', 'preparo', 'bambino anziano', None, 'Dal telefono'),
         ('/strumenti/medicine-di-casa/', 'Medicine di casa', 'La lista delle medicine, da stampare grande o mandare, con i promemoria degli orari.', 'clock', 'medicine', 'anziano', None, 'Telefono e computer'),
         ('/scopri/', 'L\'app di Serena', 'Visite, scadenze, medicine, documenti e la settimana di casa, sul telefono.', 'calendar', 'gestionale', 'bambino anziano', mini('app'), 'Sul telefono · gratis')] + \
        [(f'/stampabili/{f}/', t, d + '.', 'download', f, ST_PER[f], mini('foglio-' + f), 'Da stampare') for f, t, d in STAMPABILI]
def anteprima(k):
    """Mini-anteprima animata di uno strumento, con dati di esempio (inventati). Parte quando si vede e gira una volta
    (assets/sito.js, «anteprime»); senza script o con il movimento ridotto si vede ferma, già compiuta. È un'illustrazione: aria-hidden."""
    cb = '<i class="an-cb">' + ic('check', 'ic-s') + '</i>'
    if k == 'preparo':
        righe = (f'<span class="an-r an-fatta">{cb}<span>Febbre da ieri</span></span>'
                 f'<span class="an-r"><i class="an-cb"></i><span>Mangia poco</span></span>'
                 f'<span class="an-r an-nuova an-entra"><i class="an-cb"></i><span>Torna al nido?</span></span>')
        hd = 'Dal pediatra'
    elif k == 'medicine':
        righe = ('<span class="an-r"><b>08:00</b><span>Farmaco A</span></span>'
                 '<span class="an-r"><b>13:00</b><span>Farmaco B</span></span>'
                 '<span class="an-r an-entra"><b>20:00</b><span>Farmaco A</span></span>')
        hd = 'Per papà'
    else: return ''
    return f'<span class="ante an-{k}" data-ante aria-hidden="true"><span class="an-hd"><span>{hd}</span><em>esempio</em></span>{righe}</span>'
def tools_fila():
    def c(h, t, d, i, k, per, im, et):
        top = f'<img class="thumb" src="~/assets/stampabili/{k}-sm.webp" alt="" width="560" height="350" loading="lazy" decoding="async">' if esiste('assets', 'stampabili', f'{k}-sm.webp') else (anteprima(k) or f'<span class="tic">{ic(i)}</span>')
        return f'<li><a class="tcard vetro" href="~{h}" data-umami-event="home-strumento" data-umami-event-tool="{k}">{top}<b>{e(t)}</b><small>{e(d)}</small><span class="chip">{et}</span></a></li>'
    return '<ul class="fila">' + ''.join(c(*x) for x in TOOLS if x[0] != '/scopri/') + '</ul>'  # in home l'app ha la sua sezione «Il libro e l'app di Serena»

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
def checklist_xlsx(g):
    """Crea guide/<slug>/checklist.xlsx: nella colonna «Fatto» si sceglie Sì da un menu, e la riga si colora e si barra."""
    wb = Workbook(); ws = wb.active; ws.title = 'Lista'
    malva, ink = '97606F', '3A2C30'
    ws.column_dimensions['A'].width = 11; ws.column_dimensions['B'].width = 60; ws.column_dimensions['C'].width = 28
    ws['A1'] = g['titolo']; ws['A1'].font = Font(name='Georgia', size=16, bold=True, color=ink); ws.merge_cells('A1:C1')
    ws['A2'] = 'Tocca una casella della colonna «Fatto» e scegli Sì: la riga si colora.'; ws['A2'].font = Font(size=11, italic=True, color='5F4D52'); ws.merge_cells('A2:C2')
    ws.row_dimensions[1].height = 28; ws.row_dimensions[2].height = 20
    for col, t in zip('ABC', ['Fatto', 'Cosa', 'Note']):
        c = ws[f'{col}4']; c.value = t; c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=malva)
        c.alignment = Alignment(vertical='center'); ws.row_dimensions[4].height = 22
    thin = Side(style='thin', color='EADCDF'); box = Side(style='medium', color=malva)
    dv = DataValidation(type='list', formula1='"Sì,No"', allow_blank=True, showDropDown=False)
    dv.promptTitle = 'Fatto?'; dv.prompt = 'Scegli Sì quando è fatto'; dv.showInputMessage = True; ws.add_data_validation(dv)
    n = len(g.get('checklist', []))
    for i, item in enumerate(g.get('checklist', []), start=5):
        ws[f'A{i}'].alignment = Alignment(horizontal='center', vertical='center'); ws[f'A{i}'].font = Font(size=12, bold=True, color=malva)
        ws[f'A{i}'].border = Border(left=box, right=box, top=box, bottom=box)
        ws[f'B{i}'] = item; ws[f'B{i}'].alignment = Alignment(wrap_text=True, vertical='center'); ws.row_dimensions[i].height = 26
        dv.add(ws[f'A{i}'])
        for col in 'BC': ws[f'{col}{i}'].border = Border(bottom=thin)
    if n:
        ws.conditional_formatting.add(f'A5:C{4 + n}', FormulaRule(formula=['$A5="Sì"'], fill=PatternFill('solid', bgColor='E3ECDD', fgColor='E3ECDD'), font=Font(strike=True, color='5F4D52')))
        ws[f'B{6 + n}'] = '=COUNTIF(A5:A%d,"Sì")&" su %d fatte"' % (4 + n, n); ws[f'B{6 + n}'].font = Font(bold=True, color=malva)
    k = 8 + n
    ws[f'B{k}'] = f"Da serenainmente.it/guide/{g['slug']}/ · {g['avvertenza']}"; ws[f'B{k}'].font = Font(size=9, color='5F4D52'); ws[f'B{k}'].alignment = Alignment(wrap_text=True, vertical='top'); ws.merge_cells(f'B{k}:C{k}'); ws.row_dimensions[k].height = 54
    ws.freeze_panes = 'A5'; ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = 'portrait'; ws.page_setup.fitToWidth = 1; ws.print_options.horizontalCentered = True
    d = os.path.join(ROOT, 'guide', g['slug']); os.makedirs(d, exist_ok=True)
    wb.save(os.path.join(d, 'checklist.xlsx'))


# ---------- guide ----------
# «Calcola la scadenza»: il conto lo fa il telefono con la regola scritta nella guida (vedi assets/sito.js)
def storia(g):
    """Cosa è cambiato in una guida: voci scritte a mano in dati.json («storia»: [[data, testo], …]), più la prima versione."""
    return sorted([tuple(x) for x in g.get('storia', [])], reverse=True) + [(g['data'], 'prima versione.')]
# nelle guide di pratiche e documenti la sezione «perché» dice chi ne ha diritto o cosa sapere prima: il titolo segue il contenuto
PERCHE_T = {'indennita-di-accompagnamento': 'Chi ne ha diritto', 'esenzione-ticket': 'Chi ne ha diritto', 'carta-identita-bambini': 'Da sapere prima',
            'iscrizioni-nido-e-scuola': 'Date e regole, in breve', 'certificato-vaccinale': 'Quando serve', 'certificato-sport-bambini': 'Le regole, in breve',
            'bonus-asilo-nido': 'Chi ne ha diritto', 'congedo-parentale': 'Le regole, in breve', 'permessi-legge-104': 'Chi ne ha diritto',
            'invalidita-civile-anziani': 'Da sapere prima', 'badante-in-regola': 'Da sapere prima', 'amministratore-di-sostegno': 'Quando serve',
            'pratiche-online-per-un-genitore': 'Da sapere prima', 'prenotare-con-il-cup': 'Da sapere prima', 'svezzamento': 'Le indicazioni, in breve',
            'neonato-documenti-primi-giorni': 'Da sapere prima'}
for _g in D['guide']:
    if _g.get('perche_titolo'): PERCHE_T[_g['slug']] = _g['perche_titolo']
CALC = {'carta-identita-bambini': ('cie', 'Rinnovare la carta d\'identità'), 'certificato-sport-bambini': ('anno', 'Rinnovare il certificato per lo sport')}
def calcolo(g):
    if g['slug'] not in CALC: return ''
    tipo, tit = CALC[g['slug']]
    nasc = '<label><span>Data di nascita</span><input type="date" data-nascita></label>' if tipo == 'cie' else ''
    return (f'<section class="box box-salvia calc noprint" data-calc="{tipo}" data-titolo="{e(tit)}" data-url="{SITE}/guide/{g["slug"]}/"><h2>Calcola la scadenza</h2>'
            f'<div class="pv-grid2">{nasc}<label><span>Data di rilascio</span><input type="date" data-rilascio></label></div>'
            f'<p class="calc-o" data-esito aria-live="polite"></p><button class="btn" type="button" data-cal hidden data-umami-event="scadenza-calendario">{ic("calendar","ic-s")} Mettila in calendario</button>'
            f'<p class="small">Il conto lo fa il tuo telefono, con la regola scritta in questa guida: le date non arrivano a nessuno. Fa fede la data scritta sul documento.</p></section>')
def azioni_lista(g, cktext):
    u = f"{SITE}/guide/{g['slug']}/"
    return (f'<div class="row noprint"><button class="btn" type="button" hidden data-sharetext="{cktext}" data-umami-event="checklist-note">Salva in Note o Promemoria</button>'
            f'<button class="btn btn-line" type="button" data-ics data-umami-event="checklist-calendario">{ic("calendar","ic-s")} Ricordamelo domattina</button>'
            f'<button class="btn btn-line" type="button" data-stampa-lista data-umami-event="checklist-stampa">Stampa solo la lista</button>'
            f'<button class="btn btn-line" type="button" data-copialista data-umami-event="checklist-copia">Copia la lista</button>'
            f'<button class="btn btn-line" type="button" data-ckreset hidden>Azzera le spunte</button></div>')
# «Come è stata fatta questa guida»: dice il vero su chi l'ha controllata. Le guide di dati.json le ha lette e approvate una persona;
# quelle delle aree (gen/contenuti/*.json, campo «area») le ha controllate un revisore indipendente che usa anch'esso l'IA.
FATTA_LETTA = "Scritta con il supporto dell'intelligenza artificiale; letta e approvata da una persona prima di uscire."
FATTA_AREA = "Scritta con il supporto dell'intelligenza artificiale a partire dalle fonti ufficiali indicate; controllata fonte per fonte, prima di uscire, da un revisore indipendente che usa anch'esso l'intelligenza artificiale."
FATTA_AREA_SENZA = "Scritta con il supporto dell'intelligenza artificiale; controllata prima di uscire da un revisore indipendente che usa anch'esso l'intelligenza artificiale."
# le guide vicine al libro «Nascita»: una riga sola dopo le fonti, mai tra i passi
GUIDE_LIBRO = {'neonato-documenti-primi-giorni', 'primi-giorni-a-casa-con-il-neonato', 'aiuti-per-la-nascita-2026', 'scegliere-dove-partorire'}
LIBRO_RIGA = '<a class="libro-riga vetro noprint" href="~/il-libro/" data-umami-event="guida-libro"><img src="~/assets/mini/il-libro.webp" alt="" width="56" height="56" loading="lazy" decoding="async"><span>Per ricordare questi mesi c\'è <em>Nascita</em>, il libro dei primi due anni da scrivere a mano.</span>' + ic('arrow', 'ic-s') + '</a>'
for g in GUIDE:
    a = ARGN[g['arg']]
    if g.get('checklist'): checklist_xlsx(g)
    steps = ''.join(f'<li><details id="passo-{i+1}"{" open" if i == 0 else ""}><summary data-leggi>{e(s[0])}</summary><p data-leggi>{e(s[1])}</p></details></li>' for i, s in enumerate(g['passi']))
    breve = ''.join(f'<li><a href="#passo-{i+1}">{e(s[0])}</a></li>' for i, s in enumerate(g['passi']))
    errori = ''.join(f'<li data-leggi>{e(x)}</li>' for x in g.get('errori', []))
    check = ''.join(f'<li><label><input type="checkbox" data-ck="{g["slug"]}-{i}"><span class="cbx" aria-hidden="true">{ic("check","ic-s")}</span><span>{e(x)}</span></label></li>' for i, x in enumerate(g.get('checklist', [])))
    cktext = e(g['titolo'] + '\n' + '\n'.join('☐ ' + x for x in g.get('checklist', [])) + '\nserenainmente.it/guide/' + g['slug'] + '/')
    d0 = datetime.date.fromisoformat(g['agg']); m6 = d0.month + 6; prossimo = f"{MESI[(m6 - 1) % 12]} {d0.year + (m6 - 1) // 12}"
    if g.get('ricontrolla'): prossimo = f"{MESI[int(g['ricontrolla'][5:7]) - 1]} {g['ricontrolla'][:4]}"
    segnala = 'mailto:' + MAIL + '?subject=' + urllib.parse.quote('Segnalazione: ' + g['titolo'])
    fonti = ''.join(src_block(fid) for fid in g['fonti'])
    nf = len(g['fonti'])
    # «Continua a leggere»: prima le guide scelte a mano in dati.json («correlate»), poi quelle dello stesso argomento, poi le altre
    rel = [GN[s] for s in g.get('correlate', []) if s in GN and GN[s] is not g]
    corr = rel + [x for x in GUIDE if x is not g and x not in rel and x['arg'] == g['arg']] + [x for x in GUIDE if x is not g and x not in rel and x['arg'] != g['arg']]
    gp = f"/guide/{g['slug']}/"
    pt = PERCHE_T.get(g['slug'], 'Perché aiuta')
    indice = ''.join(f'<li><a href="#{h}">{t}</a></li>' for h, t, ok in [('passo-1', 'Come si fa', True), ('perche', pt, True), ('errori', 'Errori comuni', bool(g.get('errori'))), ('lista', 'La lista da spuntare', bool(g.get('checklist'))), ('fonti', 'Le fonti', bool(g['fonti']))] if ok)
    fonti_meta = f'<a href="#fonti">{nf} {"fonte" if nf == 1 else "fonti"}, da aprire</a>' if nf else ''
    lista = (f'<section class="box box-salvia ck" id="lista" data-titolo="{e(g["titolo"])}" data-url="{SITE}{gp}"><div class="ck-hd"><svg class="anello" viewBox="0 0 48 48" aria-hidden="true"><circle class="p" cx="24" cy="24" r="20"/><circle class="v" cx="24" cy="24" r="20"/></svg><div><h2>La lista da spuntare</h2><p class="ck-n" data-ckn aria-live="polite"></p></div></div>'
             f'<ul class="check">{check}</ul><p class="small noprint">Le spunte restano salvate su questo telefono o computer.</p>{azioni_lista(g, cktext)}</section>') if check else ''
    body = f'''<article class="art">
<header class="art-hd wrap">
<nav class="crumbs" aria-label="Percorso"><span class="corta"><a href="~/guide/#{a[0]}">{ic('chev','ic-s ind')}{e(a[1])}</a></span><span class="lunga"><a href="~/">Inizio</a>{ic('chev','ic-s')}<a href="~/guide/">Guide</a>{ic('chev','ic-s')}<a href="~/guide/#{a[0]}">{e(a[1])}</a></span></nav>
<p class="occhiello">{e(a[1])} · {g['min']} minuti</p>
<h1 data-leggi>{e(g['titolo'])}</h1>
<div class="azioni noprint"><button class="btn btn-line btn-sm" type="button" hidden data-ascolta aria-pressed="false" data-umami-event="ascolta-guida">{ic('sound','ic-s')}<span>Ascolta la guida</span></button></div>
</header>
<div class="art-body wrap">
<section class="breve vetro" aria-label="In breve"><p class="breve-t" aria-hidden="true">In breve</p><p data-leggi>{e(g['sommario'])}</p>
{tabella(g.get('tabella')) if per_eta(g.get('tabella')) else ''}
{strumento_breve(g.get('strumento'))}
<h2 class="passi-t">Come si fa, un passo alla volta</h2>
<ol class="passi">{steps}</ol>
<dl class="facts"><div><dt>Tempo</dt><dd>{e(g['tempo'])}</dd></div><div><dt>Cosa serve</dt><dd>{e(g['serve'])}</dd></div></dl></section>
<div class="sotto-breve"><p class="meta"><span>{ic('clock','ic-s')} {g['min']} min di lettura</span><span>Aggiornata il {data_it(g['agg'])}</span>{fonti_meta}</p>
<div class="azioni noprint">{salva(gp, g['titolo'])}</div></div>
{LIBRO_RIGA if g['slug'] in GUIDE_LIBRO else ''}
<div class="lato noprint">{foto(g['slug'], '', 'art-img', sizes='(min-width:960px) 300px, 100vw')}<nav class="indice-p" aria-label="In questa pagina"><h2>In questa pagina</h2><ul>{indice}</ul></nav></div>
{'' if per_eta(g.get('tabella')) else tabella(g.get('tabella'))}
{calcolo(g)}
<section id="perche"><h2 data-leggi>{pt}</h2>{''.join(f'<p data-leggi>{e(p)}</p>' for p in g['perche'])}</section>
{f'<section class="ds-rim noprint" aria-labelledby="ds-rim-t"><h2 id="ds-rim-t">Da sapere, in un minuto</h2><ul class="rows">' + ''.join(riga_scheda(s) for s in schede_di_guida(g['slug'])) + '</ul></section>' if schede_di_guida(g['slug']) else ''}
{dq_rim(g['slug'])}
{f'<section class="box box-rosa" id="errori"><h2 data-leggi>Errori comuni</h2><ul class="plain">{errori}</ul></section>' if errori else ''}
{lista}
{strumento_box(g.get('strumento')) if g.get('strumento') == 'gestionale' else ''}
{f'<section id="fonti"><h2>Le fonti</h2><p class="small">Ogni dato di questa pagina viene da qui.</p><ul class="sources">{fonti}</ul></section>' if fonti else ''}
<details class="piega fatta" id="come-e-fatta"><summary>Come è stata fatta questa guida</summary>
<ul class="plain"><li>{f'{nf} {"fonte" if nf == 1 else "fonti"}, aperte e lette prima di scrivere' if nf else 'Consigli organizzativi: non cita dati sanitari'}.</li>{f'<li>Fonti controllate il {data_it(g["agg"])}. Prossimo controllo entro {prossimo}.</li>' if nf else ''}<li>{(FATTA_AREA if nf else FATTA_AREA_SENZA) if g.get('area') else FATTA_LETTA}</li></ul>
<p class="small"><b>Cosa è cambiato.</b> {' '.join(f"{data_it(d)}: {e(t)}" for d, t in storia(g))}</p>
<div class="row noprint"><a class="btn btn-line btn-sm" href="~/metodo/">Il metodo</a><a class="btn btn-line btn-sm" href="~/correzioni/">Tutte le correzioni</a></div></details>
<p class="small fatta-r">{f'Fonti controllate il {data_it(g["agg"])}; prossimo controllo entro {prossimo}. ' if nf else ''}<a href="{segnala}" data-umami-event="segnala-errore">Segnala un errore</a></p>
<aside class="box box-line"><b>Da sapere</b><p data-leggi>{e(g['avvertenza'])}</p></aside>
{share(gp, g['titolo'])}
</div>
<section class="related wrap noprint"><div class="sec-hd"><h2>Continua a leggere</h2><a class="more" href="~/guide/">Tutte le guide {ic('arrow','ic-s')}</a></div>
<ul class="rows">{''.join(riga_guida(x) for x in corr[:3])}</ul></section>
</article>'''
    url = f"{SITE}{gp}"
    art = {"@type": "Article", "headline": g['titolo'], "description": g['sommario'], "mainEntityOfPage": url,
          "datePublished": g['data'], "dateModified": g['agg'], "inLanguage": "it", "articleSection": a[1],
          "isAccessibleForFree": True,
          "author": {"@type": "Organization", "name": "Serena", "url": SITE + "/chi-e-serena/"},
          "publisher": {"@type": "Organization", "name": "Serena", "logo": {"@type": "ImageObject", "url": SITE + "/assets/brand/avatar-320.png"}}}
    if esiste('assets', 'foto', f"{g['slug']}.webp"): art["image"] = f"{SITE}/assets/foto/{g['slug']}.webp"
    if g['fonti']: art["citation"] = [{"@type": "CreativeWork", "name": FONTI[f]['titolo'], "url": FONTI[f]['url'], "publisher": FONTI[f]['ente']} for f in g['fonti']]
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Guide", "item": SITE + "/guide/"},
        {"@type": "ListItem", "position": 2, "name": a[1], "item": SITE + "/guide/#" + a[0]},
        {"@type": "ListItem", "position": 3, "name": g['titolo'], "item": url}]}
    ld = {"@context": "https://schema.org", "@graph": [art, crumbs]}
    ogp = f"assets/og/{g['slug']}.jpg" if esiste('assets', 'og', f"{g['slug']}.jpg") else None
    pages.append(page(gp, g['titolo'], g['sommario'], body, ld, seo=g.get('titolo_seo'), og=ogp))

# ---------- elenco delle guide ----------
CHIEDI = f'<a class="chiedi cede" href="~/guide/#cerca" data-cerca role="button" data-umami-event="cerca-apri-casella">{ic("search")}<span>Cerca nelle guide di Serena</span><i>{ic("arrow")}</i></a>'
argc = {a[0]: sum(1 for g in GUIDE if g['arg'] == a[0]) for a in ARG}
chips = '<button type="button" class="fchip" data-arg="tutti" aria-pressed="true">Tutte</button>' + ''.join(
    f'<button type="button" class="fchip" data-arg="{a[0]}" aria-pressed="false">{e(a[1])}</button>' for a in ARG if argc[a[0]])
def riga_elenco(g):
    return riga(f"~/guide/{g['slug']}/", g['titolo'], f"{g['min']} min · {data_it(g['agg'])}", mini(g['slug']), 'book')
# con più di ottanta guide l'elenco si divide per argomento: un titolo e il numero per ogni gruppo. I filtri (assets/sito.js)
# nascondono i gruppi con data-a; l'id fa arrivare /guide/#argomento al gruppo giusto anche senza script.
sezioni_guide = ''.join(f'<section class="g-sez" id="{a[0]}" data-a="{a[0]}" aria-labelledby="gs-{a[0]}"><h2 class="g-sez-t" id="gs-{a[0]}">{e(a[1])} <small>{argc[a[0]]} {"guida" if argc[a[0]] == 1 else "guide"}</small></h2>'
                        f'<ul class="rows">{"".join(riga_elenco(g) for g in GUIDE if g["arg"] == a[0])}</ul></section>' for a in ARG if argc[a[0]])
pages.append(page('/guide/', 'Guide', 'Guide pratiche e brevi per la vita di famiglia, con le fonti quando servono.', f'''
<section class="ph-hd wrap-t">
<h1>Guide</h1><p class="lead">Piccoli metodi per giornate più leggere e le regole che nessuno ti spiega. Si leggono in due minuti, con le fonti.</p>
<p class="small g-conta">{len(GUIDE)} guide in {sum(1 for a in ARG if argc[a[0]])} argomenti. Scegline uno per vedere solo quelle.</p>
</section>
<section class="wrap-t list">
<div class="fchips g-chips" role="group" aria-label="Scegli un argomento">{chips}</div>
<div class="g-sezioni" data-grid>{sezioni_guide}</div>
</section>''', cls='p-list'))

# ---------- da sapere: le schede brevi ----------
def rif(s, f):
    """i rimandi [1, 2] diventano piccoli numeri che portano alla fonte; una frase di Serena (f vuoto) resta senza numero"""
    if not f: return ''
    return ' <span class="rif">' + ''.join(f'<a class="rif-n" href="#fonte-{i + 1}" aria-label="Fonte {i + 1}: {e(s["fonti"][i]["ente"])}">{i + 1}</a>' for i in f) + '</span>'
def limiti_html(t):
    a = 'I limiti di questa scheda:'
    return f'<b>{e(a)}</b>{e(t[len(a):])}' if t.startswith(a) else e(t)
def fonte_ds(i, f):
    dom = f['url'].split('/')[2].replace('www.', '').replace('www1.', '')
    return (f'<li class="src" id="fonte-{i + 1}"><span class="org"><span class="ds-n" aria-hidden="true">{i + 1}</span>{e(f["ente"])}</span><span class="ttl">{e(f["pagina"])}</span>'
            f'<span class="type">{e(data_ds(f["data"]))}</span><a href="{e(f["url"])}" target="_blank" rel="noopener" data-umami-event="scheda-fonte">Apri la fonte su {e(dom)}<span class="sr"> (si apre in una nuova scheda)</span> {ic("esterno","ic-s")}</a></li>')
def ds_chi(s, f, sic=''):
    """accanto alla citazione: la fonte in breve (e, se c'è, il refuso lasciato com'è nella fonte), poi il numero che porta alla fonte"""
    chi = ' · '.join(x for x in [s['fonti'][f[0]].get('breve', '') if f else '', sic] if x)
    return (f' <span class="small">— {e(chi)}</span>' if chi else '') + rif(s, f)
def ds_blocco(s, b):
    h = f'<h3>{e(b["titolo"])}</h3>' if b.get('titolo') else ''
    ps = ''.join(f'<p>{e(r["t"])}{ds_chi(s, r["f"], r.get("sic", ""))}</p>' for r in b.get('righe', []))
    tb = ''
    if b.get('tabella'):
        t = b['tabella']
        tb = (f'<div class="tbl pila{" lb-due" if len(t["colonne"]) == 2 else ""}"><table><thead><tr>' + ''.join(f'<th scope="col">{e(c)}</th>' for c in t['colonne']) + '</tr></thead><tbody>'
              + ''.join('<tr>' + ''.join((f'<th scope="row">{e(c)}</th>' if i == 0 else f'<td data-l="{e(t["colonne"][i])}">{e(c)}</td>') for i, c in enumerate(r)) + '</tr>' for r in t['righe'])
              + f'</tbody></table></div><p>{ds_chi(s, t["f"]).strip()}</p>')
    el = ('<ul class="ds-elenco">' + ''.join(f'<li>{e(x)}</li>' for x in b['elenco']) + f'</ul><p>{ds_chi(s, b["elenco_f"]).strip()}</p>') if b.get('elenco') else ''
    return f'<div class="ds-testo vetro lb-voce">{h}{ps}{tb}{el}</div>'
def ds_sezioni(s):
    Z = s.get('sezioni', [])
    if not Z: return ''
    indice = '<ul class="lb-indice noprint" aria-label="In questa scheda">' + ''.join(f'<li><a class="chip" href="#{z["id"]}">{e(z.get("chip") or z["titolo"].split(":")[0])}</a></li>' for z in Z) + '</ul>'
    return indice + ''.join(f'<section class="lb-sez" id="{z["id"]}" aria-labelledby="{z["id"]}-t"><h2 class="sec-t" id="{z["id"]}-t">{e(z["titolo"])}</h2>'
                            + ''.join(ds_blocco(s, b) for b in z['blocchi']) + '</section>' for z in Z)
def ds_emergenza(s):
    E = s.get('emergenza')
    if not E: return ''
    g = GN.get(E.get('guida'))
    rim = f'<ul class="rows">{riga(f"~/guide/{g["slug"]}/#passo-{E["passo"]}", g["passi"][E["passo"] - 1][0], "Nella guida «" + g["titolo"] + "»", icona="book")}</ul>' if g else ''
    return (f'<section class="box box-rosa lb-112" aria-labelledby="em-t"><h2 id="em-t">{e(E["titolo"])}</h2>'
            f'<a class="btn noprint" href="tel:112" data-umami-event="scheda-112">Chiama il 112</a>{rim}</section>')
for s in DS:
    a = ARGN[s['argomento']]
    sp = f"/da-sapere/{s['slug']}/"
    righe = ''.join(f'<p>{e(r["t"])}{rif(s, r["f"])}</p>' for r in s['righe'])
    elenco = ('<ol class="ds-elenco">' + ''.join(f'<li>{e(v)}</li>' for v in s['elenco']) + '</ol>') if s.get('elenco') else ''
    testo = f'<section class="ds-testo vetro" aria-label="La scheda">{righe}{elenco}</section>' if righe or elenco else ''
    lim = f'<aside class="box box-rosa ds-limiti"><p>{limiti_html(s["limiti"])}</p></aside>' if s.get('limiti') else ''
    nf = len(s['fonti'])
    fonti = ''.join(fonte_ds(i, f) for i, f in enumerate(s['fonti']))
    medico = f'<p class="ds-medico">{e(DS_MEDICO)}</p>' if s.get('medico') and DS_MEDICO else ''
    gc = [GN[x] for x in s.get('guide', []) if x in GN]
    altre = [x for x in DS if x is not s and x['argomento'] == s['argomento']][:3]
    segnala = 'mailto:' + MAIL + '?subject=' + urllib.parse.quote('Segnalazione: ' + s['titolo'])
    body = f'''<article class="art ds">
<header class="art-hd wrap-t">
<nav class="crumbs" aria-label="Percorso"><span class="corta"><a href="~/da-sapere/">{ic('chev','ic-s ind')}Da sapere</a></span><span class="lunga"><a href="~/">Inizio</a>{ic('chev','ic-s')}<a href="~/da-sapere/">Da sapere</a>{ic('chev','ic-s')}<a href="~/da-sapere/#{a[0]}">{e(a[1])}</a></span></nav>
<p class="ds-occh">Scheda · si legge in {s['min']} {'minuto' if s['min'] == 1 else 'minuti'}</p>
<h1>{e(s['titolo'])}</h1>
<p class="ds-sotto"><em>{e(s['sotto'])}</em></p>
<div class="azioni noprint">{salva(sp, s['titolo'])}<button class="btn btn-line btn-sm" type="button" data-stampa data-umami-event="scheda-stampa">{ic('print','ic-s')}<span>Stampa</span></button></div>
</header>
<div class="wrap-t ds-corpo">
{testo}{ds_sezioni(s)}{ds_emergenza(s)}
{lim}
<section class="ds-fonti" id="fonti" aria-labelledby="fonti-t"><h2 id="fonti-t">{'La fonte' if nf == 1 else 'Le fonti'}</h2><ol class="sources">{fonti}</ol></section>
<p class="small ds-date">Aggiornata il {data_ds(s['aggiornata'])} · prossima revisione {data_ds(s['revisione'])}</p>
{medico}
<p class="small fatta-r noprint"><a href="{segnala}" data-umami-event="segnala-errore">Segnala un errore</a></p>
{dq_rim(s['slug'])}
{share(sp, s['titolo'], 'Ti è utile? Mandala a chi ne ha bisogno.')}
</div>
<section class="related wrap-t noprint"><div class="sec-hd"><h2>Continua a leggere</h2><a class="more" href="~/da-sapere/">Tutte le schede {ic('arrow','ic-s')}</a></div>
<ul class="rows">{''.join(riga(f"~/guide/{x['slug']}/", x['titolo'], f"Guida · {x['min']} min · {ARGN[x['arg']][1]}", icona=None) for x in gc)}{''.join(riga_scheda(x) for x in altre)}</ul></section>
</article>'''
    url = SITE + sp
    art = {"@type": "Article", "headline": s['titolo'], "description": s['sotto'], "mainEntityOfPage": url, "datePublished": s['aggiornata'], "dateModified": s['aggiornata'],
           "inLanguage": "it", "isAccessibleForFree": True, "author": {"@type": "Organization", "name": "Serena", "url": SITE + "/chi-e-serena/"},
           "publisher": {"@type": "Organization", "name": "Serena", "logo": {"@type": "ImageObject", "url": SITE + "/assets/brand/avatar-320.png"}},
           "citation": [{"@type": "CreativeWork", "name": f['pagina'], "url": f['url'], "publisher": f['ente']} for f in s['fonti']]}
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Da sapere", "item": SITE + "/da-sapere/"},
              {"@type": "ListItem", "position": 2, "name": s['titolo'], "item": url}]}
    pages.append(page(sp, s['titolo'], s['sotto'], body, {"@context": "https://schema.org", "@graph": [art, crumbs]}, cls='p-ds'))
if DS:
    gruppi_ds = ''.join(f'<section class="wrap-t ds-gruppo" id="{a[0]}" aria-labelledby="ds-{a[0]}"><h2 class="sec-t" id="ds-{a[0]}">{e(a[1])}</h2><ul class="rows">'
                        + ''.join(riga(f"~/da-sapere/{s['slug']}/", s['titolo'], s['sotto'], icona=None) for s in DS if s['argomento'] == a[0]) + '</ul></section>'
                        for a in ARG if any(s['argomento'] == a[0] for s in DS))
    pages.append(page('/da-sapere/', 'Da sapere', 'Schede brevi per la famiglia: si leggono in un minuto, ognuna con le sue fonti e la data dell\'ultimo controllo.', f'''
<section class="ph-hd wrap-t"><h1>Da <em>sapere</em></h1><p class="lead">Schede brevi, da leggere in un minuto. Ognuna ha le sue fonti e la data dell'ultimo controllo.</p></section>
{gruppi_ds}''', cls='p-list p-ds-i'))
domande_pagine()  # domande

# ---------- l'app di Serena: la pagina della campagna (/scopri/) ----------
# 29 nov 2026: al posto del gestionale Excel c'è l'app (decisione del presidente). Dal ramo campagna-app la pagina
# completa è /scopri/ (l'indirizzo della campagna di lancio, da dire nei video e nei post). /gestionale/ resta valido
# per post, QR e link già in giro: è la stessa pagina, scritta anche lì (nessun rimando, nessun salto in più su
# telefoni lenti o dentro Instagram), con il canonical verso /scopri/ e fuori dalla sitemap.
# Il file Excel resta in /scarica (chi aveva il link lo scarica ancora), ma il sito non lo propone più.
# Schermate: famiglia di prova dell'anteprima dell'app, 390×844 a scala 2 (780×1688, 9:19,5), in assets/app/<nome>.webp
# e <nome>-sm.webp (390 px). Si rifanno con /home/claude/prove/campagna/catena/schermate.py (orologio fissato a
# lunedì 11 gennaio 2027, famiglia di prova seminata dopo: nessuna voce scaduta, nessun mese sbagliato).
APP = 'https://app.serenainmente.it/'
SCOPRI = '/scopri/'
# Dentro il browser di Instagram/Facebook «Apri l'app» aprirebbe Serena lì dentro, dove non si installa e i dati
# possono sparire: lo script (APP_JS) nasconde il link e mostra «Copia l'indirizzo» e, solo su Android, prima e in
# evidenza «Apri in Chrome» (un intent: Chrome apre app.serenainmente.it; se Chrome manca, il telefono apre l'indirizzo
# col browser predefinito); lì «Copia l'indirizzo» passa in secondo piano. Senza script e fuori da quei browser resta
# il solo «Apri l'app». Le istruzioni dell'avviso cambiano col sistema: su iPhone «⋯», su Android «⋮» (prova sul
# vero Samsung S22, 30 nov: il menu del browser di Instagram su Android ha «⋮» e «Apri con Samsung Browser»).
# Samsung Internet (fuori da Instagram, user agent con «SamsungBrowser»): Serena lì non si installa bene (prova sul
# vero S22, 2 dic: dentro Instagram il menu ⋮ propone «Apri con Samsung Browser»). Lo script mette per primo «Apri in
# Chrome» (lo stesso intent), sotto la riga APP_SAMSUNG, e lascia «Apri l'app» come tasto secondario.
# Provenienza: da /ig/ ogni link verso l'app porta ?da=ig (anche nell'intent, nel suo fallback e nell'indirizzo copiato).
# L'app per ora non legge il parametro e un parametro sconosciuto non le dà fastidio (verificato in js/app.js,
# auth.js, semeProva.js e sw.js il 2 dic: leggono solo error, error_description e prova).
def app_url(da=''):
    return APP + (f'?da={da}' if da else '')
def app_chrome(da=''):
    q = f'?da={da}' if da else ''
    return f'intent://app.serenainmente.it/{q}#Intent;scheme=https;package=com.android.chrome;S.browser_fallback_url={urllib.parse.quote(app_url(da), safe="")};end'
APP_CHROME = app_chrome()
APP_COPIATO = 'Indirizzo copiato: incollalo in Safari o Chrome'
APP_SAMSUNG = '<p class="small" data-samsung hidden>Con il browser Samsung Serena non si installa bene: aprila con Chrome.</p>'
# sempre=True (solo l'apertura di /ig/, 5 dic 2026): su iPhone, dentro Instagram/Facebook, «Apri l'app» NON si nasconde.
# Chi arriva dall'annuncio può guardare Serena subito, anche lì dentro: alla prima apertura l'app stessa (browserInterno
# in js/app.js) spiega come aprirla in Safari, prima che si scriva qualcosa. Su Android resta il solo «Apri in Chrome»
# (apre l'app già nel browser giusto). «Copia l'indirizzo» qui non c'è: è più giù, in «Mettila sul telefono».
def b_app(dove, c='', da='', sempre=False):
    return (f'<a class="btn {c}" href="{e(app_chrome(da))}" hidden data-app-chrome data-umami-event="app-apri-chrome" data-umami-event-dove="{dove}">Apri in Chrome {ic("arrow","ic-s")}</a>'
            f'<a class="btn {c}" href="{app_url(da)}" rel="noopener" data-app-fuori{" data-app-sempre" if sempre else ""} data-umami-event="app-apri" data-umami-event-dove="{dove}">Apri l\'app {ic("arrow","ic-s")}</a>'
            + ('' if sempre else f'<button class="btn {c}" type="button" hidden data-app-dentro data-copia-app="{app_url(da)}" data-umami-event="app-copia-indirizzo" data-umami-event-dove="{dove}">Copia l\'indirizzo</button>'))
# lo script che lo fa (anche su /ig/): riconosce il browser di Instagram/Facebook e Android
APP_JS = ('<script>(function(){var d=document,u=navigator.userAgent||"",an=/Android/i.test(u),'
          'dentro=/Instagram|FBAN|FBAV|FB_IAB|FB4A|FBIOS|Messenger|Barcelona/i.test(u);'
          'if(!dentro&&/SamsungBrowser/i.test(u)){d.documentElement.setAttribute("data-browser-samsung","");'
          '[].forEach.call(d.querySelectorAll("[data-app-chrome],[data-samsung]"),function(x){x.hidden=false});'
          '[].forEach.call(d.querySelectorAll("[data-app-fuori]"),function(x){x.classList.add("btn-line")});return}'
          'if(!dentro)return;'
          'd.documentElement.setAttribute("data-dentro-ig","");'
          '[].forEach.call(d.querySelectorAll("[data-dentro],[data-app-dentro]"),function(x){x.hidden=false});'
          '[].forEach.call(d.querySelectorAll("[data-app-fuori]"),function(x){if(an||!x.hasAttribute("data-app-sempre"))x.hidden=true});'
          'if(an){[].forEach.call(d.querySelectorAll("[data-app-chrome],[data-os-android]"),function(x){x.hidden=false});'
          '[].forEach.call(d.querySelectorAll("[data-os-ios]"),function(x){x.hidden=true});'
          '[].forEach.call(d.querySelectorAll("[data-copia-app]"),function(x){x.classList.add("btn-line")})}'
          'var ia=d.querySelector("[data-ig-alto]"),ic=d.querySelector("[data-ig-chiudi]");if(ia&&ic)ic.addEventListener("click",function(){ia.hidden=true})'
          '})();'
          '(function(){var d=document,A="' + APP + '";function msg(t){var o=d.querySelector(".toast");if(o)o.remove();var e=d.createElement("div");e.className="toast";e.setAttribute("role","status");e.textContent=t;d.body.appendChild(e);setTimeout(function(){e.remove()},3500)}'
          'function vecchio(A){var t=d.createElement("textarea");t.value=A;t.setAttribute("readonly","");t.style.cssText="position:fixed;top:0;opacity:0";d.body.appendChild(t);t.select();var ok=false;try{ok=d.execCommand("copy")}catch(e){}d.body.removeChild(t);'
          'msg(ok?"' + APP_COPIATO + '":"Scrivi in Safari o Chrome: app.serenainmente.it")}'
          '[].forEach.call(d.querySelectorAll("[data-copia-app]"),function(b){b.addEventListener("click",function(){var a=b.getAttribute("data-copia-app")||A;'
          'if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(a).then(function(){msg("' + APP_COPIATO + '")},function(){vecchio(a)});else vecchio(a)})})})()</script>')
def shot(nome, alt, cls='cp-tel', eager=False, sizes='(min-width:900px) 300px, 74vw'):
    return (f'<div class="{cls}"><img src="~/assets/app/{nome}-sm.webp" srcset="~/assets/app/{nome}-sm.webp 390w, ~/assets/app/{nome}.webp 780w" sizes="{sizes}" '
            f'alt="{e(alt)}" width="780" height="1688" decoding="async"{" fetchpriority=high" if eager else " loading=lazy"}></div>')

# l'apertura: cinque schermate vere che si danno il cambio (ferme per chi ha chiesto meno movimento, e col pulsante «Ferma»)
CP_SEQ = [('home', 'La pagina Oggi: «Buongiorno, Anna», le persone di casa e la prossima cosa da fare, «Chiamare la farmacia» alle 10 per Anna',
        '«Oggi»: la cosa di adesso, e per chi.'),
       ('scrivi', 'Il tasto «+» con la frase «domani alle 10 dentista per Luca» appena scritta',
        'Scrivi come parli.'),
       ('capito', '«Serena ha capito così»: una visita, «Dentista per Luca», domani alle 10, con i pulsanti Correggi e Aggiungi',
        'Serena ha capito così: una visita, domani alle 10, per Luca.'),
       ('agenda', 'L\'agenda di oggi: la telefonata alla farmacia, il nuoto di Sofia e la domanda «Chi ci va per Sofia?»',
        'Gli impegni di tutti, giorno per giorno.'),
       ('prenotare', 'La visita cardiologica di Rosa da prenotare: da richiamare oggi, con le tre telefonate segnate una sotto l\'altra',
        'La visita da prenotare, telefonata dopo telefonata.')]
seq_img = ''.join(f'<img src="~/assets/app/{n}-sm.webp" srcset="~/assets/app/{n}-sm.webp 390w, ~/assets/app/{n}.webp 780w" sizes="(min-width:900px) 286px, 70vw" '
                  f'alt="{e(a)}" width="780" height="1688" decoding="async"{" fetchpriority=high" if i == 0 else " loading=lazy"}>' for i, (n, a, _) in enumerate(CP_SEQ))
seq_cap = ''.join(f'<span>{e(c)}</span>' for _, _, c in CP_SEQ)

# Dentro Instagram o Facebook (il loro browser interno) Serena non si installa e i dati potrebbero non restare.
# In cima alla pagina, fisso, un cartello con una freccia grande verso l'angolo in alto a destra, dove quei browser
# hanno «⋯»; più giù, in «Mettila sul telefono», lo stesso avviso con il disegno della barra. Si vedono solo lì dentro.
CP_IG_SOTTO = 'Dentro Instagram o Facebook Serena non si mette sul telefono, e quello che scrivi potrebbe non restare.'
# iPhone (e ogni sistema che non è Android): «⋯»; Android: «⋮». Le parti Android partono nascoste, le accende APP_JS.
CP_IG_TESTO = ('<span data-os-ios>Tocca <b class="cp-ig-pt">⋯</b> in alto a destra e scegli <span class="cp-nw">«Apri nel browser esterno»</span></span>'
               '<span data-os-android hidden>Tocca <b class="cp-ig-pt cp-ig-v">⋮</b> in alto a destra</span>')
CP_IG_PIU = ('<span data-os-ios>A volte la voce si chiama «Apri in Safari».</span>'
             '<span data-os-android hidden>Poi scegli «Apri con…» e il nome del browser.</span>')
CP_IG_SAMSUNG = ('<p class="cp-ig-avviso" data-os-android hidden><b>Se la voce dice «Apri con Samsung Browser»</b>, è meglio usare il tasto '
                 '«Apri in Chrome» qui sotto: con il browser Samsung Serena non si installa bene.</p>')
CP_IG_CHROME = f'<a class="btn btn-sm" href="{e(APP_CHROME)}" hidden data-app-chrome data-umami-event="app-apri-chrome" data-umami-event-dove="avviso">Apri in Chrome {ic("arrow","ic-s")}</a>'
CP_IG_COPIA = f'<button class="btn btn-sm" type="button" data-copia-app data-umami-event="app-copia-indirizzo" data-umami-event-dove="avviso">Copia l\'indirizzo</button>'
CP_IG_FRECCIA = ('<svg class="cp-ig-freccia" viewBox="0 0 120 120" fill="none" stroke="currentColor" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                 '<path d="M14 112C30 70 58 38 104 16"/><path d="M66 12l40 3-15 37"/></svg>')
CP_DENTRO_ALTO = f'''<div class="cp-ig" data-dentro data-ig-alto hidden role="dialog" aria-labelledby="cp-ig-t">{CP_IG_FRECCIA}
<p class="cp-ig-t" id="cp-ig-t">{CP_IG_TESTO}</p>
<p class="cp-ig-s">{CP_IG_SOTTO} {CP_IG_PIU}</p>
{CP_IG_SAMSUNG}
<div class="row">{CP_IG_CHROME}{CP_IG_COPIA}<button class="btn btn-sm btn-line" type="button" data-ig-chiudi>Chiudi</button></div></div>'''
CP_DENTRO = f'''<div class="cp-dentro" data-dentro hidden role="note">
<div class="cp-ig-barra" data-os-ios aria-hidden="true"><span>✕</span><span class="cp-ig-url">serenainmente.it</span><span class="cp-ig-pt">⋯</span>{CP_IG_FRECCIA}</div>
<div class="cp-ig-barra cp-ig-barra-an" data-os-android hidden aria-hidden="true"><span>✕</span><span class="cp-ig-url">serenainmente.it<small>Instagram</small></span><svg class="cp-ig-crono" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="13.5" r="7.5"/><path d="M12 13.5V9.5M9.5 2.5h5M18.5 6.5l1.5-1.5"/></svg><span class="cp-ig-pt cp-ig-v">⋮</span>{CP_IG_FRECCIA}</div>
<p class="cp-ig-t">{CP_IG_TESTO}</p>
<p>{CP_IG_SOTTO} {CP_IG_PIU}</p>
{CP_IG_SAMSUNG}
<div class="row">{CP_IG_CHROME}{CP_IG_COPIA}</div></div>'''

CP_PER = [('Con i bambini', 'agenda', 'L\'agenda di oggi con il nuoto di Sofia e la domanda «Chi ci va per Sofia?» con Anna, Luca e Rosa', '',
        ['Il vaccino di Leo, il nuoto di Sofia, la riunione a scuola: ognuno col suo colore.',
         '«Chi ci va per Sofia?»: in Agenda si vede chi accompagna chi.',
         'La settimana di casa la mandi ai nonni o alla babysitter.']),
       ('Con i genitori anziani', 'rosa', 'La pagina Oggi con le sole cose di Rosa: «Serena ricorda, per Rosa: Visita cardiologica. C\'è da chiamare per prenotare»', ' giro',
        ['Tocca il suo nome e vedi solo le sue cose.',
         'La pastiglia delle 20 la trovi in «Oggi», con l\'ora e il nome.',
         'Le visite da prenotare, telefonata dopo telefonata.',
         'Le carte che scadono, come l\'esenzione ticket.']),
       ('Per la casa', 'spesa', 'La lista della spesa divisa per reparti: frutta e verdura, salumi e gastronomia, carne e pesce, latte uova e formaggi', '',
        ['La spesa divisa per reparto: «latte pane uova» diventano tre voci.',
         'I conti di casa, con le bollette che tornano ogni mese.',
         'Da fare, routine e note, ognuna nella sua lista.'])]
def per_blocco(t, n, alt, giro, punti):
    return (f'<div class="cp-per-c"><h3>{t}</h3><ul class="ticks">'
            + ''.join(f'<li>{ic("check","ic-s")}<span>{e(x)}</span></li>' for x in punti) + '</ul></div>')

CP_FILA = [(n, t, s, next(a for _, n_, a, _, _ in CP_PER if n_ == n)) for n, t, s in [
            ('agenda', 'Agenda', 'Gli impegni di tutti, e chi accompagna chi.'),
            ('rosa', 'Le cose di Rosa', 'Tocca un nome: vedi solo le sue cose.'),
            ('spesa', 'Spesa', 'Divisa per reparto.')]] + [
           ('famiglia', 'Famiglia', 'Ognuno col suo colore e le sue cose.', 'Famiglia: Anna, Luca, Sofia, Leo e la nonna Rosa, ognuno con il suo prossimo impegno'),
        ('liste', 'Liste', 'Da fare, spesa, conti, scadenze, note, routine.', 'Le liste: da fare, routine, spesa, conti, scadenze, prime volte, note'),
        ('settimana', 'La settimana di casa', 'Da mandare a chi ti aiuta in casa.', 'La settimana di casa dall\'11 al 17 gennaio, con le righe da tenere o togliere e il pulsante Manda'),
        ('cerca', 'La lente', 'Basta un pezzo di parola.', 'La ricerca: scrivendo «dentista» compaiono gli appuntamenti e le cose da fare col dentista'),
        ('sos-numeri', 'SOS', 'Sempre in alto: il 112 e i numeri utili.', 'Le schede emergenza della famiglia: chiama il 112, la guardia medica, il centro antiveleni'),
        ('dati', 'I tuoi dati', 'La copia la tieni tu. E il PIN, se vuoi.', 'I tuoi dati: Salva una copia, Riprendi da una copia, Imposta un PIN, il conteggio anonimo')]

# «Perché Serena è sicura» (2 dic 2026, presidente: rassicurare con i fatti di oggi, «cauti sul futuro»; testo
# approvato alle 14:37). Ogni riga è un fatto verificato nel codice pubblicato (CSP connect-src 'self', nessun
# archivio online, sola funzione /conta, PIN PBKDF2, copia AES-GCM 256, PIN delle sezioni). Niente promesse.
CP_SICURA = [('I dati restano sul tuo telefono.', 'Serena non ha un archivio online dove finisce quello che scrivi: noi non lo vediamo.'),
          ('Non può parlare con altri siti.', 'È costruita così: niente pubblicità, niente programmi di altre aziende che raccolgono dati.'),
          ('Nessun account.', 'Non ci sono email o password da rubare.'),
          ('Un PIN, se vuoi.', 'Serena si apre solo con le tue quattro cifre, e le sezioni più private di ogni persona, come ciclo e contraccezione, si possono chiudere con un PIN loro.'),
          ('La copia è cifrata.', 'È protetta da una password che scegli tu, con una cifratura AES a 256 bit, uno standard usato in tutto il mondo. Senza la password nessuno la apre, nemmeno noi.'),
          ('Una sola cosa parte dal telefono:', 'un conteggio anonimo, una volta al giorno, senza niente di quello che scrivi. Si spegne in «I tuoi dati».'),
          ('Funziona anche senza internet.', ''),
          ('Cancelli tutto quando vuoi,', 'con «Elimina tutti i dati».'),
          ('Non fa diagnosi e non suggerisce dosi.', 'L\'SOS con il 112 è sempre in alto.')]
CP_OGGI_RIGA = 'Com\'è oggi: vive su un telefono solo e non usa l\'intelligenza artificiale.'
CP_VERSIONE = ('Questa è la prima versione di Serena: le prossime potranno essere diverse. Se cambierà qualcosa '
               'su come tratta i tuoi dati, lo troverai scritto qui e nell\'informativa prima che succeda.')

# I VIDEO. Ogni video è un file in video/app/<nome>.mp4 (720×1280, con musica) con la sua copertina
# video/app/<nome>.jpg (altrimenti fa da copertina la schermata indicata). <nome> è lo stesso nome della catena dei
# video (/home/claude/prove/video-app/<nome>-sito.mp4): li copia gen/copia_video_app.py, che scrive anche le durate
# (da DURATE.txt) in gen/video-app-durate.json. Un video senza il suo file non si vede, nemmeno nell'anteprima:
# niente riquadri vuoti, e il nome del file non compare mai a schermo.
VIDEO_TUTTA = ('serena-in-70-secondi', 'Serena in un minuto', 'La Home, un «+» scritto come si parla, una medicina per Rosa, la spesa per reparto, la copia dei dati.', 'home')
VIDEO_IMPARA = [('tutorial-1-iphone', '1 · Metterla sull\'iPhone', 'Da Safari, con «Condividi» e «Aggiungi alla schermata Home».', 'home'),
                ('tutorial-2-android', '2 · Metterla su Android', 'Da Chrome: i tre puntini, «Installa e crea scorciatoia», «Installa».', 'profilo'),
                ('tutorial-3-primo-profilo', '3 · Il primo profilo', 'Il tuo nome e la prima persona di casa.', 'famiglia'),
                ('tutorial-4-il-piu', '4 · Il tasto «+»', 'Scegli dal foglio, oppure scrivi come parli: Serena divide la frase in visita e spesa.', 'capito'),
                ('tutorial-5-salva-una-copia', '5 · Salva una copia', 'I dati sono solo sul telefono: una copia con password la tieni tu.', 'dati'),
                ('tutorial-6-pin', '6 · Il PIN', 'Serena si apre solo con le tue quattro cifre.', 'dati'),
                ('tutorial-7-lente', '7 · Cerca con la lente', 'Basta un pezzo di parola, o una frase come «pressione della nonna».', 'cerca')]
VIDEO_30 = [('30s-pastiglia-nonna', 'La pastiglia della nonna', 'Alle 8 e alle 20 la trovi in «Oggi», con l\'ora e il nome. Nessuna dose suggerita: la scrivi tu.', 'rosa'),
            ('30s-pediatra', 'Segnare il pediatra', '«pediatra Leo giovedì 9:30»: giorno, ora e persona, in una frase.', 'agenda'),
            ('30s-carta-identita', 'La carta d\'identità che scade', 'La scadenza tra le Scadenze e, se vuoi, nel calendario del telefono.', 'home'),
            ('30s-spesa', 'La spesa per reparto', '«biscotti», «detersivo piatti»: ognuno va nel suo reparto.', 'spesa'),
            ('30s-conti', 'I conti del mese', 'Un tocco su «Pagato», e il totale da pagare scende.', 'liste')]
_DUR_F = os.path.join(ROOT, 'gen', 'video-app-durate.json')
VIDEO_DURATE = json.load(open(_DUR_F, encoding='utf-8')) if os.path.exists(_DUR_F) else {}
def durata_it(sec):
    s_ = round(sec)
    return (f'{s_} s' if s_ < 60 else f'{s_ // 60} min {s_ % 60} s' if s_ % 60 else f'{s_ // 60} min').replace(' ', '\u00a0')
def video_c(slug):
    return next((f'~/video/app/{slug}.{x}' for x in ('jpg', 'webp', 'png') if esiste('video', 'app', f'{slug}.{x}')), None)
def video_slot(slug, titolo, riga, shot_nome, cls='', tipo=''):
    if not esiste('video', 'app', f'{slug}.mp4'): return ''
    c = video_c(slug) or f'~/assets/app/{shot_nome}-sm.webp'
    d = f' · {durata_it(VIDEO_DURATE[slug])}' if slug in VIDEO_DURATE else ''
    return (f'<li class="{cls}"><video controls playsinline preload="none" poster="{c}" width="720" height="1280" aria-label="{e(titolo)}">'
            f'<source src="~/video/app/{slug}.mp4" type="video/mp4"></video><span class="cp-v-tipo">{tipo}</span><b>{e(titolo)}</b><small>{e(riga)}{d}</small></li>')
v_tutta = video_slot(*VIDEO_TUTTA, tipo='Il giro')
v_impara = ''.join(video_slot(*v, tipo='Impara Serena') for v in VIDEO_IMPARA)
v_30 = ''.join(video_slot(*v, tipo='In 30 secondi') for v in VIDEO_30)
c_tutta = esiste('video', 'app', VIDEO_TUTTA[0] + '.mp4')
VIDEO_SEZ = '' if not (v_tutta or v_impara or v_30) else f'''<section class="cp-video" id="video"><div class="wrap cp-testo"><p class="eyebrow">Impara Serena</p><h2>Un gesto alla volta, in pochi secondi.</h2>
<p class="small">Il giro da un minuto, i sette passi per cominciare e le cose di ogni giorno in 30 secondi. Scorri di lato.</p></div>
<ul class="cp-vid">{v_tutta}{v_impara}{v_30}</ul></section>'''

CP_DOMANDE = [('Quanto costa?', 'Niente. Serena è gratuita e non ha pubblicità.'),
           ('Serve un account?', 'No. Niente email, niente numero, niente password.'),
           ('Dove vanno i miei dati?', 'Restano sul tuo telefono. Dal telefono parte solo il conteggio anonimo descritto qui sopra, e si spegne in «I tuoi dati».'),
           ('Funziona su iPhone e su Android?', 'Sì, su tutti e due. Si mette sul telefono dal browser: Safari sull\'iPhone, Chrome su Android.'),
           ('Funziona senza internet?', 'Sì. Una volta sulla schermata Home, Serena si apre anche senza rete.'),
           ('Mi avvisa?', 'Quando apri Serena, in «Oggi» trovi quello che c\'è da fare, con l\'ora di ogni cosa. Se vuoi un avviso anche ad app chiusa, con un tocco metti l\'impegno nel calendario del telefono: l\'avviso arriva da lì.'),
           ('E se cambio telefono?', 'Prima, in «I tuoi dati», tocca «Salva una copia». Sul telefono nuovo scegli «Riprendi da una copia» e ritrovi tutto.'),
           ('E se il telefono lo usa anche qualcun altro?', 'In «I tuoi dati» puoi mettere un PIN: Serena si apre solo con quello.'),
           ('Sostituisce il medico?', 'No. Serena aiuta a ricordare e a tenere in ordine. Non fa diagnosi e non sostituisce il pediatra o il medico.'),
           ('Chi c\'è dietro?', 'Serena è un progetto italiano, ideato e curato da una persona.')]

APP_TITOLO = 'L\'app di Serena: una cosa in meno da tenere a mente'
APP_DESC = 'Impegni, visite da prenotare, medicine, scadenze, spesa e conti di tutta la casa: li tiene Serena. App gratuita, senza account, i dati restano sul telefono.'
APP_LD = {"@context": "https://schema.org", "@graph": [
    {"@type": "SoftwareApplication", "name": "Serena", "url": APP, "applicationCategory": "LifestyleApplication", "operatingSystem": "Android, iOS",
     "inLanguage": "it", "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}, "description": APP_DESC,
     "screenshot": SITE + "/assets/app/home.webp"},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in CP_DOMANDE]}]}
CP_STILE = '<style>' + re.sub(r'\s*([{};,])\s*', r'\1', re.sub(r'/\*.*?\*/', '', open(os.path.join(ROOT, 'assets', 'campagna.css'), encoding='utf-8').read(), flags=re.S)).replace(';}', '}').strip() + '</style>'
# lo script della pagina (piccolo, nella pagina): quale telefono evidenziare, l'avviso dentro Instagram/Facebook, «Ferma»
CP_JS = ('<script>(function(){var d=document,u=navigator.userAgent||"",ios=/iPhone|iPad|iPod/.test(u)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1),'
         'an=/Android/i.test(u),g=d.querySelector(".cp-ins");'
         'var pc=!ios&&!an&&matchMedia("(pointer:fine)").matches;if(g&&(ios||an||pc))g.setAttribute("data-tel",ios?"iphone":an?"android":"pc");'
         'var al=d.querySelector("[data-altri]");if(g&&al&&(ios||an)){al.hidden=false;al.addEventListener("click",function(){g.setAttribute("data-tutti","");al.hidden=true})}'
         'var b=d.querySelector("[data-ferma]"),v=d.querySelector(".cp-vista");if(b&&v){b.hidden=false;b.addEventListener("click",function(){'
         'var f=v.classList.toggle("cp-ferma-su");b.setAttribute("aria-pressed",f?"true":"false");b.querySelector("span").textContent=f?"Fai scorrere le schermate":"Ferma le schermate"})}'
         '})()</script>') + APP_JS
CP_I_SHARE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12M8 7l4-4 4 4"/><path d="M6 11H5v10h14V11h-1"/></svg>'
CP_I_PIU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="4"/><path d="M12 8v8M8 12h8"/></svg>'
CP_FRECCIA = '<i aria-hidden="true">→</i>'

# l'apertura della pagina dell'app e «Mettila sul telefono»: le stesse su /scopri/ e su /ig/ (5 dic 2026: chi arriva da
# Instagram deve vedere l'app prima di toccare un pulsante). dove = etichetta del conteggio, da = provenienza (?da=ig).
CP_LEAD = '<p class="lead">Impegni, visite da prenotare, medicine, scadenze, spesa e conti: Serena li tiene per tutta la casa, in un\'app sola. La apri e ti dice cosa c\'è adesso, e per chi.</p>'
def cp_hero(dove, da='', secondo='', sempre=False, dentro='', lead='', titolo=''):
    return f'''<section class="wrap cp-hero">
<div class="cp-testo"><h1>{titolo or 'Una cosa in meno <em>da tenere a mente.</em>'}</h1>
{lead or CP_LEAD}
<ul class="cp-garanzie">{''.join(f'<li>{ic("check","ic-s")}{t}</li>' for t in ['Gratis', 'Senza account', 'Senza pubblicità', 'Anche senza rete'])}</ul>
<div class="row">{b_app(dove, da=da, sempre=sempre)}{secondo}</div>{APP_SAMSUNG}{dentro}</div>
<div class="cp-vista"><div class="cp-tel"><div class="cp-seq">{seq_img}</div></div>
<p class="cp-cap" aria-hidden="true">{seq_cap}</p>
<button class="cp-ferma" type="button" data-ferma hidden aria-pressed="false"><i aria-hidden="true"></i><span>Ferma le schermate</span></button></div>
<p class="small cp-sotto">Si apre dal browser, senza passare dagli store. Quello che scrivi resta sul tuo telefono: non arriva a noi.</p>
</section>
'''
def cp_installa(dove, da='', sempre=False):
    return f'''<section class="wrap cp-testo" id="installa">
<p class="eyebrow">Un minuto</p><h2>Mettila sul telefono.</h2>
<p class="lead">Serena non è negli store: si apre dal browser e poi si mette sulla schermata Home, con la sua icona. Da lì si apre come un'app, anche senza rete.</p>
{CP_DENTRO}
<div class="cp-ins">
<div class="cp-carta cp-i-iphone"><p class="cp-tuo">Il tuo telefono</p><h3>Su iPhone</h3>
<p class="cp-tasti"><span>Safari</span>{CP_FRECCIA}<span>{CP_I_SHARE} Condividi</span>{CP_FRECCIA}<span>{CP_I_PIU} Aggiungi alla schermata Home</span></p>
<ol><li>Apri <b>app.serenainmente.it</b> con Safari.</li><li>Tocca «Condividi» (su iOS 26 è dentro il pulsante ⋯).</li><li>Scegli «Aggiungi alla schermata Home», poi «Aggiungi».</li></ol></div>
<div class="cp-carta cp-i-android"><p class="cp-tuo">Il tuo telefono</p><h3>Su Android</h3>
<p class="cp-tasti"><span>Chrome</span>{CP_FRECCIA}<span>⋮</span>{CP_FRECCIA}<span>Installa</span></p>
<ol><li>Apri <b>app.serenainmente.it</b> con Chrome.</li><li>Tocca i tre puntini ⋮ in alto a destra e scegli «Installa e crea scorciatoia» (con un Chrome meno recente può chiamarsi «Installa app» o «Aggiungi a schermata Home»).</li><li>Tocca «Installa», poi conferma con «Installa».</li><li>Se l'icona non compare nella schermata Home, cercala nell'elenco delle app.</li></ol>
<p class="small">Con il browser Samsung Serena non si installa bene: aprila con Chrome.</p></div>
<div class="cp-carta cp-i-pc"><p class="cp-tuo">Sei al computer</p><h3>Dal computer</h3>
<p>Inquadra il codice con la fotocamera del telefono: si apre Serena.</p>
<img class="cp-qr" src="~/assets/app/qr-app.svg" alt="Codice QR che apre app.serenainmente.it" width="168" height="168" loading="lazy"></div>
</div>
<button class="cp-altri" type="button" data-altri hidden>Hai un altro telefono? Mostra tutte le istruzioni</button>{f'<p class="small"><a href="~{INSTALLA}" data-umami-event="app-installa-passi">Tutti i passi per iPhone, iPad e Android {ic("arrow","ic-s")}</a></p>' if INSTALLA_APERTA else ''}
<div class="row">{b_app(dove, da=da, sempre=sempre)}</div>
</section>
'''
CP_SECONDO = (f'<a class="btn btn-line" href="#video" data-umami-event="app-guarda">Guarda Serena in un minuto</a>' if c_tutta
              else '<a class="btn btn-line" href="#installa" data-umami-event="app-come-si-mette">Come si mette sul telefono</a>')

CORPO_APP = f'''{CP_DENTRO_ALTO}<div class="cp">
{cp_hero('apertura', secondo=CP_SECONDO)}
<section class="wrap cp-blocco" id="da-prenotare">
<div class="cp-testo"><p class="eyebrow">Da prenotare</p><h2>Hai l'impegnativa. <em>Serena tiene il resto.</em></h2>
<p class="lead">Il medico ti dà l'impegnativa, il CUP è occupato, ti dicono di richiamare. Serena tiene il filo.</p>
<ol class="cp-passi">
<li><b>Segna la visita da prenotare</b><span>Dal «+» scegli «Visita», poi «Devo ancora prenotare». Se vuoi, la priorità e una foto dell'impegnativa.</span></li>
<li><b>Dopo ogni telefonata, «Ho chiamato»</b><span>Serena segna giorno, ora e com'è andata, e il giorno giusto ti rimette davanti la telefonata da fare.</span></li>
<li><b>Quando hai la data, è in Agenda</b><span>Con «Ho la data» la visita entra in Agenda. «Manda il riepilogo» mette in fila le telefonate.</span></li>
</ol>
<p class="cp-nota">Serena non prenota e non decide l'urgenza: tiene in ordine quello che scrivi tu.</p></div>
{shot('prenotare', cls='cp-tel cp-taglio', alt='La visita cardiologica di Rosa: da richiamare oggi, da prenotare entro il 26 febbraio, il pulsante Ho chiamato e le tre telefonate segnate')}
</section>

<section class="wrap cp-blocco giro" id="scrivi">
<div class="cp-testo"><p class="eyebrow">Il tasto «+»</p><h2>Scrivi come parli. Serena lo mette al suo posto.</h2>
<p class="lead">«domani alle 10 dentista per Luca»: Serena capisce che è una visita, il giorno, l'ora e per chi. Prima di metterla via ti fa vedere come l'ha capita, e puoi correggere.</p>
<p class="small">Oppure scegli tu: impegno, visita, medicina, spesa, conto di casa, nota, routine, compleanno.</p></div>
<div class="cp-due">{shot('scrivi', 'Il tasto «+» con la frase «domani alle 10 dentista per Luca»', cls='cp-tel cp-taglio', sizes='(min-width:900px) 230px, 43vw')}{shot('capito', '«Serena ha capito così»: visita, Dentista per Luca, domani alle 10', cls='cp-tel cp-taglio', sizes='(min-width:900px) 230px, 43vw')}</div>
</section>

<section class="cp-per" id="per-te">
<div class="wrap cp-testo"><p class="eyebrow">Cosa fa per te</p><h2>Una casa, tante persone. Ognuna con le sue cose.</h2></div>
<div class="wrap cp-per-g">{''.join(per_blocco(*x) for x in CP_PER)}</div>
<p class="wrap small cp-com" id="com-e-fatta">Com'è fatta: in basso Oggi, Agenda, Famiglia e Liste, con il «+» al centro; in alto la lente e l'SOS.</p>
<ul class="cp-fila">{''.join(f'<li>{shot(n, a, sizes="(min-width:900px) 170px, 52vw")}<span><b>{t}</b><small>{s}</small></span></li>' for n, t, s, a in CP_FILA)}</ul>
</section>

<section class="wrap cp-fid" id="fiducia">
<div class="cp-testo"><p class="eyebrow">Detto chiaro</p><h2>Perché Serena è sicura.</h2>
<ul class="cp-no cp-si">{''.join(f'<li>{ic("check","ic-s")}<span><b>{e(t)}</b>{(" " + e(x)) if x else ""}</span></li>' for t, x in CP_SICURA)}</ul>
<p class="small">{e(CP_OGGI_RIGA)}</p>
<p class="small cp-nota">{e(CP_VERSIONE)}</p>
<p class="small cp-ia">Per i testi, le immagini e la verifica delle fonti di questo sito, invece, ci aiutiamo anche con l'intelligenza artificiale. Ogni guida riporta le sue fonti.</p></div>
<div class="cp-testo">
<div class="cp-carta"><h3>Se perdi il telefono</h3><p>Proprio perché i dati stanno solo sul telefono, se lo perdi perdi anche Serena. Per questo conviene salvare ogni tanto una copia, in «I tuoi dati».</p></div>
<p class="small">Tutto quello che riguarda i dati è spiegato nell'informativa, dentro l'app.</p></div>
</section>

{cp_installa('installa')}
{VIDEO_SEZ}

<section class="wrap cp-testo cp-stretta" id="domande">
<p class="eyebrow">Domande</p><h2>Quello che ci chiedono.</h2>
<div style="width:100%">{''.join(f'<details class="piega"><summary>{e(q)}</summary><p>{e(r)}</p></details>' for q, r in CP_DOMANDE)}</div>
</section>

<section class="wrap cp-stretta cp-chiude">
<div class="cp-fine"><h2>Una cosa in meno da tenere a mente.</h2><div class="row">{b_app('chiusura')}</div>{APP_SAMSUNG}
<p class="small">Gratis · senza account · i dati restano sul telefono</p></div>
<div class="cp-testo"><p class="small">Informazioni organizzative generali. Per vaccini, terapie e documenti sanitari il riferimento resta il pediatra, il medico o la ASL.</p>
<div class="azioni">{salva(SCOPRI, 'L\'app di Serena')}</div>
{share(SCOPRI, 'L\'app di Serena')}</div></section>
</div>
{CP_JS}'''
for _p in (SCOPRI, '/gestionale/'):
    pages.append(page(_p, APP_TITOLO, APP_DESC, CORPO_APP, ld=APP_LD, seo=APP_TITOLO,
                      og='assets/og/app.jpg' if esiste('assets', 'og', 'app.jpg') else None, stile=CP_STILE, canon=SITE + SCOPRI))

# ---------- «Installa Serena» (/installa/): i passi per mettere Serena sulla schermata Home ----------
# 4 dic 2026 (rifatta: la versione del 3 dic era andata persa con l'ambiente di lavoro). Passi verificati sulle guide
# ufficiali: Apple «Aggiungere l'icona di un sito web alla schermata Home» (iPhone, iph42ab2f3a7; iPad, ipadc602b75b:
# «Condividi», anche dentro il pulsante del menu della pagina; «Modifica azioni» se la voce manca; «Apri come app web»;
# «Aggiungi»), Google «Usare le app web» per Chrome su Android (9658361: menu «Altro» ⋮ → «Installa e crea scorciatoia»
# → «Installa»). Le frasi su iPhone e sui browser interni sono quelle dell'app (IOS_SETTE_GIORNI e foglioBrowserInterno
# in js/app.js): se cambiano lì, si cambiano qui. Le foto dei passi su Android (Galaxy S22) si aggiungono in
# assets/app/installa-android-<n>.webp: finché mancano, la pagina mostra solo i passi scritti.
INS_FOTO = [(n, a) for n, a in [
    ('installa-android-1', 'Chrome su Android: il menu dei tre puntini aperto, con la voce «Installa e crea scorciatoia»'),
    ('installa-android-2', 'Chrome su Android: la finestra «Installa e crea scorciatoia» con il pulsante «Installa»'),
    ('installa-android-3', 'Chrome su Android: la richiesta «Installare l\'app?» con il pulsante «Installa»')] if esiste('assets', 'app', f'{n}.webp')]
INS_SETTE = 'Su iPhone, finché Serena resta una pagina di Safari, il telefono può cancellare i suoi dati dopo sette giorni che non la apri. Se la aggiungi alla schermata Home, non succede più.'
ins_foto = '' if not INS_FOTO else ('<ul class="ins-foto">' + ''.join(
    f'<li><img src="~/assets/app/{n}.webp" alt="{e(a)}" width="540" height="1170" loading="lazy" decoding="async"><span>{i}</span></li>'
    for i, (n, a) in enumerate(INS_FOTO, 1)) + '</ul>')
INS_DESC = 'Come mettere l\'app di Serena sulla schermata Home: iPhone e iPad con Safari, Android con Chrome, e cosa fare dentro Instagram o Facebook. Gratis, senza account.'
CORPO_INSTALLA = f'''{CP_DENTRO_ALTO}<div class="cp ins">
<section class="wrap cp-testo">
<h1>Mettere Serena <em>sul telefono.</em></h1>
<p class="lead">Serena non è negli store: si apre dal browser e si mette sulla schermata Home, con la sua icona. Da lì si apre come un\'app, anche senza rete. Ci vuole un minuto.</p>
<ul class="ins-vai">{''.join(f'<li><a href="#{h}">{t}</a></li>' for h, t in [('iphone', 'iPhone e iPad'), ('android', 'Android'), ('samsung', 'Browser Samsung'), ('instagram', 'Dentro Instagram o Facebook'), ('computer', 'Dal computer')])}</ul>
</section>

<section class="wrap cp-testo" id="iphone">
<p class="eyebrow">Con Safari</p><h2>iPhone e iPad</h2>
<p class="cp-tasti"><span>Safari</span>{CP_FRECCIA}<span>{CP_I_SHARE} Condividi</span>{CP_FRECCIA}<span>{CP_I_PIU} Aggiungi alla schermata Home</span>{CP_FRECCIA}<span>Aggiungi</span></p>
<ol class="ins-passi">
<li>Apri <b>app.serenainmente.it</b> con Safari.</li>
<li>Tocca «Condividi» {CP_I_SHARE}. Se in basso non lo vedi, tocca il pulsante con i tre puntini ⋯ accanto all\'indirizzo: «Condividi» è lì dentro.</li>
<li>Scorri l\'elenco e tocca «Aggiungi alla schermata Home». Se non c\'è, in fondo all\'elenco tocca «Modifica azioni» e aggiungila.</li>
<li>Lascia acceso «Apri come app web», se c\'è, e tocca «Aggiungi».</li>
<li>Da adesso apri Serena dall\'icona nella schermata Home, non da Safari.</li>
</ol>
<div class="cp-carta"><h3>Perché conviene farlo subito</h3><p>{e(INS_SETTE)}</p></div>
<div class="cp-carta"><h3>Se hai già scritto qualcosa in Safari</h3><p>Serena sulla schermata Home e Serena in Safari non si vedono a vicenda: quello che hai scritto in Safari non passa da solo. In Safari apri Impostazioni → «I tuoi dati» e tocca «Salva una copia». Poi apri Serena dall\'icona e, in «I tuoi dati», scegli «Riprendi da una copia».</p></div>
</section>

<section class="wrap cp-testo" id="android">
<p class="eyebrow">Con Chrome</p><h2>Android</h2>
<p class="cp-tasti"><span>Chrome</span>{CP_FRECCIA}<span>⋮</span>{CP_FRECCIA}<span>Installa e crea scorciatoia</span>{CP_FRECCIA}<span>Installa</span></p>
<ol class="ins-passi">
<li>Apri <b>app.serenainmente.it</b> con Chrome.</li>
<li>Tocca i tre puntini ⋮ in alto a destra e scegli «Installa e crea scorciatoia». Con un Chrome meno recente può chiamarsi «Installa app» o «Aggiungi a schermata Home».</li>
<li>Tocca «Installa». Se Chrome lo chiede ancora, conferma con «Installa».</li>
<li>Se l\'icona non compare nella schermata Home, cercala nell\'elenco delle app.</li>
</ol>
{ins_foto}
</section>

<section class="wrap cp-testo" id="samsung">
<p class="eyebrow">Galaxy</p><h2>Col browser Samsung</h2>
<p>Con il browser Samsung (Samsung Internet) Serena non si installa bene: aprila con Chrome, che c\'è su quasi tutti i telefoni Android, e segui i passi qui sopra.</p>
<div class="row"><a class="btn" href="{e(app_chrome('installa'))}" data-umami-event="app-apri-chrome" data-umami-event-dove="installa-samsung">Apri in Chrome {ic("arrow","ic-s")}</a></div>
</section>

<section class="wrap cp-testo" id="instagram">
<p class="eyebrow">Dentro un\'altra app</p><h2>Dentro Instagram o Facebook</h2>
<p>Se tocchi il link di Serena dentro Instagram, Facebook o Messenger, Serena si apre nel loro browser. Lì non si mette sulla schermata Home, e quello che scrivi potrebbe non restare.</p>
<ul class="ins-passi">
<li><b>Su iPhone:</b> tocca ⋯ in alto a destra, poi «Apri nel browser esterno» o «Apri in Safari».</li>
<li><b>Su Android:</b> tocca ⋮ in alto a destra, poi «Apri con…» o «Apri nel browser». Meglio Chrome: con il browser Samsung Serena non si installa bene.</li>
</ul>
<p>Oppure copia l\'indirizzo e incollalo nel browser del telefono.</p>
<div class="row"><button class="btn btn-line" type="button" data-copia-app data-umami-event="app-copia-indirizzo" data-umami-event-dove="installa">Copia l\'indirizzo</button></div>
</section>

<section class="wrap cp-testo" id="computer">
<p class="eyebrow">Sei al computer</p><h2>Dal computer</h2>
<p>Inquadra il codice con la fotocamera del telefono: si apre Serena. Poi segui i passi del tuo telefono.</p>
<img class="cp-qr" src="~/assets/app/qr-app.svg" alt="Codice QR che apre app.serenainmente.it" width="168" height="168" loading="lazy">
</section>

<section class="wrap cp-testo">
<div class="cp-fine"><h2>Pronta in un minuto.</h2><div class="row">{b_app('installa-fine')}</div>{APP_SAMSUNG}
<p class="small">Gratis · senza account · i dati restano sul telefono</p></div>
<p class="small">I passi seguono le guide di <a href="https://support.apple.com/it-it/guide/iphone/iph42ab2f3a7/ios" rel="noopener">Apple per iPhone</a>, <a href="https://support.apple.com/it-it/guide/ipad/ipadc602b75b/ipados" rel="noopener">Apple per iPad</a> e <a href="https://support.google.com/chrome/answer/9658361?hl=it&amp;co=GENIE.Platform%3DAndroid" rel="noopener">Google per Chrome su Android</a>. I nomi delle voci possono cambiare un po\' con la versione del telefono.</p>
<p class="small"><a href="~{SCOPRI}">Cos\'è l\'app di Serena {ic("arrow","ic-s")}</a></p>
</section>
</div>
{CP_JS}'''
INS_STILE = CP_STILE.replace('</style>', '.ins>section:first-child{padding-top:28px}.ins h1{font-size:clamp(2.25rem,9vw,3.5rem);line-height:1.06}.ins h1 em{color:var(--marca-t)}.ins-vai{list-style:none;margin:4px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}'
    '.ins-vai a{display:inline-flex;align-items:center;min-height:44px;padding:6px 14px;border-radius:999px;background:var(--tinta);color:var(--ink);font:600 .9375rem/1.2 var(--titoli);text-decoration:none}'
    '.ins-passi{margin:0;padding-left:22px;display:flex;flex-direction:column;gap:10px;max-width:46ch}'
    '.ins-passi svg{width:18px;height:18px;vertical-align:-3px}'
    '.ins .cp-tasti{display:flex}@media(max-width:899px){.ins .cp-tasti{display:none}}'
    '.ins .cp-carta{max-width:46ch}'
    '.ins-foto{list-style:none;margin:4px 0 0;padding:0;display:flex;gap:12px;overflow-x:auto;max-width:100%}'
    '.ins-foto li{flex:0 0 auto;width:min(200px,52vw);display:flex;flex-direction:column;align-items:center;gap:6px;font:700 .9375rem var(--titoli)}'
    '.ins-foto img{width:100%;height:auto;border-radius:18px;border:1px solid var(--linea)}</style>')
pages.append(page(INSTALLA, 'Installa Serena', INS_DESC, CORPO_INSTALLA, seo='Installa Serena sul telefono: iPhone, iPad e Android', stile=INS_STILE))

# ---------- strumenti gratuiti ----------
ck_rows = ''.join(f'''<li class="due"><a class="rowl" href="~/guide/{g['slug']}/#lista"><span class="t"><b>{e(g['titolo'])}</b><small>{len(g['checklist'])} cose da spuntare · si usa sul sito</small></span></a><a class="dl" href="~/guide/{g['slug']}/checklist.xlsx" download data-umami-event="checklist-excel" data-umami-event-guida="{g['slug']}" aria-label="Scarica la lista «{e(g.get('titolo_seo') or g['titolo'])}» in Excel">{ic('download','ic-s')} Excel</a></li>''' for g in GUIDE if g.get('checklist'))
st_rows = ''.join(f'''<li class="due"><a class="rowl" href="~/stampabili/{f}/"><img src="~{mini('foglio-' + f)}" alt="" width="64" height="64" loading="lazy"><span class="t"><b>{e(t)}</b><small>{e(d)}</small></span></a><a class="dl" href="~/scarica/{f}.pdf" download data-umami-event="stampabile" data-umami-event-file="{f}" aria-label="Scarica «{e(t)}» in PDF">{ic('download','ic-s')} PDF</a></li>''' for f, t, d in STAMPABILI)
pages.append(page('/risorse/', 'Strumenti gratuiti', 'Strumenti gratuiti per la famiglia: l\'app di Serena, Preparo la visita, fogli da stampare e le liste delle guide.', f'''
<section class="ph-hd wrap-t"><h1>Strumenti <em>gratuiti</em></h1><p class="lead">Da usare subito, senza account. Quello che scrivi resta sul tuo telefono o computer.</p></section>
<section class="wrap-t"><h2 class="sec-t">Dal telefono, senza scaricare niente</h2><ul class="vivi">{''.join(f'<li><a class="tcard vetro vivo-t" href="~{h}" data-umami-event="risorse-strumento" data-umami-event-tool="{k}">{anteprima(k)}<b>{t}</b><small>{d}</small><span class="chip">Dal telefono · gratis</span></a></li>' for h, t, d, k in [('/strumenti/preparo-la-visita/', 'Preparo la visita', 'Le domande in ordine e lo spazio per le risposte del medico', 'preparo'), ('/strumenti/medicine-di-casa/', 'Medicine di casa', 'La lista delle medicine: si stampa grande, si manda, ricorda gli orari', 'medicine')])}</ul>
<p class="small an-nota">Nelle anteprime, dati di esempio: quello che scrivi tu resta sul tuo telefono.</p></section>
<section class="wrap-t"><h2 class="sec-t">Fogli da stampare</h2><ul class="rows">{st_rows}</ul></section>
<section class="wrap-t"><h2 class="sec-t">L'app di Serena</h2><ul class="rows">{riga('~/scopri/', 'L\'app di Serena', 'Visite, scadenze, medicine, documenti e la settimana di casa, sul telefono', mini('app'))}</ul></section>
<section class="wrap-t"><h2>Le liste da spuntare delle guide</h2><p class="lead-s">Ogni guida ha la sua lista: la spunti sul sito, la salvi in Note o la metti in calendario.</p><ul class="rows">{ck_rows}</ul></section>'''))

# ---------- pagine dei fogli da stampare ----------
for f, t, d in STAMPABILI:
    I = SP_INFO[f]
    g = GN.get(I['guida'])
    rel = ''
    if I['tool'] == 'preparo':
        rel += riga('~/strumenti/preparo-la-visita/', 'Preparo la visita', 'La stessa cosa sul telefono, senza stampare', icona='list')
    if I['tool'] == 'medicine':
        rel += riga('~/strumenti/medicine-di-casa/', 'Medicine di casa', 'La stessa lista sul telefono, con i promemoria degli orari', icona='clock')
    if g: rel += riga_guida(g)
    if I['tool'] == 'gestionale':
        rel += riga('~/scopri/', 'L\'app di Serena', 'Visite, scadenze, medicine e la settimana di casa, sul telefono', mini('app'))
    for f2, t2, d2 in STAMPABILI:
        if f2 != f: rel += riga(f'~/stampabili/{f2}/', t2, 'Foglio da stampare', mini('foglio-' + f2))
    ld = {"@context": "https://schema.org", "@type": "DigitalDocument", "name": I['h1'], "description": I['intro'], "encodingFormat": "application/pdf",
          "url": f"{SITE}/stampabili/{f}/", "contentUrl": f"{SITE}/scarica/{f}.pdf", "image": f"{SITE}/assets/stampabili/{f}.webp", "isAccessibleForFree": True, "inLanguage": "it",
          "publisher": {"@type": "Organization", "name": "Serena", "url": SITE}}
    sp = f'/stampabili/{f}/'
    pages.append(page(sp, I['h1'], I['intro'][:155], f'''
<section class="wrap sp-page">
<nav class="crumbs" aria-label="Percorso"><a href="~/risorse/">‹ Strumenti gratuiti</a></nav>
<div class="sp-grid">
<div class="sp-txt"><span class="chip">Foglio da stampare · gratis</span><h1>{e(I['h1'])}</h1><p class="lead">{e(I['intro'])}</p>
<div class="row"><a class="btn" href="~/scarica/{f}.pdf" download data-umami-event="stampabile" data-umami-event-file="{f}" data-umami-event-da="pagina">{ic('download','ic-s')} Scarica il foglio (PDF)</a><a class="btn btn-line solo-mouse" href="~/scarica/{f}.pdf" target="_blank" rel="noopener" data-umami-event="stampabile-apri" data-umami-event-file="{f}">Apri e stampa</a></div>
<p class="small">Un foglio A4 {I['orient']}. Si stampa anche in bianco e nero.</p>
</div>
<figure class="sp-prev"><button type="button" data-zoom aria-label="Guarda il foglio da vicino"><img src="~/assets/stampabili/{f}-sm.webp" srcset="~/assets/stampabili/{f}-sm.webp 560w, ~/assets/stampabili/{f}.webp 1100w" sizes="(min-width:960px) 46vw, 92vw" alt="Anteprima del foglio «{e(t)}»" fetchpriority="high" decoding="async" width="{1100 if I['orient'] == 'orizzontale' else 778}" height="{778 if I['orient'] == 'orizzontale' else 1100}"></button><span class="lente">{ic('zoom','ic-s')} Guardalo da vicino</span></figure>
<div class="sp-altro">
<section class="box box-rosa noprint"><h2>Non hai una stampante adesso?</h2><div class="row">{salva(sp, t)}<button class="btn btn-line btn-sm" type="button" hidden data-share data-title="{e(I['h1'])}" data-url="{SITE}{sp}" data-umami-event="stampabile-manda">Mandalo a chi può stamparlo</button>{'<a class="btn btn-line btn-sm" href="~/strumenti/preparo-la-visita/">Fallo dal telefono</a>' if I['tool'] == 'preparo' else ''}{'<a class="btn btn-line btn-sm" href="~/strumenti/medicine-di-casa/">Scrivila sul telefono o sul computer</a>' if I['tool'] == 'medicine' else ''}</div></section>
<section><h2>Cosa contiene</h2><ul class="ticks">{''.join(f'<li>{ic("check","ic-s")}<span>{e(x)}</span></li>' for x in I['contiene'])}</ul></section>
<section><h2>Come usarlo</h2><ol class="sp-come">{''.join(f'<li>{e(x)}</li>' for x in I['come'])}</ol></section>
</div>
</div>
</section>
<dialog class="zoom" aria-label="Il foglio da vicino"><div class="zin"><img src="~/assets/stampabili/{f}.webp" alt="Il foglio «{e(t)}» ingrandito" loading="lazy"></div><button class="icbtn x" type="button" aria-label="Chiudi">{ic('close')}</button></dialog>
<section class="wrap-t"><h2 class="sec-t">Ti può servire anche</h2><ul class="rows">{rel}</ul>
<p class="small" style="margin-top:14px">Foglio gratuito, per uso personale e familiare. Strumento organizzativo: non sostituisce il parere del medico o del farmacista.</p>
{share(sp, I['h1'])}</section>''', ld=ld, seo=I['seo'], og=f'assets/og/stampabili-{f}.jpg'))

# ---------- chi è serena ----------
CHI = {s[0]: s[1] for s in D['chi']['sezioni']}
QUOTE = 'Crediamo in una quotidianità più semplice, in famiglie più consapevoli, e in un po\' più di tempo per chi si prende cura degli altri.'
SEGNALA = f'mailto:{MAIL}?subject=Segnalazione'
NON_FA = ['Non dà diagnosi e non dice cosa ha un bambino o un adulto.', 'Non suggerisce medicine né quantità: quelle le decide il medico.', 'Non ti chiede dati e non ha un\'area riservata.', 'Non ha sponsor né pubblicità dietro ai consigli.', 'Non sostituisce il pediatra, il medico o il farmacista.']
PROCESSO = [('Una domanda vera', 'Si parte da quello che le famiglie chiedono davvero: dove trovo un referto, cosa succede se salto una visita, quante ore deve dormire un bambino.'),
            ('Le fonti, prima del testo', 'Si cercano enti e istituzioni: Organizzazione Mondiale della Sanità, Istituto Superiore di Sanità, Ministeri, Regioni, società scientifiche. Una fonte entra solo dopo essere stata aperta e letta, e se ne riportano i limiti: età, anno del dato.'),
            ('La scrittura', 'Il testo si scrive con il supporto dell\'intelligenza artificiale, in parole semplici. Niente dosaggi, niente diagnosi.'),
            ('Il controllo', 'Ogni pagina, prima di uscire, viene confrontata con le fonti. Le prime guide le ha lette e approvate una persona, che ha deciso se pubblicarle; le guide e le domande uscite dal 13 novembre 2026 le ha controllate fonte per fonte un revisore indipendente, che usa anch\'esso l\'intelligenza artificiale. Ogni guida lo dice in «Come è stata fatta questa guida». Niente esce senza controllo.'),
            ('La data, in vista', 'Ogni guida dice quando è stata aggiornata, quando sono state controllate le fonti e entro quando verranno ricontrollate: almeno ogni sei mesi, e subito se cambia una regola.'),
            ('La correzione', 'Se trovi un errore o un collegamento che non funziona, scrivi a ' + MAIL + ': correggiamo e indichiamo la data dell\'aggiornamento.')]
pages.append(page('/chi-e-serena/', 'Chi è Serena', D['chi']['sommario'], f'''
<section class="chi-hero wrap"><div class="ph-hd" style="padding:0"><h1>Chi è <em>Serena</em></h1><p class="lead">{e(D['chi']['sommario'])}</p></div>{foto('chi', '', 'chi-img', eager=True)}</section>
<section class="wrap-t prose">
<h2 style="margin-top:0">Chi c'è dietro</h2>
<p>Serena è il nome del progetto. Lo cura una persona, che sceglie gli argomenti. Ogni pagina viene controllata sulle fonti prima di uscire: le prime guide le ha lette e approvate questa persona, le più recenti le ha controllate fonte per fonte un revisore indipendente, che usa anch'esso l'intelligenza artificiale. Ogni guida dice quale controllo ha avuto. L'intelligenza artificiale aiuta a scrivere i testi, a comporre le immagini e a cercare le fonti.</p>
<p>I dati non vengono da noi: vengono da enti e istituzioni che puoi aprire da ogni pagina.</p>
<div class="row"><a class="btn btn-line" href="~/metodo/">Come nasce una guida</a><a class="btn btn-line" href="~/fonti/">Tutte le fonti</a></div>
<h2>Cosa Serena non fa</h2><ul class="ticks no">{''.join(f'<li>{ic("close","ic-s")}<span>{x}</span></li>' for x in NON_FA)}</ul>
<blockquote class="quote"><p>{QUOTE}</p></blockquote>
<h2>Perché nasce</h2><p>Chi si prende cura di una famiglia tiene a mente tutto: la visita da prenotare, il documento che scade, la domanda da fare al pediatra, la routine della sera. Serena nasce per alleggerire questo carico: informazioni affidabili, guide pratiche e strumenti utili, in parole semplici.</p>
<h2>Cosa facciamo</h2>{''.join(f'<p>{e(p)}</p>' for p in CHI['Cosa facciamo'])}
</section>
<section class="wrap-t"><h2 class="sec-t">I nostri valori</h2>{valori()}</section>
<section class="wrap-t prose">
<h2 style="margin-top:0">Per scriverci o segnalare un errore</h2><p>C'è un solo indirizzo: <a href="{SEGNALA}">{MAIL}</a>. Correggiamo e indichiamo la data.</p>
<div class="row"><a class="btn" href="~/guide/">Leggi le guide</a><a class="btn btn-line" href="~/risorse/">Strumenti gratuiti</a></div>
{IGCARD}
</section>'''))

# ---------- il metodo ----------
latest = sorted(D['post'], key=lambda x: x['data'], reverse=True)[:3]
ultima = max(g['agg'] for g in GUIDE)
pages.append(page('/metodo/', 'Il metodo', 'Come nascono e si controllano le guide di Serena: fonti, intelligenza artificiale, controlli, date.', f'''
<section class="ph-hd wrap-t"><h1>Il <em>metodo</em></h1><p class="lead">Come nasce una guida di Serena, chi controlla le fonti e ogni quanto.</p></section>
<section class="wrap-t prose">
<ol class="steps">{''.join(f'<li><b>{e(a)}</b><span>{e(b)}</span></li>' for a, b in PROCESSO)}</ol>
<section class="box box-salvia"><h2>A oggi</h2><ul class="plain"><li>{len(GUIDE)} guide, con {len({f for g in GUIDE for f in g['fonti']})} fonti da aprire.</li><li>Ultimo controllo delle fonti: {data_it(ultima)}.</li><li>Le fotografie sono generate con strumenti di intelligenza artificiale e scelte da una persona: non ritraggono luoghi, oggetti o persone reali.</li></ul></section>
<h2>Cosa Serena non fa</h2><ul class="ticks no">{''.join(f'<li>{ic("close","ic-s")}<span>{x}</span></li>' for x in NON_FA)}</ul>
<section class="box box-rosa"><h2>Hai trovato un errore?</h2><p>Scrivi a {MAIL}, anche solo due righe. Correggiamo e indichiamo la data.</p><a class="btn" href="{SEGNALA}" data-umami-event="segnala-errore">Segnala un errore</a></section>
<h2>Le fonti</h2><p>Ogni guida ha in fondo le sue fonti, da aprire. Anche ogni dato citato su Instagram ha la sua pagina. Le più recenti:</p>
<ul class="postl">{''.join(f'<li><a href="~/fonti/{p["slug"]}/"><span class="date">{data_it(p["data"])}</span><b>{e(p["titolo"])}</b></a></li>' for p in latest)}</ul>
<a class="more" href="~/fonti/">Tutte le fonti {ic('arrow','ic-s')}</a>
</section>'''))

# ---------- correzioni ----------
corr = sorted([(d, t, g) for g in GUIDE for d, t in g.get('storia', [])], key=lambda x: x[0], reverse=True)
pages.append(page('/correzioni/', 'Correzioni e aggiornamenti', 'Cosa è stato corretto o aggiornato nelle guide di Serena, con la data.', f'''
<section class="ph-hd wrap-t"><h1>Correzioni e aggiornamenti</h1><p class="lead">Quando una guida cambia, lo scriviamo qui: cosa, quando e perché. Le guide nuove non compaiono: hanno la loro data.</p></section>
<section class="wrap-t"><ul class="postl">{''.join(f'<li><a href="~/guide/{g["slug"]}/#come-e-fatta"><span class="date">{data_it(d)}</span><b>{e(g["titolo"])}</b><span>{e(t)}</span></a></li>' for d, t, g in corr)}</ul></section>
<section class="wrap-t prose"><section class="box box-rosa"><h2>Hai trovato un errore?</h2><p>Scrivi a {MAIL}, anche solo due righe. Correggiamo e lo scriviamo in questa pagina.</p><a class="btn" href="{SEGNALA}" data-umami-event="segnala-errore">Segnala un errore</a></section>
<div class="row"><a class="btn btn-line" href="~/metodo/">Come nasce una guida</a></div></section>'''))

# ---------- i tuoi salvati (tutto nel browser) ----------
pages.append(page('/salvati/', 'I tuoi salvati', 'Le pagine salvate, i promemoria creati e le liste cominciate: restano su questo telefono o computer.', f'''
<section class="ph-hd wrap-t"><h1>I tuoi <em>salvati</em></h1><p class="lead">Serena tiene qui quello che hai messo da parte. Resta su questo telefono o computer: a noi non arriva.</p></section>
<section class="wrap-t tuoi" data-tuoi data-guide="{e(json.dumps({g['slug']: g['titolo'] for g in GUIDE}, ensure_ascii=False))}">
<section data-t-salvati hidden><h2 class="sec-t">Pagine salvate</h2><ul class="rows"></ul></section>
<section data-t-liste hidden><h2 class="sec-t">Liste cominciate</h2><ul class="rows"></ul></section>
<section data-t-strumenti hidden><h2 class="sec-t">Quello che hai scritto negli strumenti</h2><ul class="rows"></ul></section>
<section data-t-promemoria hidden><h2 class="sec-t">Promemoria preparati</h2><ul class="rows"></ul><p class="small">Serena ha preparato il file. Il promemoria è nel calendario solo se hai aperto il file e scelto Calendario.</p></section>
<section data-t-inizio><h2 class="sec-t">Da dove cominciare</h2><ul class="rows">{riga('~/guide/', 'Le guide', 'In ogni guida c\'è «Salva per dopo»', icona='book')}{riga('~/risorse/', 'Gli strumenti gratuiti', 'Quello che scrivi resta qui', icona='tools')}</ul></section>
<p class="small"><button class="btn btn-line btn-sm" type="button" data-t-svuota hidden>Dimentica tutto quello che è in questa pagina</button></p>
</section>''', cls='p-tuoi'))
pages.append(page('/senza-rete/', 'Questa pagina non è salvata sul telefono', 'Pagina mostrata quando manca la rete.', f'''
<section class="ph-hd wrap-t"><h1>Questa pagina non è salvata sul telefono.</h1><p class="lead">Adesso manca la rete: la pagina si apre appena torna. Le pagine che avevi già aperto o salvato, invece, si leggono anche così.</p>
<div class="row"><a class="btn" href="~/salvati/">I tuoi salvati</a><a class="btn btn-line" href="~/">Pagina iniziale</a></div>
<p class="small">Se è urgente, chiama il 112.</p></section>'''))

# ---------- privacy ----------
# Data vera dell'ultima modifica dei testi (non la data di oggi: il sito si
# rigenera ogni mattina). Si cambia a mano quando cambia il testo.
# Testo della pagina approvato dal presidente il 7/11/2026 (verifica privacy del sito); righe sul sito 2035 approvate il 12/11/2026.
AGG_PRIVACY = '2026-11-12'
AGG_NOTE_LEGALI = '2026-10-21'
PRIVACY_BODY = '<h2>Chi è responsabile dei dati</h2><p>Questo sito lo cura Antonino Creazzo, persona fisica. È il titolare del trattamento dei pochi dati descritti in questa pagina.</p><p>Per qualsiasi domanda sulla privacy scrivi a <a href="mailto:privacy@serenainmente.it">privacy@serenainmente.it</a>.</p><h2>In breve</h2><p>Non ti chiediamo dati. Non ci sono iscrizioni, moduli o account.</p><p>Quello che scrivi negli strumenti del sito resta sul tuo telefono o computer. A noi non arriva.</p><p>Ci sono solo due cose che, come per quasi tutti i siti, partono dal tuo browser:</p><ul><li>la richiesta delle pagine, che passa dal servizio che ospita il sito;</li><li>un conteggio delle visite, senza cookie.</li></ul><h2>Quando apri una pagina</h2><p>Il sito è ospitato da GitHub (GitHub, Inc., Stati Uniti). Come ogni servizio di questo tipo, GitHub riceve l\'indirizzo di rete (IP) da cui arriva la richiesta, il tipo di browser e la pagina richiesta. Li conserva per motivi di sicurezza, secondo le sue regole.</p><p>Senza questi dati la pagina non può arrivare al tuo schermo. Il motivo è il nostro interesse legittimo a far funzionare il sito e a proteggerlo.</p><p>Noi non vediamo questi dati.</p><h2>Come contiamo le visite</h2><p>Per capire quali pagine sono utili usiamo Umami (Umami Software, Inc., Stati Uniti). Umami non usa cookie e non salva niente sul tuo dispositivo.</p><p>A ogni pagina Umami riceve:</p><ul><li>l\'indirizzo di rete, che usa solo al momento e non conserva nelle statistiche;</li><li>il tipo di browser e di dispositivo, la lingua e la dimensione dello schermo;</li><li>la pagina visitata e il sito da cui arrivi;</li><li>i tocchi su alcuni pulsanti, come «Scarica il PDF». Mai quello che scrivi.</li></ul><p>Dall\'indirizzo di rete Umami ricava il Paese e la città approssimativi, e un codice di visita che non dice chi sei.</p><p>Noi vediamo solo totali: quante persone leggono una pagina, da quale canale arrivano, quanti scaricano un file. Non sappiamo chi sei e non creiamo profili.</p><p>Il motivo è il nostro interesse legittimo a capire quali contenuti servono. Per questo non c\'è un banner e non ti chiediamo il consenso.</p><p>Se nel browser hai attivato «Non tracciare», Umami non conta la tua visita. Puoi anche bloccare il conteggio con un blocco contenuti del browser: il sito funziona lo stesso.</p><p>Umami conserva le statistiche per 6 mesi. Le archivia su server nell\'Unione europea. Alcuni servizi tecnici di Umami, come la rete che distribuisce i file e i registri di sicurezza, si trovano comunque negli Stati Uniti. Umami tratta questi dati per conto nostro, con un contratto che lo obbliga a proteggerli.</p><h2>Cosa resta sul tuo telefono o computer</h2><p>Alcune parti del sito ricordano quello che fai usando la memoria del tuo browser. Non sono cookie e non arrivano a noi:</p><ul><li>le <b>spunte delle checklist</b> nelle guide;</li><li>quello che scrivi in <b>Preparo la visita</b>.</li></ul><p>Servono solo a ritrovare le cose quando torni. Puoi cancellarle quando vuoi:</p><ul><li>con «Azzera le spunte» o «Ricomincia da capo»;</li><li>cancellando i dati del sito dalle impostazioni del browser.</li></ul><p>Se il telefono o il computer lo usano anche altre persone, alla fine tocca «Ricomincia da capo».</p><h2>I file che scarichi</h2><p>Il gestionale di famiglia, i fogli da stampare e le checklist in Excel sono file. Restano dove li salvi tu.</p><p>Se usi «Apri in Fogli Google», la copia è tua, nel tuo Drive, con le regole di Google. Quello che ci scrivi non arriva a noi.</p><h2>Quando ci scrivi</h2><p>Se ci scrivi a <a href="mailto:privacy@serenainmente.it">privacy@serenainmente.it</a> o con un messaggio su Instagram, riceviamo il tuo indirizzo o il tuo nome utente e quello che scrivi.</p><p>Li usiamo solo per risponderti. Li teniamo per 12 mesi dall\'ultimo messaggio, poi li cancelliamo.</p><p>L\'email passa da Google (Gmail). I messaggi su Instagram passano da Meta, ciascuno con le sue regole.</p><p>Per favore, non mandarci dati sulla salute tua o dei tuoi figli: non possiamo darti indicazioni mediche.</p><h2>Quando esci dal sito</h2><p>I link alle fonti, a Instagram, a WhatsApp e a Fogli Google ti portano su altri siti, con le loro regole. Noi non riceviamo niente di quello che fai lì.</p><p>Se mandi qualcosa con WhatsApp o con «Condividi», il testo lo mandi tu, con l\'app che scegli.</p><h2>Fuori dall\'Unione europea</h2><p>GitHub e Umami sono aziende degli Stati Uniti. I dati tecnici descritti sopra possono quindi essere trattati negli Stati Uniti.</p><p>Questo avviene con le garanzie previste dal GDPR: la decisione della Commissione europea sul Data Privacy Framework UE‑USA, per i fornitori che vi aderiscono, e le clausole contrattuali tipo approvate dalla Commissione.</p><h2>I tuoi diritti</h2><p>Puoi chiederci in ogni momento di sapere quali dati tuoi abbiamo, di correggerli o di cancellarli, e di limitarne l\'uso.</p><p>Puoi anche <b>opporti</b> all\'uso dei tuoi dati basato sul nostro interesse legittimo, per esempio al conteggio delle visite.</p><p>Scrivi a <a href="mailto:privacy@serenainmente.it">privacy@serenainmente.it</a>: ti rispondiamo entro un mese. Tieni conto che da un indirizzo di rete spesso non è possibile risalire a una persona, e che i dati delle statistiche non ci dicono chi sei.</p><p>Puoi anche presentare reclamo al Garante per la protezione dei dati personali (<a href="https://www.garanteprivacy.it" rel="noopener">garanteprivacy.it</a>).</p><h2>Bambini</h2><p>Il sito è pensato per adulti. Non chiediamo dati a nessuno, nemmeno sui bambini.</p><h2>Se questa pagina cambia</h2><p>Se cambiamo il modo in cui trattiamo i dati, aggiorniamo questa pagina e la data qui sotto.</p>'
# Righe aggiunte con il sito 2035 e approvate dal presidente il 12/11/2026: il sito ricorda in locale alcune cose in più.
PRIVACY_BODY = PRIVACY_BODY.replace('<li>quello che scrivi in <b>Preparo la visita</b>.</li>',
    '<li>quello che scrivi in <b>Preparo la visita</b> e in <b>Medicine di casa</b>;</li><li>le pagine che <b>salvi per dopo</b>;</li><li>di chi ti prendi cura, se lo indichi nella pagina iniziale;</li><li>l\'aspetto chiaro o scuro e la grandezza del testo che scegli;</li><li>una copia delle pagine che hai aperto o salvato, per rileggerle anche senza rete;</li><li>il titolo dei promemoria che hai creato, per ritrovarli in «I tuoi salvati».</li></ul><p>«Salva una copia» in Medicine di casa crea un file sul tuo telefono: lo tieni tu, a noi non arriva.</p><p>Anche le parole che scrivi nella ricerca restano sul tuo telefono o computer: la ricerca lavora lì, senza mandarle a nessuno.</p><ul hidden>')
PRIVACY_BODY = PRIVACY_BODY.replace('<ul hidden></ul>', '').replace('con «Azzera le spunte» o «Ricomincia da capo»;', 'con «Azzera le spunte», «Ricomincia da capo» o «Dimentica»;')
pages.append(page('/privacy/', 'Privacy', 'Come serenainmente.it tratta i dati: niente cookie, niente profilazione, statistiche solo aggregate.', f'''
<section class="ph-hd wrap-t"><h1>Privacy</h1><p class="lead">In breve: niente cookie, niente profilazione. Contiamo le visite solo in forma aggregata, e quello che scrivi negli strumenti resta sul tuo telefono.</p></section>
<section class="wrap-t prose">{PRIVACY_BODY}
<p class="small">Ultimo aggiornamento: {data_it(AGG_PRIVACY)}.</p></section>'''))

# ---------- strumenti interattivi ----------
# Domande pronte: una sola fonte, usata da «Preparo la visita» e dalla ricerca. Sono domande da fare al medico o cose da raccontare, mai risposte.
TEMI = [('Sonno', ['Quante ore di sonno sono normali alla sua età?', 'Si sveglia spesso di notte: cosa possiamo provare?', 'C\'è qualcosa nel suo sonno che conviene controllare?']),
        ('Mangiare', ['Mangia abbastanza per la sua età?', 'Come capisco se cresce bene con quello che mangia?', 'Ci sono cibi da aggiungere o da aspettare?']),
        ('Crescita', ['Peso e altezza vanno bene per la sua età?', 'Cosa è normale che sappia fare, a questa età?', 'Quando è il prossimo controllo?']),
        ('Febbre o malessere', ['Da raccontare: da quando è cominciato e come è cambiato', 'Da raccontare: come mangia, beve e dorme in questi giorni', 'Da raccontare: cosa abbiamo già fatto a casa', 'Quali segnali devo tenere d\'occhio, e quando richiamo?']),
        ('Specialista', ['Servono altri esami? Dove si prenotano?', 'Chi mi comunica il risultato, e quando?', 'Cosa devo riferire al pediatra o al medico di famiglia?']),
        ('Sport e scuola', ['Serve un certificato per lo sport che fa?', 'Ha già fatto un elettrocardiogramma?', 'C\'è qualcosa da sapere prima di cominciare?']),
        ('Persona anziana', ['Le medicine che prende vanno ancora tutte bene?', 'C\'è qualcosa da controllare a casa?', 'Chi chiamo se ho un dubbio?'])]
# quali argomenti vengono prima, per età (i numeri sono le posizioni in TEMI)
TEMI_ETA = {'0-1': [2, 1, 0], '1-3': [0, 1, 2], '3-6': [2, 0, 1], '6-12': [5, 2, 0], '13-18': [5, 2], 'anziano': [6, 4], '': [2, 0, 1]}
PRONTE = ('<details class="pv-pronte"><summary>Domande pronte</summary><p class="small" style="margin-top:10px">Scegli un argomento e tocca le domande che ti servono: finiscono nella tua lista.</p><div class="pv-temi" role="group" aria-label="Argomento delle domande">'
          + ''.join(f'<button type="button" class="fchip" data-tema-q="{k}" aria-pressed="{"true" if k == 0 else "false"}">{e(t)}</button>' for k, (t, _) in enumerate(TEMI)) + '</div>'
          + ''.join(f'<ul class="esempi" data-gruppo="{k}"{"" if k == 0 else " hidden"}>' + ''.join(f'<li><button type="button" data-pronta>{e(q)}</button></li>' for q in v) + '</ul>' for k, (t, v) in enumerate(TEMI)) + '</details>')
PV = open(os.path.join(ROOT, 'gen', 'preparo.html'), encoding='utf-8').read().replace('{lock}', ic('lock','ic-s')).replace('{arrow}', ic('arrow','ic-s')).replace('{back}', '←').replace('{salva}', salva('/strumenti/preparo-la-visita/', 'Preparo la visita')).replace('{pronte}', PRONTE)
pages.append(page('/strumenti/preparo-la-visita/', 'Preparo la visita', 'Strumento gratuito: scrivi cosa hai notato e le domande per il pediatra o il medico, e in ambulatorio le hai davanti. Resta solo sul tuo telefono.', PV, seo='Preparo la visita: le domande per il medico', cls='p-tool'))

MD = open(os.path.join(ROOT, 'gen', 'medicine.html'), encoding='utf-8').read().replace('{lock}', ic('lock','ic-s')).replace('{check}', ic('check','ic-s')).replace('{salva}', salva('/strumenti/medicine-di-casa/', 'Medicine di casa'))
pages.append(page('/strumenti/medicine-di-casa/', 'Medicine di casa', 'Strumento gratuito: la lista delle medicine di una persona, da stampare grande o mandare, con i promemoria degli orari. Resta solo sul tuo telefono o computer.', MD, seo='Medicine di casa: la lista dei farmaci sul telefono', cls='p-tool'))

# ---------- da instagram (link in bio) ----------
IGL = sorted([x for x in D.get('instagram', []) if x['data'] <= OGGI and x['link'] not in ('/gestionale/', '/scopri/')], key=lambda x: (x['data'], x.get('tipo') != 'fonti'), reverse=True)
visti = set(); IGU = []
for x in IGL:  # ogni pagina una volta sola: vale il post più recente
    if x['link'] not in visti: visti.add(x['link']); IGU.append(x)
TIPO = {'strumento': 'Strumento gratuito', 'stampabile': 'Foglio da stampare', 'guida': 'Guida', 'fonti': 'Il dato del post, con la fonte'}
def ig_img(x, grande=False):
    n = x['data'] + ('' if grande else '-m')
    return f'/assets/ig/{n}.webp' if esiste('assets', 'ig', f'{n}.webp') else None
def ig_li(x):
    return riga(f"~{x['link']}", x['titolo'], f"{TIPO.get(x.get('tipo'), 'Dal post')} · post del {data_it(x['data'])}", ig_img(x), attr=f' data-umami-event="ig-link" data-umami-event-link="{e(x["link"])}"')
ig_primo = ''
if IGU:
    x = IGU[0]; im = ig_img(x, True)
    az = {'strumento': 'Apri lo strumento', 'stampabile': 'Guarda il foglio', 'guida': 'Leggi la guida', 'fonti': 'Leggi cosa dice, in breve'}.get(x.get('tipo'), 'Apri')
    post0 = next((q for q in D['post'] if x.get('tipo') == 'fonti' and x['link'].strip('/').endswith(q['slug'])), None)
    detto = f'<p>{e(post0["affermazioni"][0])}</p>' if post0 else ''
    if post0: az = 'Da dove viene questo dato'
    ig_primo = f'''<a class="ig-primo vetro cede" href="~{x['link']}" data-umami-event="ig-link" data-umami-event-link="{e(x['link'])}">{f'<img src="~{im}" alt="" width="720" height="450" decoding="async" fetchpriority="high">' if im else ''}<span class="b"><span class="chip">Dall'ultimo post · {data_it(x['data'])}</span><h2>{e(post0['titolo'] if post0 else x['titolo'])}</h2>{detto}<span class="btn">{az} {ic('arrow','ic-s')}</span></span></a>'''
ig_altri = [t for t in TOOLS if t[0] not in visti and t[0] != '/scopri/']  # l'app è già in cima
# 5 dic 2026 (presidente: «chi non conosce l'app entra lì e non capisce niente, non c'è impatto visivo»): in cima la
# stessa apertura di /scopri/ (le schermate vere che si danno il cambio, «Gratis · Senza account…», «Apri l'app»), poi
# lo spot da 15 secondi dell'annuncio e «Mettila sul telefono» con i passi scritti qui, senza un altro clic. I post
# restano sotto. Niente cartello fisso in cima dentro Instagram (CP_DENTRO_ALTO): coprirebbe le schermate; l'avviso
# resta dentro «Mettila sul telefono» e, aprendo l'app, lo dà Serena stessa.
# 5 dic 2026, sera (Umami: 53 visite a /ig/ dalla sponsorizzazione, 92% esce in pochi secondi, 4 tocchi sul pulsante):
# il titolo riprende quello che la persona ha appena visto nel post («Tu decidi, io ricordo»), sotto il pulsante una
# riga di fiducia al posto delle istruzioni tecniche (che restano in «Mettila sul telefono» e nell'app), e niente link
# «Come si mette» in cima: così le schermate dell'app salgono nel primo schermo.
IG_DENTRO = '<p class="small ig-fiducia">Non chiede email né carta: la apri e la usi.</p>'
IG_SPOT = '' if not esiste('video', 'app', 'spot-15s.mp4') else f'''<section class="wrap cp-testo ig-spot" id="spot"><p class="eyebrow">Lo spot</p><h2>Un post-it in meno sul frigo.</h2>
<video controls playsinline preload="none" poster="~/video/app/spot-15s.jpg" width="720" height="1280"><source src="~/video/app/spot-15s.mp4" type="video/mp4"></video>
<p class="small">Immagini e voce dello spot sono generate al computer. Le schermate qui sopra sono dell'app vera, con la famiglia di prova: nessun dato di persone reali.</p></section>'''
IG_APP = ('<div class="cp ig-cp">' + cp_hero('ig', da='ig', sempre=True, dentro=IG_DENTRO,
                    titolo='Tu decidi, <em>Serena ricorda.</em>',
                    lead='<p class="lead">Impegni, visite, medicine, scadenze, spesa e conti di tutta la casa, in un\'app sola.</p>')
          + IG_SPOT + cp_installa('ig-installa', da='ig') + '</div>')
IG_STILE = ('<style>.ig-app{display:flex;flex-direction:column;gap:12px;align-items:flex-start;padding:22px 20px;margin-top:22px;border-radius:var(--r2)}'
            '.ig-app h1{font-size:clamp(1.75rem,7.5vw,2.375rem);line-height:1.08}.ig-app h1 em{color:var(--marca-t)}.ig-app .eyebrow{margin:0}'
            '.ig-app .row{margin:0}.ig-app-come{display:inline-flex;align-items:center;gap:6px;min-height:44px;font:600 1rem var(--titoli);color:var(--marca-t)}'
            '.ig-hd h2{font:700 1.375rem/1.2 var(--titoli);letter-spacing:-.015em}'
            '.ig-spot video{width:min(100%,320px);height:auto;aspect-ratio:9/16;border-radius:var(--r2);background:#000}'
            '.ig-cp{margin-top:18px}.ig-cp .cp-hero{gap:18px;padding-top:14px}.ig-cp .ig-fiducia{margin:10px 0 0}'
            '@media(min-width:960px){.p-ig .hd-act{margin-left:auto}}</style>')  # senza la casella Cerca i tasti restano a destra
# 15 dic 2026: il link in bio porta qui; chi arriva dal reel del libro deve trovarlo subito (striscia sottile, sopra l'app).
IG_LIBRO = '<a class="ig-libro vetro" href="~/il-libro/" data-umami-event="ig-libro"><img src="~/img/nascita/libro/nascita.jpg?v=2" alt="" width="96" height="59" decoding="async"><span><strong>Il libro «Nascita»</strong><span class="small">Il video, le pagine e dove si compra · 19,90 € su Amazon</span></span>' + ic('arrow','ic-s') + '</a>'
IG_STILE += '<style>.ig-libro{display:flex;gap:12px;align-items:center;padding:10px 14px;margin:14px auto 0;max-width:720px;border-radius:var(--r2);text-decoration:none;color:inherit}.ig-libro img{width:96px;height:auto;border-radius:8px}.ig-libro>span{display:flex;flex-direction:column;flex:1}.ig-libro strong{font:700 1.0625rem var(--titoli)}</style>'
pages.append(page('/ig/', 'Da Instagram', 'Gli strumenti, i fogli e le guide dei post di @serenainmente, a portata di tocco.', f'''
<div class="wrap">{IG_LIBRO}</div>{IG_APP}<section class="wrap-t ig-page"><div class="ig-hd"><img src="~/assets/brand/avatar-160.png" alt="" width="56" height="56"><div><h2>Dai post di Serena</h2><p class="small">Tutto quello che hai visto su Instagram. Gratis, senza account.</p></div></div>
{ig_primo}
<section data-salvati hidden><h2 class="sec-t"></h2><ul class="rows"></ul></section>
{f'<section><h2 class="sec-t">Dai post precedenti</h2><ul class="rows">' + ''.join(ig_li(x) for x in IGU[1:8]) + '</ul></section>' if len(IGU) > 1 else ''}
{'<section><h2 class="sec-t">Sempre a portata di mano</h2><ul class="rows">' + ''.join(riga('~' + t[0], t[1], t[2], t[6], t[3]) for t in ig_altri) + '</ul></section>' if ig_altri else ''}
<div class="row"><a class="btn btn-line" href="~/guide/">Tutte le guide</a><a class="btn btn-line" href="~/chi-e-serena/">Chi è Serena</a></div></section>{CP_JS}''', cls='p-ig', stile=CP_STILE + IG_STILE, cerca=False))

# ---------- il libro «Nascita», edizione speciale (/il-libro/) ----------
# 15 dic 2026, richiesta del presidente: sul sito il video del libro, le pagine e la descrizione completa.
# Testi presi dal video, dalla didascalia del reel e dal progetto A+ (claude/libro-nascita/aplus-v2-dal-video.md).
# Le pagine mostrate sono quelle vere del PDF di stampa, compilate a penna a titolo di esempio.
LIBRO_AMAZON = 'https://www.amazon.it/dp/B0HV5KMCW4'
QUADERNO_AMAZON = 'https://www.amazon.it/dp/B0HSK8XNX5'
# Amazon Attribution, gruppo «Sito serenainmente» (campagna «Nascita - Instagram e sito»): misura le vendite arrivate dal sito
LIBRO_AMAZON_SITO = 'https://www.amazon.it/dp/B0HV5KMCW4?maas=maas_adg_45AE8293ECDE8BCCB54A9B7454FFF310_afap_abs&amp;ref_=aa_maas&amp;tag=maas'
LIBRO_PAGINE = [
    ('nascita', 'Il giorno della tua nascita e la prima foto', 1200, 742),
    ('mano', 'La mano, con il contorno a matita', 800, 800),
    ('primo-mese', 'Un mese per pagina, con il posto per la foto', 800, 800),
    ('prime-volte', 'Il primo dentino, la prima parola, i primi passi', 800, 800),
    ('un-anno', 'Un anno: chi c\'era a festeggiare', 800, 800),
    ('lettera', 'Una lettera per quando sarà grande', 800, 800),
    ('pediatra', 'Le domande per il pediatra', 800, 800),
    ('medicine', 'Le medicine date: quale, a che ora, chi l\'ha data', 800, 800),
    ('cambio', 'Per chi dà il cambio: nonni e babysitter', 800, 800),
    ('indice', 'Com\'è fatto il libro e l\'indice, una sezione per colore', 1200, 742),
]
LIBRO_STILE = ('<style>.lb2-hd{display:grid;gap:20px;padding-top:26px}.lb2-hd-t{display:flex;flex-direction:column;gap:14px}'
               '.lb2-cop{width:min(64vw,250px);height:auto;aspect-ratio:1;border-radius:4px;box-shadow:0 10px 26px rgba(50,25,30,.28)}'
               '@media(min-width:760px){.lb2-hd{grid-template-columns:300px minmax(0,1fr);gap:40px;align-items:center}.lb2-cop{width:100%}}'
               '.lb2-hd h1{font-size:clamp(2rem,8vw,3rem);line-height:1.05}.lb2-hd h1 em{color:var(--marca-t)}'
               '.lb2-dati{font:600 1rem var(--titoli)}.lb2-cta{display:flex;flex-wrap:wrap;gap:10px;align-items:center}'
               '.lb2-video{display:flex;flex-direction:column;gap:10px;align-items:flex-start;margin-top:26px}'
               '.lb2-video video{width:min(100%,360px);height:auto;aspect-ratio:9/16;border-radius:var(--r2);background:#000}'
               '.lb2-video .lb2-v-pc{display:none;width:100%;max-width:960px;aspect-ratio:16/9}'
               '@media(min-width:760px){.lb2-video .lb2-v-tel{display:none}.lb2-video .lb2-v-pc{display:block}}'  # sul computer il video orizzontale, sul telefono il verticale
               '.lb2-gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px;margin:14px 0 0;padding:0;list-style:none}'
               '.lb2-gal li.largo{grid-column:1/-1}.lb2-gal figure{margin:0}.lb2-gal img{width:100%;height:auto;border-radius:var(--r1,12px);display:block}'
               '.lb2-gal figcaption{font-size:.9375rem;margin-top:6px}.lb2-due{display:grid;gap:16px}'
               '#pagine,#acquista{margin-top:30px}@media(min-width:760px){.lb2-due{grid-template-columns:1fr 1fr}}</style>')
def libro_li(x):
    n, cap, w, h = x
    cl = ' class="largo"' if w > 1000 else ''
    return (f'<li{cl}><figure><img src="~/img/nascita/libro/{n}.jpg{'?v=2' if n in ('nascita','indice') else ''}" alt="{e(cap)}" width="{w}" height="{h}" loading="lazy" decoding="async">'
            f'<figcaption>{e(cap)}</figcaption></figure></li>')
LIBRO_LD = {"@context": "https://schema.org", "@type": "Book", "name": "Nascita. Il libro dei primi due anni, da scrivere e da ricordare (edizione speciale)",
            "bookFormat": "https://schema.org/Paperback", "numberOfPages": 154, "inLanguage": "it", "url": SITE + "/il-libro/",
            "image": [SITE + "/img/nascita/libro/copertina.jpg", SITE + "/img/nascita/libro/nascita.jpg"],
            "offers": {"@type": "Offer", "price": "19.90", "priceCurrency": "EUR", "url": LIBRO_AMAZON, "availability": "https://schema.org/InStock"}}
pages.append(page('/il-libro/', '«Nascita», il libro dei primi due anni', 'Il libro dei primi due anni, da scrivere e da ricordare: davanti i ricordi, dietro le cose utili. Edizione speciale, 154 pagine a colori, su Amazon.', f"""
<article class="lb2">
<header class="wrap-t lb2-hd">
<img class="lb2-cop" src="~/img/nascita/libro/copertina.jpg" alt="La copertina del libro «Nascita», edizione speciale" width="600" height="600" decoding="async" fetchpriority="high">
<div class="lb2-hd-t">
<p class="eyebrow">Il libro di Serena · edizione speciale</p>
<h1>«Nascita», <em>il libro dei primi due anni</em></h1>
<p class="lead">Da scrivere e da ricordare. Un giorno vi chiederà com'erano i suoi primi giorni: la risposta potete scriverla adesso.</p>
<p class="lb2-dati">154 pagine a colori · 21 × 21 cm · copertina flessibile · 19,90 €</p>
<div class="lb2-cta"><a class="btn" href="{LIBRO_AMAZON_SITO}" rel="noopener" data-umami-event="libro-amazon">Lo trovi su Amazon {ic("esterno","ic-s")}</a></div>
</div>
</header>
<section class="wrap-t lb2-video" id="video"><h2 class="sec-t">Il libro, sfogliato</h2>
<video class="lb2-v-tel" controls playsinline preload="none" poster="~/video/2026-12-15-nascita-lungo-cover.jpg" width="1080" height="1920"><source src="~/video/2026-12-15-nascita-lungo.mp4" type="video/mp4"></video>
<video class="lb2-v-pc" controls playsinline preload="none" poster="~/video/2026-12-17-nascita-lungo-16x9-cover.jpg?v=2" width="1920" height="1080"><source src="~/video/2026-12-17-nascita-lungo-16x9.mp4?v=2" type="video/mp4"></video>
<p class="small">Immagini e voce del video sono create con l'intelligenza artificiale. Le pagine sono quelle del libro stampato, compilate a titolo di esempio: il libro arriva vuoto, da scrivere.</p></section>
<section class="wrap-t prose" id="com-e-fatto"><h2>Com'è fatto</h2>
<p>Il libro ha due metà. Si scrive a penna, quando c'è un momento. Anche solo tre parole.</p>
<div class="lb2-due">
<section class="box box-rosa"><h3>Davanti, i ricordi</h3><ul>
<li>la dedica, scritta da chi lo regala, e il nome sul cartellino in copertina</li>
<li>la lettera scritta nell'attesa, prima di conoscersi</li>
<li>il giorno della nascita, con la prima foto</li>
<li>la mano e il piede, col contorno a matita</li>
<li>un mese per pagina, con il posto per la foto</li>
<li>le prime volte: il primo dentino, la prima parola, i primi passi</li>
<li>il primo e il secondo compleanno: chi c'era, e com'è una giornata insieme</li>
<li>le lettere per quando sarà grande</li>
</ul></section>
<section class="box box-salvia"><h3>Dietro, le cose utili</h3><ul>
<li>le domande per il pediatra, e le sue risposte</li>
<li>le visite, i vaccini e i bilanci di salute: le date si segnano qui</li>
<li>le medicine date: quale, a che ora, chi l'ha data</li>
<li>due pagine per chi dà il cambio: i nonni, la babysitter</li>
<li>scadenze e pratiche, il nido, i documenti</li>
<li>l'attesa e la nascita: i controlli, la borsa, le pratiche dei primi giorni</li>
<li>«Da sapere», con le fonti ufficiali; e in fondo, a pagina 154, «Se succede…»: dove andare quando c'è fretta</li>
</ul></section>
</div>
<p>Non serve riempirlo tutto: nessuna pagina ha una scadenza, e una pagina vuota non è una colpa. Il libro tiene a mente. Voi tenete in braccio.</p>
<p class="small">Il libro ricorda, non decide: non dà consigli medici. Cosa fare e quando lo dicono il pediatra, il medico e l'ostetrica.</p>
</section>
<section class="wrap-t" id="pagine"><h2 class="sec-t">Le pagine, dentro</h2>
<p class="small">Pagine vere del libro, scritte a penna come esempio.</p>
<ul class="lb2-gal">{"".join(libro_li(x) for x in LIBRO_PAGINE)}</ul>
</section>
<section class="wrap-t prose" id="acquista"><h2>Dove si compra</h2>
<p>Su Amazon, edizione speciale a colori: 154 pagine, 21 × 21 cm, 19,90 €.</p>
<div class="lb2-cta"><a class="btn" href="{LIBRO_AMAZON_SITO}" rel="noopener" data-umami-event="libro-amazon">Vai su Amazon {ic("esterno","ic-s")}</a></div>
<p class="small">C'è anche il quaderno in bianco e nero, formato A5, 140 pagine, a 9,90 €: <a href="{QUADERNO_AMAZON}" rel="noopener" data-umami-event="quaderno-amazon">lo trovi qui</a>. Le fonti aggiornate dei numeri citati nei libri sono nella <a href="~/libri/nascita/">pagina delle fonti</a>.</p>
</section>
</article>""", ld=LIBRO_LD, cls='p-libro2', stile=LIBRO_STILE, og='assets/og/il-libro.jpg'))

# ---------- note legali ----------
pages.append(page('/note-legali/', 'Note legali', 'Chi cura serenainmente.it, come si possono usare i contenuti, informazioni sanitarie, link esterni e immagini.', f'''
<section class="ph-hd wrap-t"><h1>Note legali</h1><p class="lead">Le regole del sito, in parole semplici.</p></section>
<section class="wrap-t prose">
<h2 style="margin-top:0">Chi cura il sito</h2><p>serenainmente.it e il profilo Instagram <a href="{IG}" rel="noopener">@serenainmente</a> sono un progetto editoriale indipendente, ideato e curato da una persona, con supporto AI per testi, immagini e verifica delle fonti. Non ci sono sponsor né pubblicità. Per qualsiasi comunicazione: <a href="mailto:{MAIL}">{MAIL}</a>.</p>
<h2>Uso dei contenuti</h2><p>Testi, grafiche, guide, checklist, fogli da stampare e il gestionale di famiglia sono di serenainmente.it. Puoi usarli gratuitamente per te e la tua famiglia, stamparli e condividerli con il link alla pagina originale. Non è consentito ripubblicarli, modificarli per distribuirli o usarli per scopi commerciali senza un consenso scritto: se ti servono per una scuola, un consultorio o un'associazione, scrivici e ne parliamo volentieri.</p>
<h2>Informazioni sanitarie</h2><p>I contenuti sono informazioni generali tratte da fonti indicate pagina per pagina. Non sono diagnosi né indicazioni per una persona specifica e non sostituiscono il parere del pediatra, del medico o di altri professionisti. In caso di urgenza chiama il 112.</p>
<h2>Link e fonti esterne</h2><p>Le fonti citate rimandano a siti di enti e istituzioni che non gestiamo. Controlliamo i collegamenti alla data indicata in ogni pagina, ma i loro contenuti possono cambiare: in quel caso aggiorniamo la pagina appena ce ne accorgiamo.</p>
<h2>Immagini</h2><p>Le fotografie del sito e le grafiche sono generate o composte con strumenti digitali e AI e scelte da una persona: non ritraggono persone, luoghi o oggetti reali.</p>
<h2>Marchi di terzi</h2><p>Microsoft Excel, Fogli Google, Numbers, Instagram e WhatsApp sono marchi dei rispettivi titolari: li citiamo solo per spiegare come usare gli strumenti.</p>
<h2>Errori e segnalazioni</h2><p>Se trovi un errore, un dato superato o un link che non funziona, scrivici: correggiamo e indichiamo la data dell'aggiornamento. Come trattiamo i dati è spiegato nella pagina <a href="~/privacy/">Privacy</a>.</p>
<p class="small">Ultimo aggiornamento: {data_it(AGG_NOTE_LEGALI)}.</p></section>'''))

# ---------- fonti ----------
post_cards = []
for p in sorted(D['post'], key=lambda x: x['data'], reverse=True):
    claims = ''.join(f'<li>{e(c)}</li>' for c in p['affermazioni'])
    if 'OR-02' in p['fonti'] and 'OR-28' not in p['fonti']: p['fonti'].insert(p['fonti'].index('OR-02') + 1, 'OR-28')
    fonti = ''.join(src_block(fid) for fid in p['fonti'])
    guida = GN.get(p.get('guida'))
    gl = f'<a class="btn" href="~/guide/{guida["slug"]}/">Leggi la guida</a>' if guida else ''
    pages.append(page(f"/fonti/{p['slug']}/", f"Fonti: {p['titolo']}", f"Le fonti del post «{p['titolo']}» di @serenainmente.", f'''
<section class="wrap-t prose fpage"><nav class="crumbs" aria-label="Percorso"><a href="~/fonti/">‹ Le fonti</a></nav><span class="chip" style="align-self:flex-start">Fonti del post · {data_it(p['data'])}</span><h1>{e(p['titolo'])}</h1>
<h2>Cosa dice il post, in breve</h2><ul class="plain">{claims}</ul>
<h2>Da dove viene</h2><p class="small">Qui sopra c'è il dato in italiano. Sotto trovi il documento originale: alcuni sono in inglese.</p><ul class="sources">{fonti}</ul>
<p class="small">Collegamenti controllati il {data_it(p['controllo'])}. Informazioni generali, non sostituiscono il parere del pediatra o del medico.</p>
<div class="row">{gl}<a class="btn btn-line" href="{IG}" rel="noopener" data-umami-event="instagram">Vai al profilo Instagram</a></div></section>'''))
    post_cards.append(f'<li><a href="~/fonti/{p["slug"]}/"><span class="date">{data_it(p["data"])} · {len(p["fonti"])} {"fonte" if len(p["fonti"]) == 1 else "fonti"}</span><b>{e(p["titolo"])}</b></a></li>')
guide_fonti = ''.join(f'<li><a href="~/guide/{g["slug"]}/#fonti"><span class="date">Controllate il {data_it(g["agg"])} · {len(g["fonti"])} {"fonte" if len(g["fonti"]) == 1 else "fonti"}</span><b>{e(g["titolo"])}</b></a></li>' for g in GUIDE if g['fonti'])
enti = sorted({FONTI[f]['ente'] for g in GUIDE for f in g['fonti']} | {FONTI[f]['ente'] for p in D['post'] for f in p['fonti']} | {f['ente'] for s in DS for f in s['fonti']})
pages.append(page('/fonti/', 'Le fonti di Serena', 'Le fonti dei dati citati nelle guide e nei post di @serenainmente, con i link alle pagine originali.', f'''
<section class="ph-hd wrap-t"><h1>Le <em>fonti</em></h1><p class="lead">Ogni dato di Serena viene da un ente o da un'istituzione che puoi aprire e leggere. Qui le trovi tutte, guida per guida e post per post.</p></section>
<section class="wrap-t"><h2 class="sec-t">Le fonti delle guide</h2><ul class="postl">{guide_fonti}</ul></section>
{'<section class="wrap-t"><h2 class="sec-t">Le fonti delle schede «Da sapere»</h2><ul class="postl">' + ''.join(f'<li><a href="~/da-sapere/{s["slug"]}/#fonti"><span class="date">Aggiornata il {data_ds(s["aggiornata"])} · {len(s["fonti"])} {"fonte" if len(s["fonti"]) == 1 else "fonti"}</span><b>{e(s["titolo"])}</b></a></li>' for s in DS) + '</ul></section>' if DS else ''}
<section class="wrap-t"><h2 class="sec-t">Le fonti dei post di Instagram</h2><ul class="postl">{''.join(post_cards)}</ul></section>
<section class="wrap-t"><details class="piega"><summary>Gli enti citati ({len(enti)})</summary><p>{e(' · '.join(enti))}</p></details></section>'''))

# ---------- le frasi di Serena ----------
def frase_li(f):
    txt = (f"{f['parola']}: " if f.get('parola') else '') + f['testo']
    msg = txt + ' — da @serenainmente'
    wa = 'https://wa.me/?text=' + e(urllib.parse.quote(msg))
    head = f'<span class="chip">Il vocabolario di Serena · n. {f["numero"]}</span><b class="parola">{e(f["parola"])}</b>' if f.get('parola') else ''
    return f'''<li class="fr">{head}<p>{e(f['testo'])}</p><div class="row"><button class="btn btn-sm" type="button" hidden data-sharetext="{e(msg)}" data-umami-event="frase-condividi">Manda</button><a class="btn btn-sm btn-line" href="{wa}" rel="noopener" data-umami-event="frase-whatsapp">WhatsApp</a><button class="btn btn-sm btn-line" type="button" data-copytext="{e(msg)}" data-done="Copiata" data-umami-event="frase-copia">Copia</button></div><span class="small">{data_it(f['data'])}</span></li>'''
if FRASI_ON:
    pages.append(page('/frasi/', 'Le frasi di Serena', 'Frasi brevi da mandare a chi si prende cura della famiglia, e le parole del vocabolario di Serena.', f'''
<section class="ph-hd wrap-t"><h1>Le frasi <em>di Serena</em></h1><p class="lead">Parole brevi da mandare a chi ne ha bisogno oggi. Ogni settimana se ne aggiunge una.</p></section>
<section class="wrap-t"><ul class="frasi">{''.join(frase_li(f) for f in FRASI)}</ul>{IGCARD}</section>'''))
if FRASI_ON:
    f0 = next(f for f in FRASI if not f.get('parola')); m0 = f0['testo'] + ' — da @serenainmente'
    frase_home = (f'<section class="frase-b"><div class="wrap frase"><span class="alone">{logo_svg("g", "logo-g", 200)}</span><div class="frase-t"><span class="eyebrow">La frase della settimana</span><p>{e(f0["testo"])}</p>'
                  f'<div class="row"><button class="btn btn-sm" type="button" hidden data-sharetext="{e(m0)}" data-umami-event="frase-condividi">Mandala a qualcuno</button><a class="more" href="~/frasi/">Tutte le frasi {ic("arrow","ic-s")}</a></div></div></div></section>')
else: frase_home = ''

# ---------- pagina iniziale ----------
SALUTO = {'mattino': 'Buongiorno', 'giorno': 'Buon pomeriggio', 'sera': 'Buonasera', 'notte': 'È tardi, lo sappiamo'}
INVITO = {'mattino': 'Una cosa alla volta. Cerca quella di oggi: la risposta è nelle guide di Serena.',
          'giorno': 'Una visita, un documento, una scadenza? Cerca qui: la risposta è nelle guide di Serena.',
          'sera': 'Stasera basta una cosa. Cercala qui: la risposta è nelle guide di Serena.',
          'notte': 'Basta una cosa. Cercala qui, tra le guide di Serena. Il resto può aspettare domani.'}
ORA = {'mattino': ('/strumenti/preparo-la-visita/', 'list', 'Una visita tra pochi giorni?', 'Prepara le domande in cinque minuti, dal telefono.'),
       'giorno': ('/guide/spostare-disdire-pagare-visita/', 'calendar', 'Una visita da spostare o da disdire?', 'Come si fa, e entro quando. Si legge in 2 minuti.'),
       'sera': ('/guide/routine-della-nanna/', 'moon', 'La sera che non finisce mai', 'Una routine della nanna in quattro mosse. Si legge in 2 minuti.'),
       'notte': ('/guide/quanto-dorme-un-bambino/', 'moon', 'Quanto deve dormire, alla sua età?', 'Le ore età per età, con le fonti. Sono intervalli larghi.')}
ora_cards = ''.join(f'<a class="ora-card vetro cede" data-per="{k}" href="~{h}" data-umami-event="home-ora" data-umami-event-ora="{k}"><span class="tic">{ic(i)}</span><span><b>{e(t)}</b><small>{e(s)}</small></span><i>{ic("arrow")}</i></a>' for k, (h, i, t, s) in ORA.items())
# «da dove partire»: tutte le guide e gli strumenti, il sito mostra i primi 4 adatti a chi legge
def tag_li(chi, eta, base): return f' data-tag="{chi}" data-fasce="{" ".join(eta)}" data-base="{base}"'
partenze = [riga_guida(g, li=tag_li(*per(g['slug']), 1 if i < 4 else 0) + (' data-pri="1"' if g['arg'] == 'crescita' or per(g['slug'])[0] == 'anziano' else '')) for i, g in enumerate(GUIDE)]
partenze += [riga('~' + t[0], t[1], t[7] + ' · gratis', t[6], t[3], li=tag_li(t[5], [] if t[5] == 'anziano' else TUTTE_ETA, 0) + (' data-pri="1"' if t[5] == 'anziano' else '')) for t in TOOLS]
ordine = partenze
def foto_hero():
    """La foto del primo schermo. Al computer assets/foto/hero.webp (orizzontale 16:10); al telefono, se c'è,
    assets/foto/hero-telefono.webp (verticale 4:5), altrimenti la stessa foto ritagliata. Elenco in assets/foto/LEGGIMI.txt."""
    im = foto('hero', '', 'hero-img', eager=True, sizes='(min-width:960px) 600px, 100vw').replace(' decoding="async"', ' decoding="async" fetchpriority="high"')
    if esiste('assets', 'foto', 'hero-telefono.webp'):
        im = f'<picture><source media="(max-width:959px)" srcset="~/assets/foto/hero-telefono.webp 1080w" sizes="100vw">{im}</picture>'
    # la cornice morbida (al computer) e il bollino in corsivo; la foto si avvicina piano, una volta (stile3.css, «wow»)
    return f'<div class="cornice">{im}</div><span class="bollino" aria-hidden="true">una cosa<br>alla volta</span>'
def hero_pre():
    """la foto del primo schermo si chiede già dalla testata (prima dello stile): arriva prima, l'elemento principale compare prima"""
    xs = '~/assets/foto/hero-xs.webp 480w, ' if esiste('assets', 'foto', 'hero-xs.webp') else ''
    pc = f'imagesrcset="{xs}~/assets/foto/hero-sm.webp 768w, ~/assets/foto/hero.webp 1536w" imagesizes="(min-width:960px) 600px, 100vw"'
    if esiste('assets', 'foto', 'hero-telefono.webp'):
        return (f'<link rel="preload" as="image" media="(max-width:959px)" imagesrcset="~/assets/foto/hero-telefono.webp 1080w" imagesizes="100vw" fetchpriority="high">'
                f'<link rel="preload" as="image" media="(min-width:960px)" {pc} fetchpriority="high">')
    return f'<link rel="preload" as="image" {pc} fetchpriority="high">'
def parole(t, da=0):
    """Il titolo compare parola per parola (solo CSS: senza script il testo c'è già, col movimento ridotto è fermo)"""
    return ' '.join(f'<span class="pa" style="--i:{da + i}">{e(w)}</span>' for i, w in enumerate(t.split()))
TITOLO_HOME = parole('Hai già abbastanza da') + ' <em>' + parole('tenere a mente.', 4) + '</em>'
DOMANDA = {'mattino': 'Cosa ti serve <em>oggi?</em>', 'giorno': 'Cosa ti serve <em>oggi?</em>', 'sera': 'Cosa ti serve <em>stasera?</em>', 'notte': 'Cosa ti serve <em>stasera?</em>'}
ESEMPI_D = {'non vuole dormire': 'Cosa provare da stasera, e quando parlarne con il pediatra.', 'domani ho il pediatra': 'Le domande da preparare, in cinque minuti.',
            'spostare una visita': 'Come si fa, ed entro quando disdire.', 'le medicine di mamma': 'La lista da scrivere e tenere a portata di mano.'}
def scheda(href, titolo, sotto, attr=''):
    return f'<li><a class="scheda" href="{href}"{attr}><span><b>{e(titolo)}</b><small>{e(sotto)}</small></span><i>{ic("arrow")}</i></a></li>'
# le sette foto degli argomenti (si sostituiscono in assets/foto/, stesso nome): titolo, sotto, foto, ricerca
ARG_FOTO = [('Sonno e nanna', 'Risvegli, routine della sera, quante ore', 'routine-della-nanna', 'sonno'),
            ('Visite e pediatra', 'Pediatra, specialisti, certificati', 'domande-per-il-pediatra', 'visita dal pediatra'),
            ('Documenti', 'Dove trovarli, come chiederli, esenzioni', 'documenti-sanitari-dove-trovarli', 'documenti sanitari'),
            ('Genitori anziani', 'Medicine, indennità, cosa preparare', 'lista-medicine-genitore-anziano', 'genitore anziano'),
            ('Nido e scuola', 'Iscrizioni: età, date e documenti', 'iscrizioni-nido-e-scuola', 'iscrizione al nido'),
            # argomenti nuovi del 13/11/2026: foto già presenti nel sito (le guide nuove non hanno ancora foto)
            ('Attesa e primi mesi', 'Gravidanza, congedi e il primo anno', 'neonato-documenti-primi-giorni', 'gravidanza'),
            ('Soldi e agevolazioni', 'Bonus, ISEE e detrazioni nel 730', 'esenzione-ticket', 'bonus e agevolazioni')]
argf = ''.join(f'<li><a class="argf" href="~/guide/?q={urllib.parse.quote(q)}" data-cerca="{e(q)}" role="button" data-umami-event="home-argomento">{foto(f, "", "argf-img", sizes="(min-width:960px) 360px, 50vw")}<span class="t"><b>{e(t)}</b><small>{e(d)}</small></span></a></li>' for t, d, f, q in ARG_FOTO)
# il viaggio in quattro tappe, più in basso nella pagina iniziale. Ogni tappa porta a una pagina vera.
# (numero, nome, tono di fondo, titolo, parte in corsivo, testo, bollino, foto, pulsante, altri due collegamenti)
TAPPE = [('01', 'Crescita', 'rosa', 'Ogni giorno è una', 'prima volta.', 'Il sonno che cambia, le domande per il pediatra, i piccoli dubbi della sera. Serena li mette in fila: cosa fare, età per età, con le fonti.',
          'crescere<br>insieme', 'viaggio-crescita', ('/guide/quanto-dorme-un-bambino/', 'Quanto dorme, età per età'),
          [('/guide/routine-della-nanna/', 'La routine della nanna'), ('/guide/domande-per-il-pediatra/', 'Le domande per il pediatra')]),
         ('02', 'Cura', 'crema', 'Prendersi cura è anche', 'ricordare.', 'Medicine, visite, un genitore anziano da seguire: quando i dettagli sono tanti, basta un posto dove scriverli una volta sola.',
          'con<br>attenzione', 'viaggio-cura', ('/strumenti/medicine-di-casa/', 'Apri «Medicine di casa»'),
          [('/guide/lista-medicine-genitore-anziano/', 'Le medicine di un genitore anziano'), ('/guide/visita-specialistica-come-funziona/', 'La visita specialistica, passo per passo')]),
         ('03', 'Organizzazione', 'salvia', 'Meno cose sparse.', 'Più spazio per te.', 'Documenti, domande per il medico, scadenze: strumenti gratuiti per fare ordine senza aggiungere fatica.',
          'meno<br>pensieri', 'viaggio-ordine', ('/strumenti/preparo-la-visita/', 'Prepara la prossima visita'),
          [('/scopri/', 'L\'app di Serena'), ('/guide/documenti-sanitari-dove-trovarli/', 'Dove trovare i documenti sanitari')]),
         ('04', 'Il tuo spazio', 'crema', 'Quello che ti serve,', 'a\u00a0portata di mano.', 'In ogni guida c\'è «Salva per dopo»: Serena la tiene da parte su questo telefono o computer, e la ritrovi anche senza rete. Niente account, niente dati che partono.',
          'tienilo<br>per dopo', 'viaggio-spazio', ('/salvati/', 'I tuoi salvati'),
          [('/risorse/', 'Tutti gli strumenti gratuiti'), ('/guide/', 'Tutte le guide')])]
def foto_tappa(f, cls, sizes):
    return (f'<img class="{cls}" src="~/assets/foto/{f}-sm.webp" srcset="~/assets/foto/{f}-xs.webp 480w, ~/assets/foto/{f}-sm.webp 768w, ~/assets/foto/{f}.webp 1200w" '
            f'sizes="{sizes}" width="1200" height="800" alt="" loading="lazy" decoding="async">')
def viaggio():
    capi = ''.join(f'''<li class="vg-capo" id="tappa-{i + 1}" data-i="{i}" data-tono="{tono}">
<div class="vg-foto-m">{foto_tappa(f, 'vg-img', '(min-width:960px) 1px, 92vw')}<span class="bollino" aria-hidden="true">{bol}</span></div>
<div class="vg-testo"><p class="vg-n">{n} <span aria-hidden="true">—</span> {nome}</p>
<h3>{e(t)} <em>{e(it)}</em></h3><p>{e(txt)}</p>
<a class="btn" href="~{b[0]}" data-umami-event="home-viaggio" data-umami-event-tappa="{n}">{e(b[1])} {ic('arrow','ic-s')}</a>
<ul class="vg-altri">{''.join(f'<li><a href="~{h}">{e(l)} {ic("arrow","ic-s")}</a></li>' for h, l in altri)}</ul></div></li>'''
        for i, (n, nome, tono, t, it, txt, bol, f, b, altri) in enumerate(TAPPE))
    scena = ''.join(f'<div class="vg-quadro{" on" if i == 0 else ""}" data-q="{i}">{foto_tappa(x[7], "vg-img", "(min-width:960px) 900px, 1px")}<span class="bollino">{x[6]}</span></div>' for i, x in enumerate(TAPPE))
    indice = ''.join(f'<li><a href="#tappa-{i + 1}"{" aria-current=step" if i == 0 else ""}><span class="pt" aria-hidden="true"></span><span class="lab">{x[1]}</span></a></li>' for i, x in enumerate(TAPPE))
    return f'''<section class="viaggio" id="viaggio" aria-labelledby="viaggio-t" data-tono="rosa">
<div class="wrap vg-hd"><p class="eyebrow">Un giro in quattro tappe</p><h2 id="viaggio-t">Quello che trovi qui, <em>una cosa alla volta.</em></h2></div>
<div class="wrap vg-grid"><ol class="vg-capi">{capi}</ol>
<div class="vg-scena" aria-hidden="true"><div class="vg-cornice">{scena}</div><p class="vg-conta"><span><span data-vg-n>01</span> / 04</span><span class="barra"><b></b></span></p></div>
<nav class="vg-indice" aria-label="Le tappe del viaggio"><ol>{indice}</ol></nav></div>
</section>'''
argf += f'<li class="tutte"><a class="argf" href="~/guide/"><span class="t"><b>Tutte le guide {ic("arrow","ic-s")}</b><small>{len(GUIDE)} guide brevi, ognuna con le sue fonti.</small></span></a></li>'
# «Da sapere» in pagina iniziale: tre schede e il link a tutte, sotto gli argomenti (il primo schermo resta alla ricerca)
DS_HOME_SLUG = ['carta-identita-figli', 'tessera-sanitaria', 'calendario-vaccinale']
DS_HOME = (f'<section class="wrap ds-home" aria-labelledby="ds-home-t"><div class="sec-hd"><h2 id="ds-home-t">Da <em>sapere</em></h2><a class="more" href="~/da-sapere/">Tutte le {len(DS)} schede {ic("arrow","ic-s")}</a></div>'
           f'<p class="lead-s">Schede brevi, da leggere in un minuto, con le loro fonti.</p><ul class="rows">' + ''.join(riga_scheda(DSN[x]) for x in DS_HOME_SLUG if x in DSN) + '</ul></section>') if DS else ''
DS_HOME = dq_home(DS_HOME)  # domande
# il titolo aspetta il suo carattere (al massimo 1,2 s): così le righe non saltano quando Fraunces arriva (CLS). Senza script si vede subito.
ATTESA = ("<script>(function(){var d=document.documentElement,f=document.fonts;if(!f||!f.load)return;d.classList.add('attesa');"
          "function ok(){d.classList.remove('attesa')}setTimeout(ok,1200);Promise.all([f.load('400 1em Fraunces'),f.load('italic 400 1em Fraunces')]).then(ok,ok)})()</script>")
# il libro e l'app: due tessere sotto l'apertura e una sezione a metà pagina (16/12/2026). Si compra solo da /il-libro/: qui niente prezzo né Amazon.
LA_FASCIA = (f'<section class="wrap la-fascia" aria-label="Il libro e l\'app di Serena"><ul class="la-due">'
             f'<li><a class="la-t vetro" href="~/il-libro/" data-umami-event="home-libro-alto"><img src="~/assets/mini/il-libro.webp" alt="" width="64" height="64" decoding="async"><span><b>Il libro <em>Nascita</em></b><small>I primi due anni, da scrivere a mano</small><small class="la-p">19,90&nbsp;€ su Amazon</small></span>{ic("arrow","ic-s la-go")}</a></li>'
             f'<li><a class="la-t vetro" href="~/scopri/" data-umami-event="home-app-alto"><img src="~/assets/mini/app-tel.webp" alt="" width="64" height="64" decoding="async"><span><b>L\'app di Serena</b><small>Impegni, visite, medicine, spesa</small><small class="la-p">Gratis, senza account</small></span>{ic("arrow","ic-s la-go")}</a></li></ul></section>')
LA_SEZIONE = f'''<section class="wrap la-sez" id="libro-app" aria-labelledby="la-sez-t"><h2 class="sec-t" id="la-sez-t">Il libro e l'app <em>di Serena</em></h2>
<ul class="la-schede">
<li class="vetro"><div class="la-libro"><img src="~/img/nascita/libro/nascita.jpg?v=2" alt="Il libro «Nascita» aperto sulla pagina del giorno della nascita, compilata a penna" width="1200" height="742" loading="lazy" decoding="async"><img class="la-cop" src="~/img/nascita/libro/copertina.jpg" alt="La copertina del libro «Nascita», edizione speciale" width="600" height="600" loading="lazy" decoding="async"></div><div><h3>Il libro <em>Nascita</em></h3><p>Il libro dei primi due anni. Si scrive a penna, quando c'è un momento: davanti i ricordi, dietro le cose utili. 154 pagine a colori, 21 × 21 cm. 19,90&nbsp;€ su Amazon.</p><a class="btn" href="~/il-libro/" data-umami-event="home-libro">Guarda il libro {ic('arrow','ic-s')}</a></div></li>
<li class="vetro"><div class="la-app"><span class="la-tel"><img src="~/assets/app/home-sm.webp" alt="La schermata iniziale dell'app di Serena" width="390" height="844" loading="lazy" decoding="async"></span></div><div><h3>L'app di Serena</h3><p>Impegni, visite, medicine, scadenze e spesa di tutta la casa. Gratuita, senza account: quello che scrivi resta sul telefono.</p><a class="btn" href="~/scopri/" data-umami-event="home-app">Scopri l'app {ic('arrow','ic-s')}</a></div></li>
</ul></section>'''
pages.append(page('/', 'Serena', 'Parole e idee per chi si prende cura della famiglia: guide pratiche, dati con le loro fonti, strumenti gratuiti.', f'''
{ATTESA}
<section class="hero">
<div class="hero-foto">{foto_hero()}</div>
<div class="hero-txt"><div class="hero-tit"><p class="eyebrow">{''.join(f'<span data-per="{k}">{v}</span>' for k, v in SALUTO.items())}</p>
<h1 class="parole">{TITOLO_HOME}</h1></div>
<p class="lead">{''.join(f'<span data-per="{k}">{e(v)}</span>' for k, v in INVITO.items())}</p>
<a class="giro" href="#viaggio">{ic('chev','ic-s giu')}Quello che trovi qui, in quattro tappe</a></div>
</section>
{LA_FASCIA}
<section class="wrap blocco-s" data-salvati hidden><h2 class="sec-t"></h2><ul class="rows"></ul><a class="more" href="~/salvati/">I tuoi salvati {ic('arrow','ic-s')}</a></section>
<section class="wrap subito"><h2 class="sec-t">{''.join(f'<span data-per="{k}">{v}</span>' for k, v in DOMANDA.items())}</h2>
<div class="per-voi" data-per-voi hidden></div>
{ora_cards}
<ul class="schede due" aria-label="Esempi" data-esempi>{''.join(scheda(f"~/guide/?q={urllib.parse.quote(x)}", x[0].upper() + x[1:], ESEMPI_D[x], f' data-cerca="{e(x)}" role="button"') for x in ESEMPI[:4])}</ul>
</section>
<section class="wrap"><h2 class="sec-t">Per <em>argomento</em></h2><ul class="argomenti">{argf}</ul></section>
{DS_HOME}
{LA_SEZIONE}
{viaggio()}
<section class="wrap blocco-s">
<div class="per-te" hidden><h2>Di chi ti prendi cura?</h2><p class="lead-s">Scegli anche più di una persona: Serena mette in cima quello che vi serve, qui e nella ricerca.</p>
<ul class="esempi"><li><button type="button" data-cura="bambino" aria-pressed="false">Di un bambino</button></li><li><button type="button" data-cura="anziano" aria-pressed="false">Di una persona anziana</button></li></ul>
<div data-eta-box hidden><p class="lead-s" style="margin-top:14px">Quanti anni hanno i bambini? Puoi sceglierne più di una.</p><ul class="esempi">{''.join(f'<li><button type="button" data-eta="{k}" aria-pressed="false">{v}</button></li>' for k, v in [('0-1', 'Meno di 1 anno'), ('1-3', '1-3 anni'), ('3-6', '3-6 anni'), ('6-12', '6-12 anni'), ('13-18', '13-18 anni')])}</ul></div>
<p class="small" style="margin:12px 0 4px">Lo ricorda solo questo telefono o computer. <button class="btn btn-line btn-sm" type="button" data-dimentica hidden>Dimentica</button></p></div>
<div data-partenze-casa><h2 class="sec-t" data-partenze-t>Le ultime guide</h2>
<ul class="rows" data-partenze>{''.join(ordine)}</ul>
</div><a class="more" href="~/guide/">Tutte le guide {ic('arrow','ic-s')}</a>
</section>
<section class="wrap"><div class="sec-hd"><h2>Strumenti <em>gratuiti</em></h2><a class="more" href="~/risorse/">Tutti {ic('arrow','ic-s')}</a></div>{tools_fila()}</section>
{frase_home}
<section class="wrap"><div class="chi-band"><div style="display:flex;flex-direction:column;gap:14px;align-items:flex-start"><h2>Chi è <em>Serena</em></h2><p>Serena è il nome di un progetto per chi si prende cura della famiglia. Lo cura una persona, con il supporto dell'intelligenza artificiale: ogni dato ha la sua fonte, ogni pagina è controllata prima di uscire.</p><a class="btn btn-line" href="~/chi-e-serena/">Chi c'è dietro e come lavora {ic('arrow','ic-s')}</a></div>
<div style="display:flex;flex-direction:column;gap:20px">{valori()}{IGCARD}</div></div></section>
''', cls='p-home', pre=hero_pre()))

# ---------- i quaderni: le pagine dei QR (/libri/…) ----------
# Testi in dati.json, «libri». Finché i libri non escono le pagine restano fuori da menu, ricerca e sitemap, con noindex (vedi page() e la sitemap).
# Ogni sezione compare solo se ha contenuto: «cambiato» vuoto, «numeri» null, «whatsapp» "" e «acquista» [] non mostrano niente (nessun segnaposto).
# Il QR stampato porta a serenainmente.it/libri/<slug> (senza la barra finale: il server la aggiunge da sé).
def lb_dom(u): return u.split('/')[2].replace('www.', '')
def lb_fonte(x):
    # «data»: una data (la pagina della fonte aggiornata quel giorno) oppure una frase già scritta («Pubblicata il …»)
    dt = f"Pagina aggiornata il {data_ds(x['data'])} · controllata il {data_it(x['letta'])}" if re.match(r'^\d{4}-\d{2}', x.get('data', '')) else (f"{x['data']} · controllata il {data_it(x['letta'])}" if x.get('data') else f"Controllata il {data_it(x['letta'])}")
    return (f'<li class="src"><span class="org">{e(x["ente"])}</span><span class="ttl">{e(x["pagina"])}</span><span class="type">{e(dt)}</span>'
            f'<a href="{e(x["url"])}" target="_blank" rel="noopener" data-umami-event="libro-fonte">Apri la fonte su {e(lb_dom(x["url"]))}<span class="sr"> (si apre in una nuova scheda)</span> {ic("esterno","ic-s")}</a></li>')
def lb_voce(x, n):
    tb = ''
    if x.get('tabella'):
        t = x['tabella']
        tb = (f'<div class="tbl pila{" lb-due" if len(t["colonne"]) == 2 else ""}"><table><thead><tr>' + ''.join(f'<th scope="col">{e(c)}</th>' for c in t['colonne']) + '</tr></thead><tbody>'
              + ''.join('<tr>' + ''.join((f'<th scope="row">{e(c)}</th>' if i == 0 else f'<td data-l="{e(t["colonne"][i])}">{e(c)}</td>') for i, c in enumerate(r)) + '</tr>' for r in t['righe']) + '</tbody></table></div>')
    lk = f'<a class="more" href="~{x["link"]["href"]}">{e(x["link"]["testo"])} {ic("arrow","ic-s")}</a>' if x.get('link') else ''
    hid = x.get('id', f'v{n}')
    # «pag128»: il numero della stessa pagina nell'edizione da 128 pagine (quella del QR di pag. 126), accanto a quello dell'edizione aggiornata
    return (f'<section class="ds-testo vetro lb-voce" id="{hid}" aria-labelledby="{hid}-t"><p class="lb-pag">Nel quaderno: pag. {e(x["pag"])}{(" · pag. " + e(x["pag128"]) + " nell'edizione da 128 pagine") if x.get("pag128") else ""}</p><h3 id="{hid}-t">{e(x["titolo"])}</h3>'
            + ''.join(f'<p>{e(p)}</p>' for p in x['testo']) + tb + ''.join(f'<p>{e(p)}</p>' for p in x.get('dopo', [])) + lk
            + f'<ul class="sources lb-src" aria-label="Fonti">{"".join(lb_fonte(f) for f in x["fonti"])}</ul></section>')
def lb_gruppo(g):
    def voce(x):
        # un link: il titolo stesso si tocca; più link: un link per sito
        a = lambda u, t: f'<a href="{e(u)}" target="_blank" rel="noopener" data-umami-event="libro-fonte">{t}<span class="sr"> (si apre in una nuova scheda)</span> {ic("esterno","ic-s")}</a>'
        doms = ' · '.join(dict.fromkeys(lb_dom(u) for u in x['link']))
        if len(x['link']) == 1:
            return f'<li class="src lb-f">{a(x["link"][0], e(x["titolo"]))}<span class="type">{e(doms)} · controllata il {data_it(x["letta"])}</span></li>'
        return (f'<li class="src lb-f"><span class="ttl">{e(x["titolo"])}</span><span class="lb-ll">' + ''.join(a(u, e(lb_dom(u))) for u in x['link'])
                + f'</span><span class="type">Controllata il {data_it(x["letta"])}</span></li>')
    return f'<section class="lb-gruppo"><h3>{e(g["gruppo"])}</h3><ul class="sources">{"".join(voce(x) for x in g["voci"])}</ul></section>'
for L in D.get('libri', []):
    lp = f"/libri/{L['slug']}/"
    w = L['titolo'].rsplit(' ', 1)
    h1 = (e(w[0]) + ' ' if len(w) == 2 else '') + f'<em>{e(w[-1])}</em>'
    N = L.get('numeri')
    cambiato = (f'<section class="lb-sez" id="cambiato" aria-labelledby="cambiato-t"><h2 class="sec-t" id="cambiato-t">Cosa è cambiato</h2>'
                + ''.join(lb_voce(x, i) for i, x in enumerate(L['cambiato'])) + '</section>') if L.get('cambiato') else ''
    # il canale WhatsApp: compare solo quando in dati.json c'è il link (i testi li approva il presidente)
    wa = (f'<section class="box box-salvia lb-wa noprint"><h2>Il canale WhatsApp di Serena</h2><a class="btn" href="{e(L["whatsapp"])}" rel="noopener" data-umami-event="libro-whatsapp">Apri il canale {ic("arrow","ic-s")}</a></section>') if L.get('whatsapp') else ''
    numeri = ''
    if N:
        av = N.get('avviso')
        avviso = (f'<aside class="box box-rosa lb-avviso">' + ''.join(f'<p>{e(p)}</p>' for p in av['testo']) + f'<ul class="sources lb-src" aria-label="Fonte">{"".join(lb_fonte(f) for f in av["fonti"])}</ul></aside>') if av else ''
        indice = '<ul class="lb-indice noprint" aria-label="In questa sezione">' + ''.join(f'<li><a class="chip" href="#{x["id"]}">{e(x["titolo"])}</a></li>' for x in N['voci']) + '</ul>'
        numeri = (f'<section class="lb-sez" id="numeri" aria-labelledby="numeri-t"><h2 class="sec-t" id="numeri-t">{e(N["titolo"])}</h2>' + ''.join(f'<p>{e(p)}</p>' for p in N.get('intro', []))
                  + indice + avviso + ''.join(lb_voce(x, i) for i, x in enumerate(N['voci'])) + '</section>')
    fonti = (f'<section class="lb-sez" id="fonti" aria-labelledby="fonti-t"><h2 class="sec-t" id="fonti-t">Le fonti del quaderno</h2>' + ''.join(f'<p>{e(p)}</p>' for p in L.get('fonti_intro', []))
             + ''.join(lb_gruppo(g) for g in L['fonti']) + '</section>')
    E = L.get('emergenza')
    emerg = (f'<section class="box box-rosa lb-112" aria-labelledby="em-t"><h2 id="em-t">In emergenza: 112</h2>' + ''.join(f'<p>{e(p)}</p>' for p in E['testo'])
             + f'<a class="btn noprint" href="tel:112" data-umami-event="libro-112">Chiama il 112</a><ul class="sources lb-src" aria-label="Fonte">{lb_fonte(E["fonte"])}</ul></section>') if E else ''
    # dove comprare i quaderni: compare solo quando in dati.json ci sono i link
    compra = ('<section class="lb-sez lb-compra noprint"><h2 class="sec-t">I quaderni</h2><div class="row">' + ''.join(f'<a class="btn btn-line" href="{e(a["url"])}" rel="noopener" data-umami-event="libro-acquista">{e(a["testo"])}</a>' for a in L['acquista']) + '</div></section>') if L.get('acquista') else ''
    segnala = 'mailto:' + MAIL + '?subject=' + urllib.parse.quote('Segnalazione: quaderno «' + L['titolo'] + '»')
    body = f'''<article class="art ds lb">
<header class="art-hd wrap-t">
<p class="ds-occh">Pagina del quaderno</p>
<h1>{h1}</h1>
<p class="ds-sotto"><em>{e(L['riga'])} {e(L['riga2'])}</em></p>
<p class="small">Controllata il {data_it(L['controllata'])}.</p>
</header>
<div class="wrap-t ds-corpo">
{cambiato}{wa}{numeri}{fonti}{emerg}{compra}
<p class="ds-medico">{e(DS_MEDICO)}</p>
<p class="small fatta-r noprint"><a href="{segnala}" data-umami-event="segnala-errore">Segnala un errore</a></p>
</div>
</article>'''
    pages.append(page(lp, f"«{L['titolo']}»: fonti e novità", L['riga'], body, cls='p-ds p-libro'))

# ---------- i QR corti dei quaderni (/n/…) ----------
# Dati in dati.json, «quaderni_qr». Gli indirizzi sono stampati nel libro: non si cambiano e non si spengono finché il libro è in vendita.
# Come le pagine /libri/: fuori da menu, ricerca e sitemap, con noindex (le apre chi ha il quaderno, dal QR; così si contano anche a parte).
# Ogni pagina, nell'ordine del progetto (F.5): il titolo della pagina del quaderno e il suo numero; «Da stampare ancora»; le fonti aggiornate.
# Prima del lancio pubblico dell'app (7 gennaio 2027) qui l'app non si nomina. I PDF stanno in scarica/<libro>/.
QR = D.get('quaderni_qr', [])
QRN = {x['path']: x for x in QR}
def qr_pdf(p):
    sotto = f"Pag. {p['pag']} · PDF, {p['pagine']} {'pagina' if p['pagine'] == 1 else 'pagine'}"
    return riga(f"~/scarica/{p['file']}", p['titolo'], sotto, icona='print', attr=f' data-umami-event="quaderno-pdf" data-umami-event-file="{e(p["file"])}"')
for Q in QR:
    L = next((x for x in D.get('libri', []) if x['slug'] == Q['libro']), None)
    lt = L['titolo'] if L else Q['libro'].capitalize()
    altre = ''.join(riga(f"~{QRN[x]['path']}", QRN[x]['parte'], ' · '.join(p['titolo'] for p in QRN[x]['stampa']), icona='print') for x in Q.get('parti', []) if x in QRN)
    tutte = '' if Q.get('parti') else (qr_pdf(QR[0]['stampa'][0]) if QR[0] is not Q and QR[0]['libro'] == Q['libro'] else '')
    fonti = (f'<section class="lb-sez" aria-labelledby="qf-t"><h2 class="sec-t" id="qf-t">Le fonti aggiornate</h2><ul class="rows">'
             + riga(f"~/libri/{L['slug']}/", f'Le fonti del quaderno «{lt}»', 'Con il canale WhatsApp di Serena, per sapere quando una regola cambia' if L.get('whatsapp') else 'Con il giorno in cui le abbiamo controllate', icona='book')
             + '</ul></section>') if L else ''
    body = f'''<article class="art ds lb">
<header class="art-hd wrap-t">
<h1>{e(Q['titolo'])}</h1>
<p class="ds-sotto"><em>Dal quaderno {e(lt)}, pag. {e(Q['pag'])}</em></p>
</header>
<div class="wrap-t ds-corpo">
<section class="lb-sez" aria-labelledby="qs-t"><h2 class="sec-t" id="qs-t">Da stampare ancora</h2>
<ul class="rows">{''.join(qr_pdf(p) for p in Q['stampa'])}{altre}{tutte}</ul>
<p class="small">Si possono stampare per uso personale e familiare.</p></section>
{fonti}
</div>
</article>'''
    pages.append(page(Q['path'], f"{Q['titolo']} · dal quaderno «{lt}»", f"Le pagine del quaderno «{lt}» da stampare ancora, e le fonti aggiornate.", body, cls='p-ds p-libro'))

# ---------- pagina non trovata ----------
pages_404 = page('/404/', 'Questa pagina non c\'è', 'Pagina non trovata.', f'''
<section class="ph-hd wrap-t"><h1>Questa pagina non c'è.</h1><p class="lead">Forse l'indirizzo è cambiato. Cerca qui quello che ti serviva.</p>{CHIEDI}
<div class="row"><a class="btn btn-line" href="~/">Vai alla pagina iniziale</a><a class="btn btn-line" href="~/guide/">Tutte le guide</a></div></section>''')

# ---------- indice della ricerca (resta nel browser: assets/cerca-dati.js) ----------
def voce(u, t, d, k, a, b='', **altro):
    return dict(u=u, t=t, d=d, k=k, a=a, b=b, **altro)
IDX = []
PIU_CERCATE = ['routine-della-nanna', 'risvegli-notturni', 'domande-per-il-pediatra', 'spostare-disdire-pagare-visita', 'lista-medicine-genitore-anziano']
for g in GUIDE:
    v = voce(f"/guide/{g['slug']}/", g['titolo'], g['sommario'], 'Guida',
             ' '.join([g['titolo'], g.get('titolo_seo', ''), g.get('domanda', ''), CHIAVI.get(g['slug'], '')]),
             ' '.join([g['sommario'], ARGN[g['arg']][1]] + [x for x, y in g['passi']] + g.get('checklist', [])),
             m=g['min'], ps=g['passi'], ag=data_it(g['agg']), c2=' '.join(g['perche'] + g.get('errori', []) + [y for x, y in g['passi']]), az='Tutti i passi', c=per(g['slug'])[0], fa=per(g['slug'])[1], ar=g['arg'])
    if g['slug'] in DATI: v['g'] = 'dati'
    if mini(g['slug']): v['i'] = mini(g['slug'])
    if g['slug'] in PIU_CERCATE: v['top'] = 1
    if g['slug'] == 'domande-per-il-pediatra': v['dq'] = 1
    if g['slug'] in FRASI_GUIDA: v['fr'] = FRASI_GUIDA[g['slug']]
    t = g.get('tabella')
    if per_eta(t):
        v['eta'] = dict(c=t['colonne'], r=[list(eta_mesi(r[0])) + r for r in t['righe']])
    IDX.append(v)
IDX.append(voce('/strumenti/preparo-la-visita/', 'Preparo la visita', 'Scrivi a casa cosa hai notato e le domande in ordine; in ambulatorio le hai davanti, con lo spazio per le risposte.', 'Strumento gratuito',
                'preparo la visita domande pediatra medico dottore ambulatorio domani appuntamento', 'strumento telefono appuntare risposte specialista chiedo chiedere', az='Apri lo strumento', c='bambino anziano', fa=TUTTE_ETA, dq=1, ar='salute'))
IDX.append(voce('/strumenti/medicine-di-casa/', 'Medicine di casa', 'La lista delle medicine di una persona: la stampi grande, la mandi a un familiare o al medico, e il calendario ti ricorda gli orari.', 'Strumento gratuito',
                'medicine di casa lista medicine farmaci pastiglie pillole compresse terapia promemoria orari ricordare', 'anziano anziana nonna nonno mamma papà badante stampare grande', az='Apri lo strumento', c='anziano', fa=[], ar='organizzazione'))
IDX.append(voce('/scopri/', 'L\'app di Serena', 'Visite, scadenze, medicine, documenti e la settimana di casa, sul telefono. Gratis, senza account.', 'App gratuita',
                'app serena applicazione gestionale di famiglia organizzare settimana scadenze calendario agenda promemoria medicine scaricare installare download', 'visite documenti impegni telefono', az='Scopri l\'app', i=mini('app'), ar='organizzazione'))
IDX.append(voce('/il-libro/', '«Nascita», il libro dei primi due anni', 'Da scrivere a mano: davanti i ricordi, dietro le cose utili. 154 pagine a colori, 19,90 € su Amazon.', 'Il libro di Serena',
                'libro libri il libro nascita diario album quaderno ricordi regalo regalare primi due anni amazon comprare acquistare', 'neonato bambino nato mesi foto lettera scrivere penna edizione speciale', az='Guarda il libro', i=mini('il-libro'), c='bambino', fa=['0-1', '1-3'], ar='attesa',
                ri='nascit', rh='C\'è anche il libro', rp='19,90 € su Amazon'))  # ri: parole (inizio) che lo fanno comparire sotto la risposta, in un riquadro a parte (assets/sito.js, mostra)
if INSTALLA_APERTA:
    IDX.append(voce(INSTALLA, 'Installa Serena', 'Come mettere l\'app di Serena sulla schermata Home: iPhone e iPad con Safari, Android con Chrome.', 'App gratuita',
                    'installare installa app serena schermata home iphone ipad android chrome safari icona telefono', 'scaricare aggiungere samsung instagram facebook', az='Leggi i passi', i=mini('app'), ar='organizzazione'))
for f, t, d in STAMPABILI:
    IDX.append(voce(f'/stampabili/{f}/', t, d + '.', 'Foglio da stampare', t + ' stampare foglio pdf planner ' + {'settimana-sul-frigo': 'settimana organizzare frigo', 'domande-per-il-pediatra': 'pediatra visita domande', 'lista-delle-medicine': 'medicine farmaci pastiglie anziano nonna nonno mamma papà terapia'}[f],
                    d + ' ' + ' '.join(SP_INFO[f]['contiene']), az='Guarda il foglio', i=mini('foglio-' + f), c=ST_PER[f], fa=[] if ST_PER[f] == 'anziano' else TUTTE_ETA, ar=GN[SP_INFO[f]['guida']]['arg']))
# le schede «Da sapere»: risultati normali, tipo «Scheda». Le urgenze e il 112 non dipendono da qui (assets/sito.js decide prima di guardare l'indice)
CHIAVI_DS = {
 'genitoripiu': 'genitoripiù genitori più campagna ministero sette azioni salute bambini',
 'piano-vaccinale': 'vaccini vaccinazioni piano vaccinale calendario asl servizio vaccinale',
 'nanna-a-pancia-in-su': 'nanna pancia in su dormire neonato culla sonno sicuro posizione',
 'seggiolino-e-antiabbandono': 'seggiolino auto macchina antiabbandono dispositivo allarme',
 'leggere-ad-alta-voce': 'leggere libri libro lettura alta voce nati per leggere storie',
 'carta-identita-figli': "carta d'identità cie figli minorenni espatrio impronte",
 'tessera-sanitaria': 'tessera sanitaria scaduta persa smarrita rubata duplicato team estero',
 'isee': 'isee dsu caf dichiarazione sostitutiva unica',
 'foglietto-illustrativo': 'foglietto illustrativo foglio illustrativo bugiardino triangolo nero',
 'assegno-unico': 'assegno unico universale inps figli domanda rinnovo',
 'spese-sanitarie-da-detrarre': 'spese sanitarie detrazione detrarre scontrino scontrini fatture ricevute dichiarazione redditi 730',
 'calendario-vaccinale': 'calendario vaccinale vaccinazioni vaccini età esavalente richiami',
 'casa-sicura': 'casa sicura sicurezza in casa incidenti domestici prevenire prevenzione cadute caduto fasciatoio seggiolone girello scale finestre ustioni scottature bagnetto fornelli detersivi medicine farmaci intossicazione avvelenamento piante batterie a bottone piccoli oggetti soffocamento cibo traverso uva tagliare annegamento vasca prese elettriche centro antiveleni',
}
for s in DS:
    IDX.append(voce(f"/da-sapere/{s['slug']}/", s['titolo'], s['sotto'], 'Scheda', ' '.join([s['titolo'], CHIAVI_DS.get(s['slug'], '')]), s['sotto'],
                    c2=' '.join([r['t'] for r in s['righe']] + s.get('elenco', []) + ds_parole(s)), m=s['min'], az='Leggi la scheda', ar=s['argomento'],
                    c='bambino anziano' if s['argomento'] == 'documenti' or s['slug'] == 'foglietto-illustrativo' else 'bambino', fa=s.get('eta', TUTTE_ETA),
                    gd=[f'/guide/{x}/' for x in s.get('guide', [])]))
IDX.extend(dq_indice())  # domande
IDX.append(voce('/chi-e-serena/', 'Chi è Serena', D['chi']['sommario'], 'Pagina', 'chi è serena siamo siete dietro autore progetto persona', 'trasparenza indipendenza valori'))
IDX.append(voce('/metodo/', 'Il metodo', 'Come nasce un contenuto di Serena, da dove vengono i dati e chi decide cosa pubblicare.', 'Pagina', 'metodo come lavoriamo intelligenza artificiale ai affidabile fidarsi', 'fonti controllo revisione'))
IDX.append(voce('/fonti/', 'Le fonti', 'Le fonti dei dati citati nelle guide e nei post, con i link alle pagine originali.', 'Pagina', 'fonti fonte studi dati oms istituto superiore di sanità', ''))
IDX.append(voce('/privacy/', 'Privacy', 'Niente cookie, niente profilazione: cosa succede ai dati quando usi il sito.', 'Pagina', 'privacy cookie dati personali tracciamento', ''))
if FRASI_ON: IDX.append(voce('/frasi/', 'Le frasi di Serena', 'Parole brevi da mandare a chi ne ha bisogno oggi.', 'Pagina', 'frasi frase parole mandare vocabolario', ''))
for p in D['post']:
    IDX.append(voce(f"/fonti/{p['slug']}/", p['titolo'], p['affermazioni'][0][:180], 'Le fonti di un post', p['titolo'] + ' post instagram', '', az='Apri le fonti'))
idx_js = 'window.SERENA_INDICE=' + json.dumps(IDX, ensure_ascii=False, separators=(',', ':')) + ';window.SERENA_DOMANDE=' + json.dumps({'t': TEMI, 'e': TEMI_ETA}, ensure_ascii=False, separators=(',', ':')) + ';'
open(os.path.join(OUT, 'assets', 'cerca-dati.js'), 'w', encoding='utf-8').write(idx_js)
idx_v = hashlib.md5(idx_js.encode('utf-8')).hexdigest()[:8]
for f in SCRITTI:
    t = open(f, encoding='utf-8').read()
    open(f, 'w', encoding='utf-8').write(t.replace('@@INDICE@@', idx_v))

# ---------- sitemap, robots, file ----------
fd = os.path.join(OUT, 'fonti')  # toglie le pagine fonti di post non ancora usciti
if os.path.isdir(fd):
    vivi = {x['slug'] for x in D['post']}
    for n in os.listdir(fd):
        if os.path.isdir(os.path.join(fd, n)) and n not in vivi: shutil.rmtree(os.path.join(fd, n))
if not PREVIEW:
    today = datetime.date.today().isoformat()
    sm = ''.join(f'<url><loc>{SITE}{p}</loc><lastmod>{today}</lastmod></url>' for p in pages if p not in ('/privacy/', '/salvati/', '/senza-rete/', '/gestionale/') and not (p == INSTALLA and not INSTALLA_APERTA) and not p.startswith(('/libri/', '/n/')))  # la pagina Privacy (col nome del titolare) resta fuori dai motori di ricerca
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
else:
    for d in ['assets/fonts', 'assets/brand', 'assets/gestionale', 'assets/app', 'assets/og', 'assets/foto', 'assets/mini', 'assets/ig', 'assets/stampabili', 'scarica', 'video/app']:
        s = os.path.join(ROOT, d)
        if os.path.isdir(s): shutil.copytree(s, os.path.join(OUT, d), dirs_exist_ok=True)
    for f in ['stile3.css', 'sito.js']: shutil.copy(os.path.join(ROOT, 'assets', f), os.path.join(OUT, 'assets', f))
    shutil.copy(os.path.join(ROOT, 'sw.js'), os.path.join(OUT, 'sw.js'))
    for g in D['guide']:
        s = os.path.join(ROOT, 'guide', g['slug'], 'checklist.xlsx')
        if os.path.exists(s): shutil.copy(s, os.path.join(OUT, 'guide', g['slug'], 'checklist.xlsx'))
print('\n'.join(pages))

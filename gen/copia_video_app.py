#!/usr/bin/env python3
"""Porta i video dell'app nella pagina /scopri/ (e /gestionale/), con nomi stabili.

Uso:  python3 gen/copia_video_app.py [cartella_video]      (predefinita: /home/claude/prove/video-app)
      python3 gen/copia_video_app.py --senza-build          (copia e scrive le durate, senza ricostruire il sito)

Per ogni video della pagina (VIDEO qui sotto, lo stesso nome usato in gen/build.py):
  <cartella>/<nome>-sito.mp4  ->  video/app/<nome>.mp4   (720x1280, il file leggero per il sito)
  <cartella>/<nome>.jpg       ->  video/app/<nome>.jpg   (la copertina, ridotta a 540x960 per pesare poco)
Le durate vengono da <cartella>/DURATE.txt (nome<TAB>30.9 s<TAB>descrizione) e finiscono in
gen/video-app-durate.json, che build.py legge per scrivere la durata sotto ogni video: mai a mano.
Un file toccato meno di 90 secondi fa si considera ancora in lavorazione e si salta (si rilancia dopo).
Un file già copiato e non cambiato non si ricopia. Si può rilanciare quante volte si vuole.
Alla fine ricostruisce il sito (python3 gen/build.py), così i riquadri compaiono o si aggiornano."""
import os, sys, json, shutil, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(ROOT, 'video', 'app')
DURATE_JSON = os.path.join(ROOT, 'gen', 'video-app-durate.json')
# i nomi dei video della pagina = i nomi dei file della catena dei video (niente tabelle di traduzione da tenere allineate)
VIDEO = ['serena-in-70-secondi',
         'tutorial-1-iphone', 'tutorial-2-android', 'tutorial-3-primo-profilo', 'tutorial-4-il-piu',
         'tutorial-5-salva-una-copia', 'tutorial-6-pin', 'tutorial-7-lente',
         '30s-pastiglia-nonna', '30s-pediatra', '30s-carta-identita', '30s-spesa', '30s-conti']
FRESCO = 90  # secondi: un file più giovane di così si sta ancora scrivendo


def durate_txt(src):
    out = {}
    p = os.path.join(src, 'DURATE.txt')
    if not os.path.exists(p): return out
    for riga in open(p, encoding='utf-8'):
        c = riga.rstrip('\n').split('\t')
        if len(c) >= 2 and c[1].strip().endswith('s'):
            try: out[c[0].strip()] = float(c[1].strip()[:-1].strip().replace(',', '.'))
            except ValueError: pass
    return out


def sonda(f):
    """(larghezza, altezza, durata, ha_audio) di un mp4, o None se il file non si legge (ancora a metà)."""
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height', '-show_entries', 'format=duration',
                            '-of', 'json', f], capture_output=True, text=True, timeout=30)
        j = json.loads(r.stdout); v = [s for s in j.get('streams', []) if s.get('codec_type') == 'video']
        if not v: return None
        return v[0]['width'], v[0]['height'], float(j['format']['duration']), any(s.get('codec_type') == 'audio' for s in j['streams'])
    except Exception:
        return None


def uguale(a, b):
    return os.path.exists(b) and os.path.getsize(a) == os.path.getsize(b) and int(os.path.getmtime(a)) == int(os.path.getmtime(b))


def main():
    arg = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = arg[0] if arg else '/home/claude/prove/video-app'
    os.makedirs(DEST, exist_ok=True)
    dur = durate_txt(src)
    ora = time.time(); copiati, saltati, avvisi = [], [], []
    for n in VIDEO:
        mp4, jpg = os.path.join(src, n + '-sito.mp4'), os.path.join(src, n + '.jpg')
        if not os.path.exists(mp4):
            saltati.append(f'{n}: manca {n}-sito.mp4'); continue
        if ora - os.path.getmtime(mp4) < FRESCO or (os.path.exists(jpg) and ora - os.path.getmtime(jpg) < FRESCO):
            saltati.append(f'{n}: in lavorazione (modificato meno di {FRESCO} s fa)'); continue
        s = sonda(mp4)
        if not s:
            saltati.append(f'{n}: il file non si legge ancora'); continue
        w, h, d, audio = s
        if (w, h) != (720, 1280): avvisi.append(f'{n}: {w}x{h}, atteso 720x1280')
        if not audio: avvisi.append(f'{n}: senza audio (la musica non è ancora entrata?)')
        if n not in dur: avvisi.append(f'{n}: non è in DURATE.txt, la durata non si scrive')
        dm = os.path.join(DEST, n + '.mp4')
        if not uguale(mp4, dm):
            shutil.copy2(mp4, dm); copiati.append(n + '.mp4')
        if os.path.exists(jpg):
            dj = os.path.join(DEST, n + '.jpg')
            if not os.path.exists(dj) or os.path.getmtime(dj) < os.path.getmtime(jpg):
                from PIL import Image
                im = Image.open(jpg).convert('RGB')
                if im.width > 540: im = im.resize((540, round(im.height * 540 / im.width)), Image.LANCZOS)
                im.save(dj, 'JPEG', quality=80, optimize=True, progressive=True)
                os.utime(dj, (os.path.getmtime(jpg), os.path.getmtime(jpg)))
                copiati.append(n + '.jpg')
        else:
            avvisi.append(f'{n}: manca la copertina {n}.jpg (fa da copertina una schermata)')
    # le durate: solo da DURATE.txt, solo per i video della pagina
    nuove = {n: dur[n] for n in VIDEO if n in dur}
    vecchie = json.load(open(DURATE_JSON, encoding='utf-8')) if os.path.exists(DURATE_JSON) else {}
    if nuove != vecchie:
        json.dump(nuove, open(DURATE_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
        print('durate aggiornate in gen/video-app-durate.json')
    print('copiati:', ', '.join(copiati) or 'niente di nuovo')
    for x in saltati: print('SALTATO', x)
    for x in avvisi: print('ATTENZIONE', x)
    if saltati: print('-> qualche video non era pronto: rilancia lo script più tardi.')
    if '--senza-build' not in sys.argv:
        subprocess.run([sys.executable, os.path.join(ROOT, 'gen', 'build.py')], check=True, cwd=ROOT)


if __name__ == '__main__':
    main()

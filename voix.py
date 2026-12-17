"""
voix.py — ecoute le micro en arriere-plan et transcrit avec faster-whisper (hors ligne).

Base sur le script de dictee, avec 3 ameliorations pour un jeu :
  - Whisper recoit la liste des mots a l'ecran comme "indice" (initial_prompt) :
    il les reconnait beaucoup mieux, meme avec un petit modele.
  - Pause plus courte (0,45 s) : le jeu reagit plus vite.
  - On garde un petit bout d'audio AVANT que tu parles (pre-roll) pour ne pas couper le debut du mot.

Le jeu lit les textes reconnus dans la file `ecouteur.textes`.
"""

import os
import queue
import threading
from collections import deque

import numpy as np

FREQ = 16000
BLOC = 0.03            # blocs de 30 ms
PAUSE = 0.45           # silence qui termine un mot
DUREE_MIN = 0.18       # on ignore les bruits trop courts
DUREE_MAX = 6.0
SENSIBILITE = 3.0      # baisse a 2.0 si le jeu ne t'entend pas, monte a 4.0 s'il entend tout le bruit


def _rms(x):
    return float(np.sqrt(np.mean(x * x)))


class Ecouteur:
    def __init__(self, modele="base", langue="fr"):
        self.nom_modele = modele
        self.langue = langue
        self.textes = queue.Queue()     # ce que le jeu lit
        self.indices = []               # mots a l'ecran, ecrits par le jeu
        self.actif = True               # False = on ignore le micro (pause)
        self.etat = "chargement"        # chargement / calibrage / pret / erreur
        self.erreur = ""
        self.niveau = 0.0               # volume du micro, 0..1 (pour l'affichage)
        self.parle = False
        self.en_cours = 0               # nombre de morceaux en train d'etre transcrits
        self._audio = queue.Queue()

    def demarrer(self):
        threading.Thread(target=self._principal, daemon=True).start()

    # ---------- Thread 1 : charge l'IA puis ecoute le micro ----------
    def _principal(self):
        try:
            import sounddevice as sd
            from faster_whisper import WhisperModel
        except ImportError as e:
            self.etat, self.erreur = "erreur", f"module manquant : {e.name}"
            return
        try:
            fils = max(1, min(4, (os.cpu_count() or 2) // 2))   # on laisse des coeurs au jeu
            self.modele = WhisperModel(self.nom_modele, device="cpu", compute_type="int8", cpu_threads=fils)
            segs, _ = self.modele.transcribe(np.zeros(FREQ // 2, np.float32), language=self.langue)
            list(segs)  # "echauffement" : la 1re vraie transcription sera plus rapide
        except Exception as e:
            self.etat, self.erreur = "erreur", f"IA vocale : {str(e)[:70]}"
            return
        threading.Thread(target=self._transcripteur, daemon=True).start()
        try:
            self._ecouter(sd)
        except Exception as e:
            self.etat, self.erreur = "erreur", f"micro : {str(e)[:70]}"

    def _ecouter(self, sd):
        n = int(FREQ * BLOC)
        with sd.InputStream(samplerate=FREQ, channels=1, dtype="float32", blocksize=n) as micro:
            self.etat = "calibrage"
            bruit = [_rms(micro.read(n)[0]) for _ in range(int(0.8 / BLOC))]
            seuil = max(float(np.median(bruit)) * SENSIBILITE, 0.006)
            self.etat = "pret"

            avant = deque(maxlen=7)          # ~200 ms d'audio avant la parole
            phrase, silence, parle = [], 0.0, False
            while True:
                bloc = micro.read(n)[0][:, 0].copy()
                vol = _rms(bloc)
                self.niveau = min(1.0, vol / (seuil * 4))
                if not self.actif:
                    phrase, silence, parle = [], 0.0, False
                    self.parle = False
                    continue
                if vol > seuil:
                    if not parle:
                        phrase, parle = list(avant), True
                    silence = 0.0
                    phrase.append(bloc)
                elif parle:
                    phrase.append(bloc)
                    silence += BLOC
                else:
                    avant.append(bloc)
                self.parle = parle

                duree = len(phrase) * BLOC
                if parle and (silence >= PAUSE or duree >= DUREE_MAX):
                    if duree - silence >= DUREE_MIN:
                        self.en_cours += 1
                        self._audio.put(np.concatenate(phrase))
                    phrase, silence, parle = [], 0.0, False
                    avant.clear()

    # ---------- Thread 2 : transcrit les morceaux d'audio ----------
    def _transcripteur(self):
        while True:
            audio = self._audio.get()
            try:
                mots = list(self.indices)
                indice = ("Mots : " + ", ".join(mots) + ".") if mots else None
                segs, _ = self.modele.transcribe(
                    audio, language=self.langue, beam_size=1, best_of=1, temperature=0.0,
                    condition_on_previous_text=False, without_timestamps=True,
                    initial_prompt=indice)
                txt = " ".join(s.text.strip() for s in segs if s.no_speech_prob < 0.7).strip()
                if txt:
                    self.textes.put(txt)
            except Exception as e:
                print("Erreur de transcription :", e)
            finally:
                self.en_cours = max(0, self.en_cours - 1)

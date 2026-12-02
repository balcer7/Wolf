import json, os, sqlite3, threading, webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

try:
    import keyring
except Exception:
    keyring = None
try:
    import requests
except Exception:
    requests = None

APP_NAME = "WILK v3.0"
BASE = Path(os.getenv("APPDATA", Path.home())) / "WILKv3"
BASE.mkdir(parents=True, exist_ok=True)
DB = BASE / "wilk.db"
SERVICE = "WILK-v3-OpenAI"
DEFAULT_MODEL = "gpt-4.1"

FIELDS = [
    ("location", "Miejscowość / lokalizacja", ""),
    ("location_precision", "Dokładność lokalizacji", "Przybliżona"),
    ("region", "Powiat / region / land", ""),
    ("country", "Państwo", "Polska"),
    ("routes", "Ważne drogi / autostrady / linie kolejowe", ""),
    ("household", "Liczba domowników", ""),
    ("pets", "Zwierzęta", ""),
    ("building", "Typ mieszkania / domu", ""),
    ("floor", "Piętro / charakterystyka budynku", ""),
    ("vehicle", "Samochód / transport", ""),
    ("equipment", "Wyposażenie awaryjne", ""),
    ("supplies", "Zapas wody i żywności", ""),
    ("backup_power", "Źródła zasilania awaryjnego", ""),
    ("communications", "Łączność i komunikacja", ""),
    ("autonomy", "Docelowy czas samowystarczalności", ""),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, risk TEXT, body TEXT NOT NULL);
"""

def db_conn():
    c = sqlite3.connect(DB)
    c.executescript(SCHEMA)
    return c

def load_profile():
    with db_conn() as c:
        return dict(c.execute("SELECT key,value FROM profile").fetchall())

def save_profile(data):
    with db_conn() as c:
        c.executemany("INSERT INTO profile(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", data.items())

def get_api_key():
    if keyring:
        try: return keyring.get_password(SERVICE, "api_key")
        except Exception: return None
    return os.environ.get("OPENAI_API_KEY")

def set_api_key(value):
    if keyring:
        keyring.set_password(SERVICE, "api_key", value)
    else:
        raise RuntimeError("Brak modułu keyring. Zainstaluj zależności ponownie; klucz nie został zapisany.")

def build_prompt(profile):
    profile_text = "\n".join(f"- {label}: {profile.get(key, '') or 'Nie podano'}" for key,label,_ in FIELDS)
    return f"""Jesteś WILK v3.0, analityczką bezpieczeństwa, sytuacji kryzysowych i przygotowania cywilnego (PREPPING). Pisz po polsku, spokojnie, rzeczowo i bez alarmizmu. Przygotuj aktualny raport dla poniższego profilu.

PROFIL UŻYTKOWNIKA:
{profile_text}

ZASADY:
- Użyj aktualnego wyszukiwania internetowego. Priorytet: instytucje państwowe, służby ratunkowe, meteorologia, władze lokalne, operatorzy infrastruktury i zarządcy transportu; media tylko uzupełniająco.
- Rozdziel informacje na lokalne, regionalne, krajowe i międzynarodowe. Międzynarodowe uwzględnij tylko z konkretnym mechanizmem wpływu na lokalizację.
- Dla zdarzeń podaj miejsce, czas zdarzenia i publikacji (jeśli dostępne), opis, źródło/link oraz status: POTWIERDZONE / WIARYGODNE, NIEPOTWIERDZONE / NIEPEWNE / ZDEMENTOWANE.
- Nie wymyślaj źródeł, zdarzeń, godzin ani danych. Brak publicznego komunikatu nie oznacza braku zagrożenia. Nie sugeruj dostępu do wewnętrznych systemów operatorów.
- Własna skala ryzyka: ZIELONY, ŻÓŁTY, POMARAŃCZOWY, CZERWONY. To ocena analityczna, nie oficjalny alarm.
- Nie twórz scenariuszy bez podstaw. Oddziel prawdopodobieństwo od konsekwencji. Oficjalne polecenia służb mają pierwszeństwo.
- Nie deklaruj monitoringu w tle ani ciągłego monitorowania.

STRUKTURA RAPORTU:
1. Data, godzina i strefa czasowa raportu.
2. Ocena ogólna i uzasadnienie.
3. Maksymalnie 5 najważniejszych informacji.
4. Pogoda i zagrożenia naturalne.
5. Bezpieczeństwo lokalne.
6. Energia i infrastruktura.
7. Telekomunikacja i ostrzeganie.
8. Transport, w tym wskazane trasy.
9. Zaopatrzenie i paliwa.
10. Sytuacja regionalna i krajowa.
11. Scenariusze na 24–72 godziny: najbardziej prawdopodobny, mniej prawdopodobny lecz istotny, poważny tylko jeśli są przesłanki.
12. Praktyczne zalecenia dopasowane do podanego wyposażenia i gospodarstwa.
13. Źródła oraz czas ostatniej weryfikacji.

Jeśli czegoś nie da się zweryfikować, napisz to wprost. Nie traktuj braku wyników wyszukiwania jako potwierdzenia bezpieczeństwa."""

class WilkApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1120x760")
        self.minsize(900, 650)
        self.configure(bg="#111827")
        self.profile_vars = {}
        self._style()
        self._build()
        self.load_form()
        self.refresh_history()

    def _style(self):
        s=ttk.Style(self); s.theme_use("clam")
        s.configure("TFrame", background="#111827")
        s.configure("TLabel", background="#111827", foreground="#e5e7eb", font=("Segoe UI",10))
        s.configure("Header.TLabel", font=("Segoe UI",20,"bold"), foreground="#f9fafb")
        s.configure("Sub.TLabel", foreground="#9ca3af")
        s.configure("TButton", padding=8, font=("Segoe UI",10))
        s.configure("Accent.TButton", background="#2563eb", foreground="white")
        s.map("Accent.TButton", background=[("active","#1d4ed8")])
        s.configure("TNotebook", background="#111827", borderwidth=0)
        s.configure("TNotebook.Tab", padding=(16,9), background="#1f2937", foreground="#e5e7eb")
        s.map("TNotebook.Tab", background=[("selected","#374151")])
        s.configure("Treeview", background="#1f2937", fieldbackground="#1f2937", foreground="#e5e7eb", rowheight=28)
        s.configure("Treeview.Heading", background="#374151", foreground="white")

    def _build(self):
        top=ttk.Frame(self, padding=(22,18)); top.pack(fill="x")
        ttk.Label(top,text="WILK v3.0",style="Header.TLabel").pack(anchor="w")
        ttk.Label(top,text="Osobisty monitoring bezpieczeństwa i przygotowania cywilnego",style="Sub.TLabel").pack(anchor="w",pady=(3,0))
        self.status=tk.StringVar(value="Gotowy. Raporty są generowane na żądanie.")
        ttk.Label(self,textvariable=self.status,style="Sub.TLabel").pack(fill="x",padx=24,pady=(0,8))
        nb=ttk.Notebook(self); nb.pack(fill="both",expand=True,padx=18,pady=(0,14))
        self.dashboard=ttk.Frame(nb,padding=18); self.profile=ttk.Frame(nb,padding=18); self.report=ttk.Frame(nb,padding=14); self.history=ttk.Frame(nb,padding=18); self.settings=ttk.Frame(nb,padding=18)
        nb.add(self.dashboard,text="Panel główny"); nb.add(self.profile,text="Profil użytkownika"); nb.add(self.report,text="Raport"); nb.add(self.history,text="Historia"); nb.add(self.settings,text="Ustawienia AI")
        self._dashboard_ui(); self._profile_ui(); self._report_ui(); self._history_ui(); self._settings_ui()

    def _dashboard_ui(self):
        ttk.Label(self.dashboard,text="Centrum operacyjne",style="Header.TLabel").pack(anchor="w")
        ttk.Label(self.dashboard,text="Wybierz lokalizację i uzupełnij profil, aby raport był dopasowany do Twojego gospodarstwa.",style="Sub.TLabel",wraplength=850).pack(anchor="w",pady=(8,20))
        cards=ttk.Frame(self.dashboard); cards.pack(fill="x")
        for title,desc in [("LOKALIZACJA","Własna, przybliżona lub dokładna"),("OCENA RYZYKA","Generowana na podstawie zweryfikowanych informacji"),("RAPORTY","Historia lokalna i eksport do pliku")]:
            f=ttk.Frame(cards,padding=16); f.pack(side="left",fill="both",expand=True,padx=(0,10)); f.configure(style="TFrame")
            ttk.Label(f,text=title,font=("Segoe UI",10,"bold")).pack(anchor="w")
            ttk.Label(f,text=desc,style="Sub.TLabel",wraplength=220).pack(anchor="w",pady=(8,0))
        ttk.Button(self.dashboard,text="Generuj aktualny raport",style="Accent.TButton",command=self.generate_report).pack(anchor="w",pady=26)
        ttk.Label(self.dashboard,text="Uwaga: aplikacja nie monitoruje sytuacji w tle. Aktualny przegląd jest wykonywany po uruchomieniu raportu.",style="Sub.TLabel",wraplength=850).pack(anchor="w")

    def _profile_ui(self):
        ttk.Label(self.profile,text="Profil gospodarstwa",style="Header.TLabel").grid(row=0,column=0,columnspan=2,sticky="w",pady=(0,14))
        for i,(key,label,default) in enumerate(FIELDS,1):
            ttk.Label(self.profile,text=label).grid(row=i,column=0,sticky="w",padx=(0,14),pady=5)
            if key=="location_precision":
                v=tk.StringVar(value=default); w=ttk.Combobox(self.profile,textvariable=v,values=["Przybliżona","Dokładna"],state="readonly",width=48)
            else:
                v=tk.StringVar(value=default); w=ttk.Entry(self.profile,textvariable=v,width=52)
            w.grid(row=i,column=1,sticky="ew",pady=5); self.profile_vars[key]=v
        self.profile.columnconfigure(1,weight=1)
        ttk.Button(self.profile,text="Zapisz profil",style="Accent.TButton",command=self.save_form).grid(row=len(FIELDS)+1,column=1,sticky="e",pady=18)
        ttk.Label(self.profile,text="Dane profilu są przechowywane lokalnie na tym komputerze. Dokładna lokalizacja jest opcjonalna.",style="Sub.TLabel",wraplength=800).grid(row=len(FIELDS)+2,column=0,columnspan=2,sticky="w")

    def _report_ui(self):
        bar=ttk.Frame(self.report); bar.pack(fill="x")
        ttk.Label(bar,text="Raport operacyjny",style="Header.TLabel").pack(side="left")
        ttk.Button(bar,text="Eksportuj .txt",command=self.export_report).pack(side="right")
        self.report_text=tk.Text(self.report,wrap="word",bg="#0b1220",fg="#e5e7eb",insertbackground="white",font=("Segoe UI",10),relief="flat",padx=14,pady=12)
        self.report_text.pack(fill="both",expand=True,pady=(12,0)); self.report_text.insert("1.0","Nie wygenerowano jeszcze raportu.\n\nUzupełnij profil, skonfiguruj dostęp AI i wybierz „Generuj aktualny raport”.")

    def _history_ui(self):
        ttk.Label(self.history,text="Zapisane raporty",style="Header.TLabel").pack(anchor="w",pady=(0,12))
        self.tree=ttk.Treeview(self.history,columns=("date","risk"),show="headings")
        self.tree.heading("date",text="Data i godzina"); self.tree.heading("risk",text="Ocena ryzyka")
        self.tree.column("date",width=240); self.tree.column("risk",width=180)
        self.tree.pack(fill="both",expand=True)
        self.tree.bind("<<TreeviewSelect>>",self.open_history_item)
        ttk.Button(self.history,text="Odśwież historię",command=self.refresh_history).pack(anchor="e",pady=10)

    def _settings_ui(self):
        ttk.Label(self.settings,text="Połączenie z OpenAI",style="Header.TLabel").pack(anchor="w",pady=(0,12))
        ttk.Label(self.settings,text="Klucz API OpenAI (nie jest to hasło do ChatGPT):").pack(anchor="w")
        self.key_var=tk.StringVar(value="")
        row=ttk.Frame(self.settings); row.pack(fill="x",pady=8)
        self.key_entry=ttk.Entry(row,textvariable=self.key_var,show="•",width=70); self.key_entry.pack(side="left",fill="x",expand=True)
        ttk.Button(row,text="Zapisz klucz",command=self.save_key).pack(side="left",padx=8)
        ttk.Label(self.settings,text="Model API:").pack(anchor="w",pady=(16,4))
        self.model_var=tk.StringVar(value=DEFAULT_MODEL)
        ttk.Entry(self.settings,textvariable=self.model_var,width=35).pack(anchor="w")
        ttk.Button(self.settings,text="Sprawdź połączenie",command=self.test_connection).pack(anchor="w",pady=14)
        ttk.Label(self.settings,text="Klucz jest przechowywany w magazynie poświadczeń systemu Windows (jeśli dostępny moduł keyring). Nie umieszczaj klucza w udostępnianych plikach.",style="Sub.TLabel",wraplength=820).pack(anchor="w",pady=(12,0))
        ttk.Label(self.settings,text="Dokumentacja: https://platform.openai.com/api-keys",style="Sub.TLabel").pack(anchor="w",pady=8)

    def load_form(self):
        p=load_profile()
        for k,v in self.profile_vars.items(): v.set(p.get(k, v.get()))

    def save_form(self):
        save_profile({k:v.get().strip() for k,v in self.profile_vars.items()})
        self.status.set("Profil zapisany lokalnie.")
        messagebox.showinfo(APP_NAME,"Profil został zapisany.")

    def save_key(self):
        value=self.key_var.get().strip()
        if not value: messagebox.showwarning(APP_NAME,"Wprowadź klucz API."); return
        try: set_api_key(value)
        except Exception as e: messagebox.showerror(APP_NAME,str(e)); return
        self.key_var.set(""); self.status.set("Klucz API zapisany w magazynie poświadczeń Windows.")
        messagebox.showinfo(APP_NAME,"Klucz zapisany.")

    def test_connection(self):
        if not requests: messagebox.showerror(APP_NAME,"Brak biblioteki requests."); return
        key=get_api_key()
        if not key: messagebox.showwarning(APP_NAME,"Najpierw zapisz klucz API."); return
        self.status.set("Sprawdzanie połączenia…")
        def work():
            try:
                r=requests.post("https://api.openai.com/v1/responses",headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json={"model":self.model_var.get().strip() or DEFAULT_MODEL,"input":"Odpowiedz jednym słowem: OK."},timeout=45)
                r.raise_for_status(); result="Połączenie z OpenAI działa."
            except Exception as e: result=f"Nie udało się połączyć: {e}"
            self.after(0,lambda:(self.status.set(result),messagebox.showinfo(APP_NAME,result)))
        threading.Thread(target=work,daemon=True).start()

    def generate_report(self):
        self.save_profile_silent()
        if not requests: messagebox.showerror(APP_NAME,"Brak biblioteki requests."); return
        key=get_api_key()
        if not key: messagebox.showwarning(APP_NAME,"Skonfiguruj klucz API w zakładce Ustawienia AI."); return
        profile=load_profile()
        if not profile.get("location"):
            messagebox.showwarning(APP_NAME,"Podaj przynajmniej miejscowość lub przybliżony obszar."); return
        consent = messagebox.askyesno(APP_NAME, "Aby wygenerować raport, WILK wyśle do OpenAI wpisaną lokalizację oraz dane profilu gospodarstwa, aby dopasować analizę i zalecenia. Dane lokalne pozostają na tym komputerze, ale treść zapytania jest przekazywana do usługi OpenAI. Czy kontynuować?")
        if not consent: return
        self.status.set("Trwa wyszukiwanie i przygotowywanie raportu. To może potrwać…")
        self.report_text.delete("1.0","end"); self.report_text.insert("1.0","WILK analizuje aktualne źródła…")
        def work():
            try:
                payload={"model":self.model_var.get().strip() or DEFAULT_MODEL,"tools":[{"type":"web_search"}],"input":build_prompt(profile)}
                r=requests.post("https://api.openai.com/v1/responses",headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json=payload,timeout=180)
                r.raise_for_status(); data=r.json()
                body=data.get("output_text","")
                if not body:
                    parts=[]
                    for item in data.get("output",[]):
                        for c in item.get("content",[]):
                            if c.get("type")=="output_text": parts.append(c.get("text",""))
                    body="\n".join(parts)
                if not body: body="Nie otrzymano tekstu raportu. Sprawdź odpowiedź API."
                created=datetime.now().astimezone().isoformat(timespec="seconds")
                risk="Nieustalono"
                for candidate in ["ZIELONY","ŻÓŁTY","POMARAŃCZOWY","CZERWONY"]:
                    if candidate in body.upper(): risk=candidate; break
                with db_conn() as c: c.execute("INSERT INTO reports(created_at,risk,body) VALUES(?,?,?)",(created,risk,body))
                self.after(0,lambda:self.show_report(body,created,risk))
            except Exception as e:
                msg=f"Błąd generowania raportu: {e}\n\nSprawdź połączenie internetowe, klucz API, dostępność modelu i limit API."
                self.after(0,lambda:(self.report_text.delete("1.0","end"),self.report_text.insert("1.0",msg),self.status.set("Generowanie raportu nie powiodło się.")))
        threading.Thread(target=work,daemon=True).start()

    def save_profile_silent(self):
        save_profile({k:v.get().strip() for k,v in self.profile_vars.items()})

    def show_report(self,body,created,risk):
        self.report_text.delete("1.0","end"); self.report_text.insert("1.0",body)
        self.status.set(f"Raport zapisany: {created} | Ocena: {risk}")
        self.refresh_history()

    def refresh_history(self):
        if not hasattr(self,"tree"): return
        for x in self.tree.get_children(): self.tree.delete(x)
        with db_conn() as c: rows=c.execute("SELECT id,created_at,risk FROM reports ORDER BY id DESC").fetchall()
        for row in rows: self.tree.insert("","end",iid=str(row[0]),values=(row[1],row[2]))

    def open_history_item(self,_=None):
        sel=self.tree.selection()
        if not sel: return
        with db_conn() as c: row=c.execute("SELECT body FROM reports WHERE id=?",(int(sel[0]),)).fetchone()
        if row:
            self.report_text.delete("1.0","end"); self.report_text.insert("1.0",row[0])

    def export_report(self):
        body=self.report_text.get("1.0","end").strip()
        if not body: return
        path=filedialog.asksaveasfilename(defaultextension=".txt",filetypes=[("Plik tekstowy","*.txt"),("Markdown","*.md")],initialfile="WILK_raport.txt")
        if path:
            Path(path).write_text(body,encoding="utf-8"); self.status.set(f"Raport wyeksportowany: {path}")

if __name__=="__main__":
    WilkApp().mainloop()

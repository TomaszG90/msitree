import sqlite3
from tkinter import *
from tkinter import messagebox, Toplevel, IntVar, simpledialog

# --- KONFIGURACJA WIZUALNA ---
THEME_COLOR = "#375362"
DB_NAME = "gry.db"


# --------- INICJALIZACJA BAZY DANYCH ---------

def initialize_database():
    """Inicjalizuje bazę danych z przykładowymi grami"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute('''
                   CREATE TABLE IF NOT EXISTS gry
                   (
                       id                          INTEGER PRIMARY KEY AUTOINCREMENT,
                       nazwa                       TEXT    NOT NULL,
                       ilosc_osob_min              INTEGER NOT NULL,
                       ilosc_osob_max              INTEGER NOT NULL,
                       gra_wideo                   BOOLEAN NOT NULL,
                       krotka_sesja                BOOLEAN NOT NULL,
                       wystarczy_kartka_dlugasopis BOOLEAN NOT NULL,
                       dla_dzieci                  BOOLEAN NOT NULL,
                       doswiadczenie_wymagane      BOOLEAN NOT NULL
                   )
                   ''')

    # Sprawdzenie, czy tabela jest pusta
    cursor.execute("SELECT COUNT(*) FROM gry")
    if cursor.fetchone()[0] == 0:
        # Przykładowe dane gier
        gry_przyklady = [
            ("Monopoly", 2, 8, False, False, False, True, False),
            ("Kółko i krzyżyk", 2, 2, False, True, True, True, False),
            ("Fortnite", 1, 100, True, False, False, False, True),
            ("Uno", 2, 10, False, True, False, True, False),
            ("Chess (Szachy)", 2, 2, False, False, False, True, True),
            ("Among Us", 4, 10, True, True, False, True, False),
            ("Kalaha (Mancala)", 2, 2, False, True, False, True, False),
            ("The Legend of Zelda: Breath of the Wild", 1, 1, True, False, False, False, True),
            ("Statki (Battleship)", 2, 2, False, True, True, True, False),
            ("Minecraft", 1, 100, True, False, False, True, True)
        ]

        cursor.executemany('''
                           INSERT INTO gry (nazwa, ilosc_osob_min, ilosc_osob_max, gra_wideo, krotka_sesja,
                                            wystarczy_kartka_dlugasopis, dla_dzieci, doswiadczenie_wymagane)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                           ''', gry_przyklady)

    # Zatwierdzenie zmian i zamknięcie połączenia
    conn.commit()
    conn.close()


# -------------------------- KLASA ZARZĄDZAJĄCA BAZĄ DANYCH (FILTRACJA I ZAPIS) --------------------------

class GameFilter:
    def __init__(self, db_name=DB_NAME):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.current_query = "SELECT nazwa FROM gry WHERE 1=1"
        self.current_params = []
        self.gry_do_polecenia = self.get_games()
        self.pytania_zadane = 0

    def close(self):
        """Bezpiecznie zamyka połączenie z bazą danych"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def get_games(self):
        """Pobiera listę gier na podstawie aktualnych filtrów"""
        self.cursor.execute(self.current_query, self.current_params)
        return [row[0] for row in self.cursor.fetchall()]

    def get_count(self):
        """Zwraca liczbę dopasowanych gier"""
        query_count = self.current_query.replace("nazwa", "COUNT(*)", 1)
        self.cursor.execute(query_count, self.current_params)
        return self.cursor.fetchone()[0]

    def get_next_question_info(self):
        """Zwraca informacje o następnym pytaniu do zadania"""
        pytania = [
            ("Ile osób będzie grać?", "ilosc_osob_min"),
            ("Czy szukasz gry, która wymaga komputera lub konsoli (gra wideo)?", "gra_wideo"),
            ("Czy wolisz grę, która jest przeznaczona na krótką sesję (np. do 30 minut)?", "krotka_sesja"),
            ("Czy potrzebujesz gry, w której wystarczy kartka i długopis?", "wystarczy_kartka_dlugasopis"),
            ("Czy ta gra powinna być odpowiednia dla dzieci?", "dla_dzieci"),
            ("Czy gra wymaga już pewnego doświadczenia, czy jest dla każdego?", "doswiadczenie_wymagane"),
        ]
        if self.pytania_zadane < len(pytania):
            return pytania[self.pytania_zadane]
        return None, None

    def apply_filter(self, column, value):
        """Stosuje filtr i aktualizuje listę gier"""
        if column == "ilosc_osob_min":
            try:
                num_people = int(value) if isinstance(value, str) else value
                self.current_query += " AND ilosc_osob_min <= ? AND ilosc_osob_max >= ?"
                self.current_params.extend([num_people, num_people])
            except ValueError:
                return self.get_count()
        else:
            self.current_query += f" AND {column} = ?"
            self.current_params.append(1 if value else 0)

        self.pytania_zadane += 1
        self.gry_do_polecenia = self.get_games()
        return self.get_count()

    def insert_game(self, game_data):
        """Dodaje nową grę do bazy danych"""
        columns = [
            "nazwa", "ilosc_osob_min", "ilosc_osob_max", "gra_wideo",
            "krotka_sesja", "wystarczy_kartka_dlugasopis", "dla_dzieci",
            "doswiadczenie_wymagane"
        ]
        cols = ", ".join(columns)
        placeholders = ", ".join(["?" for _ in columns])
        insert_query = f"INSERT INTO gry ({cols}) VALUES ({placeholders})"

        values = [game_data.get(col, 0) for col in columns]

        try:
            self.cursor.execute(insert_query, values)
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Błąd podczas dodawania gry: {e}")
            return False

    def reset_filters(self):
        """Resetuje wszystkie filtry do stanu początkowego"""
        self.current_query = "SELECT nazwa FROM gry WHERE 1=1"
        self.current_params = []
        self.pytania_zadane = 0
        self.gry_do_polecenia = self.get_games()


# -------------------------- KLASA OKNA DODAWANIA GRY --------------------------

class AddGameWindow(Toplevel):
    def __init__(self, master, game_filter):
        super().__init__(master)
        self.game_filter = game_filter
        self.title("Dodaj nową grę do bazy")
        self.config(padx=10, pady=10, bg=THEME_COLOR)

        # Ustawienie okna jako modalnego
        self.transient(master)
        self.grab_set()

        # Ustawienie pozycji względem okna głównego
        self.geometry(f"+{master.winfo_x() + 50}+{master.winfo_y() + 50}")

        self.fields = [
            ("Nazwa gry (TEXT):", "nazwa", "entry"),
            ("Min. os. (INT):", "ilosc_osob_min", "entry"),
            ("Max. os. (INT):", "ilosc_osob_max", "entry"),
            ("Wymaga komputera?", "gra_wideo", "bool"),
            ("Czas gry krótki (<30 min)?", "krotka_sesja", "bool"),
            ("Wystarczy kartka/długopis?", "wystarczy_kartka_dlugasopis", "bool"),
            ("Dla dzieci?", "dla_dzieci", "bool"),
            ("Wymaga doświadczenia?", "doswiadczenie_wymagane", "bool"),
        ]

        self.variables = {}

        # Tworzenie formularza
        for i, (label_text, col_name, col_type) in enumerate(self.fields):
            r = i // 2
            c = (i % 2) * 2
            Label(self, text=label_text, bg=THEME_COLOR, fg="white").grid(
                row=r, column=c, sticky=W, padx=5, pady=2
            )
            if col_type == "bool":
                var = IntVar(value=0)
                Checkbutton(self, variable=var, bg=THEME_COLOR).grid(
                    row=r, column=c + 1, sticky=W, padx=5, pady=2
                )
                self.variables[col_name] = var
            else:
                var = Entry(self, width=20)
                var.grid(row=r, column=c + 1, sticky=W, padx=5, pady=2)
                self.variables[col_name] = var

        # Przycisk zapisu
        Button(self, text="Zapisz grę w bazie", command=self.save_game,
               bg="lightgreen", font=("Arial", 10, "bold")).grid(
            row=len(self.fields) // 2 + 1, column=0, columnspan=4, pady=15
        )

    def save_game(self):
        """Zapisuje nową grę do bazy danych"""
        data = {}
        try:
            # Walidacja i zbieranie danych
            for col_name, var in self.variables.items():
                if isinstance(var, IntVar):
                    data[col_name] = var.get()
                else:
                    value = var.get().strip()
                    if col_name in ["ilosc_osob_min", "ilosc_osob_max"]:
                        if not value:
                            messagebox.showerror("Błąd", f"Pole '{col_name}' nie może być puste!")
                            return
                        data[col_name] = int(value)
                    else:
                        data[col_name] = value

            # Dodatkowa walidacja
            if not data['nazwa']:
                messagebox.showerror("Błąd", "Pole 'Nazwa gry' nie może być puste!")
                return

            if data['ilosc_osob_min'] > data['ilosc_osob_max']:
                messagebox.showerror("Błąd", "Minimalna liczba osób nie może być większa niż maksymalna!")
                return

            if data['ilosc_osob_min'] < 1:
                messagebox.showerror("Błąd", "Minimalna liczba osób musi być co najmniej 1!")
                return

            # Zapis do bazy
            if self.game_filter.insert_game(data):
                messagebox.showinfo("Sukces", f"Gra '{data['nazwa']}' została dodana do bazy!")
                if hasattr(self.master, 'refresh_after_add'):
                    self.master.refresh_after_add()
                self.destroy()
            else:
                messagebox.showerror("Błąd", "Nie udało się dodać gry. Sprawdź konsolę pod kątem błędów.")

        except ValueError as e:
            messagebox.showerror("Błąd", "Pola 'Min. os.' i 'Max. os.' muszą być liczbami całkowitymi!")
        except Exception as e:
            messagebox.showerror("Błąd", f"Wystąpił nieoczekiwany błąd: {e}")


# -------------------------- KLASA GŁÓWNEGO INTERFEJSU (REKOMENDACJE) --------------------------

class GameRecommenderInterface:
    def __init__(self, game_filter: GameFilter):
        self.filter = game_filter
        self.window = Tk()
        self.window.title("Polecajnik Gier")
        self.window.config(padx=20, pady=20, bg=THEME_COLOR)
        self.window.minsize(540, 450)

        # Zmienne dla śledzenia propozycji gier
        self.current_proposed_game = None
        self.current_proposal_index = 0
        self.final_games_list = []

        # Obsługa zamknięcia okna
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Etykieta informacyjna
        self.info_label = Label(
            text=f"Dopasowanych gier: {self.filter.get_count()}",
            fg="white", bg=THEME_COLOR, font=("Arial", 12, "bold")
        )
        self.info_label.grid(row=0, column=0, columnspan=2, pady=(0, 10))

        # Główny canvas z pytaniami
        self.canvas = Canvas(width=500, height=250, bg="white", highlightthickness=2)
        self.question_text = self.canvas.create_text(
            250, 125, width=480, text="", fill=THEME_COLOR, font=("Arial", 16, "italic")
        )
        self.canvas.grid(row=1, column=0, columnspan=2, pady=20)

        # Przyciski odpowiedzi
        try:
            self.true_image = PhotoImage(file="images/true.png")
            self.false_image = PhotoImage(file="images/false.png")
            self.true_button = Button(
                image=self.true_image, highlightthickness=0,
                command=lambda: self.button_pressed(True)
            )
            self.false_button = Button(
                image=self.false_image, highlightthickness=0,
                command=lambda: self.button_pressed(False)
            )
        except TclError:
            print("Brak obrazków. Używam przycisków tekstowych.")
            self.true_button = Button(
                text="TAK", highlightthickness=0,
                command=lambda: self.button_pressed(True),
                font=("Arial", 16, "bold"), bg="lightgreen", width=8, height=2
            )
            self.false_button = Button(
                text="NIE", highlightthickness=0,
                command=lambda: self.button_pressed(False),
                font=("Arial", 16, "bold"), bg="salmon", width=8, height=2
            )

        self.true_button.grid(row=2, column=0, padx=20, pady=10)
        self.false_button.grid(row=2, column=1, padx=20, pady=10)

        # Przycisk dodawania gry
        self.add_button = Button(
            self.window, text="➕ Dodaj nową grę do bazy",
            command=self.open_add_game_window, bg="lightblue",
            font=("Arial", 10, "bold")
        )
        self.add_button.grid(row=3, column=0, columnspan=2, pady=10)

        # Przycisk resetu
        self.reset_button = Button(
            self.window, text="🔄 Zacznij od nowa",
            command=self.reset_quiz, bg="yellow", state=DISABLED,
            font=("Arial", 10, "bold")
        )
        self.reset_button.grid(row=4, column=0, columnspan=2, pady=(0, 10))

        # Inicjalizacja pierwszego pytania
        self.next_question, self.column_to_filter = self.filter.get_next_question_info()
        self.update_question()

        self.window.mainloop()

    def open_add_game_window(self):
        """Otwiera okno dodawania nowej gry"""
        AddGameWindow(self.window, self.filter)

    def refresh_after_add(self):
        """Odświeża interfejs po dodaniu nowej gry"""
        self.filter.reset_filters()
        self.info_label.config(text=f"Dopasowanych gier: {self.filter.get_count()}")
        self.window.lift()

    def reset_quiz(self):
        """Resetuje quiz do stanu początkowego"""
        self.filter.reset_filters()
        self.true_button.config(state=NORMAL)
        self.false_button.config(state=NORMAL)
        self.reset_button.config(state=DISABLED)
        self.next_question, self.column_to_filter = self.filter.get_next_question_info()
        self.info_label.config(text=f"Dopasowanych gier: {self.filter.get_count()}")
        self.canvas.config(bg="white")

        # Resetujemy stan propozycji
        self.current_proposed_game = None
        self.current_proposal_index = 0
        self.final_games_list = []

        # Przywracamy oryginalne funkcje przycisków
        self.true_button.config(command=lambda: self.button_pressed(True))
        self.false_button.config(command=lambda: self.button_pressed(False))

        self.update_question()

    def on_closing(self):
        """Bezpiecznie zamyka aplikację"""
        self.filter.close()
        self.window.destroy()

    def update_question(self):
        """Aktualizuje wyświetlane pytanie lub pokazuje wynik"""
        if self.filter.get_count() <= 1 or self.next_question is None:
            self.display_result()
            return
        self.canvas.config(bg="white")
        self.canvas.itemconfig(self.question_text, text=self.next_question)

    def button_pressed(self, is_true_response):
        """Obsługuje naciśnięcie przycisku odpowiedzi"""
        if self.column_to_filter is None and self.next_question is None:
            return

        if self.filter.pytania_zadane == 0:  # Pytanie o liczbę osób
            num_people = simpledialog.askinteger(
                "Liczba osób", self.next_question,
                parent=self.window, minvalue=1
            )
            if num_people is None:
                return
            new_count = self.filter.apply_filter("ilosc_osob_min", num_people)
        else:
            new_count = self.filter.apply_filter(self.column_to_filter, is_true_response)

        self.info_label.config(text=f"Dopasowanych gier: {new_count}")
        self.next_question, self.column_to_filter = self.filter.get_next_question_info()

        # Wizualna odpowiedź na kliknięcie
        self.canvas.config(bg="light green" if is_true_response else "salmon")
        self.window.after(500, self.update_question)

    def display_result(self):
        """Wyświetla końcowy wynik quizu i umożliwia potwierdzenie wyboru"""
        self.true_button.config(state="disabled")
        self.false_button.config(state="disabled")
        self.reset_button.config(state=NORMAL)

        final_list = self.filter.gry_do_polecenia

        if len(final_list) == 1:
            # Jeśli tylko jedna gra - od razu proponujemy
            self.current_proposal_index = 0
            self.show_game_proposal(final_list[0])
        elif len(final_list) > 1:
            # Jeśli kilka gier - zaczynamy od pierwszej propozycji
            self.current_proposal_index = 0
            self.final_games_list = final_list
            self.show_game_proposal(final_list[0])
        else:
            result_text = "❌ Brak gier pasujących do wszystkich kryteriów.\n\nSpróbuj zmienić filtry lub dodaj nową grę do bazy!"
            self.canvas.config(bg="#ffaaaa")
            self.canvas.itemconfig(self.question_text, text=result_text)

    def show_game_proposal(self, game_name):
        """Pokazuje propozycję gry i pyta czy użytkownik ją akceptuje"""
        self.current_proposed_game = game_name
        result_text = f"🎯 Czy chcesz zagrać w:\n\n**{game_name}**?\n\n"

        if hasattr(self, 'final_games_list') and len(self.final_games_list) > 1:
            result_text += f"({self.current_proposal_index + 1}/{len(self.final_games_list)} propozycji)"

        self.canvas.config(bg="#ffffaa")
        self.canvas.itemconfig(self.question_text, text=result_text)

        # Aktywujemy przyciski TAK/NIE dla potwierdzenia
        self.true_button.config(state=NORMAL, command=self.accept_game_proposal)
        self.false_button.config(state=NORMAL, command=self.reject_game_proposal)

    def accept_game_proposal(self):
        """Użytkownik akceptuje proponowaną grę"""
        game_name = self.current_proposed_game
        result_text = f"🎉 Świetny wybór!\n\n**{game_name}**\n\nŻyczę udanej zabawy! 🎮"
        self.canvas.config(bg="#aaffaa")
        self.canvas.itemconfig(self.question_text, text=result_text)

        # Deaktywujemy przyciski po akceptacji
        self.true_button.config(state="disabled")
        self.false_button.config(state="disabled")

    def reject_game_proposal(self):
        """Użytkownik odrzuca proponowaną grę - pokazujemy następną"""
        if hasattr(self, 'final_games_list'):
            self.current_proposal_index += 1

            # Sprawdzamy czy są jeszcze gry do zaproponowania
            if self.current_proposal_index < len(self.final_games_list):
                next_game = self.final_games_list[self.current_proposal_index]
                self.show_game_proposal(next_game)
            else:
                # Nie ma więcej gier do zaproponowania
                result_text = "❌ Wyczerpały się wszystkie propozycje.\n\nSpróbuj zmienić filtry lub dodaj nową grę do bazy!"
                self.canvas.config(bg="#ffaaaa")
                self.canvas.itemconfig(self.question_text, text=result_text)
                self.true_button.config(state="disabled")
                self.false_button.config(state="disabled")
        else:
            # Tylko jedna gra była dostępna i została odrzucona
            result_text = "❌ Nie znaleziono innych gier pasujących do kryteriów.\n\nSpróbuj zmienić filtry!"
            self.canvas.config(bg="#ffaaaa")
            self.canvas.itemconfig(self.question_text, text=result_text)
            self.true_button.config(state="disabled")
            self.false_button.config(state="disabled")


# -------------------------- URUCHOMIENIE PROGRAMU --------------------------

if __name__ == "__main__":
    # Inicjalizacja bazy danych
    initialize_database()

    # Uruchomienie aplikacji
    game_filter = GameFilter()
    app = GameRecommenderInterface(game_filter)

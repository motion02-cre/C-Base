# === C-Learning コードver.2.2 (表示時間調整版 - 完全版) ===
import tkinter as tk
from tkinter import ttk, messagebox
import csv
import json
import os
import random
from itertools import chain

# ===== ファイルパス設定 =====
CSV_FILES = {"section1": "section1.csv", "section2": "section2.csv"}
LEARNED_FILE = "learned.json"
MISTAKE_FILE = "mistake.json" 

# ===== JSON読み書きユーティリティ =====
def load_json(file_path):
    if not os.path.exists(file_path): return []
    with open(file_path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ===== 全単語データ読み込み =====
ALL_WORDS_FROM_CSV = {}
for section, file_path in CSV_FILES.items():
    if not os.path.exists(file_path):
        ALL_WORDS_FROM_CSV[section] = []
        continue
    with open(file_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        ALL_WORDS_FROM_CSV[section] = [{"word": row["word"], "meaning": row["meaning"], "section": section} for row in reader]

# ===== メインアプリケーションクラス =====
class FlashcardApp(tk.Tk):
    MODE_DIGEST = "section_digest"
    MODE_RANDOM = "random_quiz"
    MODE_LEARNED = "learned_review"
    MODE_MISTAKE = "mistake_review"
    
    def __init__(self):
        super().__init__()
        self.title("C-Learning")
        self.geometry("320x500")
        self.resizable(False, False)
        self.configure(bg="#FAFAFA")
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.setup_styles()

        self.learned_words = load_json(LEARNED_FILE)
        self.mistake_words = load_json(MISTAKE_FILE)
        
        self.main_menu_section = tk.StringVar(value="すべて")
        self.main_menu_count = tk.IntVar(value=10)
        self.edit_mode_section = tk.StringVar(value="すべて")
        
        self.current_quiz_words = []
        self.session_mistakes = []

        self.container = ttk.Frame(self)
        self.container.grid(row=0, column=0, sticky="nsew")
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (MainMenu, QuizFrame, ResultConfirmationFrame, EditModeFrame):
            frame = F(self.container, self)
            self.frames[F] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame(MainMenu)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#FAFAFA")
        style.configure("TLabel", background="#FAFAFA", font=("Meiryo", 11))
        style.configure("TButton", font=("Meiryo", 11), padding=7)
        style.configure("TMenubutton", font=("Meiryo", 10), width=8)
        style.configure("Header.TLabel", font=("Meiryo", 19, "bold"))
        style.configure("QuizWord.TLabel", font=("Meiryo", 22, "bold"))
        style.configure("Result.TCheckbutton", font=("Meiryo", 9), background="#FAFAFA")

        font_setting = ("Meiryo", 10, "bold")
        
        style.configure("Correct.TButton", font=font_setting)
        style.map("Correct.TButton", foreground=[('!disabled', 'white')], background=[('!disabled', '#A2ECA5'), ('disabled', '#A2ECA5')])
        
        style.configure("Incorrect.TButton", font=font_setting)
        style.map("Incorrect.TButton", foreground=[('!disabled', 'white')], background=[('!disabled', "#F47269"), ('disabled', '#F47269')])

    def show_frame(self, frame_class, **kwargs):
        frame = self.frames[frame_class]
        if hasattr(frame, "prepare_frame"):
            frame.prepare_frame(**kwargs)
        frame.tkraise()

    def start_quiz(self, mode, section, count):
        quiz_pool = []
        
        if mode == self.MODE_DIGEST and section == "すべて":
            messagebox.showinfo("情報", "「セクション消化」モードは、\n個別のセクションを選択してください。")
            return

        if section == "すべて":
            if mode == self.MODE_RANDOM:
                quiz_pool = list(chain.from_iterable(ALL_WORDS_FROM_CSV.values()))
            elif mode == self.MODE_LEARNED:
                quiz_pool = self.learned_words
            elif mode == self.MODE_MISTAKE:
                quiz_pool = self.mistake_words
        else:
            if mode == self.MODE_DIGEST:
                learned_set = {f"{w['section']}-{w['word']}" for w in self.learned_words}
                mistake_set = {f"{w['section']}-{w['word']}" for w in self.mistake_words}
                all_csv_words = ALL_WORDS_FROM_CSV.get(section, [])
                quiz_pool = [w for w in all_csv_words if f"{w['section']}-{w['word']}" not in learned_set and f"{w['section']}-{w['word']}" not in mistake_set]
            elif mode == self.MODE_RANDOM:
                quiz_pool = ALL_WORDS_FROM_CSV.get(section, [])
            elif mode == self.MODE_LEARNED:
                quiz_pool = [w for w in self.learned_words if w['section'] == section]
            elif mode == self.MODE_MISTAKE:
                quiz_pool = [w for w in self.mistake_words if w['section'] == section]

        if not quiz_pool:
            messagebox.showinfo("情報", f"対象の単語が見つかりませんでした。")
            return

        self.current_quiz_words = random.sample(quiz_pool, min(count, len(quiz_pool)))
        self.session_mistakes = []
        self.show_frame(QuizFrame, words=self.current_quiz_words, selected_section=section)
    
    def finalize_quiz(self, checked_words, unchecked_words):
        self.move_words_to_dest(checked_words, self.learned_words, self.mistake_words)
        self.move_words_to_dest(unchecked_words, self.mistake_words, self.learned_words)
        save_json(LEARNED_FILE, self.learned_words)
        save_json(MISTAKE_FILE, self.mistake_words)
        self.show_frame(MainMenu)

    def move_words_to_dest(self, words_to_move, source_list, dest_list):
        for word in words_to_move:
            source_list[:] = [w for w in source_list if not (w['word'] == word['word'] and w['section'] == word['section'])]
            if not any(d['word'] == word['word'] and d['section'] == word['section'] for d in dest_list):
                dest_list.append(word)

# ===== メインメニュー画面 =====
class MainMenu(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
    def prepare_frame(self):
        for widget in self.winfo_children(): widget.destroy()
        self.columnconfigure((0, 2), weight=1)
        self.columnconfigure(1, weight=3)
        inner_frame = ttk.Frame(self)
        inner_frame.grid(row=0, column=1, sticky="nsew", pady=15)
        ttk.Label(inner_frame, text="C-Learning", style="Header.TLabel").pack(pady=(10, 10))
        settings_frame = ttk.Frame(inner_frame)
        settings_frame.pack(pady=5)
        ttk.Label(settings_frame, text="セクション:").grid(row=0, column=0, sticky="e", padx=4)
        
        all_sections = ["すべて"] + list(CSV_FILES.keys())
        section_menu = ttk.OptionMenu(
            settings_frame, 
            self.controller.main_menu_section, 
            self.controller.main_menu_section.get(), 
            *all_sections, 
            style="TMenubutton"
        )
        section_menu.grid(row=0, column=1, sticky="w")
        
        ttk.Label(settings_frame, text="出題数:").grid(row=1, column=0, sticky="e", padx=4, pady=(5,0))
        
        count_options = [5, 10, 15, 20, 25, 30]
        count_menu = ttk.OptionMenu(
            settings_frame, 
            self.controller.main_menu_count, 
            self.controller.main_menu_count.get(), 
            *count_options,
            style="TMenubutton"
        )
        count_menu.grid(row=1, column=1, sticky="w", pady=(5,0))
        
        btn_frame = ttk.Frame(inner_frame)
        btn_frame.pack(pady=20, fill="x", expand=True)
        ttk.Button(btn_frame, text="セクション消化", command=lambda: self.start(self.controller.MODE_DIGEST)).pack(pady=4, fill="x")
        ttk.Button(btn_frame, text="ランダム出題", command=lambda: self.start(self.controller.MODE_RANDOM)).pack(pady=4, fill="x")
        ttk.Button(btn_frame, text="覚えた単語から出題", command=lambda: self.start(self.controller.MODE_LEARNED)).pack(pady=4, fill="x")
        ttk.Button(btn_frame, text="間違えた単語から出題", command=lambda: self.start(self.controller.MODE_MISTAKE)).pack(pady=4, fill="x")
        ttk.Button(inner_frame, text="単語リスト編集", command=lambda: self.controller.show_frame(EditModeFrame)).pack(pady=(8, 0), fill="x")

    def start(self, mode):
        section = self.controller.main_menu_section.get()
        count = self.controller.main_menu_count.get()
        
        if not section:
            messagebox.showwarning("注意", "セクションが選択されていません。")
            return
            
        self.controller.start_quiz(mode, section, count)

# ===== クイズ画面 =====
class QuizFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.quiz_words, self.current_word, self.current_index, self.score, self.selected_section = [], None, 0, 0, ""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.progress_label = ttk.Label(self, text="", font=("Meiryo", 10))
        self.progress_label.grid(row=0, column=0, pady=(12, 4))
        self.word_label = ttk.Label(self, text="", style="QuizWord.TLabel", wraplength=280)
        self.word_label.grid(row=1, column=0, pady=8, padx=15)
        self.buttons_frame = ttk.Frame(self)
        self.buttons_frame.grid(row=2, column=0, padx=15, sticky="ew")
        self.choice_buttons = []
        for i in range(4):
            btn = ttk.Button(self.buttons_frame, text="", command=lambda b=i: self.check_answer(b))
            btn.pack(pady=3, ipady=4, fill="x")
            self.choice_buttons.append(btn)
        self.feedback_label = ttk.Label(self, text="", font=("Meiryo", 14, "bold"))
        self.feedback_label.grid(row=3, column=0, pady=12)

    def prepare_frame(self, words, selected_section):
        self.quiz_words, self.selected_section, self.current_index, self.score = words, selected_section, 0, 0
        self.controller.session_mistakes = []
        self.display_question()

    def display_question(self):
        if self.current_index >= len(self.quiz_words):
            self.controller.show_frame(ResultConfirmationFrame, 
                                       quiz_words=self.quiz_words, 
                                       session_mistakes=self.controller.session_mistakes,
                                       score=self.score)
            return
        self.current_word = self.quiz_words[self.current_index]
        self.progress_label.config(text=f"{self.current_index + 1} / {len(self.quiz_words)}")
        self.word_label.config(text=self.current_word["word"])
        
        if self.selected_section == "すべて":
            meanings_pool = list(chain.from_iterable(ALL_WORDS_FROM_CSV.values()))
        else:
            meanings_pool = ALL_WORDS_FROM_CSV.get(self.selected_section, [])
            
        correct_answer = self.current_word["meaning"]
        all_meanings = {w["meaning"] for w in meanings_pool}
        all_meanings.discard(correct_answer)
        
        wrong_choices = random.sample(list(all_meanings), min(3, len(all_meanings)))
        options = wrong_choices + [correct_answer]
        random.shuffle(options)
        
        for i, option in enumerate(options):
            self.choice_buttons[i].config(text=option, state="normal", style="TButton")

    def check_answer(self, idx):
        selected_answer = self.choice_buttons[idx].cget("text")
        correct_answer = self.current_word["meaning"]
        
        if selected_answer == correct_answer:
            delay = 1100  # 正解時の表示時間
            self.score += 1
            self.feedback_label.config(text="正解！", foreground="#50D555")
            self.choice_buttons[idx].config(style="Correct.TButton")
        else:
            delay = 1600  # 不正解時の表示時間を2.0秒に設定
            self.controller.session_mistakes.append(self.current_word)
            self.feedback_label.config(text="不正解！", foreground="#DD5B51")
            self.choice_buttons[idx].config(style="Incorrect.TButton")
            for btn in self.choice_buttons:
                if btn.cget("text") == correct_answer:
                    btn.config(style="Correct.TButton")
                    break
        
        for btn in self.choice_buttons:
            btn.config(state="disabled")
            
        self.after(delay, self.next_question)

    def next_question(self):
        self.current_index += 1
        
        self.word_label.config(text="")
        self.feedback_label.config(text="")
        for btn in self.choice_buttons:
            btn.config(text="", style="TButton")
        
        self.update_idletasks()
        
        self.display_question()

# ===== 結果確認画面 =====
class ResultConfirmationFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

    def prepare_frame(self, quiz_words, session_mistakes, score):
        for widget in self.winfo_children(): widget.destroy()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        ttk.Label(self, text="結果確認", font=("Meiryo", 15, "bold")).grid(row=0, column=0, pady=(22, 5))
        ttk.Label(self, text=f"スコア: {score} / {len(quiz_words)}", font=("Meiryo", 12)).grid(row=1, column=0, pady=4)
        ttk.Label(self, text="「間違い」として記録する単語にチェック", font=("Meiryo", 9)).grid(row=2, column=0, pady=(10, 4))
        self.vars_and_words = []
        mistake_word_set = {m["word"] for m in session_mistakes}
        canvas = tk.Canvas(self, bg="#FAFAFA", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        list_frame = ttk.Frame(canvas)
        list_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=list_frame, anchor="nw")
        canvas.config(yscrollcommand=scrollbar.set)
        canvas.grid(row=3, column=0, sticky="nsew", padx=15)
        scrollbar.grid(row=3, column=1, sticky="ns")
        list_frame.columnconfigure(0, weight=1)
        for idx, word in enumerate(quiz_words):
            var = tk.BooleanVar(value=(word["word"] in mistake_word_set))
            cb_text = f"{word['word']} – {word['meaning']}"
            cb = ttk.Checkbutton(list_frame, text=cb_text, variable=var, style="Result.TCheckbutton")
            cb.grid(row=idx, column=0, sticky="w", padx=5, pady=2)
            self.vars_and_words.append((var, word))
        ttk.Button(self, text="確定して保存", command=self.confirm).grid(
            row=4, column=0, columnspan=2, pady=15, padx=35, sticky="ew"
        )

    def confirm(self):
        checked_words = [word for var, word in self.vars_and_words if var.get()]
        unchecked_words = [word for var, word in self.vars_and_words if not var.get()]
        self.controller.finalize_quiz(checked_words, unchecked_words)

# ===== 単語リスト編集画面 =====
class EditModeFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

    def prepare_frame(self):
        for widget in self.winfo_children(): widget.destroy()
        
        self.grid_columnconfigure((0, 2), weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(2, weight=1)
        
        top_frame = ttk.Frame(self)
        top_frame.grid(row=0, column=0, columnspan=3, pady=(10, 5))
        
        ttk.Label(top_frame, text="セクションで絞り込み:").pack(side="left", padx=(10, 5))
        
        all_sections = ["すべて"] + list(CSV_FILES.keys())
        
        section_menu = ttk.OptionMenu(
            top_frame, 
            self.controller.edit_mode_section, 
            self.controller.edit_mode_section.get(), 
            *all_sections, 
            command=self.refresh_lists,
            style="TMenubutton"
        )
        section_menu.pack(side="left")
        
        ttk.Label(self, text="覚えた単語", font=("Meiryo", 10, "bold")).grid(row=1, column=0, pady=(5,0))
        ttk.Label(self, text="間違い単語", font=("Meiryo", 10, "bold")).grid(row=1, column=2, pady=(5,0))
        
        learned_frame = ttk.Frame(self)
        learned_frame.grid(row=2, column=0, sticky="nsew", padx=(8, 0), pady=5)
        learned_frame.rowconfigure(0, weight=1)
        learned_frame.columnconfigure(0, weight=1)
        self.learned_listbox = tk.Listbox(learned_frame, selectmode="extended", font=("Meiryo", 9))
        learned_scrollbar = ttk.Scrollbar(learned_frame, orient="vertical", command=self.learned_listbox.yview)
        self.learned_listbox.config(yscrollcommand=learned_scrollbar.set)
        self.learned_listbox.grid(row=0, column=0, sticky="nsew")
        learned_scrollbar.grid(row=0, column=1, sticky="ns")

        mistake_frame = ttk.Frame(self)
        mistake_frame.grid(row=2, column=2, sticky="nsew", padx=(0, 8), pady=5)
        mistake_frame.rowconfigure(0, weight=1)
        mistake_frame.columnconfigure(0, weight=1)
        self.mistake_listbox = tk.Listbox(mistake_frame, selectmode="extended", font=("Meiryo", 9))
        mistake_scrollbar = ttk.Scrollbar(mistake_frame, orient="vertical", command=self.mistake_listbox.yview)
        self.mistake_listbox.config(yscrollcommand=mistake_scrollbar.set)
        self.mistake_listbox.grid(row=0, column=0, sticky="nsew")
        mistake_scrollbar.grid(row=0, column=1, sticky="ns")
        
        button_frame = ttk.Frame(self)
        button_frame.grid(row=2, column=1, padx=4)
        ttk.Button(button_frame, text=">", command=self.move_to_mistake, width=2).pack(pady=10)
        ttk.Button(button_frame, text="<", command=self.move_to_learned, width=2).pack(pady=10)
        
        ttk.Button(self, text="メニューに戻る", command=self.on_close).grid(
            row=3, column=0, columnspan=3, pady=10, padx=30, sticky="ew"
        )
        
        self.refresh_lists()

    def refresh_lists(self, *_):
        self.learned_listbox.delete(0, tk.END)
        self.mistake_listbox.delete(0, tk.END)

        selected_section = self.controller.edit_mode_section.get()

        learned_pool = self.controller.learned_words
        mistake_pool = self.controller.mistake_words

        if selected_section != "すべて":
            learned_pool = [w for w in learned_pool if w.get('section') == selected_section]
            mistake_pool = [w for w in mistake_pool if w.get('section') == selected_section]

        self.sorted_learned = sorted(learned_pool, key=lambda x: x.get('word', ''))
        self.sorted_mistakes = sorted(mistake_pool, key=lambda x: x.get('word', ''))
        
        for word in self.sorted_learned: self.learned_listbox.insert(tk.END, f"{word['word']}")
        for word in self.sorted_mistakes: self.mistake_listbox.insert(tk.END, f"{word['word']}")

    def move_to_mistake(self):
        selected_indices = self.learned_listbox.curselection()
        if not selected_indices: return
        
        words_to_move = [self.sorted_learned[i] for i in selected_indices]
        self.controller.move_words_to_dest(words_to_move, self.controller.learned_words, self.controller.mistake_words)
        self.refresh_lists()

    def move_to_learned(self):
        selected_indices = self.mistake_listbox.curselection()
        if not selected_indices: return
        
        words_to_move = [self.sorted_mistakes[i] for i in selected_indices]
        self.controller.move_words_to_dest(words_to_move, self.controller.mistake_words, self.controller.learned_words)
        self.refresh_lists()

    def on_close(self):
        save_json(LEARNED_FILE, self.controller.learned_words)
        save_json(MISTAKE_FILE, self.controller.mistake_words)
        self.controller.show_frame(MainMenu)

# ===== アプリケーションの実行 =====
if __name__ == "__main__":
    app = FlashcardApp()
    app.mainloop()
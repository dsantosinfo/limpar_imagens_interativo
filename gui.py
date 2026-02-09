import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext
import threading
import queue
from typing import Optional

from logic import ImageCleanerLogic

class MainApplication(tk.Tk):
    """
    Classe principal da aplicação que constrói e gerencia a interface gráfica (GUI).
    """
    WINDOW_WIDTH: int = 700
    WINDOW_HEIGHT: int = 500

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # --- Configuração da Janela Principal ---
        self.title("Limpador de Thumbnails de Imagem")
        self.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}")
        self.minsize(self.WINDOW_WIDTH, self.WINDOW_HEIGHT)
        
        # --- Instâncias e Variáveis de Estado ---
        self.cleaner_logic = ImageCleanerLogic()
        self.log_queue = queue.Queue()
        self.folder_path = tk.StringVar()
        self.dry_run = tk.BooleanVar(value=True) # Modo simulação ativado por padrão
        
        # --- Construção da Interface ---
        self._create_widgets()
        
        # --- Iniciar o processador de logs da thread ---
        self.process_log_queue()

    def _create_widgets(self):
        """Cria e posiciona todos os widgets na janela."""
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Configuração do grid
        main_frame.columnconfigure(1, weight=1)

        # --- Seção de Seleção de Pasta ---
        folder_label = ttk.Label(main_frame, text="Pasta Raiz:")
        folder_label.grid(row=0, column=0, padx=(0, 5), pady=5, sticky=tk.W)
        
        self.folder_entry = ttk.Entry(main_frame, textvariable=self.folder_path, state="readonly")
        self.folder_entry.grid(row=0, column=1, padx=5, pady=5, sticky=tk.EW)
        
        self.select_button = ttk.Button(main_frame, text="Selecionar Pasta...", command=self.select_folder)
        self.select_button.grid(row=0, column=2, padx=(5, 0), pady=5, sticky=tk.E)

        # --- Seção de Opções e Ação ---
        options_frame = ttk.Frame(main_frame)
        options_frame.grid(row=1, column=0, columnspan=3, pady=10, sticky=tk.EW)
        
        self.dry_run_check = ttk.Checkbutton(options_frame, text="Modo Simulação (não apaga arquivos)", variable=self.dry_run)
        self.dry_run_check.pack(side=tk.LEFT)
        
        self.start_button = ttk.Button(options_frame, text="INICIAR VARREDURA", command=self.start_cleanup_thread)
        self.start_button.pack(side=tk.RIGHT)
        
        # --- Seção de Log ---
        log_frame = ttk.LabelFrame(main_frame, text="Log da Operação", padding="5")
        log_frame.grid(row=2, column=0, columnspan=3, pady=5, sticky="nsew")
        main_frame.rowconfigure(2, weight=1) # Faz o log frame expandir verticalmente
        
        self.log_area = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, state="disabled")
        self.log_area.pack(fill=tk.BOTH, expand=True)

        # --- Barra de Status ---
        self.status_label = ttk.Label(main_frame, text="Pronto para iniciar.", anchor=tk.W)
        self.status_label.grid(row=3, column=0, columnspan=3, pady=(10, 0), sticky=tk.EW)

    def select_folder(self):
        """Abre o diálogo para selecionar uma pasta."""
        path = filedialog.askdirectory(title="Selecione a pasta de uploads do WordPress")
        if path:
            self.folder_path.set(path)
            self.status_label.config(text=f"Pasta selecionada: {path}")
            # Limpa o log para uma nova análise
            self._log_message("", clear=True)

    def start_cleanup_thread(self):
        """Inicia a lógica de limpeza em uma nova thread para não bloquear a GUI."""
        path = self.folder_path.get()
        if not path:
            self.status_label.config(text="ERRO: Por favor, selecione uma pasta primeiro.")
            return

        self._toggle_ui_state(enabled=False)
        self._log_message("", clear=True)
        self.status_label.config(text="Varredura em progresso...")
        
        # A thread garante que a GUI permaneça responsiva
        self.cleanup_thread = threading.Thread(
            target=self._run_cleanup_logic,
            args=(path, self.dry_run.get()),
            daemon=True
        )
        self.cleanup_thread.start()

    def _run_cleanup_logic(self, path: str, dry_run: bool):
        """Método executado pela thread. Chama a lógica de negócio."""
        total_encontrado, total_apagado = self.cleaner_logic.find_and_delete_thumbnails(
            root_path=path,
            dry_run=dry_run,
            progress_callback=lambda msg: self.log_queue.put(msg)
        )
        # Envia um sinal de conclusão com os resultados
        self.log_queue.put(("DONE", total_encontrado, total_apagado))
        
    def process_log_queue(self):
        """Verifica a fila de logs da thread e atualiza a GUI."""
        try:
            while True:
                message = self.log_queue.get_nowait()
                if isinstance(message, tuple) and message[0] == "DONE":
                    _, total_encontrado, total_apagado = message
                    self._toggle_ui_state(enabled=True)
                    if self.dry_run.get():
                        summary = f"Simulação concluída. {total_encontrado} arquivos seriam analisados."
                    else:
                        summary = f"Operação concluída. {total_apagado} de {total_encontrado} arquivos foram apagados."
                    self.status_label.config(text=summary)
                else:
                    self._log_message(str(message))
        except queue.Empty:
            pass  # Fila vazia, nada a fazer
        finally:
            self.after(100, self.process_log_queue) # Re-agenda a verificação

    def _log_message(self, message: str, clear: bool = False):
        """Adiciona uma mensagem à área de log de forma segura."""
        self.log_area.config(state="normal")
        if clear:
            self.log_area.delete('1.0', tk.END)
        if message:
            self.log_area.insert(tk.END, message + "\n")
            self.log_area.see(tk.END) # Auto-scroll
        self.log_area.config(state="disabled")

    def _toggle_ui_state(self, enabled: bool):
        """Habilita ou desabilita os controles da interface."""
        state = "normal" if enabled else "disabled"
        self.select_button.config(state=state)
        self.start_button.config(state=state)
        self.dry_run_check.config(state=state)
        self.folder_entry.config(state="readonly" if enabled else "disabled")
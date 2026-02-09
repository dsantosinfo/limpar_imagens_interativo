from gui import MainApplication

def main():
    """
    Ponto de entrada principal para a aplicação.
    Cria a instância da GUI e inicia o loop de eventos do Tkinter.
    """
    try:
        app = MainApplication()
        app.mainloop()
    except Exception as e:
        # Um fallback para capturar erros de inicialização.
        # Idealmente, logs mais robustos seriam implementados aqui em uma aplicação maior.
        print(f"Ocorreu um erro fatal ao iniciar a aplicação: {e}")

if __name__ == "__main__":
    # O bloco __name__ == "__main__" garante que o código só seja
    # executado quando o script é chamado diretamente.
    main()
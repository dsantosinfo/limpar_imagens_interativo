import os
import re
import sys
from typing import Callable, Tuple, List

class ImageCleanerLogic:
    """
    Encapsula a lógica de negócio para encontrar e excluir
    imagens de thumbnail geradas pelo WordPress ou sistemas similares.
    
    Esta classe foi projetada para ser executada em uma thread separada
    e comunicar o progresso através de uma função de callback.
    """
    
    # Expressão regular para encontrar o padrão '-LxA' (ex: -150x150) no final do nome do arquivo.
    PADRAO_REGEX: re.Pattern = re.compile(r'-\d+x\d+$')
    
    # Lista de extensões de imagem a serem consideradas.
    EXTENSOES_IMAGEM: Tuple[str, ...] = ('.jpg', '.jpeg', '.png', '.gif', '.webp')

    def find_and_delete_thumbnails(self,
                                     root_path: str,
                                     dry_run: bool,
                                     progress_callback: Callable[[str], None]) -> Tuple[int, int]:
        """
        Varre recursivamente um diretório em busca de thumbnails e os exclui.

        Args:
            root_path (str): O caminho completo para a pasta raiz a ser verificada.
            dry_run (bool): Se True, apenas simula a exclusão e relata o que seria feito.
            progress_callback (Callable[[str], None]): Função chamada para relatar o progresso.

        Returns:
            Tuple[int, int]: Uma tupla contendo (total_encontrado, total_apagado).
        """
        if not os.path.isdir(root_path):
            progress_callback(f"ERRO: O caminho '{root_path}' não é um diretório válido.")
            return 0, 0

        total_encontrado: int = 0
        total_apagado: int = 0
        
        modo = "SIMULAÇÃO" if dry_run else "EXCLUSÃO"
        progress_callback(f"--- INICIANDO MODO DE {modo} ---")
        progress_callback(f"Buscando em: {root_path}\n")

        try:
            for subdir, _, files in os.walk(root_path):
                for file in files:
                    nome_base, extensao = os.path.splitext(file)
                    
                    if extensao.lower() in self.EXTENSOES_IMAGEM and self.PADRAO_REGEX.search(nome_base):
                        caminho_completo = os.path.join(subdir, file)
                        total_encontrado += 1
                        
                        if dry_run:
                            progress_callback(f"[Encontrado]: {caminho_completo}")
                        else:
                            try:
                                os.remove(caminho_completo)
                                total_apagado += 1
                                progress_callback(f"[Apagado]: {caminho_completo}")
                            except OSError as e:
                                progress_callback(f"[ERRO ao apagar]: {caminho_completo} -> {e}")
                                
        except Exception as e:
            progress_callback(f"\nERRO INESPERADO durante a varredura: {e}")
            # Garante que o processo seja interrompido em caso de erro grave (ex: permissão de leitura)
            
        progress_callback("\n--- OPERAÇÃO CONCLUÍDA ---")
        return total_encontrado, total_apagado
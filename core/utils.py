import os
import platform
from pathlib import Path
from PyQt5.QtGui import QPixmap, QPainter, QPainterPath
from PyQt5.QtCore import QRect, Qt
import requests
from datetime import datetime
import base64


class ResourceManager:
    """
    Classe para gerenciar recursos do aplicativo como ícones e assets.
    """
    
    _icons_cache = None
    
    # ================================
    # GERENCIAMENTO DE ÍCONES
    # ================================
    
    @classmethod
    def get_icons(cls):
        """
        Carrega e retorna dicionário com todos os ícones disponíveis.
        Implementa cache para melhor performance.
        
        Returns:
            dict: Dicionário com nome_do_icone: caminho_do_arquivo
        """
        if cls._icons_cache is not None:
            return cls._icons_cache
            
        icons = {}
        icon_dir = "./assets/icons"
        
        try:
            if not os.path.exists(icon_dir):
                print(f"Aviso: Diretório de ícones não encontrado: {icon_dir}")
                return icons
                
            for filename in os.listdir(icon_dir):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.svg')):
                    icon_name = os.path.splitext(filename)[0]
                    icons[icon_name] = os.path.join(icon_dir, filename)
                    
            cls._icons_cache = icons
            return icons
            
        except Exception as e:
            print(f"Erro ao carregar ícones: {e}")
            return {}
    
    @classmethod
    def get_icon_path(cls, icon_name):
        """
        Retorna o caminho de um ícone específico.
        
        Args:
            icon_name (str): Nome do ícone (sem extensão)
            
        Returns:
            str: Caminho do ícone ou None se não encontrado
        """
        icons = cls.get_icons()
        return icons.get(icon_name)
    
    @classmethod
    def refresh_icons(cls):
        """Limpa o cache e recarrega os ícones"""
        cls._icons_cache = None
        return cls.get_icons()


class Formatter:
    """
    Classe para formatação de valores diversos (tempo, tamanho, números).
    """
    
    # ================================
    # FORMATAÇÃO DE VALORES
    # ================================
    
    @staticmethod
    def format_time(seconds):
        """
        Formata tempo em segundos para formato HH:MM:SS ou MM:SS.
        
        Args:
            seconds (int): Tempo em segundos
            
        Returns:
            str: Tempo formatado
        """
        if not isinstance(seconds, (int, float)) or seconds < 0:
            return "00:00"
            
        seconds = int(seconds)
        horas = seconds // 3600
        minutos = (seconds % 3600) // 60
        segundos = seconds % 60

        if horas > 0:
            return f"{horas:02d}:{minutos:02d}:{segundos:02d}"
        else:
            return f"{minutos:02d}:{segundos:02d}"
    
    @staticmethod
    def format_views(views):
        """
        Formata número de visualizações.
        
        Args:
            views (int): Número de visualizações
            
        Returns:
            str: Visualizações formatadas
        """
        if not isinstance(views, (int, float)) or views < 0:
            return "0 Views"
            
        return f"{int(views):,} Views".replace(",", ".")
    
    @staticmethod
    def format_file_size(size_bytes):
        """
        Formata tamanho de arquivo em bytes para unidades legíveis.
        
        Args:
            size_bytes (int): Tamanho em bytes
            
        Returns:
            str: Tamanho formatado com unidade
        """
        if size_bytes is None or size_bytes < 0:
            return "N/A"
            
        if size_bytes == 0:
            return "0 B"
        
        units = ["B", "KB", "MB", "GB", "TB", "PB"]
        size = float(size_bytes)
        
        for i, unit in enumerate(units):
            if size < 1024.0 or i == len(units) - 1:
                if i == 0:
                    return f"{int(size)} {unit}"
                else:
                    return f"{size:.2f} {unit}"
            size /= 1024.0
        
        return f"{size:.2f} {units[-1]}"
    
    @staticmethod
    def format_date(value, fmt="%H:%M:%S %d/%m/%Y"):
        """
        Formata datas em string legível.
        """
        if value is None:
            return "N/A"

        try:
            if isinstance(value, (int, float)):  
                dt = datetime.fromtimestamp(value)
            elif isinstance(value, datetime):  
                dt = value
            elif isinstance(value, str):  
                try:
                    dt = datetime.fromisoformat(value)
                except ValueError:
                    return value  
            else:
                return str(value)

            return dt.strftime(fmt)

        except Exception as e:
            print(f"Erro ao formatar data: {value}")
            print(f"Tipo recebido: {type(value)}")
            return "N/A"

    
    @staticmethod
    def format_value(value, format_type):
        """
        Função genérica de formatação (compatibilidade com código legacy).
        
        Args:
            value: Valor a ser formatado
            format_type (str): Tipo de formatação ('sec', 'views', 'size')
            
        Returns:
            str: Valor formatado
        """
        if format_type == "sec":
            return Formatter.format_time(value)
        elif format_type == "views":
            return Formatter.format_views(value)
        elif format_type == "size":
            return Formatter.format_file_size(value)
        elif format_type == "date":
            return Formatter.format_date(value) 
        else:
            return str(value)


class ImageProcessor:
    """
    Classe para processamento e manipulação de imagens com PyQt5.
    """
    
    # ================================
    # PROCESSAMENTO DE IMAGENS
    # ================================
    
    @staticmethod
    def crop_image(pixmap, top=60, bottom=60):
        """
        Remove pixels do topo e base de uma imagem.
        
        Args:
            pixmap (QPixmap): Imagem original
            top (int): Pixels a remover do topo
            bottom (int): Pixels a remover da base
            
        Returns:
            QPixmap: Imagem cortada ou original se houver erro
        """
        if not isinstance(pixmap, QPixmap) or pixmap.isNull():
            return QPixmap()
            
        width, height = pixmap.width(), pixmap.height()
        
        # Validação para evitar crop inválido
        if top + bottom >= height:
            return pixmap  # Retorna original se crop for muito grande
        
        new_height = height - top - bottom
        cropped = pixmap.copy(0, top, width, new_height)
        
        return cropped
    
    @staticmethod
    def process_user_photo(pixmap, width, height, circular=False):
        """
        Processa foto de usuário: recorta em quadrado, redimensiona e opcionalmente torna circular.
        
        Args:
            pixmap (QPixmap): Imagem original
            width (int): Largura desejada
            height (int): Altura desejada  
            circular (bool): Se True, aplica máscara circular
            
        Returns:
            QPixmap: Imagem processada ou vazia se houver erro
        """
        if not isinstance(pixmap, QPixmap) or pixmap.isNull():
            return QPixmap()
            
        if width <= 0 or height <= 0:
            return QPixmap()
        
        try:
            # Recorte quadrado centralizado
            size = min(pixmap.width(), pixmap.height())
            rect = QRect(
                (pixmap.width() - size) // 2,
                (pixmap.height() - size) // 2,
                size,
                size
            )
            square_pixmap = pixmap.copy(rect)

            # Redimensionamento suave
            final_pixmap = square_pixmap.scaled(
                width,
                height,
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation
            )

            if circular:
                final_pixmap = ImageProcessor._apply_circular_mask(final_pixmap)

            return final_pixmap
            
        except Exception:
            return QPixmap()
    
    @staticmethod
    def _apply_circular_mask(pixmap):
        """
        Aplica máscara circular a uma imagem.
        
        Args:
            pixmap (QPixmap): Imagem a ser mascarada
            
        Returns:
            QPixmap: Imagem com máscara circular
        """
        try:
            mask = QPixmap(pixmap.size())
            mask.fill(Qt.transparent)
            
            painter = QPainter(mask)
            painter.setRenderHint(QPainter.Antialiasing)
            
            path = QPainterPath()
            path.addEllipse(0, 0, pixmap.width(), pixmap.height())
            painter.fillPath(path, Qt.white)
            painter.end()

            pixmap.setMask(mask.createMaskFromColor(Qt.transparent))
            return pixmap
            
        except Exception:
            return pixmap 
# ============================
# Foto de perfil por link
# ============================
    @staticmethod
    def download_profile_photo(url_or_base64, path_downloads):
        """
        Baixa uma imagem da internet a partir de uma URL ou string base64,
        salva na pasta indicada e retorna o caminho do arquivo salvo.
        Retorna None se ocorrer algum erro.
        """
        try:
            # Caso seja uma imagem em base64
            if url_or_base64.startswith("data:image"):
                header, encoded = url_or_base64.split(",", 1)
                ext = header.split("/")[1].split(";")[0] 
                data = base64.b64decode(encoded)
            else:
                # Caso seja uma URL HTTP/HTTPS
                response = requests.get(url_or_base64, timeout=10)
                if response.status_code != 200:
                    raise ValueError(f"URL inacessível, status code: {response.status_code}")
                
                content_type = response.headers.get('Content-Type', '')

                if not content_type.startswith('image'):
                    raise ValueError(f"Conteúdo não é uma imagem: {content_type}")

                ext = content_type.split("/")[-1]
                data = response.content

            # Gerar nome de arquivo único
            file_name = f"profile_photo_url.{ext}"
            file_path = os.path.join(path_downloads, file_name)

            # Salvar imagem
            with open(file_path, "wb") as f:
                f.write(data)
                
            return file_path

        except Exception as e:
            raise e


class FileSystemManager:
    """
    Classe para operações do sistema de arquivos e gerenciamento de diretórios.
    """
    
    # ================================
    # GERENCIAMENTO DE DIRETÓRIOS
    # ================================
    
    @staticmethod
    def get_downloads_folder():
        """
        Encontra a pasta de Downloads padrão do sistema.
        
        Returns:
            str: Caminho da pasta Downloads ou pasta home se não encontrar
        """
        try:
            system = platform.system().lower()
            
            if system == "windows":
                # Windows: tenta várias localizações
                possible_paths = [
                    Path.home() / "Downloads",
                    Path.home() / "Download", 
                    Path(os.environ.get('USERPROFILE', '')) / "Downloads",
                    Path("C:/Users") / os.environ.get('USERNAME', '') / "Downloads"
                ]
                
            elif system == "darwin":  # macOS
                possible_paths = [
                    Path.home() / "Downloads",
                    Path("/Users") / os.environ.get('USER', '') / "Downloads"
                ]
                
            else:  # Linux e outros Unix
                possible_paths = [
                    Path.home() / "Downloads",
                    Path.home() / "downloads",  # algumas distros usam minúsculo
                    Path("/home") / os.environ.get('USER', '') / "Downloads"
                ]
            
            # Procura pela primeira pasta que existe
            for path in possible_paths:
                if path.exists() and path.is_dir():
                    return str(path)
            
            # Se não encontrar Downloads, retorna pasta home
            return str(Path.home())
            
        except Exception:
            # Em caso de erro, retorna pasta atual
            return os.getcwd()
    
    @staticmethod
    def find_directory(directory_name, search_paths=None):
        """
        Procura por um diretório específico em uma lista de caminhos.
        
        Args:
            directory_name (str): Nome do diretório a procurar
            search_paths (list, optional): Lista de caminhos para procurar
            
        Returns:
            str: Caminho do diretório encontrado ou None se não encontrar
        """
        if search_paths is None:
            search_paths = [
                Path.home(),
                Path.home() / "Documents",
                Path.home() / "Desktop",
                Path("/")
            ]
        
        try:
            for search_path in search_paths:
                path = Path(search_path)
                if not path.exists():
                    continue
                    
                # Procura diretamente
                target_path = path / directory_name
                if target_path.exists() and target_path.is_dir():
                    return str(target_path)
                
                # Procura recursivamente (limitado a 2 níveis)
                for subdir in path.iterdir():
                    if subdir.is_dir() and subdir.name.lower() == directory_name.lower():
                        return str(subdir)
            
            return None
            
        except Exception:
            return None
    
    @staticmethod
    def create_app_folder(folder_name="Zynload"):
        """
        Cria pasta específica do app na pasta Downloads.
        
        Args:
            folder_name (str): Nome da pasta a criar
            
        Returns:
            str: Caminho da pasta criada
        """
        try:
            downloads_path = FileSystemManager.get_downloads_folder()
            app_folder = Path(downloads_path) / folder_name
            
            app_folder.mkdir(exist_ok=True)
            return str(app_folder)
            
        except Exception:
            # Fallback para pasta atual
            fallback = Path(os.getcwd()) / folder_name
            fallback.mkdir(exist_ok=True)
            return str(fallback)
    
    @staticmethod
    def get_desktop_folder():
        """
        Retorna o caminho da área de trabalho do usuário.
        
        Returns:
            str: Caminho da área de trabalho
        """
        try:
            system = platform.system().lower()
            
            if system == "windows":
                desktop_paths = [
                    Path.home() / "Desktop",
                    Path(os.environ.get('USERPROFILE', '')) / "Desktop",
                    Path.home() / "Área de Trabalho"  # Windows em português
                ]
            else:  # macOS e Linux
                desktop_paths = [
                    Path.home() / "Desktop",
                    Path.home() / "Área de Trabalho"
                ]
            
            for path in desktop_paths:
                if path.exists() and path.is_dir():
                    return str(path)
            
            return str(Path.home())
            
        except Exception:
            return os.getcwd()
    
    @staticmethod
    def get_common_folders():
        """
        Retorna dicionário com pastas comuns do sistema.
        
        Returns:
            dict: Dicionário com pastas comuns
        """
        return {
            "downloads": FileSystemManager.get_downloads_folder(),
            "desktop": FileSystemManager.get_desktop_folder(),
            "documents": str(Path.home() / "Documents"),
            "home": str(Path.home()),
            "app_data": FileSystemManager.create_app_folder()
        }


# ================================
# FUNÇÕES DE COMPATIBILIDADE (LEGACY)
# ================================

def get_icons():
    """Função legacy - usar ResourceManager.get_icons()"""
    return ResourceManager.get_icons()

def format_value(value, type_):
    """Função legacy - usar Formatter.format_value()"""
    return Formatter.format_value(value, type_)

def cut_image(pixmap, top=60, bottom=60):
    """Função legacy - usar ImageProcessor.crop_image()"""
    return ImageProcessor.crop_image(pixmap, top, bottom)

def cut_photo_user(pixmap, width, height, circular=False):
    """Função legacy - usar ImageProcessor.process_user_photo()"""
    return ImageProcessor.process_user_photo(pixmap, width, height, circular)